import csv
import json
import os

import pytest

from benchmark.speech_score import align_counts, main, normalize_text


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["audio", "script", "language"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def make_fake(mapping):
    def fake(audio_path, language=None, model="small"):
        key = os.path.basename(audio_path)
        value = mapping[key]
        if isinstance(value, Exception):
            raise value
        return value
    return fake


def test_hand_calculated_wer_and_cer(tmp_path):
    csv_path = tmp_path / "recordings.csv"
    out_path = tmp_path / "results.json"
    write_csv(csv_path, [
        {"audio": "a.wav", "script": "hello world", "language": "en"},
    ])
    fake = make_fake({"a.wav": "hello word"})

    assert main([str(csv_path), str(out_path), "--model", "small"], transcriber=fake) == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    en = data["results"]["languages"]["en"]

    assert en["recordings"] == 1
    assert en["words"] == 2
    assert en["substitutions"] == 1
    assert en["insertions"] == 0
    assert en["deletions"] == 0
    assert en["wer"] == pytest.approx(0.5)
    assert en["cer"] == pytest.approx(1 / 11)
    assert en["status"] == "too few to judge"
    assert data["note"] == "Measured on the recordings supplied. Not proof for all speakers."


def test_totals_are_not_average_of_percentages(tmp_path):
    csv_path = tmp_path / "recordings.csv"
    out_path = tmp_path / "results.json"
    write_csv(csv_path, [
        {"audio": "a.wav", "script": "a b", "language": "en"},
        {"audio": "b.wav", "script": "a b c d", "language": "en"},
    ])
    fake = make_fake({
        "a.wav": "a x",
        "b.wav": "a b c d",
    })

    assert main([str(csv_path), str(out_path)], transcriber=fake) == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    en = data["results"]["languages"]["en"]

    assert en["recordings"] == 2
    assert en["words"] == 6
    assert en["substitutions"] == 1
    assert en["wer"] == pytest.approx(1 / 6)


def test_hindi_vowel_signs_are_preserved():
    assert normalize_text("हिंदी!") == "हिंदी"
    assert normalize_text("किताब") == "किताब"
    assert "\u093f" in normalize_text("किताब")
    assert align_counts(list("किताब"), list("कताब")) == (0, 0, 1)


def test_empty_transcript_is_counted(tmp_path):
    csv_path = tmp_path / "recordings.csv"
    out_path = tmp_path / "results.json"
    write_csv(csv_path, [
        {"audio": "a.wav", "script": "hello world", "language": "en"},
    ])
    fake = make_fake({"a.wav": ""})

    assert main([str(csv_path), str(out_path)], transcriber=fake) == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    en = data["results"]["languages"]["en"]

    assert en["words"] == 2
    assert en["deletions"] == 2
    assert en["wer"] == pytest.approx(1.0)
    assert en["cer"] == pytest.approx(1.0)


def test_failed_file_does_not_stop_the_rest(tmp_path):
    csv_path = tmp_path / "recordings.csv"
    out_path = tmp_path / "results.json"
    write_csv(csv_path, [
        {"audio": "good.wav", "script": "hello", "language": "en"},
        {"audio": "bad.wav", "script": "bye", "language": "en"},
    ])
    fake = make_fake({
        "good.wav": "hello",
        "bad.wav": RuntimeError("missing audio"),
    })

    assert main([str(csv_path), str(out_path)], transcriber=fake) == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    en = data["results"]["languages"]["en"]

    assert en["recordings"] == 1
    assert en["words"] == 1
    assert data["failed_files"] == [
        {"audio": "bad.wav", "language": "en", "error": "missing audio"}
    ]


def test_languages_without_spaces_use_characters_only(tmp_path):
    csv_path, out_path = tmp_path / "recordings.csv", tmp_path / "results.json"
    write_csv(csv_path, [{"audio": "z.wav", "script": "我喜欢书" * 100, "language": "zh"},
                         {"audio": "e.wav", "script": "hello world", "language": "en"},
                         {"audio": "n.wav", "script": "", "language": "en"}])
    csv_path.write_bytes(b"\xef\xbb\xbf" + csv_path.read_bytes())  # as saved by Excel
    assert main([str(csv_path), str(out_path)], transcriber=make_fake({"z.wav": "我喜欢书" * 100, "e.wav": "hello word"})) == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["results"]["languages"]["zh"]["wer"] is None
    assert data["results"]["languages"]["zh"]["status"] == "measured"
    assert data["results"]["overall"]["words"] == 2
    assert [f["audio"] for f in data["failed_files"]] == ["n.wav"]


def test_missing_list_gives_a_message(tmp_path):
    assert main([str(tmp_path / "no.csv"), str(tmp_path / "out.json")]) == 2


def test_empty_recordings_list_is_refused(tmp_path):
    csv_path = tmp_path / "recordings.csv"
    out_path = tmp_path / "results.json"
    write_csv(csv_path, [])

    assert main([str(csv_path), str(out_path)], transcriber=lambda *a, **k: "") == 2
    assert not out_path.exists()
