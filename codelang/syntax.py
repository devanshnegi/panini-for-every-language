"""Show the structure of code and explain syntax errors. It reads code and never runs it.

Usage: python codelang/syntax.py FILE [--language python]
Python, JSON and HTML need nothing extra. The others need: pip install -e ".[code]"
Correct syntax does not mean the code works or is safe.
"""
import argparse
import ast
import json
import sys
import warnings
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules.home import HOME  # noqa: E402

REGISTRY = HOME / "docs" / "data" / "formal" / "languages.json"
LIMIT, DEPTH = 400, 40  # nodes shown, levels shown
VOID = set("area base br col embed hr img input link meta source track wbr".split())
OPTIONAL_END = set("li dt dd p rt rp optgroup option colgroup caption thead tbody tfoot tr td th html head body".split())


@lru_cache(maxsize=1)
def registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))["languages"]


def by_file(name):
    """Languages that use this file name or extension. Several can share one."""
    name = Path(name).name
    exact = [x["name"] for x in registry() if name in x["filenames"]]
    ends = [(max(map(len, hits)), x["name"]) for x in registry() if (hits := [e for e in x["extensions"] if name.lower().endswith(e.lower())])]
    return exact or [n for size, n in ends if size == max(ends)[0]]


def find(query):
    q = str(query).strip().casefold()
    if not q:
        return []
    exact = [x for x in registry() if q == x["name"].casefold() or q in map(str.casefold, x["aliases"]) or q in x["extensions"]]
    return (exact or [x for x in registry() if q in x["name"].casefold()])[:10]


class Budget:
    def __init__(self):
        self.left, self.cut = LIMIT, False

    def take(self, level):
        if self.left <= 0 or level > DEPTH:
            self.cut = True
            return False
        self.left -= 1
        return True


def _python(code, budget):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            root = ast.parse(code)
    except SyntaxError as e:
        return None, [{"line": e.lineno, "column": e.offset, "message": e.msg}]
    except (ValueError, RecursionError, MemoryError) as e:
        return None, [{"line": None, "column": None, "message": f"Could not be read: {type(e).__name__}"}]

    def walk(n, level=0):
        if not budget.take(level):
            return None
        name = getattr(n, "name", None) or getattr(n, "id", None) or getattr(n, "attr", None) or getattr(n, "arg", None)
        return {"type": type(n).__name__, **({"name": name} if isinstance(name, str) else {}), **({"line": n.lineno} if hasattr(n, "lineno") else {}),
                "children": [c for c in (walk(k, level + 1) for k in ast.iter_child_nodes(n) if not isinstance(k, ast.expr_context)) if c]}
    return walk(root), []


def _json(code, budget):
    twice, not_json = [], []

    def pairs(items):
        keys = [k for k, _ in items]
        twice.extend(k for k in dict.fromkeys(keys) if keys.count(k) > 1)
        return dict(items)
    try:
        value = json.loads(code, object_pairs_hook=pairs, parse_constant=lambda x: not_json.append(x))
    except json.JSONDecodeError as e:
        return None, [{"line": e.lineno, "column": e.colno, "message": e.msg}]
    except (RecursionError, ValueError) as e:
        return None, [{"line": None, "column": None, "message": f"Could not be read: {type(e).__name__}"}]
    if not_json:
        return None, [{"line": None, "column": None, "message": f"{not_json[0]} is not allowed in JSON"}]

    def walk(v, key=None, level=0):
        if not budget.take(level):
            return None
        kids = [walk(x, k, level + 1) for k, x in v.items()] if isinstance(v, dict) else [walk(x, None, level + 1) for x in v] if isinstance(v, list) else []
        kind = {dict: "object", list: "array", str: "string", bool: "true or false", type(None): "null"}.get(type(v), "number")
        return {"type": kind, **({"name": key} if key is not None else {}), "children": [k for k in kids if k]}
    return walk(value), [{"line": None, "column": None, "message": f"The key '{k}' appears twice. Programs may keep only one.", "warning": True} for k in twice]


class _Html(HTMLParser):
    def __init__(self, budget):
        super().__init__()
        self.root = {"type": "document", "children": []}
        self.stack, self.found, self.budget = [(None, self.root, 0)], [], budget

    def handle_starttag(self, tag, attrs):
        node = {"type": tag, "line": self.getpos()[0], "children": []}
        if self.budget.take(len(self.stack)):
            self.stack[-1][1]["children"].append(node)
        if tag not in VOID:
            self.stack.append((tag, node, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        # Inside SVG and MathML "/>" closes a tag. In plain HTML it does not.
        self.handle_starttag(tag, attrs)
        if tag not in VOID and any(t in ("svg", "math") for t, _, _ in self.stack):
            self.stack.pop()

    def handle_endtag(self, tag):
        line = self.getpos()[0]
        if tag in VOID or tag not in [t for t, _, _ in self.stack]:
            self.found.append({"line": line, "column": None, "message": f"</{tag}> has no matching opening tag"})
            return
        while True:
            t, _, opened = self.stack.pop()
            if t == tag:
                return
            if t not in OPTIONAL_END:
                self.found.append({"line": opened, "column": None, "message": f"<{t}> is not closed before </{tag}> on line {line}"})


def _html(code, budget):
    p = _Html(budget)
    p.feed(code)
    p.close()
    p.found += [{"line": n, "column": None, "message": f"<{t}> is never closed"} for t, _, n in p.stack[1:] if t not in OPTIONAL_END]
    return p.root, p.found


def _tree_sitter(module, name="language"):
    def run(code, budget):
        import importlib

        from tree_sitter import Language, Parser
        root = Parser(Language(getattr(importlib.import_module(module), name)())).parse(code.encode()).root_node
        found = []

        def walk(n, level=0):
            if n.is_error or n.is_missing:
                near = code.encode()[n.start_byte:n.end_byte].decode(errors="replace")[:30]
                found.append({"line": n.start_point[0] + 1, "column": n.start_point[1] + 1, "message": f"'{n.type}' is missing" if n.is_missing else f"Not understood near '{near}'"})
            show = budget.take(level)
            if not show and not n.has_error:
                return None
            kids = [walk(k, level + 1) for k in n.children if k.is_named or k.is_missing or k.is_error] if level < 500 else []
            return {"type": n.type, "line": n.start_point[0] + 1, "children": [k for k in kids if k]} if show else None
        tree = walk(root)
        if root.has_error and not found:
            found.append({"line": None, "column": None, "message": "There is a syntax error, but its place was not found"})
        return tree, found
    return run


READERS = {"python": _python, "json": _json, "html": _html, "javascript": _tree_sitter("tree_sitter_javascript"), "sql": _tree_sitter("tree_sitter_sql"),
           "typescript": _tree_sitter("tree_sitter_typescript", "language_typescript"), "php": _tree_sitter("tree_sitter_php", "language_php"), "c++": _tree_sitter("tree_sitter_cpp"),
           "c#": _tree_sitter("tree_sitter_c_sharp"), "shell": _tree_sitter("tree_sitter_bash"), **{x: _tree_sitter(f"tree_sitter_{x}") for x in ("java", "c", "go", "rust", "ruby", "css", "yaml", "toml", "kotlin", "swift", "scala", "lua", "dart")}, "xml": _tree_sitter("tree_sitter_xml", "language_xml")}
NOTES = {"html": "Browsers accept a lot of broken HTML. Only tags that do not match are reported.", "sql": "SQL has many dialects. A reported error may be correct in another dialect, and this reader is lenient: it accepts some broken queries.",
         "python": f"Checked as Python {sys.version_info.major}.{sys.version_info.minor}. Other versions can differ."}


def analyse(code, language):
    hit = find(language)
    key = hit[0]["name"].lower() if hit else str(language).lower()
    base = {"language": key, "not_checked": ["whether it does what was intended", "security", "whether it runs"]}
    if key not in READERS:
        return {**base, "syntax": "cannot judge", "why": "There is no syntax reader for this language. Available: " + ", ".join(sorted(READERS))}
    if len(code) > 1_000_000:
        return {**base, "syntax": "cannot judge", "why": "The code is longer than one million characters."}
    budget = Budget()
    try:
        tree, found = READERS[key](code, budget)
    except ImportError:
        return {**base, "syntax": "cannot judge", "why": 'Install the readers first: pip install -e ".[code]"'}
    errors = [f for f in found if not f.pop("warning", False)]
    return {**base, "syntax": "errors found" if errors else "no errors found", "errors": errors[:50], "warnings": [f for f in found if f not in errors],
            **({"note": NOTES[key]} if key in NOTES else {}), "tree": tree, "tree_cut_short": budget.cut}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    p.add_argument("--language")
    a = p.parse_args()
    names = [a.language] if a.language else by_file(a.file)
    if not names:
        raise SystemExit("Unknown file type. Add --language.")
    names.sort(key=lambda n: n.lower() not in READERS)
    print(json.dumps({"could_be": names, **analyse(Path(a.file).read_text(encoding="utf-8"), names[0])}, ensure_ascii=False, indent=1))
