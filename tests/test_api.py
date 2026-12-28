import json
import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_api  # noqa: E402

from langrules import learned  # noqa: E402

API = ROOT / "docs" / "api" / "v1"
read = lambda name: json.loads((API / name).read_text(encoding="utf-8"))
GRAMMAR = read("grammar/index.json")


def follow_written_method(rules, word, form_type):
    """Written only from the 'method' text in the file, not from the project's own code."""
    t, word = rules["form_types"][form_type], unicodedata.normalize("NFC", word)
    if word in t["exceptions"]:
        return t["exceptions"][word]
    kind = t.get("kind", "ending")
    for size in range(min(6, len(word)), -1, -1):
        key = word[:size] if kind == "start" else word[len(word) - size:]
        if key not in t["rules"]:
            continue
        if kind == "inside":
            front, edits = t["rules"][key]
            made = word
            for n, old, new in reversed(edits):  # last edit first, so earlier places do not move
                at = len(word) - n
                if at < 0 or word[at:at + len(old)] != old:
                    return []
                made = made[:at] + new + made[at + len(old):]
            return [front + made]
        far, cut, add = t["rules"][key]
        if kind == "start":
            return [add + word[len(cut):] + far] if word.startswith(cut) else []
        return [far + word[:len(word) - len(cut)] + add] if word.endswith(cut) else []
    return []


def test_files_are_up_to_date():
    stale, extra = build_api.compare(build_api.build())
    assert not stale and not extra, "Run: python tools/build_api.py"


def test_an_outside_program_gets_the_same_answers():
    seen = 0
    for g in GRAMMAR:
        if g["percent_right_on_hidden_words"] is None:
            continue
        rules = read(f"rules/{g['code']}.json")
        for c in rules["checks_for_your_code"]:
            assert follow_written_method(rules, c["word"], c["form_type"]) == c["forms"], (g["code"], c)
            seen += 1
        tag = list(rules["form_types"])[-1]
        for word in learned.load(g["code"])["sample"]:
            assert follow_written_method(rules, word, tag) == learned.form(g["code"], word, tag)["forms"]
    assert seen > 500


def test_every_link_opens():
    codes = read("codes.json")
    names = {f"{d}/{p.name}" for d in ("languages", "grammar", "rules") for p in (API / d).glob("*.json")}
    links = [x for c in codes.values() for x in c.values() if x]
    for g in GRAMMAR:
        p = read(g["file"])
        links += [x for x in (p["registry"], (p["learned_word_rules"] or {}).get("file")) if x]
        assert g["code"] in codes and (p["registry"] or p["registry_note"])
    assert set(links) <= names
    assert codes["hi"] == codes["hin"] and codes["ara"]["registry"] is None


def test_claims_stay_honest():
    for g in GRAMMAR:
        p = read(g["file"])
        w, b = p["learned_word_rules"], p["rulebook"]
        assert "Meaning and translation have not been tested." in p["gaps"]
        assert ("No rule has been approved by speakers." in p["gaps"]) == (g["rules_approved_by_speakers"] == 0)
        assert ("No learned word rules." in p["gaps"]) == (w is None)
        assert all(x["licence"] for x in (w, p["word_order"], b) if x)


def test_files_match_their_schemas():
    js = pytest.importorskip("jsonschema")
    for kind, files in (("grammar", [g["file"] for g in GRAMMAR]), ("rules", [f"rules/{p.name}" for p in (API / "rules").glob("*.json")]),
                        ("language", [f"languages/{p.name}" for p in (API / "languages").glob("*.json")])):
        schema = read(f"schema/{kind}.schema.json")
        js.Draft202012Validator.check_schema(schema)
        v = js.Draft202012Validator(schema)
        for f in files if kind != "language" else sorted(files)[::20] + ["languages/hind1269.json", "languages/garh1243.json"]:
            error = next(v.iter_errors(read(f)), None)
            assert error is None, (f, error.message)
