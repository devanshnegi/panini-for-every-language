import argparse
import csv
import hashlib
import json
import random
import sys
from pathlib import Path

from . import engine, registry


def show(x):
    print(json.dumps(x, ensure_ascii=False, indent=2))


def prompt(pack, text):
    b = engine.brief(pack, text)
    return (f"Translate the text into {pack['name']}.\n\n{b['advice'].replace(' check inflected words with check_form.', ' check inflected words against the rules.')}\n\n"
            f"RULES\n{json.dumps(b['rules'], ensure_ascii=False, indent=1)}\n\nEXAMPLES\n"
            f"{json.dumps(b['similar_examples'], ensure_ascii=False, indent=1)}\n\nTEXT\n{text}")


def split(path, out, hidden, seed):
    """Hide whole words, so no form of a hidden word can leak into the open set."""
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    lemmas = sorted({engine.norm(r["lemma"]) for r in rows})
    random.Random(seed).shuffle(lemmas)
    chosen, n = set(), 0
    for lemma in lemmas:
        if n >= hidden:
            break
        chosen.add(lemma)
        n += sum(engine.norm(r["lemma"]) == lemma for r in rows)
    Path(out).mkdir(parents=True, exist_ok=True)
    for name, keep in (("open.csv", False), ("hidden.csv", True)):
        with open(Path(out) / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(r for r in rows if (engine.norm(r["lemma"]) in chosen) == keep)
    digest = hashlib.sha256((Path(out) / "hidden.csv").read_bytes()).hexdigest()
    return {"open": len(rows) - n, "hidden": n, "hidden_sha256": digest,
            "next": "Publish the sha256 now. Keep hidden.csv private until results are final."}


def score(gold, answers):
    """Both files: columns id and form. In the gold file, separate accepted forms with |."""
    read = lambda p: {r["id"]: r["form"] for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
    g, a = read(gold), read(answers)
    if not g:
        raise SystemExit("The gold file is empty.")
    wrong = [{"id": i, "accepted": f, "answer": a.get(i, "")} for i, f in g.items()
             if engine.norm(a.get(i, "")) not in [engine.norm(x) for x in f.split("|")]]
    return {"total": len(g), "correct": len(g) - len(wrong), "accuracy": round(1 - len(wrong) / len(g), 4), "wrong": wrong}


def main(argv=None):
    p = argparse.ArgumentParser(prog="langrules")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("list", help="show available languages")
    s.add_parser("validate", help="test every language pack")
    c = s.add_parser("make", help="build a form"); [c.add_argument(x) for x in ("language", "word", "task")]
    c = s.add_parser("check", help="check a form"); [c.add_argument(x) for x in ("language", "word", "task", "form")]
    c = s.add_parser("find", help="find any language by name or code"); c.add_argument("query")
    c = s.add_parser("language", help="show one language record"); c.add_argument("code")
    c = s.add_parser("new", help="start a pack for any language"); [c.add_argument(x) for x in ("code", "name")]
    c = s.add_parser("type", help="turn English letters into the real script"); [c.add_argument(x) for x in ("language", "text")]
    c = s.add_parser("translation", help="check what survived a translation"); [c.add_argument(x) for x in ("source", "translated")]
    c.add_argument("--from", dest="source_language", default=""); c.add_argument("--to", dest="target_language", default="")
    c = s.add_parser("listen", help="compare a script with an audio transcript"); c.add_argument("audio"); c.add_argument("script"); c.add_argument("--language", default=None); c.add_argument("--model", default="small")
    c = s.add_parser("evidence", help="show the proof behind a learned rule"); [c.add_argument(x) for x in ("language", "word", "form_type")]
    c = s.add_parser("sutra", help="look up or search the Ashtadhyayi"); c.add_argument("query")
    c = s.add_parser("prompt", help="text to paste into any AI chat"); [c.add_argument(x) for x in ("language", "text")]
    c = s.add_parser("split", help="split a CSV into open and hidden sets"); c.add_argument("csv"); c.add_argument("out")
    c.add_argument("--hidden", type=int, default=200); c.add_argument("--seed", type=int, required=True)
    c = s.add_parser("score", help="score answers"); c.add_argument("gold"); c.add_argument("answers")
    c = s.add_parser("serve", help="run the AI connector"); c.add_argument("--http", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.cmd == "list":
            show([engine.summary(engine.load(c)) for c in engine.codes()])
        elif a.cmd == "validate":
            bad = {c: engine.problems(engine.load(c)) for c in engine.codes()}
            for code, found in bad.items():
                print(f"{code}: {'PASS' if not found else 'FAIL'}")
                for x in found:
                    print("  -", x)
            return int(any(bad.values()))
        elif a.cmd == "make":
            show(engine.make_form(engine.load(a.language), a.word, a.task))
        elif a.cmd == "check":
            show(engine.check_form(engine.load(a.language), a.word, a.task, a.form))
        elif a.cmd == "find":
            show(registry.find(a.query))
        elif a.cmd == "language":
            show(registry.get(a.code))
        elif a.cmd == "new":
            print(engine.start_pack(a.code, a.name))
        elif a.cmd == "type":
            from . import translit
            show(translit.text(a.language, a.text))
        elif a.cmd == "translation":
            from . import checks
            show(checks.check(a.source, a.translated, a.source_language, a.target_language))
        elif a.cmd == "listen":
            from . import listen
            try:
                result = listen.listen(a.audio, Path(a.script).read_text(encoding="utf-8"), a.language, a.model)
            except RuntimeError as e:
                print(e, file=sys.stderr)
                return 1
            show(result)
        elif a.cmd == "evidence":
            from . import learned
            show(learned.evidence(a.language, a.word, a.form_type))
        elif a.cmd == "sutra":
            show(engine.find_sutras(a.query))
        elif a.cmd == "prompt":
            print(prompt(engine.load(a.language), a.text))
        elif a.cmd == "split":
            show(split(a.csv, a.out, a.hidden, a.seed))
        elif a.cmd == "score":
            show(score(a.gold, a.answers))
        else:
            from .server import serve
            serve(a.http)
    except KeyError as e:
        print(e.args[0], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
