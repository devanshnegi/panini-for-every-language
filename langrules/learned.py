"""Rules learned automatically for many languages (see tools/learn_rules.py). Scores come from hidden words."""
import json
import os
from functools import lru_cache
from pathlib import Path

from .home import HOME
from .engine import norm

DATA = Path(os.environ.get("LANGRULES_LEARNED", HOME / "docs" / "data"))
LONGEST, TRUST = 6, 70  # below this score we do not judge a form


@lru_cache(maxsize=1)
def languages():
    return {x["code"]: x for x in json.loads((DATA / "index.js").read_text(encoding="utf-8")[6:].rstrip()[:-2])}


@lru_cache(maxsize=16)
def load(code):
    if code not in languages():
        raise KeyError(f"No learned rules for '{code}'.")
    return json.loads((DATA / f"{code}.js").read_text(encoding="utf-8")[5:].rstrip()[:-2])


def predict(rules, word, how):
    """Return the form and the rule that made it, or (None, None). "how" is ending, start or inside: see tools/learn_rules.py."""
    size = range(min(LONGEST, len(word)), -1, -1)
    key = next((k for k in ((word[:n] if how == "start" else word[len(word) - n:]) for n in size) if k in rules), None)
    if key is None:
        return None, None
    if how == "inside":
        front, edits = rules[key]
        out, last = "", 0
        for back, old, new in edits:
            i = len(word) - back
            if i < last or not word.startswith(old, i):
                return None, None
            out, last = out + word[last:i] + new, i + len(old)
        return front + out + word[last:], {"when_word_ends_in": key, "put_in_front": front, "changes": [{"letters_from_the_end": b, "cut": o, "add": n} for b, o, n in edits]}
    far, cut, add = rules[key]
    if how == "start":
        return (add + word[len(cut):] + far, {"when_word_starts_with": key, "put_at_the_end": far, "cut": cut, "add": add}) if word.startswith(cut) else (None, None)
    return (far + word[:len(word) - len(cut)] + add, {"when_word_ends_in": key, "put_in_front": far, "cut": cut, "add": add}) if word.endswith(cut) else (None, None)


def form(code, word, tag, given=None):
    pack, word = load(code), norm(word)
    if tag not in pack["tags"]:
        return {"error": f"Unknown form type '{tag}'.", "form_types": list(pack["tags"])}
    t = pack["tags"][tag]
    out = {"language": pack["name"], "word": word, "form_type": tag, "score_on_hidden_words": t["score"]}
    if word in t["words"]:
        out.update(forms=t["words"][word], origin="listed exception")
    else:
        made, rule = predict(t["rules"], word, t.get("how", "ending"))
        key = rule and rule.get("when_word_starts_with", rule.get("when_word_ends_in"))
        out.update(forms=[] if made is None else [made], origin="predicted by rule", rule=rule, strong_rule=key is not None and key in t["strong"])
    if given is not None:
        match = norm(given).lower() in [f.lower() for f in out["forms"]]
        sure = out["forms"] and (t["score"] >= TRUST or out.get("strong_rule") or out["origin"] == "listed exception")
        out["verdict"] = "agrees" if match else "differs_so_review" if sure else "cannot_judge"
    return out


def evidence(code, word, tag):
    """Everything known about the rule behind a form: who made it, how often it held, and the words that break it."""
    got = form(code, word, tag)
    if "error" in got:
        return got
    t = load(code)["tags"][tag]
    how = t.get("how", "ending")
    rule = predict(t["rules"], norm(word), how)[1]
    if rule is None:
        return {**got, "status": "no rule fits this word"}
    key = rule.get("when_word_starts_with", rule.get("when_word_ends_in"))
    used, agreed = t["seen"].get(key, [0, 0])
    breaks = []
    for w, forms in t["words"].items():
        made, other = predict(t["rules"], w, how)
        if other and other.get("when_word_starts_with", other.get("when_word_ends_in")) == key:
            breaks.append({"word": w, "rule_gives": made, "listed_form": forms[0]})
    licences = json.loads((DATA / "licences.json").read_text(encoding="utf-8"))
    return {"rule_id": f"{code}/{tag}/{how}/{key or '(any)'}", "rule": rule, "language": got["language"], "example": {"word": got["word"], "form": predict(t["rules"], norm(word), how)[0]},
            "training_words_that_used_it": used, "of_which_agreed": agreed, "strong_rule": key in t["strong"], "form_type_score_on_hidden_words": t["score"],
            "words_that_break_it": breaks[:10], "words_that_break_it_known": len(breaks), "listed_exception": got["origin"] == "listed exception",
            "status": "learned from data and tested automatically", "reviewed_by_a_speaker": False,
            "source": f"UniMorph {code}", "licence": licences.get(code, "unknown")}
