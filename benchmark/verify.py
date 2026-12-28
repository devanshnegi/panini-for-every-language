"""Measure how often the checks are wrong, on data they did not learn from. Writes benchmark/verification.json.

Usage: python benchmark/verify.py UNIMORPH_FOLDER PUD_FOLDER [--half final|dev] [--worlds 100]
UNIMORPH_FOLDER holds one word list per language (see tools/learn_rules.py). PUD_FOLDER holds the Parallel Universal
Dependencies files as CODE.conllu (en, de, hi ...): 1,000 sentences translated by people into 21 languages, CC BY-SA.
Faults were looked for only on the "dev" half of PUD. The published numbers use the "final" half and new random worlds.
"""
import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "benchmark")]
from langrules import agreement, checks, learned  # noqa: E402

ISO = {"ar": "ara", "cs": "ces", "de": "deu", "en": "eng", "es": "spa", "fi": "fin", "fr": "fra", "gl": "glg", "hi": "hin", "id": "ind", "is": "isl", "it": "ita", "ja": "jpn", "ko": "kor",
       "pl": "pol", "pt": "por", "ru": "rus", "sv": "swe", "th": "tha", "tr": "tur", "zh": "cmn"}
TYPING = ["ben", "guj", "hin", "kan", "mal", "mar", "pan", "sin", "snd", "tam", "tel", "urd"]
CASES = dict(Nom="NOM", Acc="ACC", Gen="GEN", Dat="DAT", Abl="ABL", Loc="LOC", Ins="INS", Voc="VOC", Ess="ESS", Par="PRT", Tra="TRANS", Ine="IN+ESS", Ela="IN+ABL", Ill="IN+ALL", Ade="AT+ESS", All="AT+ALL")
pct = lambda a, b: round(100 * a / b, 1) if b else None


def words_of(path):
    table = defaultdict(lambda: defaultdict(set))
    from learn_rules import n
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        p = line.split("\t")
        if len(p) >= 3 and p[0].strip() and p[1].strip() not in ("", "-") and " " not in p[0].strip() + p[1].strip():
            table[n(p[0])][p[2].strip()].add(n(p[1]))
    return table


def resplit(job):
    """Learn again on three new splits. Controls: leave the word unchanged; learn from forms given to the wrong words."""
    import learn_rules as L
    path, tags = job
    table, out = words_of(path), []
    for seed in (101, 102, 103):
        rng, words = random.Random(seed), sorted(table)
        rng.shuffle(words)
        cut, c = min(len(words), 3000) // 5, Counter()  # the same hidden words as in 0.3.0
        words = words[:cut + L.TEACH]
        for tag in tags:
            test, train = ([(w, table[w][tag]) for w in part if tag in table[w]] for part in (words[:cut], words[cut:]))
            if len(test) < 10:
                continue
            how = L.choose(train)
            rules, forms = L.learn(train, how), [f for _, f in train]
            rng.shuffle(forms)
            wrong = L.learn([(w, f) for (w, _), f in zip(train, forms)], how)
            sure = set(L.strong(rules, train, how)[0])
            for w, gold in test:
                ok = L.predict(rules, w, how) in gold
                c.update(all=1, ok=ok, same=w in gold, control=L.predict(wrong, w, how) in gold)
                if L.key_of(rules, w, how) in sure:
                    c.update(sure=1, sure_ok=ok)
        out.append(c)
    return path.name, out


def check_rules(folder):
    import learn_rules as L
    jobs = [(folder / code, list(learned.load(code)["tags"])[:12]) for code in learned.languages()]
    with Pool() as pool:
        got = [r for r in pool.imap_unordered(resplit, jobs) if all(c["all"] for c in r[1])]
    runs = []
    for i in range(3):
        mid = sorted(pct(r[i]["ok"], r[i]["all"]) for _, r in got)
        t = sum((r[i] for _, r in got), Counter())
        runs.append({"split": i + 1, "answers": t["all"], "middle_language": mid[len(mid) // 2], "all_answers_right": pct(t["ok"], t["all"]), "strong_rules_right": pct(t["sure_ok"], t["sure"]), "strong_share": pct(t["sure"], t["all"]),
                     "control_word_unchanged": pct(t["same"], t["all"]), "control_forms_given_to_wrong_words": pct(t["control"], t["all"])})
    wide = max(max(pct(c["ok"], c["all"]) for c in r) - min(pct(c["ok"], c["all"]) for c in r) for _, r in got)
    return {"languages": len(got), "runs": runs, "largest_change_between_splits": round(wide, 1)}


def outside_words(folder, pud, half):
    """Nouns from real sentences, a source the rules never saw. Words in the training list are left out."""
    from learn_rules import TEACH, n
    out = {}
    for short, iso in ISO.items():
        if iso not in learned.languages() or not (folder / iso).exists():
            continue
        words = sorted(words_of(folder / iso))
        random.Random(7).shuffle(words)
        known, pack, c, seen = set(words[:min(len(words), 5000) // 5 + TEACH]), learned.load(iso)["tags"], Counter(), set()
        for s in half(agreement.read((pud / f"{short}.conllu").read_text(encoding="utf-8"))):
            for w in s:
                f = w["features"]
                tag = f"N;{CASES.get(f.get('Case'))};{dict(Sing='SG', Plur='PL').get(f.get('Number'))}"
                if w["kind"] != "NOUN" or tag not in pack or set(f) - {"Case", "Number", "Gender", "Animacy", "Definite", "Person"} or not w["lemma"].isalpha() or w["lemma"].isupper() or n(w["lemma"]) in known or (w["lemma"], tag) in seen:
                    continue
                seen.add((w["lemma"], tag))
                t, lemma = pack[tag], n(w["lemma"])
                made, rule = learned.predict(t["rules"], lemma, t.get("how", "ending"))
                ok, key = made is not None and made.lower() == n(w["word"]).lower(), rule and rule.get("when_word_starts_with", rule.get("when_word_ends_in"))
                c.update(all=1, ok=ok)
                if key in t["strong"]:
                    c.update(sure=1, sure_ok=ok)
        if c["all"] >= 30:
            out[iso] = {"words": c["all"], "right": pct(c["ok"], c["all"]), "strong_words": c["sure"], "strong_right": pct(c["sure_ok"], c["sure"])}
    return out


def check_grammar(pud, half):
    """False alarms on real sentences, and how many planted mismatches are missed."""
    out, rng = {}, random.Random(11)
    text = lambda s: "\n".join("\t".join([w["id"], w["word"], w["lemma"], w["kind"], "_", "|".join(f"{k}={v}" for k, v in w["features"].items()) or "_", w["head"], w["full_link"], "_", "_"]) for w in s)
    for short, iso in ISO.items():
        info = agreement.languages().get(iso)
        if not info or "PUD" in info["source"]:
            continue
        sentences = half(agreement.read((pud / f"{short}.conllu").read_text(encoding="utf-8")))
        values, c = defaultdict(set), Counter()
        for s in sentences:
            for w in s:
                for k, v in w["features"].items():
                    values[k].add(v)
        rules = {(r["pair"], r["feature"]) for r in info["rules"] if r["held_on_hidden_sentences"] >= agreement.TRUST}
        by = defaultdict(Counter)
        for s in sentences:
            for name, f, a, b in agreement.pairs(s):
                by[f"{name}: {f}"].update(pairs=1, differ=a["features"][f] != b["features"][f], used=(name, f) in rules)
            before = agreement.check(iso, text(s))
            c["judged"] += before["result"] != "cannot judge"
            c["false"] += before["result"] == "review"
            spots = [(w, k) for w in s if w["kind"] in ("ADJ", "DET", "VERB") and w["link"] in ("amod", "det", "root") for k in ("Gender", "Number", "Case") if k in w["features"] and len(values[k]) > 1]
            if before["result"] != "review" and spots:
                w, k = rng.choice(spots)
                old = w["features"][k]
                w["features"][k] = rng.choice(sorted(values[k] - {old}))
                c["planted"] += 1
                c["caught"] += agreement.check(iso, text(s))["result"] == "review"
                w["features"][k] = old
        out[iso] = {"sentences": len(sentences), "judged": c["judged"], "false_alarms": c["false"], "false_alarm_rate": pct(c["false"], c["judged"]), "planted": c["planted"], "missed": c["planted"] - c["caught"], "missed_rate": pct(c["planted"] - c["caught"], c["planted"]),
                    "by_feature": {k: {"pairs": v["pairs"], "did_not_match": v["differ"], "rate": pct(v["differ"], v["pairs"]), "checked": bool(v["used"])} for k, v in sorted(by.items()) if v["pairs"] >= 20}}
    return out


def pud_texts(path):
    out = {}
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        i, t = re.search(r"^# sent_id = (.+)$", block, re.M), re.search(r"^# text = (.+)$", block, re.M)
        if i and t:
            out[i.group(1)] = (t.group(1), [r.split("\t")[1] for r in block.splitlines() if "Polarity=Neg" in r])
    return out


def spoil(part, text, negatives, rng):
    """Plant one mistake. This does not use the checker's own word lists. None if there is nothing to spoil."""
    if part == "number changed":
        spots = [m for m in re.finditer(r"\d", text)]
        if spots:
            m = rng.choice(spots)
            return text[:m.start()] + str((int(m.group()) + rng.randint(1, 9)) % 10) + text[m.end():]
    if part == "number dropped" and re.search(r"\d[\d.,]*", text):
        return re.sub(r"\d[\d.,]*", "", text, count=1)
    if part == "money sign changed" and re.search(r"[$€£]", text):
        return re.sub(r"[$€£]", lambda m: {"$": "€", "€": "£", "£": "$"}[m.group()], text)
    if part == "opposite swapped":  # used on the English text, with this list and not the checker's
        swaps = {"before": "after", "after": "before", "more than": "less than", "less than": "more than", "at least": "at most", "increased": "decreased", "decreased": "increased"}
        for a, b in rng.sample(sorted(swaps.items()), len(swaps)):
            if re.search(rf"\b{a}\b", text):
                return re.sub(rf"\b{a}\b", b, text, count=1)
    if part == "negation removed" and negatives:
        out = text
        for w in negatives:
            out = re.sub(r"(?<!\w)" + re.escape(w) + (r"(?!\w)" if w[-1] != "'" else "") if len(w) > 1 and w.isascii() else re.escape(w), "", out, count=1)
        return out if out != text else None


def noisy(text, rng, share=0.05):
    """Typing slips: swap neighbouring letters in some words. Digits and signs are left alone."""
    out = []
    for w in text.split(" "):
        if len(w) > 3 and w.isalpha() and rng.random() < share:
            i = rng.randrange(len(w) - 1)
            w = w[:i] + w[i + 1] + w[i] + w[i + 2:]
        out.append(w)
    return " ".join(out)


def check_dates(n=1000):
    """Made-up dates, because real numeric dates are rare in PUD. Each is written another way; then one day, month or year is changed."""
    from datetime import date, timedelta
    rng, c = random.Random(13), Counter()
    native = lambda s: "".join(chr(0x966 + int(x)) if x.isdigit() else x for x in s)
    for _ in range(n):
        d = date(1950, 1, 1) + timedelta(days=rng.randrange(36000))
        ways = [lambda x: f"{x.day}.{x.month}.{x.year}", lambda x: f"{x.day:02}/{x.month:02}/{x.year}", lambda x: native(f"{x.day}-{x.month}-{x.year}"), lambda x: x.isoformat()]
        way, other = rng.choice(ways), d + timedelta(days=rng.choice([1, -1, 31, 365, 366]))
        row = lambda x: next((r for r in checks.check(f"Due on {d.isoformat()}.", f"Bis {way(x)}.")["checks"] if r["part"] == "dates"), {"result": "none", "why": ""})
        good, bad = row(d), row(other)
        swap = "swapped" in good["why"]
        c.update(right=good["result"] == "ok", asked_about_order=swap, false=good["result"] != "ok" and not swap, missed=bad["result"] == "ok" or "swapped" in bad["why"])
    return {"tested": n, "passed": c["right"], "asked_whether_day_and_month_are_swapped": c["asked_about_order"], "other_false_alarms": c["false"], "changed_dates": n, "changed_dates_missed": c["missed"]}


def flagged(a, b, iso, part):
    row = [r["result"] for r in checks.check(a, b, "eng", iso)["checks"] if r["part"] == part]
    return "review" if "review" in row else row[0] if row else None


def check_meaning(pud, half, show=0, noise=False):
    en, rng, out = pud_texts(pud / "en.conllu"), random.Random(12), {}
    ids = half(sorted(en))
    kinds = {"number changed": "numbers", "number dropped": "numbers", "money sign changed": "money and units", "negation removed": "negation", "opposite swapped": "opposites"}
    for part in ("numbers", "dates", "money and units", "negation", "opposites"):
        by = {}
        for short, iso in ISO.items():
            if short == "en" or part == "negation" and "PUD" in checks.negation_data().get(iso, {}).get("source", ""):
                continue
            other, c, wrong = pud_texts(pud / f"{short}.conllu"), Counter(), []
            for i in ids:
                if i not in other:
                    continue
                a, (b, negatives) = en[i][0], other[i]
                b = noisy(b, rng) if noise else b
                got = flagged(a, b, iso, part)
                c[got] += 1
                if got == "review":
                    wrong.append((a, b))
                for kind, row in kinds.items():
                    if row == part and got == "ok" and (part != "negation" or en[i][1]):
                        swap = kind == "opposite swapped"
                        bad = spoil(kind, a if swap else b, negatives, rng)
                        if bad:
                            c[kind] += 1
                            c[kind + " missed"] += flagged(*((bad, b) if swap else (a, bad)), iso, part) != "review"
            if c["ok"] + c["review"]:
                by[iso] = {"judged": c["ok"] + c["review"], "false_alarms": c["review"], "not_judged": c["cannot judge"], **{k: v for k, v in c.items() if k and k.split(" missed")[0] in kinds}}
            for a, b in rng.sample(wrong, min(show, len(wrong))):
                print(part, iso, "|", a, "|", b)
        t = sum((Counter(v) for v in by.values()), Counter())
        out[part] = {"judged": t["judged"], "false_alarms": t["false_alarms"], "false_alarm_rate": pct(t["false_alarms"], t["judged"]), "not_judged": t["not_judged"],
                     "planted": {k: {"planted": t[k], "missed": t[k + " missed"], "missed_rate": pct(t[k + " missed"], t[k])} for k in kinds if t[k]}, "by_language": by}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("unimorph", type=Path)
    ap.add_argument("pud", type=Path)
    ap.add_argument("--half", choices=("final", "dev"), default="final")
    ap.add_argument("--worlds", type=int, default=100)
    ap.add_argument("--show", type=int, default=0, help="print this many false alarms per check and language")
    a = ap.parse_args()
    half = lambda rows: rows[0 if a.half == "final" else 1::2]
    out = {"half": a.half, "word_rules_on_new_splits": check_rules(a.unimorph), "word_rules_on_another_source": outside_words(a.unimorph, a.pud, half), "sentence_grammar": check_grammar(a.pud, half),
           "typing_languages_with_grammar_patterns": {c: c in agreement.languages() for c in TYPING}, "meaning": check_meaning(a.pud, half, a.show),
           "meaning_with_typing_slips": {k: {x: y for x, y in v.items() if x != "by_language"} for k, v in check_meaning(a.pud, half, 0, True).items()}, "made_up_dates": check_dates()}
    if a.worlds:
        import contact_worlds
        out["first_contact"] = contact_worlds.measure(a.worlds, 900000 if a.half == "final" else 1)
    if a.half == "final":
        (ROOT / "benchmark" / "verification.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v if k != "meaning" else {p: {x: y for x, y in r.items() if x != "by_language"} for p, r in v.items()} for k, v in out.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
