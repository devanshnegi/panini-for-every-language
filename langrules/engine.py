"""Loads language packs and applies their rules. No AI and no outside libraries."""
import csv
import json
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(os.environ.get("LANGRULES_DATA", Path(__file__).resolve().parent.parent / "languages"))
REVIEWS_NEEDED = 3
CODE = re.compile(r"^[a-z]{3}(-[a-z0-9]+)*$")


SUTRAS = ROOT.parent / "method" / "ashtadhyayi_3983_sutras_v2.csv"


@lru_cache(maxsize=1)
def sutras():
    with open(SUTRAS, encoding="utf-8-sig", newline="") as f:
        return {r["sutra_id"]: r for r in csv.DictReader(f)}


def find_sutras(query, limit=10):
    """Look up one sutra by number, or search the text and English meanings."""
    q = norm(query)
    if q in sutras():
        return [sutras()[q]]
    words = q.lower().split()
    fields = ("sutra_devanagari", "sutra_iast", "rule_type", "english_meaning_vasu", "meaning_note")
    return [r for r in sutras().values() if words and all(w in norm(" ".join(r[f] for f in fields)).lower() for w in words)][:limit]


def start_pack(code, name):
    """Create an empty pack. Works for any language."""
    if not CODE.match(code) or (ROOT / code).exists():
        raise KeyError(f"'{code}' already exists or is not a three-letter language code.")
    (ROOT / code).mkdir()
    pack = {**_read(ROOT / "_template" / "pack.json", {}), "name": name, "script": "undecided", "stewards": [], "note": "No rules yet."}
    for f, data in (("pack", pack), ("rules", []), ("words", []), ("examples", [])):
        (ROOT / code / f"{f}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return str(ROOT / code)


def norm(text):
    return unicodedata.normalize("NFC", str(text)).strip()


def _read(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def codes():
    return sorted(p.parent.name for p in ROOT.glob("*/pack.json") if CODE.match(p.parent.name))


def load(code):
    if not CODE.match(code or "") or code not in codes():
        raise KeyError(f"No language pack for '{code}'. Available: {', '.join(codes())}")
    base = ROOT / code
    return {**_read(base / "pack.json", {}), "code": code, "rules": _read(base / "rules.json", []),
            "words": _read(base / "words.json", []), "examples": _read(base / "examples.json", [])}


def status(item):
    """Worked out from the reviews, so nobody can simply declare a rule validated."""
    latest = {r["reviewer"]: r["decision"] for r in item.get("reviews", [])}
    if "reject" in latest.values():
        return "disputed"
    return "validated" if sum(d == "approve" for d in latest.values()) >= REVIEWS_NEEDED else "draft"


def _applies(rule, lemma):
    if rule.get("lemmas"):
        return lemma in map(norm, rule["lemmas"])
    return bool(re.search(norm(rule["pattern"]), lemma))


def _output(rule, lemma):
    if rule.get("forms"):
        return [norm(f) for f in rule["forms"]]
    strip = norm(rule.get("strip", ""))
    if strip and not lemma.endswith(strip):
        return []
    stem = lemma[: len(lemma) - len(strip)] if strip else lemma
    return [norm(stem + a) for a in rule["add"]]


def make_form(pack, lemma, task, dialect=None):
    """Named words beat patterns, then `overrides`. A remaining clash is reported, never guessed."""
    lemma = norm(lemma)
    hits = [r for r in pack["rules"] if r["task"] == task and _applies(r, lemma)
            and (not r.get("dialects") or dialect in r["dialects"])]
    considered = [r["id"] for r in hits]
    if any(r.get("lemmas") for r in hits):
        hits = [r for r in hits if r.get("lemmas")]
    beaten = {o for r in hits for o in r.get("overrides", [])}
    hits = [r for r in hits if r["id"] not in beaten]
    outputs = {r["id"]: _output(r, lemma) for r in hits}
    outputs = {k: v for k, v in outputs.items() if v}
    distinct = {tuple(sorted(v)) for v in outputs.values()}
    result = {"lemma": lemma, "task": task, "forms": [], "rules_considered": considered, "rules_used": list(outputs)}
    if not outputs:
        return {**result, "outcome": "no_rule"}
    if len(distinct) > 1:
        return {**result, "outcome": "conflict", "candidates": outputs}
    used = [r for r in hits if r["id"] in outputs]
    forms = next(iter(outputs.values()))
    listed = {norm(e["form"]) for r in used for e in r["examples"] if norm(e["lemma"]) == lemma}
    return {**result, "outcome": "ok", "forms": forms,
            "origin": {f: "listed_in_source" if f in listed else "predicted_by_rule" for f in forms},
            "sources": [{k: r["source"][k] for k in ("type", "year") if k in r["source"]} for r in used],
            "why": [r["explanation"] for r in used],
            "evidence": "validated" if all(status(r) == "validated" for r in used) else "draft"}


def check_form(pack, lemma, task, form, dialect=None):
    made = make_form(pack, lemma, task, dialect)
    verdict = made["outcome"]
    if verdict == "ok":
        verdict = "matches_rules" if norm(form) in made["forms"] else "does_not_match_rules"
    return {"form": norm(form), "verdict": verdict, "expected": made["forms"], **{k: v for k, v in made.items() if k not in ("forms", "outcome")}}


def problems(pack):
    """Every reason this pack should not be merged."""
    out, seen, ids = [], set(), {r.get("id") for r in pack["rules"]}
    for key in ("name", "script", "licence", "stewards", "maturity"):
        if key not in pack:
            out.append(f"pack.json: missing '{key}'")
    for r in pack["rules"]:
        rid = r.get("id", "?")
        missing = [k for k in ("id", "task", "explanation", "examples", "source") if not r.get(k)]
        if missing:
            out.append(f"{rid}: missing {', '.join(missing)}")
            continue
        if rid in seen:
            out.append(f"{rid}: duplicate id")
        seen.add(rid)
        if bool(r.get("lemmas")) == bool(r.get("pattern")):
            out.append(f"{rid}: needs either 'lemmas' or 'pattern', not both")
            continue
        if bool(r.get("forms")) == bool(r.get("add")):
            out.append(f"{rid}: needs either 'forms' or 'add', not both")
            continue
        if r.get("pattern"):
            try:
                re.compile(r["pattern"])
            except re.error as e:
                out.append(f"{rid}: bad pattern ({e})")
                continue
        out += [f"{rid}: overrides unknown rule {o}" for o in r.get("overrides", []) if o not in ids]
        out += [f"{rid}: no sutra numbered {m}" for m in r.get("method", []) if m not in sutras()]
    if out:
        return out
    for r in pack["rules"]:
        dialect = (r.get("dialects") or [None])[0]
        for ex in r["examples"]:
            got = make_form(pack, ex["lemma"], r["task"], dialect)
            if norm(ex["form"]) not in got["forms"] or r["id"] not in got["rules_used"]:
                out.append(f"{r['id']}: example {ex['lemma']} gives {got['forms'] or got['outcome']}, expected {ex['form']}")
        for ex in r.get("counterexamples", []):
            if norm(ex["wrong"]) in make_form(pack, ex["lemma"], r["task"], dialect)["forms"]:
                out.append(f"{r['id']}: wrongly produces {ex['wrong']} for {ex['lemma']}")
    for w in pack["words"]:
        got = make_form(pack, w["lemma"], w["task"], w.get("dialect"))
        if set(got["forms"]) != set(map(norm, w["forms"])):
            out.append(f"word {w['lemma']} ({w['task']}): rules give {got['forms'] or got['outcome']}, recorded {w['forms']}")
    return out


def summary(pack):
    count = lambda items: {s: sum(status(i) == s for i in items) for s in ("validated", "draft", "disputed")}
    return {"code": pack["code"], "name": pack["name"], "maturity": pack["maturity"], "note": pack.get("note", ""),
            "tasks": sorted({r["task"] for r in pack["rules"]}), "rules": count(pack["rules"]),
            "words": len(pack["words"]), "example_sentences": len(pack["examples"])}


def public_rule(r):
    return {**{k: r[k] for k in ("id", "task", "explanation", "lemmas", "pattern", "strip", "add", "forms", "overrides", "dialects", "examples", "counterexamples", "method", "source") if r.get(k)}, "status": status(r)}


def find_examples(pack, query, limit=5):
    words = set(re.findall(r"\w+", norm(query).lower()))
    score = lambda e: len(words & set(re.findall(r"\w+", (e["text"] + " " + e["english"]).lower())))
    ranked = sorted(((score(e), e) for e in pack["examples"]), key=lambda x: -x[0])
    return [{"text": e["text"], "english": e["english"], "status": status(e)} for s, e in ranked if s][:limit]


ADVICE = ("Use these rules and examples as evidence, and use your own knowledge elsewhere. Rules marked draft have not "
          "been confirmed by speakers. An old source does not show how people speak today. After translating, check inflected words with check_form. Tell the user which "
          "words were checked, which were not, and that a fluent speaker must review anything important. This project "
          "checks word forms only: it cannot confirm that a translation is accurate or natural.")


def brief(pack, text, limit=40):
    """What an assistant should read before translating into this language."""
    rules = sorted(pack["rules"], key=lambda r: status(r) != "validated")
    return {"language": summary(pack), "advice": ADVICE, "rules": [public_rule(r) for r in rules[:limit]],
            "rules_left_out": max(0, len(rules) - limit), "similar_examples": find_examples(pack, text)}


def any_brief(code, text):
    """Like brief, but answers honestly for a language that has no pack yet."""
    if code in codes():
        return brief(load(code), text)
    return {"language": code, "coverage": "none", "rules": [], "similar_examples": [],
            "advice": "There are no rules for this language yet. You may translate from your own knowledge, but tell the "
                      "user that nothing was checked and that a fluent speaker should review it."}


def try_rule(pack, rule):
    """Test a proposed rule against the pack without saving it."""
    return problems({**pack, "rules": [r for r in pack["rules"] if r["id"] != rule.get("id")] + [{**rule, "reviews": []}]})
