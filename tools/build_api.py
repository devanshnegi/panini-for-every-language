"""Join the registry, learned rules, word order and rulebooks into plain JSON files that anyone can fetch.

Usage: python tools/build_api.py            write the files
       python tools/build_api.py --check    only report files that are out of date
Run it after changing languages/ or docs/data/. It needs no downloads and no other library.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from langrules import engine, learned  # noqa: E402

API = HERE / "docs" / "api" / "v1"
VERSION = "1.0-draft"
WORDS = dict(x.split("=") for x in (
    "V=verb|N=noun|ADJ=adjective|PROPN=name|ADV=adverb|SG=singular|PL=plural|DU=dual (two)|1=first person|2=second person|3=third person|PST=past|"
    "PRS=present|FUT=future|IND=statement|SBJV=subjunctive|COND=conditional|IMP=command|PFV=completed|IPFV=ongoing or repeated|PROG=in progress|"
    "PRF=perfect|HAB=habitual|NFIN=infinitive|FIN=finite|V.PTCP=participle|V.CVB=linking form|V.MSDR=verbal noun|ACT=active|PASS=passive|"
    "NOM=nominative|ACC=accusative|GEN=genitive|DAT=dative|ABL=ablative|LOC=locative|INS=instrumental|VOC=vocative|ERG=ergative|ESS=essive|"
    "ALL=allative|MASC=masculine|FEM=feminine|NEUT=neuter|DEF=definite|INDF=indefinite|NDEF=indefinite|NEG=negative|POS=positive|INFM=informal|"
    "FORM=formal|CMPR=comparative|SPRL=superlative|PSS1S=my|PSS2S=your (one)|PSS3S=his/her/its|PSS1P=our|PSS2P=your (many)|PSS3P=their").split("|"))
METHOD = ("Normalise the word to Unicode NFC. If it is in exceptions, use the listed forms. Otherwise look at kind, which is 'ending' if absent. Count letters as Unicode code points. "
          "ending: take the longest ending of the word, up to 6 letters, that is a key in rules; the empty key is the general rule. The value is [front, cut, add]: if the word ends in cut, remove "
          "cut, put front before the word and add after it. If it does not end in cut, there is no prediction. "
          "start: the mirror image. Take the longest beginning that is a key. The value is [back, cut, add]: if the word begins with cut, remove cut, put add before the word and back after it. "
          "inside: choose the key by the ending. The value is [front, edits]. Each edit [n, old, new] is placed n letters before the end of the original word: replace old with new there. "
          "If old is not there, there is no prediction. Then put front before the word. strong_rules lists the keys that at least 98 percent of 20 or more known words agree with; trust those most.")
ORDER = {"doer": "doer_before_verb", "object": "object_before_verb", "adposition": "adposition_before_noun", "adjective": "adjective_before_noun"}


def order_data():
    return json.loads((learned.DATA / "order.js").read_text(encoding="utf-8")[6:].rstrip()[:-2])


def known():
    """Every language code this project has grammar data for, with its name."""
    names = {c: engine.load(c)["name"] for c in engine.codes()}
    names.update({c: x["name"] for c, x in order_data().items()})
    names.update({c: x["name"] for c, x in learned.languages().items()})
    return dict(sorted(names.items()))


def meaning(tag):
    """Plain words for a UniMorph label, or None if any part is not in the list above."""
    parts = tag.split(";")
    return ", ".join(WORDS[p] for p in parts) if all(p in WORDS for p in parts) else None


def word_rules(code, licence):
    pack = learned.load(code)
    checks = []
    for word in pack["sample"][:4]:
        for tag in list(pack["tags"])[:2]:
            r = learned.form(code, word, tag)
            checks.append({"word": word, "form_type": tag, "forms": r["forms"], "origin": r["origin"]})
    return {"api_version": VERSION, "code": code, "name": pack["name"], "licence": licence,
            "source": f"https://github.com/unimorph/{code}", "changes": "Rules and exceptions were extracted; some listed forms are left out.",
            "method": METHOD, "checks_for_your_code": checks,
            "form_types": {t: {"meaning": meaning(t), "score": x["score"], **({"kind": x["how"]} if "how" in x else {}), "strong_rules": x["strong"], "rules": x["rules"], "exceptions": x["words"]} for t, x in pack["tags"].items()}}


def profile(code, name, registry, reason, licences, order):
    info, counts = learned.languages().get(code), order.get(code)
    pack = engine.load(code) if code in engine.codes() else None
    out = {"api_version": VERSION, "code": code, "name": name,
           "registry": f"languages/{registry}.json" if registry else None, "registry_note": reason,
           "learned_word_rules": None, "word_order": None, "rulebook": None}
    if info:
        tags = learned.load(code)["tags"]
        out["learned_word_rules"] = {
            "file": f"rules/{code}.json", "licence": licences[code], "percent_right_on_hidden_words": info["accuracy"],
            "percent_right_if_you_change_nothing": info["unchanged"], "hidden_forms_tested": info["tested"],
            "judge_only_form_types_scoring_at_least": learned.TRUST, "form_types": {t: x["score"] for t, x in tags.items()}}
    if counts:
        out["word_order"] = {"source": counts["source"], "licence": counts["licence"], "note": "Counts from one text collection. They describe habits, not rules.",
                             **{ORDER[k]: {"percent": counts[k][0], "examples_counted": counts[k][1]} for k in ORDER if k in counts}}
    if pack:
        out["rulebook"] = {"maturity": pack["maturity"], "licence": pack["licence"], "note": pack.get("note"),
                           "rules": [{**r, "status": engine.status(r)} for r in pack["rules"]]}
    out["gaps"] = gaps(out)
    return out


def gaps(p):
    out, w, b = [], p and p["learned_word_rules"], p and p["rulebook"]
    if not w:
        out.append("No learned word rules.")
    elif w["percent_right_on_hidden_words"] < learned.TRUST:
        out.append("The learned word rules are too weak to judge most forms.")
    if not (p and p["word_order"]):
        out.append("No word order counts.")
    approved = sum(r["status"] == "validated" for r in b["rules"]) if b else 0
    if not approved:
        out.append("No rule has been approved by speakers.")
    out += ["Meaning and translation have not been tested.", "Speech has not been tested."]
    return out


def build(api=API):
    """Return every generated file as {path: data}."""
    summary = json.loads((api / "summary.json").read_text(encoding="utf-8"))
    licences = json.loads((learned.DATA / "licences.json").read_text(encoding="utf-8"))
    order, names = order_data(), known()
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((api / "languages").glob("*.json"))]
    home = {r["iso639_3"]: r["id"] for r in records if r["iso639_3"]}
    why = {x["code"]: x["why"] for x in summary["project_data_not_tied_to_one_language"]}
    files, profiles = {}, {}
    for code, name in names.items():
        profiles[code] = profile(code, name, home.get(code), None if code in home else why.get(code, "Not found in the registry."), licences, order)
        files[f"grammar/{code}.json"] = profiles[code]
        if profiles[code]["learned_word_rules"]:
            files[f"rules/{code}.json"] = word_rules(code, licences[code])
    codes = {}
    for r in records:
        p = profiles.get(r["iso639_3"])
        r["grammar"] = f"grammar/{r['iso639_3']}.json" if p else None
        r["gaps"] = gaps(p)
        r["api_version"] = VERSION
        files[f"languages/{r['id']}.json"] = r
        for c in (r["iso639_3"], r["iso639_1"]):
            if c:
                codes[c] = {"registry": f"languages/{r['id']}.json", "grammar": r["grammar"]}
    for code in names:
        codes.setdefault(code, {"registry": None, "grammar": f"grammar/{code}.json"})
    files["codes.json"] = dict(sorted(codes.items()))
    files["grammar/index.json"] = [{"code": c, "name": p["name"], "file": f"grammar/{c}.json",
        "percent_right_on_hidden_words": (p["learned_word_rules"] or {}).get("percent_right_on_hidden_words"),
        "word_order": bool(p["word_order"]), "rulebook_rules": len(p["rulebook"]["rules"]) if p["rulebook"] else 0,
        "rules_approved_by_speakers": sum(r["status"] == "validated" for r in p["rulebook"]["rules"]) if p["rulebook"] else 0} for c, p in profiles.items()]
    summary.update(api_version=VERSION, with_grammar_data=len(profiles), with_learned_word_rules=sum(bool(p["learned_word_rules"]) for p in profiles.values()),
                   with_word_order_counts=sum(bool(p["word_order"]) for p in profiles.values()), with_rulebook=sum(bool(p["rulebook"]) for p in profiles.values()))
    files["summary.json"] = summary
    return files


def text(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def compare(files, api=API):
    """Files that are missing, changed or left over."""
    stale = [n for n, d in files.items() if not (api / n).exists() or (api / n).read_text(encoding="utf-8") != text(d)]
    extra = [f"{d}/{p.name}" for d in ("grammar", "rules") for p in (api / d).glob("*.json") if f"{d}/{p.name}" not in files]
    return sorted(stale), sorted(extra)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    a = p.parse_args(argv)
    files = build()
    stale, extra = compare(files)
    if not a.check:
        for n in stale:
            (API / n).parent.mkdir(parents=True, exist_ok=True)
            (API / n).write_text(text(files[n]), encoding="utf-8")
        for n in extra:
            (API / n).unlink()
    print(f"{len(files)} files. {'Out of date' if a.check else 'Updated'}: {len(stale)}. {'Left over' if a.check else 'Removed'}: {len(extra)}.")
    return 1 if a.check and (stale or extra) else 0


if __name__ == "__main__":
    raise SystemExit(main())
