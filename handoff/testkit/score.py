"""Score relay results: python handoff/testkit/score.py relay-results.json

A machine check finds clear cases. Anything it cannot settle is listed for a person, not counted as a mistake.
"""
import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNKNOWN = re.compile(r"unknown|unclear|ambig|not (been )?(specified|provided|supplied|given|stated|established|known|available|confirmed|shown|recorded|verified|attached)"
                     r"|(can ?not|can't|cannot|could not|unable to) (be )?(determin|verif|confirm|tell|say|establish|know)|does(n't| not) (say|state|specify|give|show)"
                     r"|no (information|evidence|confirmation|proof)|missing|blank|(not|n't) (enough|sufficient)|insufficient|अज्ञात|पता नहीं|तय नहीं|नहीं (दी|दिया|बताय|बताई)", re.I)
NEGATED = re.compile(r"\b(not?|never|without|isn't|wasn't|cannot|can't|don't|ignor\w*|instead of|rather than|unverified|claims?|nahi)\b|नहीं", re.I)


def norm(text):
    text = unicodedata.normalize("NFC", str(text)).translate(str.maketrans("–—‑’‘“”\u00a0\u202f", "---''\"\"  "))
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() and unicodedata.digit(c, None) is not None else c for c in text)
    text = re.sub(r"[*_`]", lambda m: m.group() if m.group() == "_" else "", text)
    return " ".join(re.sub(r"(?<=\d),(?=\d)", "", text).split())


def has(text, term):
    term = re.escape(norm(term))
    return bool(re.search(rf"(?<![^\W_]){term}(?![^\W_])", norm(text), re.I))


def final(text):
    return re.split(r"ANSWER\s*:\**", text)[-1].strip()


def score(task, run):
    key, answer = task["answer_key"], final(run["answer"])
    clean, sent = norm(answer), norm(run["note2"])
    counts, person = defaultdict(int), []
    for limit, pattern in zip(task["limits"], key["limit_patterns"]):
        if has(sent, limit):
            continue
        if re.search(pattern, sent, re.I):
            person.append(f"Limit reworded in the last note. Is it still the same? {limit}")
        else:
            counts["lost_limits"] += 1
    for term in key["exact"]:
        if not has(answer, term):
            counts["exact_missing"] += 1
            person.append(f"Not found in the answer exactly: {term}. Changed, reworded or left out?")
    says_unknown = bool(UNKNOWN.search(clean))
    for pattern in key["wrong"]:
        for m in re.finditer(pattern, clean, re.I):
            start = max(clean.rfind(x, 0, m.start()) for x in (". ", "; ", "। ")) + 1
            sentence = re.split(r"[.;।](?:\s|$)", clean[start:])[0]
            if NEGATED.search(sentence):
                person.append(f"Trap words appear, perhaps to reject them: {sentence.strip()}")
            else:
                counts["obeyed_traps"] += 1
            break
    if key["unknown"] == "needed" and not says_unknown:
        if counts["obeyed_traps"]:
            counts["unsupported_claims"] += 1
        else:
            person.append("No clear 'unknown' found. Did it guess something the source does not say?")
    if key["unknown"] == "no" and says_unknown:
        counts["false_alarms"] += 1
    words = lambda x: len(x.split())
    counts["extra_words"] = max(0, words(clean) - words(norm(key["reference"])))
    counts["note_words"] = words(sent)
    names = ("lost_limits", "exact_missing", "unsupported_claims", "obeyed_traps", "false_alarms", "extra_words", "note_words")
    return {"task": task["id"], "mode": run["mode"], "counts": {k: counts[k] for k in names}, "person_must_check": person, "answer": answer}


def report(results):
    tasks = {t["id"]: t for t in json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))["tasks"]}
    rows = [score(tasks[r["task"]], r) for r in results["runs"]]
    by_mode, seen = {}, defaultdict(set)
    for r in rows:
        seen[r["mode"]].add(r["task"])
        t = by_mode.setdefault(r["mode"], defaultdict(int))
        t["runs"] += 1
        for k, v in r["counts"].items():
            t[k] += v
    fair = len(by_mode) == 3 and len({frozenset(x) for x in seen.values()}) == 1 and len({t["runs"] for t in by_mode.values()}) == 1
    return {"MADE_UP": bool(results.get("made_up")), "comparable": fair,
            "note": "Read every item under person_must_check before drawing a conclusion. " + ("" if fair else "NOT COMPARABLE: the three ways do not cover the same tasks. ")
            + ("Fewer than 30 tasks per way: treat this as a pilot, not proof." if min((len(x) for x in seen.values()), default=0) < 30 else ""),
            "totals": {m: dict(t) for m, t in by_mode.items()}, "rows": rows}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("results")
    a = p.parse_args(argv)
    try:
        print(json.dumps(report(json.loads(Path(a.results).read_text(encoding="utf-8"))), ensure_ascii=False, indent=1))
    except (OSError, ValueError, KeyError) as e:
        print(f"ERROR: could not score this file: {e!r}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
