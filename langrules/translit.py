"""Turn words typed in English letters into their own script, such as "namaste" to Devanagari. No AI.

The spelling patterns were learned by tools/learn_translit.py and tested on words held back.
"""
import json
import math
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from .home import HOME

DATA = Path(os.environ.get("LANGRULES_TRANSLIT", HOME / "docs" / "data" / "translit"))
BEAM, BACKOFF, UNSEEN = 16, 0.4, 1e-7


@lru_cache(maxsize=1)
def languages():
    return json.loads((DATA / "index.js").read_text(encoding="utf-8")[15:].rstrip()[:-1])


@lru_cache(maxsize=4)
def load(code):
    if code not in languages():
        raise KeyError(f"No transliteration for '{code}'. Available: {', '.join(languages())}.")
    model = json.loads((DATA / f"{code}.js").read_text(encoding="utf-8")[9:].rstrip()[:-2])
    model["common"] = dict(zip(model["common"].split(), model["counts"]))
    names = list(model["common"])
    model["pairs"] = {names[int(a)]: {names[b]: n for b, n in zip(row[::2], row[1::2])} for a, row in model["pairs"].items()}
    return model


def decode(model, word):
    """The best spellings with a score each. model: units maps typed letters to letters of the script; next counts what follows what."""
    units, nxt, order = model["units"], model["next"], model["order"]
    states = [dict() for _ in range(len(word) + 1)]
    states[0][("^",)] = {"": 0.0}
    for i in range(len(word)):
        flat = sorted(((s, h, o) for h, outs in states[i].items() for o, s in outs.items()), key=lambda x: (-x[0], x[2]))[:BEAM]
        for score, hist, out in flat:
            for n in (1, 2, 3):
                typed = word[i:i + n]
                if len(typed) < n:
                    break
                for to in units.get(typed, ()):
                    unit = typed + ">" + to
                    h = hist + (unit,)
                    slot = states[i + n].setdefault(h[-(order - 1):], {})
                    s = score + math.log(chance(nxt, hist, unit))
                    if s > slot.get(out + to, -1e9):
                        slot[out + to] = s
    ends = {}
    for hist, outs in states[len(word)].items():
        for out, s in outs.items():
            s += math.log(chance(nxt, hist, "$"))
            ends[out] = max(s, ends.get(out, -1e9))
    return sorted(ends.items(), key=lambda x: (-x[1], x[0]))[:5]


def chance(nxt, hist, unit):
    weight = 1.0
    for k in range(len(hist), -1, -1):
        row = nxt.get(" ".join(hist[len(hist) - k:]))
        if row and unit in row:
            return weight * row[unit] / row["#"]
        weight *= BACKOFF
    return UNSEEN


def clean(text):
    """Compare spellings without joining marks, which the patterns were learned without."""
    return unicodedata.normalize("NFC", text).replace("\u200c", "").replace("\u200d", "")


def candidates(model, typed):
    """Possible spellings of one word with a log chance each: what people wrote, mixed with what the patterns suggest."""
    w = unicodedata.normalize("NFC", typed).lower()
    got, listed = decode(model, w), model["typed"].get(w, [])
    total = sum(math.exp(s - got[0][1]) for _, s in got) if got else 1
    out = {c: math.exp(s - got[0][1]) / total for c, s in got}
    many = sum(listed[1::2])
    if many:
        share = many / (many + 1)  # the more often people were seen writing it, the more the list counts
        out = {c: v * (1 - share) for c, v in out.items()}
        for c, n in zip(listed[::2], listed[1::2]):
            out[c] = out.get(c, 0) + share * n / many
    return sorted(((c, math.log(v)) for c, v in out.items()), key=lambda x: (-x[1], x[0]))[:8] or [(typed, 0.0)]


def follows(model, before, c):
    """Log chance of a word after another, from ordinary text."""
    words, total = model["common"], model["total"]
    one = (words.get(c, 0) + 0.1) / total
    n = words.get(before, 0) if before else 0
    if not n:
        return math.log(one)
    pair = model["pairs"].get(before, {}).get(c, 0)
    return math.log(0.6 * pair / (n * model["pair_share"]) + 0.4 * one)


def choose(model, typed):
    """Pick spellings for a run of words together. Returns (word, sure, other spellings) for each."""
    lists, weight = [candidates(model, w) for w in typed], model["weight"]
    best, back = [{c: s + weight * follows(model, None, c) for c, s in lists[0]}], []
    for i in range(1, len(lists)):
        now, link = {}, {}
        for c, s in lists[i]:
            now[c], link[c] = max((best[-1][b] + s + weight * follows(model, b, c), b) for b in best[-1])
        best.append(now)
        back.append(link)
    path = [max(best[-1], key=lambda c: (best[-1][c], c))]
    for link in reversed(back):
        path.append(link[path[-1]])
    path.reverse()
    out = []
    for i, options in enumerate(lists):
        score = {c: s + weight * (follows(model, path[i - 1] if i else None, c) + (follows(model, c, path[i + 1]) if i + 1 < len(path) else 0)) for c, s in options}
        top = max(score.values())
        chance_ = 1 / sum(math.exp(v - top) for v in score.values()) * math.exp(score[path[i]] - top)
        others = sorted((c for c in score if c != path[i]), key=lambda c: (-score[c], c))[:3]
        out.append((path[i], chance_, others))
    return out


def show(model, c):
    return model["joined"].get(c, c)


def text(code, typed):
    """Convert a sentence. The words next to each other help to choose. English words are converted by sound."""
    model, parts = load(code), re.split(r"([A-Za-z]+)", unicodedata.normalize("NFC", typed))
    runs = [[]]
    for i, part in enumerate(parts):
        if i % 2:
            runs[-1].append(i)
        elif part.strip():
            runs.append([])  # punctuation or a number: start again
    words = []
    for run in filter(None, runs):
        for i, (c, p, others) in zip(run, choose(model, [parts[i] for i in run])):
            words.append({"typed": parts[i], "best": show(model, c), "others": [show(model, o) for o in others], "sure": p >= model["sure_at"]})
            parts[i] = words[-1]["best"]
    info = languages()[code]
    return {"language": info["name"], "text": "".join(parts), "words": words, "tested": {k: info[k] for k in ("sentence_words_right", "sentence_right_when_sure", "sentence_sure_share", "new_words_right") if k in info},
            "note": "Words that are not sure are guesses, so check them."}


def word(code, typed):
    return text(code, typed)["words"][0]
