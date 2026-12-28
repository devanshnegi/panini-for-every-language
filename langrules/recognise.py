"""Recognise the script and guess the language of a text. No AI and no network. It says when it is not sure."""
import json
import os
import re
import unicodedata
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from pathlib import Path

from .home import HOME

DATA = Path(os.environ.get("LANGRULES_RECOGNISE", HOME / "docs" / "data" / "recognise"))
# Chosen on half of the test sentences; the published scores come from the other half.
EVIDENCE, SHORTEST, MISSING = 160, 12, 85  # how far ahead the first guess must be; fewest letters; cost of an unseen letter group
STRANGE = 68


@lru_cache(maxsize=None)
def _read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def clear():
    _read.cache_clear()


def index():
    return _read("index.json")


def script_of(char):
    ranges = _read("scripts.json")
    return ranges[bisect_right(ranges, [ord(char), "\uffff"]) - 1][1]


def scripts(text):
    """Scripts in the text, most used first. Shared marks and digits are left out."""
    seen = Counter(s for s in map(script_of, unicodedata.normalize("NFC", str(text))) if s not in ("Zyyy", "Zinh", "Zzzz"))
    if seen["Hira"] or seen["Kana"]:
        seen = Counter({"Jpan": seen.pop("Hira", 0) + seen.pop("Kana", 0) + seen.pop("Hani", 0), **seen})
    total = sum(seen.values())
    return [{"script": s, "letters": n, "percent": round(100 * n / total)} for s, n in sorted(seen.items(), key=lambda x: (-x[1], x[0]))]


def grams(text):
    """Letter groups of one to three, inside words, with a space at each word edge."""
    words = re.findall(r"[^\W\d_](?:[^\W\d_]|[\u0300-\u036f\u0900-\u0d7f\u0e00-\u0fff\u1000-\u109f\u1780-\u17ff'’ʼ])*", unicodedata.normalize("NFC", str(text)).lower())
    out = Counter()
    for w in words:
        w = f" {w} "
        for n in (1, 2, 3):
            out.update(w[i:i + n] for i in range(len(w) - n + 1) if w[i:i + n] != " ")
    return out


def recognise(text, limit=3):
    text = str(text)[:5000]
    found = scripts(text)
    out = {"scripts": found, "languages": [], "sure": False, "why": ""}
    if not found:
        return {**out, "why": "There are no letters to look at."}
    main, letters = found[0]["script"], found[0]["letters"]
    if main not in index()["scripts"]:
        return {**out, "why": "No language was learned for this script."}
    part = "".join(c if script_of(c) in ({"Hira", "Kana", "Hani"} if main == "Jpan" else {main, "Zinh"}) or c in "'’ʼ" else " " for c in unicodedata.normalize("NFC", text))
    seen = grams(part)
    total = sum(seen.values()) or 1
    table = _read(f"{main}.json")
    ranked = sorted((sum(n * t.get(g, MISSING) for g, n in seen.items()) / total, code) for code, t in table.items())
    names = index()["languages"]
    out["languages"] = [{"code": c, **names[c], "distance": round(s, 1)} for s, c in ranked[:limit]]
    if len(found) > 1 and found[1]["percent"] >= 15:
        out["why"] = "The text mixes scripts, so it may mix languages. The guess is for the main script only."
    elif letters < SHORTEST:
        out["why"] = "The text is too short."
    elif len(ranked) == 1:
        out["why"] = "Only one language was learned for this script, so others were not compared."
    elif (ranked[1][0] - ranked[0][0]) * total < EVIDENCE:
        out["why"] = "Two or more languages fit about equally well."
    elif ranked[0][0] > STRANGE:
        out["why"] = "The text does not look much like any language learned. It may be romanised, mixed or missing from the list."
    else:
        out.update(sure=True, why="One language fits clearly better than the others learned.")
    return out
