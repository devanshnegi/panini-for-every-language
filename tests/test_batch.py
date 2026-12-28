"""Tests for langrules.batch: the spreadsheet checker."""
import csv
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from langrules.batch import guard, main, run


def write_csv(path, rows, fieldnames):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_guard_prefixes_formula_starts():
    assert guard("=1+1") == "'=1+1"
    assert guard("+5") == "'+5"
    assert guard("-3") == "'-3"
    assert guard("@cmd") == "'@cmd"
    assert guard("hello") == "hello"
    assert guard("") == ""


def test_basic_round_trip_keeps_other_columns_and_order(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [
        {"id": "1", "source": "It costs 20 dollars.", "translated": "It costs 30 dollars.", "note": "keep me"},
        {"id": "2", "source": "Do not send it.", "translated": "Send it.", "note": ""},
    ], ["id", "source", "translated", "note"])
    rc = main([str(inp), str(out), "--from", "eng", "--to", "eng"])
    assert rc == 0
    rows = read_csv(out)
    assert [r["id"] for r in rows] == ["1", "2"]
    assert rows[0]["note"] == "keep me"
    assert rows[1]["note"] == ""
    for col in ("needs_review", "parts_to_review", "reasons", "could_not_judge"):
        assert col in rows[0]


def test_numbers_differ_needs_review(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [
        {"source": "It costs 20 dollars.", "translated": "It costs 30 dollars."},
    ], ["source", "translated"])
    main([str(inp), str(out), "--from", "eng", "--to", "eng"])
    rows = read_csv(out)
    assert rows[0]["needs_review"] == "yes"
    assert "numbers" in rows[0]["parts_to_review"]


def test_negation_dropped_needs_review(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [
        {"source": "Do not send it.", "translated": "Send it."},
    ], ["source", "translated"])
    main([str(inp), str(out), "--from", "eng", "--to", "eng"])
    rows = read_csv(out)
    assert rows[0]["needs_review"] == "yes"
    assert "negation" in rows[0]["parts_to_review"]


def test_empty_cell_reason(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [
        {"source": "", "translated": "anything"},
        {"source": "anything", "translated": ""},
        {"source": "", "translated": ""},
    ], ["source", "translated"])
    rc = main([str(inp), str(out), "--from", "eng", "--to", "eng"])
    assert rc == 0
    rows = read_csv(out)
    for r in rows:
        assert r["needs_review"] == "yes"
        assert r["reasons"] == "Empty cell"


def test_output_is_utf8_with_bom(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [{"source": "a", "translated": "a"}], ["source", "translated"])
    main([str(inp), str(out), "--from", "eng", "--to", "eng"])
    assert out.read_bytes().startswith(b"\xef\xbb\xbf")


def test_commas_quotes_and_newlines_inside_cells(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [
        {"source": 'He said, "hello"\nand left.', "translated": 'He said, "hi"\nand left.'},
    ], ["source", "translated"])
    main([str(inp), str(out), "--from", "eng", "--to", "eng"])
    rows = read_csv(out)
    assert '"' in rows[0]["source"]
    assert "\n" in rows[0]["source"]


def test_hindi_text(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [
        {"source": "यह 20 रुपये का है।", "translated": "यह 30 रुपये का है।"},
    ], ["source", "translated"])
    rc = main([str(inp), str(out), "--from", "hin", "--to", "hin"])
    assert rc == 0
    rows = read_csv(out)
    assert rows[0]["needs_review"] == "yes"


def test_file_that_is_not_utf8(tmp_path, capsys):
    inp = tmp_path / "in.csv"
    inp.write_bytes("source,translated\ncafé,café\n".encode("cp1252"))
    assert run([str(inp), str(tmp_path / "out.csv")]) == 2
    assert "CSV UTF-8" in capsys.readouterr().err


def test_existing_result_columns_are_not_replaced(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [{"source": "a", "translated": "a", "reasons": "mine"}], ["source", "translated", "reasons"])
    assert main([str(inp), str(out)]) == 2
    assert not out.exists()


def test_missing_file(tmp_path, capsys):
    inp = tmp_path / "nope.csv"
    out = tmp_path / "out.csv"
    rc = main([str(inp), str(out)])
    assert rc != 0
    assert "not found" in capsys.readouterr().err.lower()


def test_missing_columns(tmp_path, capsys):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [{"a": "1", "b": "2"}], ["a", "b"])
    rc = main([str(inp), str(out)])
    assert rc != 0
    err = capsys.readouterr().err
    assert "missing" in err.lower()
    assert not out.exists()


def test_same_input_and_output(tmp_path, capsys):
    inp = tmp_path / "in.csv"
    write_csv(inp, [{"source": "a", "translated": "a"}], ["source", "translated"])
    rc = main([str(inp), str(inp)])
    assert rc != 0
    assert "different" in capsys.readouterr().err.lower()


def test_input_is_never_overwritten(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [{"source": "a", "translated": "a"}], ["source", "translated"])
    original = inp.read_bytes()
    main([str(inp), str(out)])
    assert inp.read_bytes() == original


def test_summary_printed(tmp_path, capsys):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [
        {"source": "It costs 20 dollars.", "translated": "It costs 30 dollars."},
        {"source": "Same text.", "translated": "Same text."},
    ], ["source", "translated"])
    main([str(inp), str(out), "--from", "eng", "--to", "eng"])
    printed = capsys.readouterr().out
    assert "rows: 2" in printed
    assert "rows to review: 1" in printed
    assert "numbers" in printed


def test_help_text_says_clean_result_is_not_proof(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    out = capsys.readouterr().out
    assert "does not prove" in out.lower()


def test_could_not_judge_when_no_language_codes(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [{"source": "hello", "translated": "hello"}], ["source", "translated"])
    main([str(inp), str(out)])
    rows = read_csv(out)
    assert "negation" in rows[0]["could_not_judge"]
    assert rows[0]["needs_review"] == "no"


def test_runs_as_module(tmp_path):
    inp, out = tmp_path / "in.csv", tmp_path / "out.csv"
    write_csv(inp, [{"source": "a", "translated": "a"}], ["source", "translated"])
    result = subprocess.run(
        [sys.executable, "-m", "langrules.batch", str(inp), str(out)],
        capture_output=True, text=True, cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
