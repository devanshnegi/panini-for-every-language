"""Typing in English letters, money and size checks, rule evidence, agreement and first contact."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
from langrules import agreement, checks, learned, translit  # noqa: E402


def part(a, b, name):
    return {r["part"]: r["result"] for r in checks.check(a, b)["checks"]}.get(name)


@pytest.mark.parametrize("a, b, result", [
    ("Budget is 5 lakh", "बजट 5,00,000 है", "ok"), ("Budget is 5 lakh", "Budget is 5 million", "review"), ("5 crore views", "50 million views", "ok"),
    ("3 billion people", "3 Milliarden Menschen", "ok"), ("In 5 months", "5 महीने में", "ok"), ("5 million", "5 constructor", "review")])
def test_size_words(a, b, result):
    assert part(a, b, "numbers") == result


@pytest.mark.parametrize("a, b, result", [
    ("It costs $20", "यह ₹20 का है", "review"), ("Rs. 200 only", "केवल 200 रुपये", "ok"), ("Pay $3 billion", "Zahlen Sie 3 Milliarden Dollar", "ok"),
    ("5 km away", "5 किमी दूर", "ok"), ("5 km away", "5 miles away", "review"), ("20 euros", "20 yuroi", "cannot judge"), ("Room 20", "कमरा 20", None)])
def test_money_and_units(a, b, result):
    assert part(a, b, "money and units") == result


@pytest.mark.parametrize("a, b, name, result", [
    ("12,34,567 people", "1,234,567 people", "numbers", "ok"), ("₹1,00,000", "₹1,000,000", "numbers", "review"), ("१२,३४५ लोग", "12,345 people", "numbers", "ok"),
    ("Rate is 7.5", "Der Satz ist 7,5", "numbers", "ok"), ("Rate is 7.5", "Rate is 75", "numbers", "review"), ("Rate is 1.200", "Rate is 1200", "numbers", "ok"),
    ("Up 12%", "12 प्रतिशत बढ़ा", "money and units", "ok"), ("Up 12%", "12 प्रतिशत बढ़ा", "numbers", "ok"), ("Up 12%", "Up 12 kg", "money and units", "review"),
    ("₹2.5 crore", "₹25 million", "numbers", "ok"), ("₹2.5 crore", "₹2.5 lakh", "numbers", "review"),
    ("On 2026-12-28", "28.12.2026 को", "dates", "ok"), ("On 2026-12-28", "29.12.2026 को", "dates", "review"), ("On 2026-12-05", "05/12/2026", "dates", "review"),
    ("from £15,001-£19,999", "15.001-19.999 punda", "dates", None), ("In August", "8月に", "numbers", "ok"), ("the thirteenth century", "Im 13. Jahrhundert", "numbers", "ok")])
def test_number_formats(a, b, name, result):
    assert part(a, b, name) == result


@pytest.mark.parametrize("a, b, code, result", [
    ("More than 5 people", "5 से अधिक लोग", "hin", "ok"), ("More than 5 people", "5 से कम लोग", "hin", "review"), ("At least 5 people", "कम से कम 5 लोग", "hin", "ok"),
    ("Pay before Monday", "Zahlen Sie nach Montag", "deu", "review"), ("Sales increased", "Les ventes ont diminué", "fra", "review"), ("Five people", "Cinco personas", "spa", None)])
def test_opposites(a, b, code, result):
    assert {r["part"]: r["result"] for r in checks.check(a, b, "eng", code)["checks"]}.get("opposites") == result


def test_other_ways_to_say_no():
    say = lambda a, b: {r["part"]: r["result"] for r in checks.check(a, b, "eng", "deu")["checks"]}["negation"]
    assert say("He never came", "Er kam nicht") == "cannot judge" and say("He came", "Er kam nicht") == "review" and say("He did not come", "Er kam nicht") == "ok"


def test_says_what_it_does_not_check():
    assert any("comparisons" in x for x in checks.check("a", "b")["not_checked"])


def test_typing():
    assert len(translit.languages()) == 12
    for code, info in translit.languages().items():
        assert info["sentences_tested"] == 1000 and info["sentence_words_right"] > info["before_words_right"], code
        got = translit.text(code, "ama 20, na!")
        assert got["text"].endswith("!") and " 20, " in got["text"] and len(got["words"]) == 2
    assert translit.text("hin", "kal meeting hai, mujhe office jana hai")["text"] == "कल मीटिंग है, मुझे ऑफिस जाना है"
    assert translit.text("hin", "")["text"] == "" and translit.text("hin", "20!")["words"] == []
    with pytest.raises(KeyError):
        translit.word("eng", "hello")


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_typing_is_the_same_in_the_browser():
    lines = ["kal meeting hai, mujhe office jana hai", "aap kaise hain? bahut accha", "xqz constructor 20 vanakkam eppadi irukkinga", "main ne kaha ki woh nahi aaya", "a"]
    js = """const fs=require('fs'),T=require('./docs/lib/translit.js'),o={};globalThis.TR=(c,m)=>{o[c]=JSON.parse(process.argv[1]).map(w=>T.text(m,w).filter(x=>x.typed))};
    for(const c of ['hin','tam','urd','sin'])eval(fs.readFileSync(`docs/data/translit/${c}.js`,'utf8'));console.log(JSON.stringify(o))"""
    out = json.loads(subprocess.run(["node", "-e", js, json.dumps(lines)], cwd=ROOT, capture_output=True, text=True, check=True, encoding="utf-8").stdout)
    for code, rows in out.items():
        for line, r in zip(lines, rows):
            assert r == [{k: w[k] for k in ("typed", "best", "others", "sure")} for w in translit.text(code, line)["words"]], (code, line)


def test_rule_evidence():
    e = learned.evidence("tur", "kitap", "N;ACC;PL")
    assert e["training_words_that_used_it"] >= e["of_which_agreed"] > 0
    assert e["reviewed_by_a_speaker"] is False and e["licence"].startswith("CC BY") and e["rule_id"].startswith("tur/N;ACC;PL/")
    for b in e["words_that_break_it"]:
        assert b["rule_gives"] != b["listed_form"]


def test_agreement():
    assert len(agreement.languages()) == 27
    row = lambda i, w, kind, f, head, link: "\t".join([str(i), w, w, kind, "_", f, str(head), link, "_", "_"])
    noun = row(2, "Haus", "NOUN", "Gender=Neut|Number=Sing", 0, "root")
    good = row(1, "das", "DET", "Gender=Neut|Number=Sing", 2, "det") + "\n" + noun
    assert agreement.check("deu", good)["result"] == "ok"
    bad = agreement.check("deu", good.replace("das\tdas\tDET\t_\tGender=Neut", "die\tdie\tDET\t_\tGender=Fem"))
    assert bad["result"] == "review" and bad["differences"][0]["should_match"] == "Gender"
    assert agreement.check("xxx", good)["result"] == "cannot judge"


def test_home_finds_the_data():
    from langrules.home import HOME
    assert (HOME / "docs" / "data" / "index.js").exists() and (HOME / "languages").exists() and (HOME / "method").exists()


def test_first_contact_learner_cannot_see_the_code():
    sys.path.insert(0, str(ROOT / "benchmark"))
    import contact_worlds as W
    rows, new, code = W.world("one symbol each", 3)
    assert set(rows[0]) == {"in_view", "signal"}
    learner = W.LEARNER.read_text(encoding="utf-8")
    assert "contact_worlds" not in learner.split('"""')[2]
    real = W.LEARNER
    for attack in ("open('/etc/hostname').read()", "import subprocess; subprocess.run(['ls'])", "import socket; socket.socket()", "import os; os.listdir('/')"):
        class Bad:
            read_text = staticmethod(lambda encoding, a=attack: a)
        W.LEARNER = Bad
        try:
            with pytest.raises(RuntimeError, match="blocked"):
                W.ask(rows, new)
        finally:
            W.LEARNER = real


def test_first_contact():
    sys.path.insert(0, str(ROOT / "benchmark"))
    import contact_worlds as W
    got = W.measure(3, 77)
    for kind, r in got.items():
        if r["should_find_meaning"]:
            assert r["worlds_with_a_claim"] == 3 and r["claims_right"] >= 0.9 * r["claimed"], kind
        else:
            assert r["worlds_with_a_claim"] <= 1, kind
    assert got["repeats to show how many"]["said_repeating_shows_how_many"] == 3
