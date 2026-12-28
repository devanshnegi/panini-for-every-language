"""Check that words which should match in a sentence do match. Needs a sentence already analysed in CoNLL-U format.

The patterns were learned by tools/learn_agreement.py and tested on sentences held back. No AI.
"""
import json
import os
from functools import lru_cache
from pathlib import Path

from .home import HOME

DATA = Path(os.environ.get("LANGRULES_AGREEMENT", HOME / "docs" / "data" / "agreement.json"))
FEATURES = ("Gender", "Number", "Case", "Person")
PAIRS = {("amod", "ADJ", "NOUN"): "adjective and noun", ("det", "DET", "NOUN"): "determiner and noun",
         ("nsubj", "NOUN", "VERB"): "subject noun and verb", ("nsubj", "PRON", "VERB"): "subject pronoun and verb",
         ("case", "ADP", "NOUN"): "postposition or preposition and noun"}
TRUST = 97  # patterns that held less often gave too many false alarms on another source


@lru_cache(maxsize=1)
def languages():
    return json.loads(DATA.read_text(encoding="utf-8"))


def read(conllu):
    out = []
    for block in conllu.replace("\r", "").split("\n\n"):
        rows = [r.split("\t") for r in block.splitlines() if r[:1].isdigit()]
        words = [{"id": r[0], "word": r[1], "lemma": r[2], "kind": r[3], "head": r[6], "link": r[7].split(":")[0], "full_link": r[7],
                  "features": dict(x.split("=", 1) for x in r[5].split("|") if "=" in x)} for r in rows if len(r) >= 8 and r[0].isdigit()]
        if words:
            out.append(words)
    return out


def pairs(sentence):
    """Every pair of linked words that both state the same feature."""
    by_id, group = {w["id"]: w for w in sentence}, {w["head"] for w in sentence if w["link"] == "conj"}
    for w in sentence:
        h = by_id.get(w["head"])
        name = h and PAIRS.get((w["link"], w["kind"], h["kind"]))
        if not name or "pass" in w["full_link"] and w["link"] != "nsubj" or w["link"] == "nsubj" and w["id"] in group:
            continue  # "Ram and Sita are": a joined subject does not match word by word
        for f in FEATURES:
            if f in w["features"] and f in h["features"]:
                yield name, f, w, h


def check(code, conllu):
    if code not in languages():
        return {"result": "cannot judge", "why": f"No tested agreement patterns for '{code}'."}
    rules = {(r["pair"], r["feature"]): r for r in languages()[code]["rules"] if r["held_on_hidden_sentences"] >= TRUST}
    checked, found = 0, []
    for s in read(conllu):
        for name, f, a, b in pairs(s):
            r = rules.get((name, f))
            if not r:
                continue
            checked += 1
            if a["features"][f] != b["features"][f]:
                found.append({"words": [a["word"], b["word"]], "should_match": f, "has": [a["features"][f], b["features"][f]], "rule": name, "held_on_hidden_sentences": r["held_on_hidden_sentences"]})
    return {"result": "review" if found else "ok" if checked else "cannot judge", "pairs_checked": checked, "differences": found,
            "note": "This trusts the analysis it was given. A wrong analysis gives a wrong answer."}
