import copy
import json
import random
from pathlib import Path

from langrules.schema import problems
from signals.unknown_signal import study

ROOT = Path(__file__).resolve().parents[1]
read = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
ENTRIES = read("docs/data/signals.json")["entries"]


def test_entries_are_sound():
    schema = read("signals/signal.schema.json")
    assert [p for e in ENTRIES for p in problems(e, schema)] == []
    assert len({e["id"] for e in ENTRIES}) == len(ENTRIES) >= 19
    human = {p.stem for p in (ROOT / "docs/api/v1/languages").glob("*.json")}
    assert not human & {e["id"] for e in ENTRIES}
    assert not any(e["evidence"]["level"] == 5 for e in ENTRIES)
    assert all(e["evidence"]["level"] == "not applicable" for e in ENTRIES if e["group"] in ("sacred", "planet"))
    bad = copy.deepcopy(ENTRIES[-1]); del bad["tradition"]
    assert problems(bad, schema)


def test_measurement():
    schema = read("signals/measurement.schema.json")
    m = {"measured": {"what": "magnitude", "value": 4.1, "unit": "Mw", "time": "2026-12-28T00:00:00Z", "place": "invented", "instrument": "invented", "error": None},
         "interpretation": {"says": "A small earthquake", "by": "invented", "certainty": "likely"}, "official_source": "https://earthquake.usgs.gov/"}
    assert problems(m, schema) == []
    assert problems({**m, "possible_action": "Leave the building now"}, schema)
    assert problems({k: v for k, v in m.items() if k != "official_source"}, schema)


def test_unknown_signal():
    r = random.Random(5)
    assert study([r.choice("ABCD") for _ in range(1000)], 99)["result"] == "no order found"
    assert study("1000000" * 100, 99)["repeats_every"] == 7
    assert study(("1" + "0" * 40) * 20, 99)["repeats_every"] == 41
    text = " ".join(e["what_is_reported"] for e in ENTRIES)
    assert study(text, 99)["result"] == "has order"
    assert study("abc")["result"] == "not enough to study" and study("a" * 500)["result"] == "not enough to study"
    assert "intelligent" in study(text, 9)["cannot_say"]
