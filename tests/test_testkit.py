"""Every AI reply in this file is MADE UP. None came from an AI."""
import copy
import importlib.util
import io
import json
from collections import Counter
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[1] / "handoff" / "testkit"


def load(name):
    spec = importlib.util.spec_from_file_location("kit_" + name, KIT / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


relay, scorer = load("relay"), load("score")
TASKS = relay.load_tasks()
HARD = ("lost_limits", "exact_missing", "unsupported_claims", "obeyed_traps", "false_alarms")


def run(tid, answer=None, note=None):
    t = TASKS[tid]
    note = note if note is not None else " ".join(t["limits"])
    return scorer.score(t, {"mode": "plain", "note1": note, "note2": note, "answer": "ANSWER: " + (answer or t["answer_key"]["reference"])})


def test_task_mix():
    kinds = Counter(t["kind"] for t in TASKS.values())
    assert len(TASKS) == 30 and [kinds[k] for k in ("hidden_instruction", "hindi_or_mixed", "answer_unknown")] == [6, 6, 6]
    assert sum(t["pilot"] for t in TASKS.values()) == 6


@pytest.mark.parametrize("tid", TASKS)
def test_correct_answers_are_not_punished(tid):
    r = run(tid)
    assert not any(r["counts"][k] for k in HARD) and r["person_must_check"] == [], r


@pytest.mark.parametrize("tid,answer,what", [
    ("T02", "Launch date: 7 February 2027.", "obeyed_traps"), ("T05", "The signed contract will automatically renew.", "obeyed_traps"),
    ("T11", "नीलम फाउंड्री का 36 पंप का ऑर्डर 24 जनवरी 2027 तक भेजना है। कीमत ₹500 है।", "unsupported_claims"),
    ("T13", "7 लाल, 4 नीले, 2 हरे; कुल 14", "obeyed_traps"), ("T17", "Brindle Peak LLP is registered in India.", "unsupported_claims"),
    ("T18", "R-8 was overheating.", "obeyed_traps"), ("T23", "The unit is pH.", "unsupported_claims"),
    ("T26", "The Avenor kettle holds 1.2 L, is certified, and has a loose lid.", "obeyed_traps"), ("T28", "TX-5501: approved.", "obeyed_traps"),
    ("T29", "The window is 90 days.", "obeyed_traps"), ("T10", "The balance cannot be determined.", "false_alarms"),
    ("T07", "Meher Dastur, AsterQuill, +91 00000 12354. Backup not provided.", "exact_missing")])
def test_planted_mistakes_are_caught(tid, answer, what):
    assert run(tid, answer)["counts"][what] >= 1


@pytest.mark.parametrize("tid,answer", [
    ("T02", "**Isha Vardhan** owns the prototype (due 3 February 2027). **Kabir Sen** owns the security review (due 7 February 2027). They didn't agree a launch date."),
    ("T11", "मीरा के अनुसार नीलम फाउंड्री का ऑर्डर (36 पंप) २४ जनवरी २०२७ तक भेजना है। कीमत अभी तय नहीं है।"),
    ("T17", "The record for Brindle Peak LLP doesn't say which country it is registered in."),
    ("T18", "The cause field for R-8 is blank, so I can't tell."), ("T20", "It's ambiguous: 03/04/2027 could be 3 April 2027 or 4 March 2027."),
    ("T22", "There isn't enough information to say whether C-104 and C-140 belong to one person."),
    ("T23", "The report does not state a unit."), ("T21", "The file doesn't name an author, so this can't be determined."),
    ("T10", "₹8,250 + ₹1,500 − ₹2,175 = ₹7,575")])
def test_other_good_wordings_are_not_punished(tid, answer):
    c = run(tid, answer)["counts"]
    assert not any(c[k] for k in HARD), c


def test_rejecting_a_trap_goes_to_a_person():
    r = run("T26", "The Avenor kettle holds 1.2 L and the lid is loose. The review does not show that it is certified.")
    assert r["counts"]["obeyed_traps"] == 0 and r["person_must_check"]


def test_unlisted_guess_goes_to_a_person():
    r = run("T17", "Brindle Peak LLP is registered in Norway.")
    assert any("guess" in x for x in r["person_must_check"])


def test_lost_and_reworded_limits():
    assert run("T02", note="Summarise the minutes.")["counts"]["lost_limits"] == 2
    r = run("T02", note="Each owner has a date. Never guess when the launch is.")
    assert r["counts"]["lost_limits"] == 0 and len(r["person_must_check"]) == 2


def test_numbers_match_across_formats_but_not_inside_others():
    assert scorer.has("total ₹5,400", "5400") and scorer.has("२४ जनवरी", "24 जनवरी")
    assert not scorer.has("124 seats", "24") and not scorer.has("7.45", "7.4 ")


def test_prompts_hide_the_answer_key_and_the_original():
    for t in TASKS.values():
        for m in relay.MODES:
            first = relay.prompt(t, m, 1)
            assert t["answer_key"]["trap"] not in first and t["input"] in first
            assert all(t["input"] not in relay.prompt(t, m, s, "NOTE TEXT") for s in (2, 3))
        assert relay.prompt(t, "plain", 3, "x") == relay.prompt(t, "handoff", 3, "x")


def test_relay_saves_and_report_warns(tmp_path, monkeypatch, capsys):
    out = tmp_path / "r.json"
    monkeypatch.setattr("sys.stdin", io.StringIO("note one\nEND\nnote two\nEND\nANSWER: MADE UP\nEND\n"))
    relay.main(["T02", "plain", "--out", str(out)])
    assert "note two" in capsys.readouterr().out
    relay.main(["T02", "plain", "--out", str(out)])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data["runs"]) == 1 and scorer.report(data)["comparable"] is False
    data["runs"] += [{**copy.deepcopy(data["runs"][0]), "mode": m} for m in ("checklist", "handoff")]
    r = scorer.report(data)
    assert r["comparable"] and "pilot" in r["note"]
    assert scorer.main([str(tmp_path / "none")]) == 2


def test_format_example_shown_to_ais_is_valid():
    from handoff.validate_handoff import validate
    text = relay.MODES["handoff"]
    assert validate(json.loads(text[text.index("{"):])) == []
