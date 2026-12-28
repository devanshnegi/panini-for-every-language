"""Validator for Panini AI handoff v1.0. Needs no other library and reads its rules from the schema file."""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SCHEMA = json.loads((Path(__file__).parent / "ai-handoff-v1.schema.json").read_text(encoding="utf-8"))
KINDS = {"object": dict, "array": list, "string": str, "null": type(None)}
DATE = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)")
URI = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:[A-Za-z0-9\-._~:/?#@!$&'()*+,;=%]+")


def is_kind(value, kind):
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, KINDS[kind])


def check(value, rule, path, errors):
    if "$ref" in rule:
        rule = SCHEMA["$defs"][rule["$ref"].rsplit("/", 1)[1]]
    kinds = rule.get("type")
    kinds = [kinds] if isinstance(kinds, str) else kinds
    if kinds and not any(is_kind(value, k) for k in kinds):
        errors.append(f"{path}: expected {' or '.join(kinds)}")
        return
    if "const" in rule and value != rule["const"]:
        errors.append(f"{path}: must be {rule['const']!r}")
    if "enum" in rule and not any(value == x for x in rule["enum"]):
        errors.append(f"{path}: must be one of {', '.join(rule['enum'])}")
    if isinstance(value, str):
        if len(value) < rule.get("minLength", 0) or (rule.get("minLength") and not value.strip()):
            errors.append(f"{path}: must not be empty")
        if len(value) > rule.get("maxLength", len(value)):
            errors.append(f"{path}: longer than {rule['maxLength']} characters")
        if "pattern" in rule and not re.fullmatch(rule["pattern"].strip("^$"), value):
            errors.append(f"{path}: wrong format")
        if rule.get("format") == "date-time":
            try:
                ok = bool(DATE.fullmatch(value) and datetime.fromisoformat(value.replace("Z", "+00:00")))
            except ValueError:
                ok = False
            if not ok:
                errors.append(f"{path}: needs a date and time with timezone, such as 2026-12-28T09:00:00+05:30")
        if rule.get("format") == "uri" and not URI.fullmatch(value):
            errors.append(f"{path}: expected a full address")
    if is_kind(value, "integer") and value < rule.get("minimum", value):
        errors.append(f"{path}: must be at least {rule['minimum']}")
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            errors.append(f"{path}: needs at least {rule['minItems']} item")
        for i, x in enumerate(value):
            check(x, rule.get("items", {}), f"{path}[{i}]", errors)
    if isinstance(value, dict):
        known = rule.get("properties", {})
        errors += [f"{path}.{k}: required but missing" for k in rule.get("required", []) if k not in value]
        if rule.get("additionalProperties") is False:
            errors += [f"{path}.{k}: unknown field" for k in value if k not in known]
        for k, r in known.items():
            if k in value:
                check(value[k], r, f"{path}.{k}", errors)
    for branch in rule.get("allOf", []):
        test = []
        check(value, branch["if"], path, test)
        if not test:
            check(value, branch["then"], path, errors)


def validate(data):
    """Return a list of problems. An empty list means well formed, not true or trustworthy."""
    errors = []
    check(data, SCHEMA, "$", errors)
    return list(dict.fromkeys(errors))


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
