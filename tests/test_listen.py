import sys

import pytest

from langrules import listen


def fake_transcriber(text, language="eng"):
    def _transcriber(audio_path, language=None, model="small"):
        return {"text": text, "language": language or "eng"}
    return _transcriber


def test_same_text_has_no_warning():
    result = listen.listen(
        "audio.wav",
        "The budget is 5 lakh.",
        "eng",
        transcriber=fake_transcriber("The budget is 5 lakh.", "eng"),
    )
    assert result["label"] == "Not tested"
    assert result["check"]["needs_review"] is False


def test_changed_number_is_flagged():
    result = listen.listen(
        "audio.wav",
        "It costs 20 dollars.",
        "eng",
        transcriber=fake_transcriber("It costs 30 dollars.", "eng"),
    )
    assert result["check"]["needs_review"] is True


def test_missing_not_is_flagged():
    result = listen.listen(
        "audio.wav",
        "Do not send it.",
        "eng",
        transcriber=fake_transcriber("Send it.", "eng"),
    )
    assert result["check"]["needs_review"] is True


def test_missing_faster_whisper_gives_clear_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    with pytest.raises(RuntimeError, match=r'pip install "\.\[speech\]"'):
        listen.listen("audio.wav", "Hello", "en")


@pytest.mark.parametrize("code", ["en", "eng"])
def test_short_and_long_codes_both_reach_the_checks(code):
    result = listen.listen("audio.wav", "Do not send it.", code, transcriber=fake_transcriber("Send it.", code))
    assert result["language"] == "en"
    assert any(row["part"] == "negation" and row["result"] == "review" for row in result["check"]["checks"])


def test_every_whisper_language_has_a_long_code():
    assert set(listen.LONG_CODES) == listen.WHISPER_LANGUAGES


def test_command_line_without_whisper(monkeypatch, tmp_path, capsys):
    from langrules import cli
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    script = tmp_path / "script.txt"
    script.write_text("Hello", encoding="utf-8")
    assert cli.main(["listen", "audio.wav", str(script)]) == 1
    assert "[speech]" in capsys.readouterr().err


def test_unknown_language_is_not_supported():
    result = listen.listen(
        "audio.wav",
        "Hello",
        "zzz",
        transcriber=fake_transcriber("Hello", "zzz"),
    )
    assert result["label"] == "Not supported"
