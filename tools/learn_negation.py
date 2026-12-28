"""Learn negation words from Universal Dependencies and test them on sentences held back.

Usage: python tools/learn_negation.py FOLDER docs/data
Even-numbered sentences teach; odd-numbered sentences test.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules.checks import has_word  # noqa: E402

src, out, result = Path(sys.argv[1]), Path(sys.argv[2]), {}
for f in sorted(src.glob("*.conllu")):
    lic = f.with_suffix(".lic").read_text().strip() if f.with_suffix(".lic").exists() else ""
    if not re.fullmatch(r"License: CC BY(-SA)? \d\.\d", lic):
        continue
    rows = []
    for block in f.read_text(encoding="utf-8").split("\n\n"):
        text = re.search(r"^# text = (.+)$", block, re.M)
        words = [r.split("\t") for r in block.splitlines() if r[:1].isdigit()]
        if text and words:
            rows.append((text.group(1), [(w[1].lower(), "Polarity=Neg" in w[5]) for w in words]))
    teach, test = rows[::2], rows[1::2]
    neg, every = Counter(), Counter()
    for _, words in teach:
        every.update(w for w, _ in words)
        neg.update(w for w, n in words if n)
    if sum(any(n for _, n in w) for _, w in test) < 20:
        continue
    # Keep words that are nearly always negative, and seen at least twice.
    words = sorted((w for w, n in neg.items() if n >= 2 and n / every[w] >= 0.8 and re.search(r"\w", w)), key=lambda w: (-neg[w], w))[:60]
    if not words:
        continue
    yes = [t for t, w in test if any(n for _, n in w)]
    no = [t for t, w in test if not any(n for _, n in w)]
    found = lambda ts: round(100 * sum(has_word(t, words) for t in ts) / len(ts)) if ts else None
    result[f.stem] = {"words": words, "found": found(yes), "false_alarms": found(no), "tested": [len(yes), len(no)], "source": "UD_" + f.with_suffix(".name").read_text().strip(), "licence": lic[9:]}
(out / "negation.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
# The same data for the web page, which must also open from a computer without a server.
(out / "negation.js").write_text("NEG(" + json.dumps(result, ensure_ascii=False, separators=(",", ":")) + ");\n", encoding="utf-8")
print(len(result), {k: (v["found"], v["false_alarms"], v["tested"]) for k, v in result.items()})
