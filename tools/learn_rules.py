"""Learn suffix and prefix rules from UniMorph lists: a general rule, with more specific endings overriding it.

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


def predict(rules, lemma):
    for i in range(max(0, len(lemma) - LONGEST), len(lemma) + 1):
        if lemma[i:] in rules:
            return apply(rules[lemma[i:]], lemma)
    return None


def learn(pairs):
    seen = defaultdict(Counter)
    for lemma, forms in pairs:
        c = change(lemma, sorted(forms)[0])
        for k in range(len(c[1]), min(LONGEST, len(lemma)) + 1):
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
    sample = words[:LEMMAS]
    cut = len(sample) // 5
    test, train = sample[:cut], sample[cut:]
    tags = [t for t, _ in Counter(t for w in train for t in table[w]).most_common(TAGS)]
    model, right, same, total, per = {}, 0, 0, 0, {}
    for t in tags:
        rules = learn([(w, table[w][t]) for w in train if t in table[w]])
        gold = [(w, table[w][t]) for w in test if t in table[w]]
        ok = sum(predict(rules, w) in g for w, g in gold)
        right, total, same = right + ok, total + len(gold), same + sum(w in g for w, g in gold)
        if rules and len(gold) >= 10:
            model[t], per[t] = rules, round(100 * ok / len(gold))
    if total < MIN_TEST or not model:
        return code, "too few words to test"
    named, spent = defaultdict(dict), 0
    for w in sorted(words, key=lambda w: (len(w), w)):
        for t in model:
            if t in table[w] and predict(model[t], w) not in table[w][t]:
                named[t][w] = sorted(table[w][t])
                spent += 1
        if spent >= 2500:
            break
    lang = pycountry.languages.get(alpha_3=code)
    info = {"code": code, "name": lang.name if lang else code, "accuracy": round(100 * right / total),
            "unchanged": round(100 * same / total), "tested": total, "words": len(words)}
    data = {**info, "sample": sorted(random.Random(1).sample(test, min(8, len(test)))),
            "tags": {t: {"score": per[t], "rules": model[t], "words": named[t]} for t in model}}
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
