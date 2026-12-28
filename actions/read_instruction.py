"""Read a short English instruction into a structured request, or check one made by an AI. It never carries anything out.

python actions/read_instruction.py "Do not open the door until the light is green."
python actions/read_instruction.py --check request.json
The reader knows a small set of English patterns. Anything else goes to "not_understood".
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules import checks  # noqa: E402
from langrules.schema import problems  # noqa: E402

SCHEMA = json.loads((Path(__file__).resolve().parent / "action.schema.json").read_text(encoding="utf-8"))
VERBS = set("""open close shut send give take bring put move turn stop start pay buy sell call tell ask write read delete remove add change keep hold wait
 lock unlock switch press push pull lift lower fill empty check clean cut copy save print show hide book cancel order deliver transfer play pause increase decrease
 reduce raise set go come walk run drive enter leave touch use share publish post email reply forward upload download install restart charge connect disconnect
 follow report record translate stay pour mix heat cook serve return approve reject sign schedule invite block""".split())
CONDITION = re.compile(r"\b(only if|as soon as|if|unless|until|when|after|before|while)\b", re.I)
LIMIT = re.compile(r"\b(?:(?:no more than|not more than|at most|at least|up to|less than|more than|under|over|only|exactly|within)\s+(?:[₹$€£]\s?)?(?:\d[\d.,]*|once|twice|one|two|three|four|five|six|seven|eight|nine|ten)(?:\s?(?:%|[a-z]+))?)", re.I)
DIRECTION = re.compile(r"\b((?:to|into|onto|towards?|from|out of|through|left|right|up|down|forwards?|backwards?|north|south|east|west)\b.*)$", re.I)
NOT = re.compile(r"^(?:do not|don['’]t|never|you must not|you should not|must not)\s+", re.I)
VAGUE = re.compile(r"^(?:it|this|that|them|these|those|there|something|someone|he|she|him|her|they)$", re.I)
NEEDS = {"send": ("target", "direction"), "give": ("target", "direction"), "pay": ("target",), "transfer": ("target", "direction"), "open": ("target",), "close": ("target",), "delete": ("target",), "remove": ("target",), "buy": ("target",), "cancel": ("target",), "book": ("target",), "move": ("target", "direction")}


def one(part):
    """Read one request, or return None."""
    text = part.strip(" ,.!;")
    conditions = []
    lead = re.match(r"^(only if|as soon as|if|unless|until|when|after|before|while)\b(.+?),\s*(?:then\s+)?(.+)$", text, re.I)
    if lead:
        conditions.append({"kind": lead.group(1).lower(), "words": lead.group(2).strip()})
        text = lead.group(3)
    marks = list(CONDITION.finditer(text))
    for i, m in enumerate(marks):
        words = text[m.end():marks[i + 1].start() if i + 1 < len(marks) else len(text)].strip(" ,")
        if not words:
            return None
        conditions.append({"kind": m.group(1).lower(), "words": words})
    if marks:
        text = text[:marks[0].start()].strip(" ,")
    who = None
    named = re.match(r"^([A-Z][\w-]+),\s*(.+)$", text)
    if named and named.group(1).lower() not in VERBS | {"please", "never", "do", "don't", "then"}:
        who, text = named.groups()
    text = re.sub(r"^(?:please|kindly|then)\s+|\s*,?\s*please$", "", text, flags=re.I)
    forbidden = bool(NOT.match(text))
    text = re.sub(r"^(?:please)\s+", "", NOT.sub("", text), flags=re.I)
    words = text.split()
    # A second "not" or "never" is outside what this reader understands.
    if not words or words[0].lower() not in VERBS or re.search(r"\b(?:not|never|n['’]t|except|without|instead|neither|nor|either|or)\b|n['’]t\b", text, re.I):
        return None
    limits = [m.group().strip() for m in LIMIT.finditer(text)]
    rest = " ".join(words[1:])
    direction = DIRECTION.search(rest)
    target = rest[:direction.start()].strip(" ,") if direction else rest
    out = {"action": words[0].lower(), "forbidden": forbidden, "conditions": conditions, "limits": limits, "missing": []}
    out |= {k: v for k, v in (("who", who), ("target", target), ("direction", direction and direction.group(1).strip())) if v}
    out["missing"] = [f"{'what' if k == 'target' else 'where or to whom'}" for k in NEEDS.get(out["action"], ()) if not out.get(k)]
    out["missing"] += [f"what '{out[k]}' refers to" for k in ("target",) if VAGUE.match(out.get(k, ""))]
    if forbidden and any(c["kind"] == "until" for c in conditions):
        out["missing"].append(f"whether to {out['action']} once that happens, or only that it is allowed")
    return out


def read(text):
    requests, unknown = [], []
    for sentence in re.split(r"(?<=[.!?])\s+|;\s*", text.strip()):
        if not sentence.strip():
            continue
        # Join on "and" only where the next word is a known verb.
        parts = re.split(r",?\s+(?:and then|then|and|but)\s+(?=(?:please\s+)?(?:do not|don['’]t|never|" + "|".join(sorted(VERBS)) + r")\b)", sentence, flags=re.I)
        # A condition shared by joined actions is unclear, so it is left for a person.
        unclear = len(parts) > 1 and CONDITION.search(sentence)
        found = [None] if unclear or sentence.strip().endswith("?") else [one(p) for p in parts]
        if None in found:
            unknown.append(sentence.strip())
        else:
            requests += found
    out = {"text": text, "language": "eng", "status": "described, not carried out", "requests": requests, "not_understood": unknown}
    assert not problems(out, SCHEMA)
    return out


def check(request):
    """Check that a structured request, for example one made by an AI, kept what its own text says."""
    bad = problems(request, SCHEMA)
    if bad:
        return {"well_formed": False, "problems": bad, "lost": []}
    text, lost = request["text"], []
    said = json.dumps([request["requests"], request.get("not_understood", [])], ensure_ascii=False)
    missing, _ = checks.match(checks.numbers(text), checks.numbers(said))
    lost += [f"The number {n} is missing." for n in missing]
    unread = " ".join(request.get("not_understood", []))
    english = request["language"].lower() in ("en", "eng", "english")
    d = checks.negation_data().get(request["language"])
    words = d["words"] if d and d["false_alarms"] <= checks.QUIET else []
    negative = checks.has_word(text, words + (["never", "don't", "must not"] if english else []))
    if negative and not any(r["forbidden"] for r in request["requests"]) and not checks.has_word(said, words + ["never", "don't"]):
        lost.append("The text has a negation word, but nothing in the request is forbidden or negative.")
    if english:
        kept = [c["kind"] for r in request["requests"] for c in r["conditions"]]
        for m in CONDITION.finditer(text):
            if m.group(1).lower() not in kept and m.group(1).lower() not in unread.lower():
                lost.append(f"The condition '{m.group(1).lower()}' is missing.")
    return {"well_formed": True, "problems": [], "lost": list(dict.fromkeys(lost)),
            "not_checked": [] if english else ["conditions"] + ([] if words else ["negation"])}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("text", nargs="?")
    p.add_argument("--check")
    a = p.parse_args()
    if not a.text and not a.check:
        p.error("give an instruction, or --check FILE")
    print(json.dumps(check(json.loads(Path(a.check).read_text(encoding="utf-8"))) if a.check else read(a.text), ensure_ascii=False, indent=2))
