import csv
import json

import pytest

from langrules import cli, engine

H, T, G = (engine.load(c) for c in ("hin", "tur", "gbm"))
P = "perfective.m.sg"


@pytest.mark.parametrize("code", engine.codes())
def test_packs_are_sound(code):
    assert engine.problems(engine.load(code)) == []


def test_named_word_beats_pattern():
    r = engine.make_form(H, "जाना", P)
    assert r["forms"] == ["गया"] and "hin-v-002" in r["rules_considered"] and r["rules_used"] == ["hin-v-008"]


def test_words_not_in_the_pack():
    assert engine.make_form(H, "हँसना", P)["forms"] == ["हँसा"]
    assert engine.make_form(T, "köy", "plural")["forms"] == ["köyler"]


def test_both_unicode_spellings_match():
    assert engine.make_form(H, "प\u095dना", P)["forms"] == engine.make_form(H, "पढ\u093cना", P)["forms"]


def test_empty_pack_never_guesses():
    assert engine.check_form(G, "x", "past", "y")["verdict"] == "no_rule"
    assert engine.make_form(G, "चल", "past.intr.3sg.m")["evidence"] == "draft"


def test_book_forms_and_predictions_are_kept_apart():
    r = engine.make_form(G, "चल", "past.intr.3sg.m")
    assert r["origin"] == {"चल्यो": "listed_in_source", "चले": "predicted_by_rule"} and r["sources"][0]["year"] == 1916


def rule(**k):
    return {"id": "z", "task": "plural", "explanation": "e", "examples": [{"lemma": "ev", "form": "evlar"}], "source": {"type": "ai-draft"}, "pattern": "v$", "add": ["lar"], **k}


def test_bad_rule_is_caught_and_clash_not_guessed():
    assert engine.try_rule(T, rule())
    assert engine.make_form({**T, "rules": T["rules"] + [rule()]}, "ev", "plural")["outcome"] == "conflict"
    assert engine.make_form({**T, "rules": T["rules"] + [rule(overrides=["tur-n-002"])]}, "ev", "plural")["forms"] == ["evlar"]


def test_status_needs_three_different_people():
    a = lambda n, d="approve": {"reviewer": n, "decision": d}
    assert engine.status({"reviews": [a("x")] * 3}) == "draft"
    assert engine.status({"reviews": [a("x"), a("y"), a("z")]}) == "validated"
    assert engine.status({"reviews": [a("x"), a("y"), a("z"), a("w", "reject")]}) == "disputed"


def test_proposed_rule_cannot_bring_its_own_approval():
    r = rule(reviews=[{"reviewer": n, "decision": "approve"} for n in "abc"])
    engine.try_rule(T, r)
    assert "z" not in [x["id"] for x in engine.load("tur")["rules"]]


def test_path_tricks_refused():
    for bad in ("../hin", "_template", "", "zzz"):
        with pytest.raises(KeyError):
            engine.load(bad)


def test_split_has_no_leak_and_score(tmp_path):
    src = tmp_path / "f.csv"
    with open(src, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "lemma", "task", "form"])
        w.writerows([i, f"v{i // 5}", "t", f"f{i}|g{i}"] for i in range(1000))
    r = cli.split(src, tmp_path / "o", 200, 7)
    read = lambda n: list(csv.DictReader(open(tmp_path / "o" / n, encoding="utf-8")))
    o, h = read("open.csv"), read("hidden.csv")
    assert (len(o), len(h), r["hidden"]) == (800, 200, 200)
    assert not {x["lemma"] for x in o} & {x["lemma"] for x in h}
    assert cli.score(tmp_path / "o/hidden.csv", tmp_path / "o/open.csv")["accuracy"] == 0


def test_connector():
    anyio = pytest.importorskip("anyio")
    Client = pytest.importorskip("mcp").Client
    from langrules.server import app

    async def go():
        async with Client(app) as c:
            tools = (await c.list_tools()).tools
            assert len(tools) == 11 and all(t.annotations.read_only_hint for t in tools)
            get = lambda r: json.loads(r.content[0].text)
            r = get(await c.call_tool("check_form", {"language": "tur", "word": "saat", "task": "plural", "form": "saatlar"}))
            assert r["verdict"] == "does_not_match_rules" and r["expected"] == ["saatler"]
            assert get(await c.call_tool("translation_brief", {"language": "zul", "text": "hi"}))["coverage"] == "none"
            assert len(get(await c.call_tool("sutra_lookup", {"query": "1.4.2"}))["sutras"]) == 1
            assert get(await c.call_tool("translation_brief", {"language": "hin", "text": "He went home"}))["similar_examples"]
            assert "error" in get(await c.call_tool("test_rule", {"language": "tur", "rule_json": "nope"}))
    anyio.run(go)


def test_sutras_and_method_links():
    assert len(engine.sutras()) == 3983
    assert engine.try_rule(T, {**T["rules"][1], "method": ["1.4.2"]}) == []
    assert engine.try_rule(T, {**T["rules"][1], "method": ["9.9.9"]})


def test_start_any_language(tmp_path, monkeypatch):
    (tmp_path / "_template").mkdir()
    (tmp_path / "_template" / "pack.json").write_text((engine.ROOT / "_template" / "pack.json").read_text())
    monkeypatch.setattr(engine, "ROOT", tmp_path)
    engine.start_pack("zul", "Zulu")
    assert engine.problems(engine.load("zul")) == []
    with pytest.raises(KeyError):
        engine.start_pack("../x", "bad")


def test_learned_rules():
    from langrules import learned
    assert learned.form("eng", "go", "V;PST", "goed")["verdict"] == "differs_so_review"
    assert learned.form("eng", "walk", "V;PST", "walked")["verdict"] == "agrees"
    assert "form_types" in learned.form("eng", "walk", "")
    for code, info in learned.languages().items():
        pack = learned.load(code)
        assert info["tested"] >= 200 and all(learned.form(code, w, t)["forms"] is not None for w in pack["sample"] for t in pack["tags"])


def test_registry_lookup():
    from langrules import registry
    assert registry.find("gbm")[0]["name"] == "Garhwali"
    assert registry.find("गढ़वाली") == [] or registry.find("गढ़वाली")[0]["id"] == "garh1243"
    assert registry.get("garh1243") == registry.get("gbm")
    assert registry.find("") == []
    for bad in ("../../x", "zzzz9999", "ara"):
        with pytest.raises(KeyError):
            registry.get(bad)


def test_registry_is_consistent():
    from langrules import registry
    s, rows = registry.summary(), registry._index()
    files = {p.stem for p in (registry.API / "languages").glob("*.json")}
    assert s["language_entries"] == len(rows) == len(files) and files == {r["id"] for r, _, _ in rows}
    isos = [r["iso639_3"] for r, _, _ in rows if r["iso639_3"]]
    assert len(isos) == len(set(isos)) == s["with_iso639_3"]
    assert sum(s["by_kind"].values()) == len(rows)


def test_importer_keeps_unknowns(tmp_path):
    pytest.importorskip("pycountry")
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("imp", Path(__file__).parent.parent / "tools" / "import_registry.py")
    imp = importlib.util.module_from_spec(spec); spec.loader.exec_module(imp)
    put = lambda n, t: (tmp_path / n).write_text(t, encoding="utf-8")
    put("languages.csv", "ID,Name,Macroarea,Latitude,Longitude,ISO639P3code,Level,Countries,Family_ID,Language_ID,Is_Isolate\n"
        "aaaa1111,Alpha,Eurasia,1,2,hin,language,IN;NP,ffff1111,,false\nbbbb1111,Beta,,,,,language,,,,true\n"
        "dddd1111,Alpha South,,,,,dialect,,ffff1111,aaaa1111,false\nffff1111,Fam,,,,,family,,,,false\n")
    put("values.csv", "Language_ID,Parameter_ID,Code_ID,Value\naaaa1111,category,category-Sign_Language,x\naaaa1111,med,med-grammar,x\n")
    put("names.csv", "Language_ID,Name,lang\naaaa1111,Own,hi\naaaa1111,Alfa,fr\n")
    put("languageData.json", '{"supplemental":{"languageData":{"hi":{"_scripts":["Arab"]}}}}')
    put("scriptMetadata.json", '{"scriptMetadata":{"Arab":{"rtl":"YES"}}}')
    (a, b), left = imp.build(tmp_path, {"xyz": "Group"})
    assert a["kind"] == "sign" and a["native_names"] == ["Own"] and a["other_names"] == ["Alfa"] and a["scripts"][0]["right_to_left"]
    assert [d["name"] for d in a["dialects"]] == ["Alpha South"] and a["best_published_description"] == "grammar"
    assert b["kind"] == "unknown" and b["location"] is b["family"] is b["scripts"] is b["endangerment"] is None
    assert [x["code"] for x in left] == ["xyz"]
