"""Learn word-form rules from UniMorph lists: a general rule, with more specific ones overriding it.

Three kinds are tried for each form type, and the choice is made on training words only:
  ending   chosen by how the word ends; changes the end and may add letters in front
  start    the mirror image: chosen by how the word begins
  inside   chosen by how the word ends; may also change letters inside the word
"ending" stays unless another kind is at least GAIN points better.

Usage: python tools/learn_rules.py FOLDER_OF_LISTS docs/data
Every score comes from dictionary words the learner never saw.
"""
import json
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import pycountry

LEMMAS, TAGS, LONGEST, MIN_TEST = 5000, 60, 6, 200
TEACH = 8000  # most dictionary words used for teaching in one language
GAIN, MIN_CHOOSE = 3, 20
STRONG, STRONG_WORDS = 0.98, 20  # a rule is strong if this share of at least this many training words agree. Set on training words only
n = lambda s: unicodedata.normalize("NFC", s.strip())


def change(lemma, form):
    """Describe form as: letters added in front, letters cut from the end, letters added to the end."""
    best = (0, 0)
    for j in range(min(len(form), 7)):
        k = 0
        while k < len(lemma) and j + k < len(form) and lemma[k] == form[j + k]:
            k += 1
        if k > best[0] + (2 if j else 0):
            best = (k, j)
    k, j = best
    return form[:j], lemma[k:], form[j + k:]


def apply(rule, lemma):
    pre, cut, add = rule
    return pre + (lemma[:len(lemma) - len(cut)] if cut else lemma) + add if lemma.endswith(cut) else None


def inside(lemma, form):
    """Describe form as letters in front plus edits, each placed by counting from the end of the word."""
    back, edits = len(lemma), []
    table = [[0] * (len(form) + 1) for _ in range(len(lemma) + 1)]
    for i in range(len(lemma) - 1, -1, -1):
        for j in range(len(form) - 1, -1, -1):
            table[i][j] = table[i + 1][j + 1] + 1 if lemma[i] == form[j] else max(table[i + 1][j], table[i][j + 1])
    i = j = 0
    while i < len(lemma) or j < len(form):
        if i < len(lemma) and j < len(form) and lemma[i] == form[j]:
            i, j = i + 1, j + 1
            continue
        at, old, new = i, "", ""
        while (i < len(lemma) or j < len(form)) and not (i < len(lemma) and j < len(form) and lemma[i] == form[j]):
            if j < len(form) and (i == len(lemma) or table[i][j + 1] >= table[i + 1][j]):
                new, j = new + form[j], j + 1
            else:
                old, i = old + lemma[i], i + 1
        edits.append((back - at, old, new))
    pre = ""
    if lemma and edits and edits[0][:2] == (back, "") and table[0][0]:
        pre, edits = edits[0][2], edits[1:]
    return (pre, tuple(edits))


def apply_inside(rule, lemma):
    pre, edits = rule
    out, last = "", 0
    for at, old, new in edits:
        i = len(lemma) - at
        if i < last or not lemma.startswith(old, i):
            return None
        out, last = out + lemma[last:i] + new, i + len(old)
    return pre + out + lemma[last:]


def predict(rules, lemma, how="ending"):
    if how == "start":
        got = predict(rules, lemma[::-1])
        return got if got is None else got[::-1]
    for i in range(max(0, len(lemma) - LONGEST), len(lemma) + 1):
        if lemma[i:] in rules:
            return (apply_inside if how == "inside" else apply)(rules[lemma[i:]], lemma)
    return None


def learn(pairs, how="ending"):
    if how == "start":
        pairs = [(w[::-1], [f[::-1] for f in sorted(fs)][:1]) for w, fs in pairs]
    seen = defaultdict(Counter)
    for lemma, forms in pairs:
        form = sorted(forms)[0]
        c = inside(lemma, form) if how == "inside" else change(lemma, form)
        if how == "inside" and len(c[1]) > 4:
            continue
        for k in range(0 if how == "inside" else len(c[1]), min(LONGEST, len(lemma)) + 1):
            seen[lemma[len(lemma) - k:]][c] += 1
    rules = {}
    for ending in sorted(seen, key=lambda e: (len(e), e)):
        c, support = min(seen[ending].items(), key=lambda x: (-x[1], x[0]))
        if support < 2:
            continue
        parent = next((rules[ending[i:]] for i in range(1, len(ending) + 1) if ending[i:] in rules), None)
        if c != parent:
            rules[ending] = c
    return rules


def key_of(rules, lemma, how="ending"):
    lemma = lemma[::-1] if how == "start" else lemma
    return next((lemma[i:] for i in range(max(0, len(lemma) - LONGEST), len(lemma) + 1) if lemma[i:] in rules), None)


def strong(rules, pairs, how):
    """The rules that nearly every training word agrees with, and for every rule how many training words used it and how many agreed."""
    used, right = Counter(), Counter()
    for lemma, forms in pairs:
        k = key_of(rules, lemma, how)
        used[k] += 1
        right[k] += predict(rules, lemma, how) in forms
    return sorted(k for k in rules if used[k] >= STRONG_WORDS and right[k] / used[k] >= STRONG), {k: [used[k], right[k]] for k in sorted(rules) if used[k]}


def readable(rules, how):
    """"start" rules are learned on words written backwards. Turn them round again."""
    return {k[::-1]: [x[::-1] for x in v] for k, v in rules.items()} if how == "start" else rules


def choose(pairs):
    """Pick the kind of rule on a fifth of the training words. The hidden test words are never used here."""
    cut = len(pairs) // 5
    if cut < MIN_CHOOSE:
        return "ending"
    held, rest = pairs[:cut], pairs[cut:]
    score = {}
    for how in ("ending", "start", "inside"):
        rules = learn(rest, how)
        score[how] = 100 * sum(predict(rules, w, how) in g for w, g in held) / cut
    best = max(score, key=score.get)
    return best if score[best] >= score["ending"] + GAIN else "ending"


def run(job):
    path, out = job
    code = path.name
    readme = path.with_suffix(".md").read_text(errors="ignore") if path.with_suffix(".md").exists() else ""
    if not re.search(r"licenses/by(-sa)?/\d|Creative Commons BY-SA", readme) or "by-nc" in readme.lower():
        return code, "no clear open licence"
    table = defaultdict(lambda: defaultdict(set))
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3 and p[0].strip() and p[1].strip() not in ("", "-") and " " not in p[0].strip() + p[1].strip():
                table[n(p[0])][p[2].strip()].add(n(p[1]))
    words = sorted(table)
    random.Random(7).shuffle(words)
    cut = min(len(words), LEMMAS) // 5  # the hidden words are the same ones as in 0.3.0
    sample = words[:cut + TEACH]
    test, train = sample[:cut], sample[cut:]
    tags = [t for t, _ in Counter(t for w in train for t in table[w]).most_common(TAGS)]
    sure, seen, sure_right, sure_all = {}, {}, 0, 0
    model, kind, right, before, same, total, per = {}, {}, 0, 0, 0, 0, {}
    for t in tags:
        pairs = [(w, table[w][t]) for w in train if t in table[w]]
        how = choose(pairs)
        rules = learn(pairs, how)
        gold = [(w, table[w][t]) for w in test if t in table[w]]
        ok = sum(predict(rules, w, how) in g for w, g in gold)
        plain = learn(pairs) if how != "ending" else rules
        before += sum(predict(plain, w) in g for w, g in gold)
        right, total, same = right + ok, total + len(gold), same + sum(w in g for w, g in gold)
        if rules and len(gold) >= 10:
            sure[t], seen[t] = strong(rules, pairs, how)
            hit = [predict(rules, w, how) in g for w, g in gold if key_of(rules, w, how) in sure[t]]
            sure_right, sure_all = sure_right + sum(hit), sure_all + len(hit)
            model[t], kind[t], per[t] = rules, how, round(100 * ok / len(gold))
    if total < MIN_TEST or not model:
        return code, "too few words to test"
    named, spent = defaultdict(dict), 0
    for w in sorted(words, key=lambda w: (len(w), w)):
        for t in model:
            if t in table[w] and predict(model[t], w, kind[t]) not in table[w][t]:
                named[t][w] = sorted(table[w][t])
                spent += 1
        if spent >= 2500:
            break
    lang = pycountry.languages.get(alpha_3=code)
    info = {"code": code, "name": lang.name if lang else code, "accuracy": round(100 * right / total),
            "unchanged": round(100 * same / total), "endings_only": round(100 * before / total), "strong_right": round(100 * sure_right / sure_all, 1) if sure_all >= 20 else None, "strong_tested": sure_all, "tested": total, "words": len(words)}
    data = {**info, "sample": sorted(random.Random(1).sample(test, min(8, len(test)))),
            "tags": {t: {"score": per[t], **({"how": kind[t]} if kind[t] != "ending" else {}), "strong": [k[::-1] for k in sure[t]] if kind[t] == "start" else sure[t], "seen": {k[::-1]: v for k, v in seen[t].items()} if kind[t] == "start" else seen[t], "rules": readable(model[t], kind[t]), "words": named[t]} for t in model}}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (out / f"{code}.js").write_text(f"PACK({text});\n", encoding="utf-8")
    return code, info


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    files = sorted((p for p in src.iterdir() if re.fullmatch(r"[a-z]{3}", p.name)), key=lambda p: -p.stat().st_size)
    with Pool() as pool:
        done = dict(pool.imap_unordered(run, [(p, out) for p in files]))
    good = sorted((v for v in done.values() if isinstance(v, dict)), key=lambda v: v["name"])
    (out / "index.js").write_text("LANGS(" + json.dumps(good, ensure_ascii=False, separators=(",", ":")) + ");\n", encoding="utf-8")
    licences = {}
    for v in good:
        kind, number = re.search(r"licenses/(by(?:-sa)?)/(\d\.\d)", (src / f"{v['code']}.md").read_text(errors="ignore")).groups()
        licences[v["code"]] = f"CC {kind.upper()} {number}"
    (out / "licences.json").write_text(json.dumps(licences, indent=0) + "\n", encoding="utf-8")
    for why in ("no clear open licence", "too few words to test"):
        print(why + ":", " ".join(sorted(c for c, v in done.items() if v == why)))
    print(len(good), "languages")
