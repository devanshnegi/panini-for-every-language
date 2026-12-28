"""Build the registry of programming and other formal languages from GitHub Linguist (MIT).

Usage: python tools/import_formal.py languages.yml VERSION     Needs PyYAML.
"""
import json
import sys
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parent.parent / "docs" / "data" / "formal" / "languages.json"
# Added by hand and checked. Everything else stays null, meaning unknown.
SPEC = {"Python": ("https://docs.python.org/3/reference/", "ast (Python standard library)"), "JavaScript": ("https://tc39.es/ecma262/", "tree-sitter-javascript (MIT)"),
        "SQL": (None, "tree-sitter-sql (MIT)"), "HTML": ("https://html.spec.whatwg.org/", "html.parser (Python standard library)"), "JSON": ("https://www.rfc-editor.org/rfc/rfc8259", "json (Python standard library)")}
SPEC |= {n: (None, f"tree-sitter-{p} (MIT)") for n, p in {"Java": "java", "C": "c", "C++": "cpp", "Go": "go", "Rust": "rust", "PHP": "php", "Ruby": "ruby", "TypeScript": "typescript", "CSS": "css", "C#": "c-sharp", "Shell": "bash", "YAML": "yaml", "TOML": "toml", "Kotlin": "kotlin", "Swift": "swift", "Scala": "scala", "Lua": "lua", "Dart": "dart", "XML": "xml"}.items()}
rows = []
for name, x in sorted(yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8")).items(), key=lambda kv: kv[0].lower()):
    spec, parser = SPEC.get(name, (None, None))
    rows.append({"name": name, "kind": x["type"], "aliases": x.get("aliases", []), "extensions": x.get("extensions", []), "filenames": x.get("filenames", []),
                 "interpreters": x.get("interpreters", []), "part_of": x.get("group"), "official_specification": spec, "version": None, "we_can_check_syntax": parser})
data = {"source": {"name": "GitHub Linguist", "version": sys.argv[2], "licence": "MIT, Copyright (c) 2017 GitHub, Inc.", "address": "https://github.com/github-linguist/linguist"},
        "note": "These are formal languages, kept apart from human languages. null means unknown.", "languages": rows}
OUT.write_text("{" + ",\n".join(f"{json.dumps(k)}:" + (json.dumps(v, ensure_ascii=False) if k != "languages" else "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in v) + "\n]") for k, v in data.items()) + "}\n", encoding="utf-8")
kinds = {}
for r in rows:
    kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
print(len(rows), kinds)
