"""Check a spoken or signed item: python speech/check_item.py item.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules.schema import problems  # noqa: E402

SCHEMA = json.loads((Path(__file__).resolve().parent / "item.schema.json").read_text(encoding="utf-8"))


def check(item):
    found = problems(item, SCHEMA)
    if not found and item["recording"]:
        c = item["recording"]["consent"]
        if not c["adult"] and not c.get("guardian_agreed"):
            found.append("$.recording.consent: a child's recording needs a guardian's agreement")
    return found


if __name__ == "__main__":
    bad = check(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print("\n".join(bad) or "Well formed. This does not check that it is true or that consent was really given.")
    raise SystemExit(bool(bad))
