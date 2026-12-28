import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "explore.html"
html = PAGE.read_text(encoding="utf-8")


def test_filters_have_visible_labels():
    for sid, label in (("fkind", "Kind"), ("ffamily", "Family"), ("frisk", "Risk of being lost")):
        assert re.search(rf'<label\s+for="{sid}"\s*>\s*{re.escape(label)}\s*</label>', html), (sid, label)
        assert re.search(rf'<select\s+id="{sid}"', html), sid


def test_filters_start_with_any():
    for sid in ("fkind", "ffamily", "frisk"):
        m = re.search(rf'<select\s+id="{sid}"[^>]*>(.*?)</select>', html, re.S)
        assert m, sid
        options = re.findall(r'<option\b[^>]*>(.*?)</option>', m.group(1), re.S)
        assert options and options[0].strip() == "Any", (sid, options)


def test_clear_and_more_buttons():
    assert re.search(r'<button\s+id="clear"[^>]*>\s*Clear\s*</button>', html)
    m = re.search(r'<button[^>]*id="more"[^>]*>\s*Show 30 more\s*</button>', html)
    assert m, "Show 30 more button is missing"
    assert re.search(r'\bhidden\b', m.group(0)), "Show 30 more must start hidden"


def test_two_letter_code_lookup_is_present():
    assert "api/v1/codes.json" in html


def test_no_innerhtml():
    assert "innerHTML" not in html
