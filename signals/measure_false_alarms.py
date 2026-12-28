"""Measure false alarms: python signals/measure_false_alarms.py UDHR_FOLDER     (npm package 'udhr', MIT)"""
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from signals.unknown_signal import study  # noqa: E402

N = 1000


def scrambled(text, key):
    """Text hidden with a key stream, shown as sixteen symbols. A stand-in for encrypted data."""
    data, stream, i = text.encode(), b"", 0
    while len(stream) < len(data):
        stream, i = stream + hashlib.sha256(f"{key}{i}".encode()).digest(), i + 1
    return bytes(a ^ b for a, b in zip(data, stream)).hex()[:N]


def drift(seed):
    r, x, out = random.Random(seed), 0.0, []
    for _ in range(N):
        x = 0.8 * x + r.gauss(0, 1)
        out.append("abcdef"[max(0, min(5, int(x + 3)))])
    return out


def main(folder):
    pages = sorted((Path(folder) / "declaration").glob("*.html"))
    texts = [t for t in (re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<head>.*?</head>", "", p.read_text(encoding="utf-8")))).strip()[:N] for p in pages[::5]) if len(t) >= 600]
    sets = {
        "random noise, 4 symbols": [random.Random(i).choices("ABCD", k=N) for i in range(300)],
        "random noise, uneven symbols": [random.Random(i).choices("ABCDEFGH", [30, 20, 15, 10, 10, 8, 5, 2], k=N) for i in range(300)],
        "text hidden with a key": [scrambled(t, i) for i, t in enumerate(texts)],
        "slow natural-looking drift (made by computer)": [drift(i) for i in range(50)],
        "regular pulses (made by computer)": [([1] + [0] * (6 + i)) * (N // (7 + i)) for i in range(50)],
        "human languages, written": texts}
    out = {name: {"tested": len(x), **Counter(study(s, 99)["result"] for s in x)} for name, x in sets.items()}
    return {"symbols_each": N, "results": out, "not_run": ["undeciphered scripts: no openly licensed text was confirmed", "real radio recordings", "real natural recordings"],
            "lesson": "Drift with no sender is called 'has order' just as human language is. Order alone is not evidence of a message."}


if __name__ == "__main__":
    result = main(sys.argv[1])
    (Path(__file__).parent / "false-alarms.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))
