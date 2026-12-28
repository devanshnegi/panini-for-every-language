"""Count word order in Universal Dependencies test files.

Usage: python tools/learn_order.py FOLDER docs/data   (FOLDER holds CODE.conllu, CODE.lic and CODE.name)
"""
import json
import re
import sys
from pathlib import Path

import pycountry

MIN = 50
src, out, result = Path(sys.argv[1]), Path(sys.argv[2]), {}
for f in sorted(src.glob("*.conllu")):
    lic = f.with_suffix(".lic").read_text().strip() if f.with_suffix(".lic").exists() else ""
    if not re.fullmatch(r"License: CC BY(-SA)? \d\.\d", lic):
        continue
    count = {k: [0, 0] for k in ("doer", "object", "adposition", "adjective")}
    for sent in f.read_text(encoding="utf-8").split("\n\n"):
        rows = [r.split("\t") for r in sent.splitlines() if r and r[0].isdigit()]
        words = {r[0]: r for r in rows if r[0].isdigit()}
        for r in words.values():
            head = words.get(r[6])
            if not head:
                continue
            rel, kind = r[7].split(":")[0], None
            if rel == "nsubj" and head[3] == "VERB" and r[7] != "nsubj:pass" and r[3] in ("NOUN", "PROPN"):
                kind = "doer"
            elif rel == "obj" and head[3] == "VERB" and r[3] in ("NOUN", "PROPN"):
                kind = "object"
            elif rel == "case" and r[3] == "ADP" and head[3] in ("NOUN", "PROPN"):
                kind = "adposition"
            elif rel == "amod" and r[3] == "ADJ" and head[3] == "NOUN":
                kind = "adjective"
            if kind:
                count[kind][int(r[0]) < int(r[6])] += 1
    stats = {k: [round(100 * b / (a + b)), a + b] for k, (a, b) in count.items() if a + b >= MIN}
    if "doer" in stats or "object" in stats:
        code = f.stem if len(f.stem) == 3 else "sjo"
        lang = pycountry.languages.get(alpha_3=code)
        result[code] = {"name": lang.name if lang else "Serbo-Croatian", **stats, "source": "UD_" + f.with_suffix(".name").read_text().strip(), "licence": lic[9:]}
(out / "order.js").write_text("ORDER(" + json.dumps(result, ensure_ascii=False, separators=(",", ":")) + ");\n", encoding="utf-8")
print(len(result), {k: (v.get("doer"), v.get("object")) for k, v in result.items() if k in ("eng", "hin", "tur", "gle", "spa", "jpn", "bho", "cym")})
