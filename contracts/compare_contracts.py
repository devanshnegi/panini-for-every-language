"""Compare what two systems mean by a field: same, convertible, different or unknown, with the reason.

Usage: python contracts/compare_contracts.py seller.json buyer.json
It never converts a value. It says what conversion would be needed. A missing detail is "unknown", never "same".
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from langrules.schema import problems  # noqa: E402

SCHEMA = json.loads((HERE / "contract.schema.json").read_text(encoding="utf-8"))
NA = "not applicable"
# kind of measure, size in the base unit
UNITS = {"m": ("length", 1), "km": ("length", 1000), "cm": ("length", 0.01), "mm": ("length", 0.001), "mi": ("length", 1609.344), "ft": ("length", 0.3048), "in": ("length", 0.0254),
         "g": ("mass", 1), "kg": ("mass", 1000), "lb": ("mass", 453.59237), "ms": ("time", 0.001), "s": ("time", 1), "min": ("time", 60), "h": ("time", 3600), "day": ("time", 86400),
         "byte": ("data", 1), "kB": ("data", 1000), "MB": ("data", 1e6), "GB": ("data", 1e9), "KiB": ("data", 1024), "MiB": ("data", 1024 ** 2), "GiB": ("data", 1024 ** 3),
         "fraction": ("share", 1), "percent": ("share", 0.01), "each": ("price basis", 1), "per thousand": ("price basis", 0.001)}
NAMES = {"metre": "m", "meter": "m", "kilometre": "km", "kilometer": "km", "mile": "mi", "foot": "ft", "feet": "ft", "inch": "in", "gram": "g", "kilogram": "kg", "pound": "lb",
         "second": "s", "minute": "min", "hour": "h", "millisecond": "ms", "%": "percent", "cpm": "per thousand", "centimetre": "cm", "millimetre": "mm"}
FULL_DATE = re.compile(r"(?=.*YYYY)(?=.*MM)(?=.*DD)[YMDHhmsZTz:/. -]+")


def norm(x):
    return " ".join(unicodedata.normalize("NFC", str(x)).split())


def unit(name):
    name = norm(name)
    if name in UNITS:
        return name
    low = name.casefold()
    return NAMES.get(low) or NAMES.get(low.removesuffix("s")) or name


def units(a, b):
    a, b = unit(a), unit(b)
    if a == b:
        return "same", f"Both use {a}."
    if NA in (a, b):
        return "different", "Only one side has a unit."
    if a not in UNITS or b not in UNITS:
        return "unknown", f"'{a}' and '{b}' are not both in the unit table."
    if UNITS[a][0] != UNITS[b][0]:
        return "different", f"One is a {UNITS[a][0]}, the other a {UNITS[b][0]}."
    return "convertible", f"Multiply the first by {UNITS[a][1] / UNITS[b][1]:.10g} to get {b}."


def currency(a, b):
    if a == b:
        return "same", f"Both use {a}."
    if NA in (a, b):
        return "different", "Only one side is money."
    return "convertible", f"{a} to {b} needs an exchange rate, its source and its date. No rate is assumed."


def zone(a, b):
    if norm(a) == norm(b):
        return "same", f"Both use {norm(a)}."
    if NA in (a, b):
        return "different", "Only one side has a time zone."
    for z in (a, b):
        try:
            ZoneInfo(norm(z))
        except Exception:
            return "unknown", f"'{z}' is not a known time zone name. Short names such as IST have several meanings."
    return "convertible", f"Convert each full date and time from {norm(a)} to {norm(b)}. A date without a time cannot be converted."


def date(a, b):
    a, b = norm(a), norm(b)
    if a == b:
        return "same", f"Both use {a}."
    if NA in (a, b):
        return "different", "Only one side is a date."
    if not (FULL_DATE.fullmatch(a) and FULL_DATE.fullmatch(b)):
        return "unknown", "At least one format does not show a four-digit year, month and day."
    order = lambda f: re.sub(r"[^YMD]", "", f.split("T")[0].split(" ")[0])
    parts = lambda f: set(re.findall(r"[Hhmsz]+", re.sub(r"[YMDT]", "", f)))
    if parts(a) != parts(b):
        return "different", "One side has a time of day and the other does not."
    clash = " The same text, such as 03/04/2027, can be two different dates." if order(a) != order(b) else ""
    return "convertible", f"Read with {a}, then write with {b}.{clash}"


def values(a, b):
    if a == b:
        return "same", "Same values with the same meanings."
    if NA in (a, b):
        return "different", "Only one side has a fixed list."
    clash = [k for k in a if k in b and norm(a[k]).casefold() != norm(b[k]).casefold()]
    if clash:
        return "different", "Same value, different stated meaning: " + "; ".join(f"{k} is '{a[k]}' or '{b[k]}'" for k in sorted(clash)) + "."
    flip = {norm(v).casefold(): k for k, v in b.items()}
    if len(flip) == len(b) == len(a) and all(norm(v).casefold() in flip for v in a.values()):
        return "convertible", "Same meanings, different codes: " + ", ".join(f"{k} becomes {flip[norm(v).casefold()]}" for k, v in a.items()) + "."
    only = lambda x, y: ", ".join(sorted(set(x) - set(y))) or "none"
    return "different", f"Values only in the first: {only(a, b)}. Only in the second: {only(b, a)}."


def counts(a, b):
    tidy = lambda x: {k: norm(v).casefold() if isinstance(v, str) else v for k, v in x.items()} if isinstance(x, dict) else x
    if tidy(a) == tidy(b) and (a == NA or {"what", "each_once", "period"} <= set(a)):
        return "same", "Both count the same thing."
    if NA in (a, b):
        return "different", "Only one side is a count."
    if norm(a["what"]).casefold() != norm(b["what"]).casefold():
        return "different", f"One counts each {a['what']}, the other each {b['what']}. One cannot be worked out from the other."
    for k, say in (("each_once", "whether repeats are removed"), ("period", "the period covered")):
        if k in a and k in b and tidy(a)[k] != tidy(b)[k]:
            return "different", f"They differ in {say}: {a[k]} and {b[k]}."
    return "unknown", "One side does not say whether repeats are removed, or which period is covered."


def idea(a, b):
    if a.get("concept") and b.get("concept"):
        return ("same", "Both name the same shared idea.") if norm(a["concept"]) == norm(b["concept"]) else ("different", f"Different ideas: {a['concept']} and {b['concept']}.")
    if norm(a["definition"]).casefold() == norm(b["definition"]).casefold():
        return "same", "The definitions are word for word the same."
    return "unknown", "The definitions are worded differently and no shared idea is named. A person must decide."


def empty(a, b):
    if a.get("empty_means") != b.get("empty_means"):
        return "different", f"Empty means '{a['empty_means']}' to one and '{b['empty_means']}' to the other."
    if a["empty_means"] == "use default":
        if "default" not in a or "default" not in b:
            return "unknown", "Empty means a default, but one side does not say which."
        if type(a["default"]) is not type(b["default"]) or a["default"] != b["default"]:
            return "different", f"The defaults differ: {a['default']} and {b['default']}."
    return "same", f"Empty means '{a['empty_means']}' to both."


PARTS = {"counts": counts, "unit": units, "currency": currency, "time_zone": zone, "date_format": date, "allowed_values": values}


def compare(a, b):
    rows = [{"part": "definition", **dict(zip(("result", "reason"), idea(a, b)))}]
    for part, test in {**PARTS, "empty_means": None}.items():
        missing = [n for n, x in (("first", a), ("second", b)) if part not in x]
        if missing:
            result = "unknown", "Not stated by either side." if len(missing) == 2 else f"Not stated by the {missing[0]} side."
        else:
            result = empty(a, b) if part == "empty_means" else test(a[part], b[part])
        rows.append({"part": part, "result": result[0], "reason": result[1]})
    found = {r["result"] for r in rows}
    advice = ("different", "Do not combine these values.") if "different" in found else ("unknown", "Ask before combining these values.") if "unknown" in found \
        else ("convertible", "Convert first, and record the conversion.") if "convertible" in found else ("same", "The stated meanings match.")
    return {"result": advice[0], "advice": advice[1], "parts": rows,
            "about": {"first": {k: a.get(k) for k in ("field", "source", "version")}, "second": {k: b.get(k) for k in ("field", "source", "version")}},
            "warning": "This compares what the contracts say. It cannot tell whether the real data follows them."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("first")
    p.add_argument("second")
    a = p.parse_args(argv)
    try:
        pair = [json.loads(Path(f).read_text(encoding="utf-8")) for f in (a.first, a.second)]
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    bad = [f"{f}: {x}" for f, c in zip((a.first, a.second), pair) for x in problems(c, SCHEMA)]
    if bad:
        print("ERROR: fix these first\n" + "\n".join(bad), file=sys.stderr)
        return 2
    result = compare(*pair)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"same": 0, "convertible": 1, "different": 1, "unknown": 1}[result["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
