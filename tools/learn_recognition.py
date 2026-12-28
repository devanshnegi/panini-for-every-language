"""Build script and language recognition data, and test it on sentences from other sources.

Usage: python tools/learn_recognition.py UDHR_PACKAGE_FOLDER TEST_FOLDER
Learns from the texts of the Universal Declaration of Human Rights (npm package 'udhr', MIT).
Tests on Universal Dependencies sentences, one CODE.conllu file per language. Needs fontTools and beautifulsoup4.
"""
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import fontTools.unicodedata.Scripts as S
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from langrules import recognise, registry  # noqa: E402

KEEP = 700
# The test sets use a few wider codes than the training texts.
GROUPS = {"ara": {"arb"}, "aze": {"azj"}, "est": {"ekk", "est"}, "fas": {"pes", "prs"}, "hbs": {"hrv", "srp", "bos", "cnr"}, "lav": {"lav", "lvs"},
          "sqi": {"als"}, "grn": {"gug"}, "nob": {"nob"}, "hau": {"hau"}}


def text_of(path):
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    return " ".join(p.get_text(" ") for p in soup.find_all(["p", "h1", "h2", "h3", "li"])), soup.html.get("data-iso6393")


def learn(folder):
    ranges, last = [], None
    for start, value in zip(S.RANGES, S.VALUES):
        if value != last:
            ranges.append([start, value])
        last = value
    (recognise.DATA / "scripts.json").parent.mkdir(parents=True, exist_ok=True)
    (recognise.DATA / "scripts.json").write_text(json.dumps(ranges, separators=(",", ":")) + "\n", encoding="utf-8")
    recognise.clear()
    texts = defaultdict(lambda: defaultdict(list))
    for path in sorted((Path(folder) / "declaration").glob("*.html")):
        text, iso = text_of(path)
        found = recognise.scripts(text)
        if iso and iso != "und" and found and len(text) > 1500:
            texts[found[0]["script"]][iso].append(text)
    index = {}
    for script, langs in texts.items():
        table = {}
        for iso, parts in langs.items():
            seen = Counter()
            for t in parts:
                seen.update(recognise.grams(t))
            totals = Counter()
            for g, n in seen.items():
                totals[len(g)] += n
            best = sorted(seen.items(), key=lambda x: (-x[1], x[0]))[:KEEP]
            table[iso] = {g: round(-10 * math.log(n / totals[len(g)])) for g, n in best}
        (recognise.DATA / f"{script}.json").write_text(json.dumps(table, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        index[script] = sorted(table)
    names = {}
    for iso in sorted({i for x in index.values() for i in x}):
        try:
            r = registry.get(iso)
            names[iso] = {"name": r["name"], "registry": r["id"]}
        except KeyError:
            names[iso] = {"name": iso, "registry": None}
    (recognise.DATA / "index.json").write_text(json.dumps({"scripts": index, "languages": names, "scores": {}}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    recognise.clear()


def test(folder):
    known = {i for x in recognise.index()["scripts"].values() for i in x}
    scores, untaught, wrong_sure = {}, [], Counter()
    for path in sorted(Path(folder).glob("*.conllu")):
        code = path.stem
        ok = GROUPS.get(code, {code})
        lines = [x.split("=", 1)[1].strip() for x in path.read_text(encoding="utf-8").splitlines() if x.startswith("# text =")]
        if recognise.scripts(" ".join(lines[:50]))[:1] and recognise.scripts(" ".join(lines[:50]))[0]["script"] not in [s for s, x in recognise.index()["scripts"].items() if ok & set(x)] and ok & known:
            print("skipped, the test text is in another script:", code)
            continue
        lines = random.Random(3).sample(lines, min(240, len(lines)))
        # The first 60 were used to choose the settings in recognise.py.
        lines = [x for x in lines[60:] if x]
        if len(lines) < 20:
            continue
        if not ok & known:
            guesses = [recognise.recognise(t) for t in lines]
            untaught.append({"code": code, "sentences": len(lines), "percent_not_sure": round(100 * sum(not g["sure"] for g in guesses) / len(guesses))})
            continue
        row = {"sentences": len(lines)}
        for label, cut in (("whole", lambda t: t), ("three_words", lambda t: " ".join(t.split()[:3]))):
            g = [recognise.recognise(cut(t)) for t in lines]
            top = [bool(x["languages"]) and x["languages"][0]["code"] in ok for x in g]
            near = [any(l["code"] in ok for l in x["languages"]) for x in g]
            sure = [t for t, x in zip(top, g) if x["sure"]]
            row[label] = {"first_guess_right": round(100 * sum(top) / len(g)), "in_first_three": round(100 * sum(near) / len(g)), "said_sure": round(100 * len(sure) / len(g)),
                          "right_when_sure": round(100 * sum(sure) / len(sure)) if sure else None}
            if label == "whole":
                wrong_sure.update((code, x["languages"][0]["code"]) for t, x in zip(top, g) if x["sure"] and not t)
        scores[code] = row
    data = recognise.index()
    data["scores"], data["languages_not_taught"] = scores, untaught
    (recognise.DATA / "index.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    recognise.clear()
    mean = lambda label, k: round(sum(r[label][k] for r in scores.values()) / len(scores))
    print(len(known), "language codes learned;", len(scores), "tested")
    for label in ("whole", "three_words"):
        s = [(r[label]["right_when_sure"], r[label]["said_sure"]) for r in scores.values() if r[label]["said_sure"]]
        print(label, "right", mean(label, "first_guess_right"), "in three", mean(label, "in_first_three"), "sure", mean(label, "said_sure"), "right when sure", round(sum(a * b for a, b in s) / sum(b for _, b in s)))
    print("weakest", sorted((r["whole"]["first_guess_right"], c) for c, r in scores.items())[:14])
    print("sure but wrong", wrong_sure.most_common(12)); print("not taught", untaught)


if __name__ == "__main__":
    learn(sys.argv[1])
    test(sys.argv[2])
