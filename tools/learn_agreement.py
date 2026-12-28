"""Learn which words in a sentence must match, such as an adjective and its noun, from Universal Dependencies.

Usage: python tools/learn_agreement.py FOLDER docs/data
Even-numbered sentences teach; odd-numbered sentences test. A pattern is kept only if it held in at least 95% of
the teaching cases and chance alone would give 80% or less.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules.agreement import FEATURES, PAIRS, pairs, read  # noqa: E402

HELD, CHANCE, CASES, TESTS = 0.95, 0.80, 50, 20
src, out, result = Path(sys.argv[1]), Path(sys.argv[2]), {}
for f in sorted(src.glob("*.conllu")):
    lic = f.with_suffix(".lic").read_text().strip() if f.with_suffix(".lic").exists() else ""
    if not re.fullmatch(r"License: CC BY(-SA)? \d\.\d", lic):
        continue
    seen = [defaultdict(list), defaultdict(list)]
    sentences = read(f.read_text(encoding="utf-8"))
    for i, s in enumerate(sentences):
        for pair, feature, a, b in pairs(s):
            seen[i % 2][pair, feature].append((a["features"][feature], b["features"][feature]))
    rules = []
    for (pair, feature), teach in sorted(seen[0].items()):
        test = seen[1][pair, feature]
        if len(teach) < CASES or len(test) < TESTS:
            continue
        left, right = Counter(a for a, _ in teach), Counter(b for _, b in teach)
        luck = sum(left[v] * right[v] for v in left) / len(teach) ** 2
        same = lambda rows: sum(a == b for a, b in rows) / len(rows)
        if same(teach) >= HELD and luck <= CHANCE:
            rules.append({"pair": pair, "feature": feature, "held_on_hidden_sentences": round(100 * same(test), 1), "tested": len(test), "by_chance": round(100 * luck)})
    if rules:
        result[f.stem] = {"rules": rules, "sentences": len(sentences), "source": "UD_" + f.with_suffix(".name").read_text().strip(), "licence": lic[9:]}
(out / "agreement.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
n = [r["held_on_hidden_sentences"] for x in result.values() for r in x["rules"]]
print(len(result), "languages,", len(n), "patterns; lowest on hidden sentences", min(n), "below 95:", sum(x < 95 for x in n))
