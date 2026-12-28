import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from langrules import learned
from langrules.recognise import recognise, scripts

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


@pytest.mark.parametrize("text,code", [
    ("मुझे कल दिल्ली जाना है और वहाँ अपने दोस्त से मिलना है", "hin"),
    ("Все люди идут на рынок, потому что сегодня праздник и хорошая погода", "rus"),
    ("இன்று காலை நான் சந்தைக்குச் சென்று காய்கறிகள் வாங்கினேன்", "tam"),
    ("Wszyscy ludzie idą dzisiaj na targ, ponieważ jest piękna pogoda", "pol")])
def test_recognises(text, code):
    assert recognise(text)["languages"][0]["code"] == code


def test_recognition_admits_doubt():
    for text in ("", "123 !!", "hi", "asdf qwer zxcv poiu lkjh mnbv", "Rohan bol raha hai ki vendor file missing hai", "Las niñas fueron al mercado con su madre ayer por la tarde"):
        r = recognise(text)
        assert not r["sure"] and r["why"]
    assert not recognise("मुझे कल दिल्ली जाना है please send the final report today")["sure"]
    assert scripts("今日はいい天気")[0]["script"] == "Jpan" and scripts("ab गव")[0]["percent"] == 50


def test_new_kinds_of_word_rule():
    kinds = {t.get("how", "ending") for c in ("zul", "tgl", "heb", "ara") for t in learned.load(c)["tags"].values()}
    assert "start" in kinds and "inside" in kinds
    assert learned.predict({"a": ["", [[3, "a", "u"]]]}, "bata", "inside")[0] == "buta"
    assert learned.predict({"um": ["ni", "um", "aba"]}, "umfana", "start")[0] == "abafanani"
    assert learned.predict({"a": ["", [[3, "x", "u"]]]}, "bata", "inside") == (None, None)


def test_results_page_is_current_and_shows_failures():
    import build_benchmark
    page = (ROOT / "docs/benchmark.html").read_text(encoding="utf-8")
    assert page == build_benchmark.build(), "Run: python tools/build_benchmark.py"
    assert "Got worse" in page and "Azerbaijani" in page and "Not run yet" in page


@pytest.mark.parametrize("name", ["check_translation.py", "compare_prices.py"])
def test_examples_run(name):
    r = subprocess.run([sys.executable, str(ROOT / "examples" / name)], capture_output=True, text=True, encoding="utf-8", env={"PYTHONUTF8": "1", "PATH": ""})
    assert r.returncode == 0 and r.stdout, r.stderr


def test_links_inside_the_project_work():
    broken = []
    for page in [*ROOT.glob("*.md"), *ROOT.glob("*/*.md"), *ROOT.glob("docs/*.txt")]:
        for target in re.findall(r"\]\((?!https?:|#|mailto:)([^)#\s]+)", page.read_text(encoding="utf-8")):
            if not (page.parent / target).exists():
                broken.append(f"{page.name}: {target}")
    assert not broken


def test_connector_tools():
    pytest.importorskip("mcp")
    from langrules import server as s
    assert s.recognise_text("मुझे कल दिल्ली जाना है और वहाँ अपने दोस्त से मिलना है")["tested"]["hin"]["first_guess_right"] > 80
    assert s.check_translation("Pay 12", "Zahlen Sie 21", "eng", "deu")["needs_review"]
    c = {"field": "a", "definition": "b", "version": "1"}
    assert s.compare_meanings(json.dumps(c), json.dumps(c))["result"] == "unknown" and "error" in s.compare_meanings("{", "{}")
    assert s.check_syntax("x = (", "python")["syntax"] == "errors found"
    assert s.check_request("[]")["well_formed"] is False and "error" in s.check_request("{")
    assert s.signal_lookup("whale")["entries"] and s.signal_lookup("")["entries"] == []
    tools = asyncio.run(s.app.list_tools())
    assert all(t.annotations.read_only_hint for t in tools)


def test_strong_rules():
    langs = [x for x in learned.languages().values() if x["strong_right"] is not None]
    right = sum(x["strong_right"] * x["strong_tested"] for x in langs) / sum(x["strong_tested"] for x in langs)
    assert len(langs) > 75 and right > 99
    for code in ("tur", "zul", "ara", "heb"):
        for t in learned.load(code)["tags"].values():
            assert set(t["strong"]) <= set(t["rules"])
    ok = learned.form("tur", "kalem", "N;ACC;PL", "kalemleri")
    assert ok["verdict"] == "agrees" and isinstance(ok["strong_rule"], bool)
