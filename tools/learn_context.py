"""Teach the typing tool which words are common and which follow each other. Run after tools/learn_translit.py.

Usage: python tools/learn_context.py DAKSHINA_FOLDER PATTERNS_FOLDER docs/data/translit [--languages hi,ta]
Teaches on Wikipedia text, the train word list and the first 80% of the dev sentences. Settings come from the other
20%. The test sentences and test words are scored once, and never teach. Dakshina is CC BY-SA 4.0.
"""
import argparse
import gzip
import json
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
from langrules import translit as T  # noqa: E402
from learn_translit import CODES, read  # noqa: E402

WORDS, PAIRS, LINES, TYPED, TESTED, SURE = 25000, 60000, 200000, 14000, 1000, 0.97


def sentences(folder, code):
    """Lists of (typed, real) words for dev and test, using the split made by the authors."""
    base = folder / code / "romanized" / f"{code}.romanized.rejoined"
    lines = lambda part: {T.clean(x).strip() for x in Path(f"{base}.{part}.native.txt").read_text(encoding="utf-8").splitlines()}
    test, out, now, raw = lines("test"), {"dev": [], "test": []}, [], []
    marked = Path(f"{base}.aligned.tsv").read_text(encoding="utf-8").splitlines()
    plain = Path(f"{base}.aligned.cased_nopunct.tsv").read_text(encoding="utf-8").splitlines()
    if len(marked) != len(plain):
        raise SystemExit(f"{code}: the two aligned files differ in length")
    for m, p in zip(marked, plain):
        native, roman = (p.split("\t") + [""])[:2]
        if native == "</s>":
            if now:
                out["test" if " ".join(raw) in test else "dev"].append(now)
            now, raw = [], []
            continue
        raw.append(T.clean(m.split("\t")[0]))
        now.append((roman.lower(), T.clean(native)))
    return out


def usable(s):
    return [(r, n) if r.isascii() and r.isalpha() else None for r, n in s]


def runs(s):
    run = []
    for x in usable(s) + [None]:
        if x:
            run.append(x)
        elif run:
            yield run
            run = []


def judge(model, data):
    """(chance given, right) for every word, choosing words together as in real use."""
    out = []
    for s in data:
        for run in runs(s):
            out += [(p, c == gold) for (c, p, _), (_, gold) in zip(T.choose(model, [r for r, _ in run]), run)]
    return out


def job(a):
    folder, patterns, code = a
    iso, name = CODES[code]
    old = json.loads((patterns / f"{iso}.js").read_text(encoding="utf-8")[9:].rstrip()[:-2])
    talk = sentences(folder, code)
    cut = len(talk["dev"]) * 4 // 5
    teach, tune, test = talk["dev"][:cut], talk["dev"][cut:][:400], talk["test"][:TESTED]
    typed = defaultdict(Counter)
    for part in ("train", "dev"):
        for r, ns in read(folder, code, part).items():
            typed[r].update(ns)
    lexicon = {r: Counter(c) for r, c in typed.items()}
    for s in teach:
        for x in filter(None, usable(s)):
            typed[x[0]][x[1]] += 1
    held = read(folder, code, "test")
    counts, real = Counter(), defaultdict(Counter)
    source = folder / code / "native_script_wikipedia"
    banned = {" ".join(n for _, n in s) for s in talk["test"]}
    after, left = defaultdict(Counter), 0
    script = {ch for ns in lexicon.values() for n in ns for ch in n}
    with gzip.open(source / f"{code}.wiki-filt.train.text.shuf.txt.gz", "rt", encoding="utf-8", errors="ignore") as f:
        for i, line in enumerate(f):
            if i >= LINES:
                break
            before = None
            words = [w.strip(".,;:!?()[]{}\"'“”‘’।॥|/-–—،۔؟") for w in line.split()]
            if " ".join(T.clean(w) for w in words) in banned:
                continue
            for w in words:
                c = T.clean(w)
                if not c or not set(c) <= script:
                    before = None
                    continue
                counts[c] += 1
                if w != c:
                    real[c][w] += 1
                else:
                    real[c][c] += 1
                if before:
                    after[before][c] += 1
                    left += 1
                before = c
    top = [w for w, _ in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:WORDS]]
    place = {w: i for i, w in enumerate(top)}
    best = sorted(((n, place[a], place[b]) for a, row in after.items() if a in place for b, n in row.items() if n >= 3 and b in place), key=lambda x: (-x[0], x[1:]))[:PAIRS]
    pairs = defaultdict(list)
    for n, x, y in sorted(best, key=lambda x: (x[1], x[2])):
        pairs[str(x)] += [y, n]
    common = sorted(typed, key=lambda r: (-sum(typed[r].values()), r))[:TYPED]
    model = {"order": old["order"], "units": old["units"], "next": old["next"], "typed": {r: [v for c, n in sorted(typed[r].items(), key=lambda x: (-x[1], x[0]))[:5] for v in (c, n)] for r in sorted(common)},
             "common": " ".join(top), "counts": [counts[w] for w in top], "total": sum(counts.values()), "pairs": pairs, "pair_share": round(left / sum(counts.values()), 4),
             "joined": {c: max(sorted(real[c]), key=real[c].get) for c in top if max(sorted(real[c]), key=real[c].get) != c}}
    ready = lambda m: {**m, "common": dict(zip(m["common"].split(), m["counts"])), "pairs": {top[int(a)]: {top[b]: n for b, n in zip(r[::2], r[1::2])} for a, r in m["pairs"].items()}}
    live, memory, plain, spelled, decode = ready(model), {}, T.candidates, {}, T.decode

    def once(store, work):
        def ask(m, w):
            if w not in store:
                store[w] = work(m, w)
            return store[w]
        return ask
    T.decode, T.candidates = once(spelled, decode), once(memory, plain)
    pct = lambda v: round(100 * sum(v) / len(v), 1) if v else None
    grid = {}
    for w in (0.0, 0.4):  # more than 0.4 gained about a point on Wikipedia sentences, but turned everyday words into formal ones
        live["weight"] = w
        grid[w] = pct([ok for _, ok in judge(live, tune)])
    live["weight"] = model["weight"] = max(grid, key=grid.get)
    seen, right, limit = 0, 0, 2.0
    for p, ok in sorted(judge(live, tune), reverse=True):
        seen, right = seen + 1, right + ok
        if seen >= 200 and right / seen >= SURE:
            limit = p
    model["sure_at"] = round(limit, 4)
    res = judge(live, test)
    sure = [ok for p, ok in res if p >= limit]
    vocabulary = {n for r in teach for x in filter(None, usable(r)) for n in x[1:]}
    fresh = {r: ns for r, ns in list(sorted(held.items()))[::3] if not set(ns) & vocabulary}
    alone = lambda rows: pct([T.choose(live, [r])[0][0] in ns for r, ns in sorted(rows.items())])
    first = lambda r: (lexicon[r].most_common(1)[0][0] if r in lexicon else (T.decode(live, r) or [(r, 0)])[0][0])
    known = {r for r in typed}
    base = pct([first(r) == n for s in test for x in filter(None, usable(s)) for r, n in [x]])
    whole = [all(ok for _, ok in judge(live, [s])) for s in test if any(usable(s))]
    unseen = [(p, ok) for s in test for run in runs(s) for (c, p, _), (r, gold) in zip(T.choose(live, [r for r, _ in run]), run) for ok in [c == gold] if r not in known]
    info = {"name": name, "sentences_tested": len(test), "sentence_words": len(res), "sentence_words_right": pct([ok for _, ok in res]), "before_words_right": base,
            "sentence_right_when_sure": pct(sure), "sentence_sure_share": round(100 * len(sure) / len(res), 1), "whole_sentences_right": pct(whole),
            "words_never_seen_typed": len(unseen), "words_never_seen_typed_right": pct([ok for _, ok in unseen]),
            "new_words": len(fresh), "new_words_right": alone(fresh), "new_words_before": pct([(T.decode(live, r) or [("", 0)])[0][0] in ns for r, ns in sorted(fresh.items())]),
            "context_weight": model["weight"], "tuning": grid, "source": "Dakshina 1.0", "licence": "CC BY-SA 4.0"}
    T.candidates, T.decode = plain, decode
    return iso, model, info


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path), ap.add_argument("patterns", type=Path), ap.add_argument("out", type=Path)
    ap.add_argument("--languages", default=",".join(CODES))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    index = {}
    with Pool() as pool:
        for iso, model, info in pool.imap_unordered(job, [(a.folder, a.patterns, c) for c in a.languages.split(",")]):
            index[iso] = info
            (a.out / f"{iso}.js").write_text(f'TR("{iso}",' + json.dumps(model, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ");\n", encoding="utf-8")
            print(iso, json.dumps(info), flush=True)
    (a.out / "index.js").write_text("const TRANSLIT=" + json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
