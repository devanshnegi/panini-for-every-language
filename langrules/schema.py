"""A small JSON Schema checker with no other library. It supports only the keywords this project uses."""
import re
from datetime import datetime

KINDS = {"object": dict, "array": list, "string": str, "null": type(None), "boolean": bool}
DATE = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)")
URI = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:[A-Za-z0-9\-._~:/?#@!$&'()*+,;=%]+")


def is_kind(value, kind):
    if kind in ("integer", "number"):
        return isinstance(value, int if kind == "integer" else (int, float)) and not isinstance(value, bool)
    return isinstance(value, KINDS[kind])


def _same(a, b):
    return a == b and isinstance(a, bool) == isinstance(b, bool)


def check(value, rule, path, errors, root):
    if "$ref" in rule:
        rule = root["$defs"][rule["$ref"].rsplit("/", 1)[1]]
    kinds = rule.get("type")
    kinds = [kinds] if isinstance(kinds, str) else kinds
    if kinds and not any(is_kind(value, k) for k in kinds):
        errors.append(f"{path}: expected {' or '.join(kinds)}")
        return
    if "anyOf" in rule:
        tries = []
        for option in rule["anyOf"]:
            found = []
            check(value, option, path, found, root)
            tries.append(found)
        if all(tries):
            errors.extend(max(tries, key=lambda t: (max(len(e.split(":")[0]) for e in t), -len(t))))
    if "const" in rule and not _same(value, rule["const"]):
        errors.append(f"{path}: must be {rule['const']!r}")
    if "enum" in rule and not any(_same(value, x) for x in rule["enum"]):
        errors.append(f"{path}: must be one of {', '.join(map(str, rule['enum']))}")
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
    if is_kind(value, "number"):
        if value < rule.get("minimum", value):
            errors.append(f"{path}: must be at least {rule['minimum']}")
        if value > rule.get("maximum", value):
            errors.append(f"{path}: must be at most {rule['maximum']}")
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            errors.append(f"{path}: needs at least {rule['minItems']} item")
        for i, x in enumerate(value):
            check(x, rule.get("items", {}), f"{path}[{i}]", errors, root)
    if isinstance(value, dict):
        known, extra = rule.get("properties", {}), rule.get("additionalProperties")
        errors += [f"{path}.{k}: required but missing" for k in rule.get("required", []) if k not in value]
        for k in value:
            if k in known:
                check(value[k], known[k], f"{path}.{k}", errors, root)
            elif extra is False:
                errors.append(f"{path}.{k}: unknown field")
            elif isinstance(extra, dict):
                check(value[k], extra, f"{path}.{k}", errors, root)
    for branch in rule.get("allOf", []):
        test = []
        check(value, branch["if"], path, test, root)
        if not test:
            check(value, branch["then"], path, errors, root)


def problems(value, schema):
    """A list of problems. Empty means well formed, not true."""
    errors = []
    check(value, schema, "$", errors, schema)
    return list(dict.fromkeys(errors))
