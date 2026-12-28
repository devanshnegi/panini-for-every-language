import re
from pathlib import Path

import pytest

PAGE = Path(__file__).resolve().parent.parent / "docs" / "developers.html"


@pytest.fixture(scope="module")
def html():
    assert PAGE.exists(), f"Missing page: {PAGE}"
    return PAGE.read_text(encoding="utf-8")


def test_links_to_project_pages(html):
    for name in ("index.html", "check.html", "explore.html", "benchmark.html"):
        assert f'href="{name}"' in html, f"Missing link to {name}"


def test_required_sections(html):
    for heading in ("What it is", "Quick start", "Try it", "Files", "Licences", "Limits"):
        assert f">{heading}<" in html or heading in html, f"Missing section: {heading}"


def test_quick_start_languages(html):
    for label in ("JavaScript", "Python", "curl"):
        assert label in html
    assert "pip install git+https://github.com/devanshnegi/panini-for-every-language" in html
    assert 'from "./lib/panini.mjs"' in html
    assert 'open("./")' in html


def test_copy_buttons(html):
    assert html.count("data-copy=") >= 3
    assert 'class="copy"' in html


def test_no_innerhtml(html):
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert bad not in html, f"Found forbidden API: {bad}"


def test_no_outside_scripts(html):
    assert re.search(r"<script[^>]+\bsrc\s*=", html, re.I) is None
    assert re.search(r"<link[^>]+href\s*=\s*[\"']https?://", html, re.I) is None
    assert re.search(r"src\s*=\s*[\"']https?://", html, re.I) is None


def test_inline_module_script(html):
    assert 'type="module"' in html
    assert 'import("./lib/panini.mjs")' in html


def test_data_address(html):
    assert "https://devanshnegi.github.io/panini-for-every-language/api/v1/" in html


def test_null_means_unknown(html):
    assert "null means unknown" in html
    assert "never" in html


def test_files_table(html):
    for name in ("summary.json", "index.json", "names.json", "codes.json",
                 "languages/hind1269.json", "grammar/hin.json", "rules/hin.json"):
        assert name in html, f"Missing file entry: {name}"
    assert "8,623" in html
    assert "hi" in html and "hin" in html


def test_api_calls(html):
    for call in ("p.language(", "p.recognise(", "p.formTypes(", "p.makeForm(", "p.checkForm("):
        assert call in html
    for verdict in ("agrees", "differs_so_review", "cannot_judge"):
        assert verdict in html
    for field in ("native_names", "countries", "endangerment", "verdict", "licence"):
        assert field in html


def test_licences(html):
    assert "CC BY-SA 3.0" in html
    assert "CC BY 4.0" in html


def test_limits(html):
    assert "37 languages" in html
    assert "does not translate" in html
    assert "No fluent speakers" in html


def test_theme_and_responsive(html):
    assert "#0b5f4a" in html.lower()
    assert "prefers-color-scheme" in html
    assert "@media (max-width" in html


def test_loading_failure_message(html):
    assert "Could not load" in html


def test_try_box_uses_recognise(html):
    assert 'id="try-text"' in html
    assert 'id="try-run"' in html
    assert 'id="try-status"' in html
    assert 'id="try-out"' in html
    assert "p.recognise(text)" in html
