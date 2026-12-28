"""Build speech sound inventories from PHOIBLE's CLDF files (CC BY 4.0).

Usage: python tools/import_sounds.py VALUES.csv PARAMETERS.csv
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
kinds = {r["ID"]: r["SegmentClass"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
known = {p.stem for p in (HERE / "docs/api/v1/languages").glob("*.json")}
found, skipped = defaultdict(dict), set()
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    if r["Language_ID"] not in known:
        skipped.add(r["Language_ID"])
        continue
    inv = found[r["Language_ID"]].setdefault(r["Inventory_ID"], {"consonant": [], "vowel": [], "tone": [], "rare": []})
    inv[kinds[r["Parameter_ID"]]].append(r["Value"])
    if r["Marginal"].upper() == "TRUE":
        inv["rare"].append(r["Value"])
rows = {}
for code, invs in sorted(found.items()):
    rows[code] = [{"inventory": int(i), "consonants": " ".join(sorted(v["consonant"])), "vowels": " ".join(sorted(v["vowel"])),
                   **({"tones": " ".join(sorted(v["tone"]))} if v["tone"] else {}), **({"rare": " ".join(sorted(v["rare"]))} if v["rare"] else {})} for i, v in sorted(invs.items(), key=lambda x: int(x[0]))]
data = {"source": "PHOIBLE, https://phoible.org, CC BY 4.0", "note": "Several inventories for one language are different descriptions or dialects. They can disagree, and all are kept. No tones listed means none were recorded, not that there are none.", "languages": rows}
(HERE / "docs/data/sounds.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
print(len(rows), "languages", sum(map(len, rows.values())), "inventories; not in the registry:", sorted(skipped))
