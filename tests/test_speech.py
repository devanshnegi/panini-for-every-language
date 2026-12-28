import copy
import json
from pathlib import Path

from speech.check_item import check

CONSENT = {"given": True, "adult": True, "uses_allowed": ["study"], "how_to_withdraw": "Open an issue"}
SPOKEN = {"language": "stan1293", "meaning": "invented example", "form": {"kind": "spoken", "pronunciation": "ma", "tone": ["high"]}, "recording": None, "source": "invented"}
SIGNED = {**SPOKEN, "form": {"kind": "signed", "hands": [{"hand": "both", "handshape": "flat", "location": "chest", "movement": "outward", "orientation": "palms up"}], "face": "raised brows"},
          "recording": {"address": "https://example.org/a", "licence": "CC0", "consent": CONSENT}}


def test_items():
    assert check(SPOKEN) == [] and check(SIGNED) == []
    no = copy.deepcopy(SIGNED); del no["recording"]["consent"]
    child = copy.deepcopy(SIGNED); child["recording"]["consent"]["adult"] = False
    flat = copy.deepcopy(SIGNED); del flat["form"]["hands"][0]["movement"]
    assert all(map(check, (no, child, flat)))
    child["recording"]["consent"]["guardian_agreed"] = True
    assert check(child) == []


def test_sounds():
    d = json.loads((Path(__file__).resolve().parents[1] / "docs/data/sounds.json").read_text(encoding="utf-8"))["languages"]
    assert len(d) > 2000 and "p" in d["hind1269"][0]["consonants"].split() and any("tones" in x for x in d["mand1415"])
