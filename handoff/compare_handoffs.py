"""Report what was lost, added or changed between an earlier handoff and a later one.

Compares exact wording. It never decides that two different wordings mean the same.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

LISTS = {"constraints": "limit", "exceptions": "exception", "keep_exact": "exact term", "authority.needs_approval": "approval step",
         "task.instructions": "instruction", "expected_output.acceptance_criteria": "acceptance test"}
STRENGTH = {"unknown": 0, "guessed": 0, "inferred": 1, "observed": 2, "repeated": 3, "tested": 4, "corroborated": 5}


def norm(x):
    return " ".join(unicodedata.normalize("NFC", str(x)).split())


def get(data, path, default=None):
    for part in path.split("."):
        data = data.get(part) if isinstance(data, dict) else None
    return default if data is None else data


def numbers(text):
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() and unicodedata.digit(c, None) is not None else c for c in str(text))
    return set(re.findall(r"\d+(?:[.:/-]\d+)*", re.sub(r"(?<=\d),(?=\d)", "", text)))


def compare(before, after):
    """problem: something agreed was lost or altered. review: a person or agent should look."""
    found = []
    add = lambda level, what, detail: found.append({"level": level, "what": what, "detail": detail})
    for path, name in (("task.original_words", "original request"), ("task.objective", "goal"), ("requested_action", "requested action")):
        a, b = norm(get(before, path, "")), norm(get(after, path, ""))
        if a != b:
            add("review" if path == "task.objective" else "problem", f"{name} changed", {"before": a, "after": b})
    lost = numbers(get(before, "task.objective", "")) - numbers(get(after, "task.objective", ""))
    if lost:
        add("problem", "numbers or dates lost from the goal", sorted(lost))
    for path, name in LISTS.items():
        a, b = [norm(x) for x in get(before, path, [])], [norm(x) for x in get(after, path, [])]
        for x in a:
            if x not in b:
                add("problem", f"{name} dropped or reworded", x)
        for x in b:
            if x not in a:
                add("review", f"{name} added", x)
    a, b = set(map(norm, get(before, "authority.instructions_from", []))), set(map(norm, get(after, "authority.instructions_from", [])))
    for x in sorted(b - a):
        add("problem", "someone new was given authority", x)
    for x in sorted(a - b):
        add("review", "someone lost authority", x)
    old, new = get(before, "roles", []), get(after, "roles", [])
    for r in old:
        if r not in new:
            add("problem", "role dropped or changed", f"{r['role']}: {r['value']}")
    for r in new:
        if r not in old:
            add("review", "role added", f"{r['role']}: {r['value']}")
    claims = {norm(e["claim"]): e for e in get(before, "evidence", [])}
    for e in get(after, "evidence", []):
        was = claims.pop(norm(e["claim"]), None)
        if was is None:
            add("review", "claim added", f"{e['claim']} ({e['evidence_level']})")
        elif STRENGTH[e["evidence_level"]] > STRENGTH[was["evidence_level"]]:
            same = norm(e.get("source") or "") == norm(was.get("source") or "")
            add("problem" if same else "review", "claim made stronger" + (" with no new source" if same else ""),
                f"{e['claim']}: {was['evidence_level']} to {e['evidence_level']}")
        if was:
            for x in was.get("limitations", []):
                if norm(x) not in map(norm, e.get("limitations", [])):
                    add("review", "limitation removed from a claim", x)
    for c in claims:
        add("review", "claim dropped", c)
    for path, name in (("uncertainties", "open question"), ("assumptions", "assumption")):
        for x in get(before, path, []):
            if norm(x) not in map(norm, get(after, path, [])):
                add("review", f"{name} no longer listed", x)
    if get(after, "result"):
        for x in get(before, "keep_exact", []):
            if norm(x) not in norm(after["result"]):
                add("review", "exact term is not in the result", x)
    found.sort(key=lambda x: x["level"] != "problem")
    count = lambda level: sum(x["level"] == level for x in found)
    return {"verdict": "problems" if count("problem") else "review" if found else "nothing lost", "problems": count("problem"),
            "to_review": count("review"), "findings": found,
            "warning": "Compares recorded wording only. It does not prove the work is right, true or understood."}


def main(argv=None):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from handoff.validate_handoff import validate
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before")
    p.add_argument("after")
    a = p.parse_args(argv)
    try:
        data = [json.loads(Path(f).read_text(encoding="utf-8")) for f in (a.before, a.after)]
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    bad = [f"{f}: {x}" for f, d in zip((a.before, a.after), data) for x in validate(d)]
    if bad:
        print("ERROR: fix these first\n" + "\n".join(bad), file=sys.stderr)
        return 2
    result = compare(*data)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
