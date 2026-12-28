"""Find languages in the registry. Matches on codes and names only; it does not recognise text."""
import json
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

API = Path(os.environ.get("LANGRULES_API", Path(__file__).resolve().parent.parent / "docs" / "api" / "v1"))


def plain(text):
    text = unicodedata.normalize("NFD", str(text)).casefold()
    return "".join(c for c in text if not "\u0300" <= c <= "\u036f").strip()


@lru_cache(maxsize=1)
def _index():
    data = json.loads((API / "index.json").read_text(encoding="utf-8"))
    names = json.loads((API / "names.json").read_text(encoding="utf-8"))
    rows = [dict(zip(data["fields"], r)) for r in data["languages"]]
    return [(r, plain(r["name"]), [plain(n) for n in names.get(r["id"], [])]) for r in rows]


def summary():
    return json.loads((API / "summary.json").read_text(encoding="utf-8"))


def find(query, limit=10):
    q = plain(query)
    if not q:
        return []
    ranked = []
    for r, name, others in _index():
        if q in (r["id"], r["iso639_3"]):
            rank, how = 0, "code"
        elif q == name:
            rank, how = 1, "name"
        elif q in others:
            rank, how = 2, "other name"
        elif name.startswith(q):
            rank, how = 3, "start of name"
        elif len(q) > 3 and (q in name or any(q in o for o in others)):
            rank, how = 4, "part of a name"
        else:
            continue
        ranked.append((rank, r["kind"] == "retired", len(name), r["id"], {**r, "matched": how}))
    return [x[-1] for x in sorted(ranked, key=lambda x: x[:4])[:limit]]


def get(code):
    """Full record by Glottocode or ISO 639-3 code."""
    code = str(code).strip().lower()
    if not re.fullmatch(r"[a-z0-9]{3,8}", code):
        raise KeyError("Use a Glottocode such as garh1243 or an ISO 639-3 code such as gbm.")
    gid = next((r["id"] for r, _, _ in _index() if code in (r["id"], r["iso639_3"])), None)
    if not gid:
        raise KeyError(f"'{code}' is not one language in the registry. It may be a group, a dialect or an unknown code.")
    return json.loads((API / "languages" / f"{gid}.json").read_text(encoding="utf-8"))
