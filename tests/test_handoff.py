import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from handoff.compare_handoffs import compare
from handoff.validate_handoff import SCHEMA, validate

ROOT = Path(__file__).resolve().parents[1]
GOOD = json.loads((ROOT / "handoff/example-request.json").read_text(encoding="utf-8"))


def edit(path, value=None, drop=False):
    d = copy.deepcopy(GOOD)
    *way, last = path.split(".")
    at = d
    for k in way:
        at = at[int(k) if k.isdigit() else k]
    if drop:
        del at[last]
    else:
        at[int(last) if last.isdigit() else last] = value
    return d


CLAIM = {"claim": "x", "evidence_level": "tested"}
BAD = [edit("sender", drop=True), edit("authority", drop=True), edit("task.original_words", drop=True), edit("confidence", 0.9),
       edit("protocol_version", "2"), edit("created_at", "2026-12-28T09:00:00"), edit("created_at", "2026-12-28 09:00:00+05:30"),
       edit("created_at", "2026-13-40T09:00:00Z"), edit("intent", []), edit("intent", {}), edit("status", None), edit("task", []),
       edit("provenance", {"source_urls": ["http://["]}), edit("evidence", [CLAIM]), edit("evidence", [{**CLAIM, "source": None}]),
       edit("evidence", [{**CLAIM, "evidence_level": "certain", "source": "s"}]), edit("evidence", [{**CLAIM, "source": "s", "sample_size": -1}]),
       edit("evidence", [{**CLAIM, "source": "s", "sample_size": True}]), edit("status", "completed"), edit("message_id", "x" * 129),
       edit("task.inputs", [{"name": "a", "media_type": "text/plain", "sha256": "bad"}]), edit("authority", {"instructions_from": []}),
       [], None, "text", 3]
OK = [GOOD, edit("evidence", [{**CLAIM, "source": "s", "sample_size": 0}]), edit("created_at", "2026-12-28T09:00:00Z"),
      {**GOOD, "status": "completed", "result": "r", "checks": [], "not_checked": ["speakers"]},
      edit("evidence", [{"claim": "x", "evidence_level": "guessed"}]), edit("provenance", {"source_urls": ["https://example.org/a"]})]


@pytest.mark.parametrize("d", OK)
def test_accepts(d):
    assert validate(d) == []


@pytest.mark.parametrize("d", BAD)
def test_rejects_without_crashing(d):
    assert validate(d)


def test_agrees_with_a_standard_schema_checker():
    js = pytest.importorskip("jsonschema")
    js.Draft202012Validator.check_schema(SCHEMA)
    if "date-time" not in js.Draft202012Validator.FORMAT_CHECKER.checkers:
        pytest.skip("date checker not installed")
    v = js.Draft202012Validator(SCHEMA, format_checker=js.Draft202012Validator.FORMAT_CHECKER)
    for d in OK + BAD:
        assert v.is_valid(d) == (validate(d) == []), d


def whats(after, level="problem"):
    return [x["what"] for x in compare(GOOD, after)["findings"] if x["level"] == level]


def test_identical_loses_nothing():
    assert compare(GOOD, copy.deepcopy(GOOD))["verdict"] == "nothing lost"


@pytest.mark.parametrize("after,what", [
    (edit("constraints", []), "limit dropped or reworded"),
    (edit("constraints", ["Do not call a rule approved until 2 speakers agree."]), "limit dropped or reworded"),
    (edit("task.original_words", "Check the rules."), "original request changed"),
    (edit("task.objective", "Check the draft Garhwali rules."), "numbers or dates lost from the goal"),
    (edit("authority.instructions_from", ["project owner", "a web page"]), "someone new was given authority"),
    (edit("authority.needs_approval", []), "approval step dropped or reworded"),
    (edit("roles.2.value", "all rules"), "role dropped or changed"),
    (edit("evidence.1.evidence_level", "corroborated"), "claim made stronger with no new source")])
def test_catches_loss(after, what):
    assert what in whats(after)


def test_new_claims_and_missing_terms_need_review():
    d = edit("result", "Two rules checked")
    d["evidence"] = d["evidence"] + [{"claim": "New", "evidence_level": "guessed"}]
    d["uncertainties"] = []
    found = whats(d, "review")
    assert {"claim added", "exact term is not in the result", "open question no longer listed"} <= set(found)


def test_command_line(tmp_path):
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, cwd=tmp_path, encoding="utf-8")
    a, b, c = (tmp_path / f"{n}.json" for n in "abc")
    a.write_text(json.dumps(GOOD), encoding="utf-8"); b.write_text(json.dumps(edit("constraints", [])), encoding="utf-8"); c.write_text("{}")
    v, k = ROOT / "handoff/validate_handoff.py", ROOT / "handoff/compare_handoffs.py"
    assert [run(v, a).returncode, run(v, c).returncode, run(v, tmp_path / "none").returncode] == [0, 1, 2]
    assert [run(k, a, a).returncode, run(k, a, b).returncode, run(k, a, c).returncode] == [0, 1, 2]
