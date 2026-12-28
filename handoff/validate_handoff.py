"""Validator for Panini AI handoff v1.0. Reads its rules from the schema file."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules.schema import problems  # noqa: E402

SCHEMA = json.loads((Path(__file__).parent / "ai-handoff-v1.schema.json").read_text(encoding="utf-8"))
def validate(data):
    """Return a list of problems. An empty list means well formed, not true or trustworthy."""
    return problems(data, SCHEMA)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", help="handoff JSON file, or - for standard input")
    a = p.parse_args(argv)
    try:
        data = json.loads(sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"INVALID: {e}", file=sys.stderr)
        return 2
    errors = validate(data)
    print("\n".join(["INVALID"] + [f"- {x}" for x in errors]) if errors else "VALID: well formed. This does not prove its claims are true.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
