"""Build the language registry from Glottolog (CC BY 4.0) and Unicode CLDR script data (Unicode License V3).

Usage: python tools/import_registry.py FOLDER docs/api/v1
FOLDER holds languages.csv, values.csv, names.csv and cldf-metadata.json from glottolog/glottolog-cldf, and
languageData.json and scriptMetadata.json from unicode-org/cldr-json. ISO codes are the ones Glottolog lists;
SIL's ISO 639-3 table is not used or copied. Anything the sources do not say is written as null, meaning unknown.
"""
import csv
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pycountry

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "tools")]
import build_api  # noqa: E402

KINDS = {"Spoken_L1_Language": "spoken", "Sign_Language": "sign", "Pidgin": "pidgin", "Mixed_Language": "mixed",
         "Artificial_Language": "constructed", "Speech_Register": "register", "Unclassifiable": "unclassifiable",
         "Unattested": "unattested", "Bookkeeping": "retired"}
BOOKS = {"long_grammar": "long grammar", "grammar": "grammar", "grammar_sketch": "grammar sketch",
         "phonology_or_text": "sound study, texts or dictionary", "wordlist_or_less": "word list or less"}


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def tidy(value, prefix):
    return value[len(prefix):] if value and value.startswith(prefix) else value or None


def build(src, known):
    raw = {r["ID"]: r for r in rows(src / "languages.csv")}
    facts = defaultdict(dict)
    for r in rows(src / "values.csv"):
        if r["Parameter_ID"] in ("category", "aes", "med"):
            facts[r["Language_ID"]][r["Parameter_ID"]] = tidy(r.get("Code_ID") or r["Value"], r["Parameter_ID"] + "-")
    names = defaultdict(lambda: defaultdict(set))
    for r in rows(src / "names.csv"):
        names[r["Language_ID"]][r["Name"].strip()].add(r["lang"].strip())
    scripts = json.loads((src / "languageData.json").read_text(encoding="utf-8"))["supplemental"]["languageData"]
    script_info = json.loads((src / "scriptMetadata.json").read_text(encoding="utf-8"))["scriptMetadata"]
    dialects = defaultdict(list)
    for r in raw.values():
        if r["Level"] == "dialect" and r["Language_ID"]:
            dialects[r["Language_ID"]].append({"id": r["ID"], "name": r["Name"], "iso639_3": r["ISO639P3code"] or None})
    out, used = [], set()
    for gid, r in sorted(raw.items()):
        if r["Level"] != "language":
            continue
        iso, f = r["ISO639P3code"] or None, facts[gid]
        lang = pycountry.languages.get(alpha_3=iso) if iso else None
        short = getattr(lang, "alpha_2", None)
        own = {c for c in (iso, short) if c}
        native = sorted(n for n, tags in names[gid].items() if tags & own)
        entry = scripts.get(short) or scripts.get(iso) or {}
        used_scripts = [{"code": s, "right_to_left": script_info[s]["rtl"] == "YES" if s in script_info else None}
                        for s in entry.get("_scripts", [])]
        fam = raw.get(r["Family_ID"])
        used.add(iso)
        out.append({
            "id": gid, "name": r["Name"], "native_names": native or None, "iso639_3": iso, "iso639_1": short,
            "kind": KINDS.get(f.get("category"), "unknown"),
            "family": {"id": fam["ID"], "name": fam["Name"]} if fam else None,
            "isolate": r["Is_Isolate"] == "true",
            "macroarea": r["Macroarea"] or None, "countries": [c for c in re.split(r"[;\s]+", r["Countries"]) if c],
            "location": {"latitude": float(r["Latitude"]), "longitude": float(r["Longitude"])} if r["Latitude"] else None,
            "endangerment": (f.get("aes") or "").replace("_", " ") or None,
            "scripts": used_scripts or None,
            "other_names": sorted(n for n in names[gid] if n and n != r["Name"] and n not in native)[:60],
            "dialects": sorted(dialects[gid], key=lambda d: d["name"]),
            "best_published_description": BOOKS.get(f.get("med")),
            "source": f"https://glottolog.org/resource/languoid/id/{gid}"})
    left = sorted(set(known) - used)
    where = {r["ISO639P3code"]: {"id": r["ID"], "name": r["Name"], "level": r["Level"]} for r in raw.values() if r["ISO639P3code"] and r["Level"] != "language"}
    unplaced = [{"code": c, "name": known[c], "glottolog": where.get(c),
                 "why": "This code covers a group or a dialect, not one Glottolog language."} for c in left]
    return out, unplaced


def write(folder, langs, unplaced, version):
    target = folder / "languages"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    dump = lambda p, x: p.write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    for x in langs:
        dump(target / f"{x['id']}.json", x)
    count = lambda key: dict(Counter(str(key(x)) for x in langs).most_common())
    summary = {
        "source": version, "source_licence": "CC BY 4.0", "scripts_source": "Unicode CLDR, Unicode License V3",
        "language_entries": len(langs), "note": "Entries include extinct, unattested and retired ones. This is not a count of living languages.",
        "dialects": sum(len(x["dialects"]) for x in langs), "with_iso639_3": sum(bool(x["iso639_3"]) for x in langs),
        "by_kind": count(lambda x: x["kind"]), "by_endangerment": count(lambda x: x["endangerment"] or "unknown"),
        "by_best_published_description": count(lambda x: x["best_published_description"] or "unknown"),
        "project_data_not_tied_to_one_language": unplaced}
    dump(folder / "summary.json", summary)
    dump(folder / "index.json", {"fields": ["id", "name", "iso639_3", "kind", "family", "endangerment", "best_published_description"],
         "languages": [[x["id"], x["name"], x["iso639_3"], x["kind"], x["family"] and x["family"]["name"], x["endangerment"], x["best_published_description"]] for x in langs]})
    dump(folder / "names.json", {x["id"]: (x["native_names"] or []) + x["other_names"] for x in langs if x["native_names"] or x["other_names"]})
    return summary


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    meta = json.loads((src / "cldf-metadata.json").read_text(encoding="utf-8"))
    langs, unplaced = build(src, build_api.known())
    print(json.dumps(write(out, langs, unplaced, meta["dc:bibliographicCitation"]), ensure_ascii=False, indent=1))
    build_api.main([])
