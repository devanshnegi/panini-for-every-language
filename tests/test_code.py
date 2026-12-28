import json

import pytest

from codelang.syntax import analyse, by_file, find, registry

GOOD = {"python": "def f(x):\n    return x + 1\n", "json": '{"a": [1, true, null]}', "html": "<!DOCTYPE html><ul><li>a<li>b</ul><p>one<p>two<br><svg><path/></svg>",
        "javascript": "const f = (x) => x + 1;", "sql": "SELECT a, b FROM t WHERE a > 1;"}
BAD = {"python": "def f(x)\n    return x", "json": '{"a": 1,}', "html": "<div><b>x</div>", "javascript": "const f = (x => x + ;", "sql": "SELECT a FROM t WHERE (a > ;"}
MORE = {
    "java": ("class A { int f(int x) { return x + 1; } }", "class A { int f(int x) { return x + ; } }"),
    "c": ("int f(int x) { return x + 1; }", "int f(int x) { return x + ; }"),
    "c++": ("template <class T> T f(T x) { return x + 1; }", "template <class T> T f(T x) { return x + ; }"),
    "c#": ("class A { int F(int x) => x + 1; }", "class A { int F(int x) => x + ; }"),
    "go": ("package main\nfunc f(x int) int { return x + 1 }\n", "package main\nfunc f(x int int { return x + 1 }\n"),
    "rust": ("fn f(x: i32) -> i32 { x + 1 }", "fn f(x: i32 -> i32 { x + 1 }"),
    "php": ("<?php function f($x) { return $x + 1; }", "<?php function f($x { return $x + 1; }"),
    "ruby": ("def f(x)\n  x + 1\nend\n", "def f(x\n  x + 1\nend\n"),
    "typescript": ("const f = (x: number): number => x + 1;", "const f = (x: number: number => x + 1;"),
    "css": ("a { color: red; }", "a { color: red; "),
    "shell": ("if [ -f a ]; then echo hi; fi\n", "if [ -f a ]; then echo hi;\n"),
    "yaml": ("a: 1\nb:\n  - x\n", "a: [1, 2\nb: 3\n"),
    "kotlin": ("fun f(x: Int): Int { return x + 1 }", "fun f(x: Int: Int { return x + 1 }"),
    "swift": ("func f(x: Int) -> Int { return x + 1 }", "func f(x: Int -> Int { return x + 1 }"),
    "scala": ("object A { def f(x: Int): Int = x + 1 }", "object A { def f(x: Int: Int = x + 1 }"),
    "lua": ("function f(x) return x + 1 end", "function f(x return x + 1 end"),
    "dart": ("int f(int x) { return x + 1; }", "int f(int x { return x + 1; }"),
    "xml": ("<a><b>1</b></a>", "<a><b>1</a>"),
    "toml": ('[a]\nb = 1\nc = "x"\n', "[a\nb = 1\n")}
GOOD |= {k: v[0] for k, v in MORE.items()}
BAD |= {k: v[1] for k, v in MORE.items()}
MODULE = {"c++": "cpp", "c#": "c_sharp", "shell": "bash"}


def need(language):
    if language not in ("python", "json", "html"):
        pytest.importorskip(f"tree_sitter_{MODULE.get(language, language)}")


@pytest.mark.parametrize("language", GOOD)
def test_good_code_passes_and_bad_code_is_explained(language):
    need(language)
    good, bad = analyse(GOOD[language], language), analyse(BAD[language], language)
    assert good["syntax"] == "no errors found" and good["tree"]["children"] and not good["warnings"], good
    assert bad["syntax"] == "errors found" and bad["errors"][0]["message"]


def test_never_runs_and_never_overclaims():
    r = analyse("raise SystemExit('ran')", "py")
    assert r["syntax"] == "no errors found" and "security" in r["not_checked"]
    assert analyse("x", "COBOL")["syntax"] == "cannot judge"


def test_odd_input():
    assert "twice" in analyse('{"a":1,"a":2}', "json")["warnings"][0]["message"]
    assert analyse('{"a": NaN}', "json")["syntax"] == "errors found"
    assert analyse("[" * 100000, "json")["syntax"] == "errors found"
    assert analyse("a = [" + "1," * 5000 + "]", "python")["tree_cut_short"]
    assert analyse("(" * 5000 + ")" * 5000, "python")["syntax"] == "errors found"
    json.dumps(analyse(GOOD["python"], "python"))


def test_registry():
    assert len(registry()) > 700 and len({x["name"] for x in registry()}) == len(registry())
    assert sum(bool(x["we_can_check_syntax"]) for x in registry()) == len(GOOD) == 24
    assert find("js")[0]["name"] == "JavaScript" and find("") == []
    assert by_file("a.py") == ["Python"] and "Dockerfile" in by_file("Dockerfile") and len(by_file("a.h")) > 1
