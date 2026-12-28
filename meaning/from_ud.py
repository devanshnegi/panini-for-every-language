"""Turn a sentence already analysed in Universal Dependencies (CoNLL-U) into the meaning format.

Usage: python meaning/from_ud.py sentence.conllu --language eng
It reads an existing analysis; it does not analyse plain text. Where the analysis does not settle a role, it says "other" or "unknown".
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules.schema import problems  # noqa: E402

SCHEMA = json.loads((Path(__file__).resolve().parent / "meaning.schema.json").read_text(encoding="utf-8"))
# Only labels that Universal Dependencies itself defines. A plain "obl" is not guessed.
OBL = {"obl:agent": "doer", "obl:tmod": "time", "obl:lmod": "place", "obl:arg": "other"}
CASES = {"Ins": "tool", "Com": "companion", "Loc": "place", "Ine": "place", "Ade": "place", "Abl": "from", "Ela": "from", "All": "to", "Ill": "to"}
# English words with one usual link. Others, such as "since" and "as", stay unknown.
LINKS = {"eng": {"if": "condition", "unless": "condition", "because": "cause", "when": "time", "while": "time", "until": "time", "before": "time", "after": "time"}}
SUBJECT = "experiencer or subject"


def read(block):
    rows = [r.split("\t") for r in block.splitlines() if r and not r.startswith("#")]
    text = re.search(r"^# text = (.*)$", block, re.M)
    out = []
    for r in rows:
        if len(r) != 10:
            raise ValueError("Each word line needs ten tab-separated columns.")
        if r[0].isdigit():
            feats = dict(x.split("=", 1) for x in r[5].split("|") if "=" in x)
            out.append({"id": int(r[0]), "form": r[1], "lemma": r[2], "pos": r[3], "feats": feats, "head": int(r[6]), "rel": r[7], "base": r[7].split(":")[0]})
    return (text.group(1).strip() if text else " ".join(w["form"] for w in out)), out


def sentence(block, language):
    text, words = read(block)
    kids = {}
    for w in words:
        kids.setdefault(w["head"], []).append(w)
    child = lambda w, *rels: [k for k in kids.get(w["id"], []) if k["base"] in rels]

    def phrase(w, skip=("case", "punct", "cc", "conj", "mark", "acl", "parataxis")):
        got, todo = [w], [k for k in kids.get(w["id"], []) if k["base"] not in skip]
        while todo:
            k = todo.pop()
            got.append(k)
            todo += [x for x in kids.get(k["id"], []) if x["base"] != "punct"]
        return " ".join(x["form"] for x in sorted(got, key=lambda x: x["id"]))

    clauses = [w for w in words if w["base"] in ("root", "advcl", "ccomp", "xcomp", "parataxis", "acl") or (w["base"] == "conj" and w["pos"] in ("VERB", "AUX"))]
    events = []
    for w in clauses:
        near = child(w, "advmod", "aux", "cop", "det", "discourse", "mark")
        # Two negatives can cancel or reinforce, depending on the language, so only the presence is recorded.
        negated = w["feats"].get("Polarity") == "Neg" or any(k["feats"].get("Polarity") == "Neg" for k in near)
        parts = []
        for k in kids.get(w["id"], []):
            marks = " ".join(x["form"] for x in child(k, "case"))
            passive = k["rel"].startswith("nsubj:pass") or w["feats"].get("Voice") == "Pass" or any(x["rel"].startswith("aux:pass") for x in child(w, "aux"))
            role = None
            if k["base"] == "nsubj":
                role = "object" if passive else "doer" if w["pos"] == "VERB" and k["feats"].get("Case") == "Erg" else SUBJECT
            elif k["base"] == "obj":
                role = "object"
            elif k["base"] == "iobj":
                role = "receiver"
            elif k["base"] == "obl":
                role = OBL.get(k["rel"]) or (CASES.get(k["feats"].get("Case")) if not marks else None) or "other"
            if not role:
                continue
            for x in [k] + child(k, "conj"):
                part = {"role": role, "words": phrase(x)}
                number = child(x, "nummod")
                parts.append({**part, **({"marker": marks} if marks else {}), **({"quantity": number[0]["form"]} if number else {})})
        links = []
        for k in child(w, "advcl"):
            mark = " ".join(x["form"] for x in child(k, "mark", "advmod") if x["base"] == "mark" or x["lemma"].lower() in LINKS.get(language, {}))
            kind = "condition" if k["feats"].get("Mood") == "Cnd" else LINKS.get(language, {}).get(mark.lower(), "unknown")
            links.append({"kind": kind, "event": f"e{k['id']}", **({"marker": mark} if mark else {})})
        events.append({"id": f"e{w['id']}", "action": w["lemma"] if w["lemma"] != "_" else w["form"], "negated": negated, "certainty": "unknown", "parts": parts, **({"links": links} if links else {})})
    root = next((w for w in words if w["base"] == "root"), None)
    if not root:
        raise ValueError("The analysis has no root word.")
    mood = next((w["feats"]["Mood"] for w in [root, *child(root, "aux", "cop")] if "Mood" in w["feats"]), None)
    kind = "question" if re.search(r"[?？؟;]\s*[\"”»']*$", text) and (";" not in text[-3:] or language in ("ell", "grc")) else {"Imp": "instruction", "Ind": "statement"}.get(mood, "unknown")
    result = {"text": text, "language": language, "readings": [{"kind": kind, "literal": "unknown", "events": events}]}
    assert not problems(result, SCHEMA)
    return result


def blocks(path):
    return [b for b in Path(path).read_text(encoding="utf-8").strip().split("\n\n") if b.strip()]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    p.add_argument("--language", required=True)
    a = p.parse_args()
    print(json.dumps([sentence(b, a.language) for b in blocks(a.file)], ensure_ascii=False, indent=1))
