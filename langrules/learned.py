"""Rules learned automatically for many languages (see tools/learn_rules.py). Scores come from hidden words."""
import json
import os
from functools import lru_cache
from pathlib import Path

from .engine import norm

DATA = Path(os.environ.get("LANGRULES_LEARNED", Path(__file__).resolve().parent.parent / "docs" / "data"))
TRUST = 70  # below this score we do not judge a form


@lru_cache(maxsize=1)
def languages():
    return {x["code"]: x for x in json.loads((DATA / "index.js").read_text(encoding="utf-8")[6:].rstrip()[:-2])}


@lru_cache(maxsize=16)
def load(code):
    if code not in languages():
        raise KeyError(f"No learned rules for '{code}'.")
    return json.loads((DATA / f"{code}.js").read_text(encoding="utf-8")[5:].rstrip()[:-2])


def form(code, word, tag, given=None):
    pack, word = load(code), norm(word)
    if tag not in pack["tags"]:
        return {"error": f"Unknown form type '{tag}'.", "form_types": list(pack["tags"])}
    t = pack["tags"][tag]
    out = {"language": pack["name"], "word": word, "form_type": tag, "score_on_hidden_words": t["score"]}
    if word in t["words"]:
        out.update(forms=t["words"][word], origin="listed exception")
    else:
        ending = next((word[i:] for i in range(max(0, len(word) - 6), len(word) + 1) if word[i:] in t["rules"]), None)
        pre, cut, add = t["rules"].get(ending, ("", "\0", ""))
        ok = word.endswith(cut)
        out.update(forms=[pre + (word[:len(word) - len(cut)] if cut else word) + add] if ok else [], origin="predicted by rule",
                   rule={"when_word_ends_in": ending, "put_in_front": pre, "cut": cut, "add": add} if ok else None)
    if given is not None:
        match = norm(given).lower() in [f.lower() for f in out["forms"]]
        sure = out["forms"] and (t["score"] >= TRUST or out["origin"] == "listed exception")
        out["verdict"] = "agrees" if match else "differs_so_review" if sure else "cannot_judge"
    return out
