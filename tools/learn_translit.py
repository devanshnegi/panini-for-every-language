"""Learn how people type South Asian languages in English letters, from the Dakshina dataset (CC BY-SA 4.0).

Usage: python tools/learn_translit.py DAKSHINA_FOLDER PATTERNS_FOLDER, then tools/learn_context.py
Teaches on the train words, sets the "sure" limit on the dev words, and scores once on the test words.
"""
import json
import math
import sys
import unicodedata
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules import translit as T  # noqa: E402

CODES = {"bn": ("ben", "Bengali"), "gu": ("guj", "Gujarati"), "hi": ("hin", "Hindi"), "kn": ("kan", "Kannada"), "ml": ("mal", "Malayalam"), "mr": ("mar", "Marathi"),
         "pa": ("pan", "Punjabi"), "sd": ("snd", "Sindhi"), "si": ("sin", "Sinhala"), "ta": ("tam", "Tamil"), "te": ("tel", "Telugu"), "ur": ("urd", "Urdu")}
ORDER, ROUNDS, SAMPLE, LAST, SURE, BAND, LISTED = 4, 4, 3000, 30000, 0.95, 3, 12000


def read(folder, code, part):
    rows = defaultdict(Counter)
    for line in (folder / code / "lexicons" / f"{code}.translit.sampled.{part}.tsv").read_text(encoding="utf-8").splitlines():
        native, roman, n = line.split("\t")
        if roman.isascii() and roman.isalpha():
            rows[roman.lower()][unicodedata.normalize("NFC", native.replace("\u200c", "").replace("\u200d", ""))] += int(n)
    return rows


def align(roman, native, p):
    """The likeliest way to cut both spellings into matching pieces. p holds log chances, or None on the first round."""
    R, N = len(roman), len(native)
    best = [[None] * (N + 1) for _ in range(R + 1)]
    best[0][0] = (0.0, None)
    for i in range(R):
        for j in range(max(0, i * N // R - BAND), min(N, i * N // R + BAND) + 1):
            if best[i][j] is None:
                continue
            here = best[i][j][0]
            for a in range(1, min(3, R - i) + 1):
                for b in range(0, min(3, N - j) + 1):
                    if a == 3 and b == 0:
                        continue
                    u = (roman[i:i + a], native[j:j + b])
                    s = here + (a + b) * (p.get(u, -20.7) if p else -abs(a - b) - 0.5 * (a + b))
                    if best[i + a][j + b] is None or s > best[i + a][j + b][0]:
                        best[i + a][j + b] = (s, u)
    if best[R][N] is None:
        return None
    out, i, j = [], R, N
    while i:
        u = best[i][j][1]
        out.append(u)
        i, j = i - len(u[0]), j - len(u[1])
    return out[::-1]


def teach(rows):
    pairs = [(r, n, c) for r, ns in sorted(rows.items()) for n, c in ns.items()]
    p = None
    for turn in range(ROUNDS + 1):
        counts, cuts = Counter(), []
        for r, n, c in pairs[::max(1, len(pairs) // (LAST if turn == ROUNDS else SAMPLE))]:
            a = align(r, n, p)
            if a:
                cuts.append((a, c))
                for u in a:
                    counts[u] += c
        total = sum(counts.values())
        p = {u: math.log(c / total) for u, c in counts.items()}
    units = defaultdict(set)
    for (a, b), c in counts.items():
        if c >= 3:
            units[a].add(b)
    nxt = defaultdict(Counter)
    for a, c in cuts:
        if any(y not in units[x] for x, y in a):
            continue
        seq = ["^"] + [x + ">" + y for x, y in a] + ["$"]
        for i in range(1, len(seq)):
            for k in range(0, ORDER):
                if i - k >= 0:
                    nxt[" ".join(seq[i - k:i])][seq[i]] += c
    small = {}
    for ctx, row in nxt.items():
        total = sum(row.values())
        keep = {u: c for u, c in row.items() if c >= (1 if ctx.count(" ") < 1 else 2)}
        if keep:
            small[ctx] = {"#": total, **dict(sorted(keep.items()))}
    return {"order": ORDER, "units": {k: sorted(v) for k, v in sorted(units.items())}, "next": dict(sorted(small.items()))}


def scores(model, rows):
    out = []
    for r, ns in sorted(rows.items()):
        got = T.decode(model, r)
        out.append(((got[0][1] - got[1][1] if len(got) > 1 else 99) if got else -1, bool(got) and got[0][0] in ns, any(g[0] in ns for g in got[:3])))
    return out


def job(a):
    folder, code = a
    train, dev, test = (read(folder, code, x) for x in ("train", "dev", "test"))
    known = set().union(*train.values())
    shared = sum(bool(set(ns) & known) for ns in test.values())
    model = teach(train)
    tuned = sorted(scores(model, dev), reverse=True)
    gap, right = 99, 0
    for i, (g, ok, _) in enumerate(tuned, 1):
        right += ok
        if i >= 200 and right / i >= SURE:
            gap = g
    res = scores(model, test)
    sure = [x for x in res if x[0] >= gap]
    pct = lambda v: round(100 * sum(v) / len(v), 1) if v else None
    model["sure_gap"] = round(gap, 3)
    words = {}
    common = sorted(set(train) | set(dev), key=lambda r: (-sum(train.get(r, Counter()).values()) - sum(dev.get(r, Counter()).values()), r))[:LISTED]
    for r in sorted(common):  # list the common words that the patterns get wrong
        ns = train.get(r, Counter()) + dev.get(r, Counter())
        listed = [n for n, _ in sorted(ns.items(), key=lambda x: (-x[1], x[0]))][:4]
        got = T.decode(model, r)
        if not got or got[0][0] != listed[0]:
            words[r] = listed
    model["words"] = words
    model["seen"] = " ".join(sorted(r for r in common if r not in words and len(train.get(r, Counter()) + dev.get(r, Counter())) == 1))  # people agree, and so do the patterns
    iso, name = CODES[code]
    return iso, model, {"name": name, "right": pct([x[1] for x in res]), "in_first_three": pct([x[2] for x in res]), "sure_right": pct([x[1] for x in sure]),
                        "sure_share": round(100 * len(sure) / len(res), 1), "tested": len(res), "also_in_training": shared, "source": "Dakshina 1.0", "licence": "CC BY-SA 4.0"}


if __name__ == "__main__":
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    index = {}
    todo = [(folder, c) for c in CODES if (folder / c / "lexicons" / f"{c}.translit.sampled.test.tsv").exists()]
    with Pool() as pool:
        for iso, model, info in pool.imap_unordered(job, todo):
            index[iso] = info
            (out / f"{iso}.js").write_text(f"TR(\"{iso}\"," + json.dumps(model, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ");\n", encoding="utf-8")
            print(iso, info, flush=True)
    (out / "index.js").write_text("const TRANSLIT=" + json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
