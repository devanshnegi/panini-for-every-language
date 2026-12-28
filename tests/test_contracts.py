import json
from pathlib import Path

import pytest

from contracts.compare_contracts import SCHEMA, compare, main
from contracts.versus_schema import rows
from langrules.schema import problems

PAIRS = json.loads((Path(__file__).resolve().parents[1] / "contracts/examples.json").read_text(encoding="utf-8"))["pairs"]


@pytest.mark.parametrize("p", PAIRS, ids=lambda p: p["id"])
def test_examples(p):
    assert not problems(p["first"], SCHEMA) and not problems(p["second"], SCHEMA)
    for a, b in ((p["first"], p["second"]), (p["second"], p["first"])):
        r = compare(a, b)
        assert r["result"] == p["expected"], r
        if p["expected"] != "same":
            assert next(x for x in r["parts"] if x["part"] == p["part"])["result"] == p["expected"]
    assert compare(p["first"], p["first"])["result"] in ("same", "unknown")


def test_what_ordinary_validation_misses_and_where_it_is_better():
    r = {x["pair"]: x for x in rows()}
    missed = [k for k, x in r.items() if x["ordinary_check"] == "passed" and x["contract"] != "same"]
    assert len(missed) == 13
    assert r["ordinary-type"]["ordinary_check"] == "flagged" and r["ordinary-type"]["contract"] == "same"  # ordinary is better here
    assert r["ordinary-list"]["ordinary_check"] == "flagged" and r["ordinary-list"]["contract"] == "different"  # no better


def test_missing_is_never_same():
    p = PAIRS[0]["first"]
    for part in ("counts", "unit", "currency", "time_zone", "date_format", "allowed_values", "empty_means"):
        q = {k: v for k, v in p.items() if k != part}
        assert next(x for x in compare(p, q)["parts"] if x["part"] == part)["result"] == "unknown"
        assert next(x for x in compare(q, q)["parts"] if x["part"] == part)["result"] == "unknown"


def test_conversions_are_right_but_never_applied():
    km, mi = PAIRS[1]["first"], PAIRS[1]["second"]
    assert "0.6213711922" in next(x for x in compare(km, mi)["parts"] if x["part"] == "unit")["reason"]
    assert "1.609344" in next(x for x in compare(mi, km)["parts"] if x["part"] == "unit")["reason"]
    assert "No rate is assumed" in str(compare(PAIRS[0]["first"], PAIRS[0]["second"]))


@pytest.mark.parametrize("change,result", [({"time_zone": "IST"}, "unknown"), ({"unit": "furlong"}, "unknown"), ({"unit": "kg"}, "different")])
def test_unclear_names(change, result):
    a = PAIRS[1]["first"] | ({"time_zone": "UTC"} if "time_zone" in change else {})
    assert next(x for x in compare(a, a | change)["parts"] if x["part"] == next(iter(change)))["result"] == result


def test_command_line(tmp_path):
    a, b, c = (tmp_path / f"{n}.json" for n in "abc")
    a.write_text(json.dumps(PAIRS[0]["first"])); b.write_text(json.dumps(PAIRS[0]["second"])); c.write_text('{"field":"x"}')
    assert [main([str(a), str(a)]), main([str(a), str(b)]), main([str(a), str(c)]), main([str(a), "none"])] == [0, 1, 2, 2]
