"""Compare meaning contracts with ordinary schema validation on every example pair: python contracts/versus_schema.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from contracts.compare_contracts import compare  # noqa: E402
from langrules.schema import problems  # noqa: E402


def rows():
    for p in json.loads((HERE / "examples.json").read_text(encoding="utf-8"))["pairs"]:
        ordinary = any(problems(p["sample_value"], s) for s in p["ordinary_schema"].values())
        ours = compare(p["first"], p["second"])["result"]
        yield {"pair": p["id"], "about": p["about"], "ordinary_check": "flagged" if ordinary else "passed", "contract": ours, "expected": p["expected"]}


if __name__ == "__main__":
    print("| Example | Ordinary check | Meaning contract |\n|---|---|---|")
    for r in rows():
        print(f"| {r['about']} | {r['ordinary_check']} | {r['contract']} |")
