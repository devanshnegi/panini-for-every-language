import argparse
import csv
import datetime
import json
import os
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langrules.listen import transcribe

NOTE = "Measured on the recordings supplied. Not proof for all speakers."
CER_ONLY_LANGS = {"zh", "yue", "ja", "th", "zho", "cmn", "jpn", "tha"}  # written without spaces between words


def normalize_text(text):
    if text is None:
        return ""
    text = unicodedata.normalize("NFC", str(text))
    text = text.lower()
    out = []
    for ch in text:
        if unicodedata.category(ch).startswith("P"):
            continue
        out.append(ch)
    return " ".join("".join(out).split())


def is_cer_only(language):
    lang = (language or "").lower().replace("_", "-").split("-")[0]
    return lang in CER_ONLY_LANGS


def align_counts(ref, hyp):
    n = len(ref)
    m = len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j

    for i in range(1, n + 1):
        ri = ref[i - 1]
        row = dp[i]
        prev = dp[i - 1]
        for j in range(1, m + 1):
            if ri == hyp[j - 1]:
                row[j] = prev[j - 1]
            else:
                row[j] = min(prev[j - 1] + 1, prev[j] + 1, row[j - 1] + 1)

    subs = 0
    ins = 0
    dels = 0
    i = n
    j = m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and ref[i - 1] == hyp[j - 1] and dp[i][j] == dp[i - 1][j - 1]:
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            subs += 1
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            dels += 1
            i -= 1
        elif j > 0 and dp[i][j] == dp[i][j - 1] + 1:
            ins += 1
            j -= 1
        else:
            if i > 0:
                i -= 1
            elif j > 0:
                j -= 1
    return subs, ins, dels


def _new_acc(cer_only=False):
    return {
        "recordings": 0,
        "words": 0,
        "word_subs": 0,
        "word_ins": 0,
        "word_dels": 0,
        "chars": 0,
        "char_subs": 0,
        "char_ins": 0,
        "char_dels": 0,
        "cer_only": cer_only,
    }


def _add(acc, ref_text, hyp_text, cer_only=False):
    ref_norm = normalize_text(ref_text)
    hyp_norm = normalize_text(hyp_text)
    ref_words = ref_norm.split()
    hyp_words = hyp_norm.split()

    ws, wi, wd = align_counts(ref_words, hyp_words)
    cs, ci, cd = align_counts(list(ref_norm), list(hyp_norm))

    acc["recordings"] += 1
    if not cer_only:
        acc["words"] += len(ref_words)
        acc["word_subs"] += ws
        acc["word_ins"] += wi
        acc["word_dels"] += wd
    acc["chars"] += len(ref_norm)
    acc["char_subs"] += cs
    acc["char_ins"] += ci
    acc["char_dels"] += cd


def _rate(errors, total):
    if total <= 0:
        return None if errors else 0.0
    return errors / total


def _result(acc):
    word_errors = acc["word_subs"] + acc["word_ins"] + acc["word_dels"]
    char_errors = acc["char_subs"] + acc["char_ins"] + acc["char_dels"]
    cer_only = acc["cer_only"]
    status = "too few to judge" if (acc["chars"] < 300 if cer_only else acc["words"] < 100) else "measured"
    out = {
        "recordings": acc["recordings"],
        "words": acc["words"],
        "substitutions": acc["word_subs"],
        "insertions": acc["word_ins"],
        "deletions": acc["word_dels"],
        "wer": None if not acc["words"] else _rate(word_errors, acc["words"]),
        "cer": _rate(char_errors, acc["chars"]),
        "character_substitutions": acc["char_subs"],
        "character_insertions": acc["char_ins"],
        "character_deletions": acc["char_dels"],
        "status": status,
    }
    if cer_only:
        out["wer_note"] = "not reported for this language"
    return out


def _read_rows(csv_path):
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames
    if not rows:
        return []
    required = {"audio", "script", "language"}
    if fieldnames is None or not required.issubset(set(fieldnames)):
        raise ValueError("CSV must contain columns: audio, script, language")
    return rows


def evaluate(csv_path, model="small", transcriber=None):
    rows = _read_rows(csv_path)
    if not rows:
        raise ValueError("refusing empty recordings list")

    base = os.path.dirname(os.path.abspath(csv_path))
    languages = {}
    overall = _new_acc(False)
    failed = []

    for row in rows:
        audio = (row.get("audio") or "").strip()
        language = (row.get("language") or "").strip()
        ref_text = row.get("script") or ""

        if not audio or not language or not normalize_text(ref_text):
            failed.append({
                "audio": audio,
                "language": language,
                "error": "missing audio, language or script",
            })
            continue

        audio_path = audio
        if not os.path.isabs(audio_path):
            audio_path = os.path.normpath(os.path.join(base, audio_path))

        try:
            raw = transcribe(
                audio_path,
                language=language,
                model=model,
                transcriber=transcriber,
            )
            if isinstance(raw, str):
                hyp_text = raw
            elif isinstance(raw, dict):
                hyp_text = raw.get("text", "")
            else:
                raise TypeError("transcriber returned unsupported type")
            if hyp_text is None:
                hyp_text = ""
        except Exception as exc:
            failed.append({
                "audio": audio,
                "language": language,
                "error": str(exc),
            })
            continue

        cer_only = is_cer_only(language)
        if language not in languages:
            languages[language] = _new_acc(cer_only)
        _add(languages[language], ref_text, hyp_text, cer_only)
        _add(overall, ref_text, hyp_text, cer_only)

    results = {
        "overall": _result(overall) if overall["recordings"] > 0 else {},
        "languages": {lang: _result(acc) for lang, acc in languages.items()},
    }

    return {
        "date": datetime.date.today().isoformat(),
        "model": model,
        "results": results,
        "failed_files": failed,
        "note": NOTE,
    }


def main(argv=None, transcriber=None):
    parser = argparse.ArgumentParser(description="Score speech transcripts.")
    parser.add_argument("csv_path")
    parser.add_argument("results_path")
    parser.add_argument("--model", default="small")
    args = parser.parse_args(argv)

    try:
        payload = evaluate(args.csv_path, model=args.model, transcriber=transcriber)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    with open(args.results_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
