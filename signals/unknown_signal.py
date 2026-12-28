"""Study patterns in a signal nobody can read: python signals/unknown_signal.py FILE

It compares the signal with shuffled copies of itself. It cannot say that a signal is a language, a message or intelligent.
"""
import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

ORDINARY = ["interference from our own equipment", "a natural process, such as a spinning star", "the file's own format or compression", "a mistake in recording"]


def order_score(s, step=1):
    """How much one symbol tells you about the one a few steps later, in bits. Always at least a little above zero by chance."""
    pairs = list(zip(s, s[step:]))
    a, b, both, n = Counter(x for x, _ in pairs), Counter(y for _, y in pairs), Counter(pairs), len(pairs)
    return sum(c / n * math.log2(c * n / (a[x] * b[y])) for (x, y), c in both.items())


def study(symbols, shuffles=199, seed=1):
    s = list(symbols)[:20000]
    kinds = Counter(s)
    out = {"length": len(s), "different_symbols": len(kinds), "cannot_say": "whether it is a language, a message or intelligent", "check_first": ORDINARY}
    if len(s) < 200 or len(kinds) < 2:
        return {**out, "result": "not enough to study", "why": "At least 200 symbols of at least two kinds are needed."}
    entropy = -sum(c / len(s) * math.log2(c / len(s)) for c in kinds.values())
    out["bits_per_symbol"], out["most_possible"] = round(entropy, 2), round(math.log2(len(kinds)), 2)
    # A strict repeat: the same block again and again.
    top = min(len(s) // 3, 2000)
    chance = sum((c / len(s)) ** 2 for c in kinds.values())
    same = {k: sum(x == y for x, y in zip(s, s[k:])) / (len(s) - k) for k in range(1, top + 1)}
    # How far above chance the match is, where 1 is a perfect repeat.
    period = next((k for k in same if (same[k] - chance) / (1 - chance) > 0.8), None)
    part, rng = s[:4000], random.Random(seed)
    real, beaten = order_score(part), 0
    copy = part[:]
    for _ in range(shuffles):
        rng.shuffle(copy)
        beaten += order_score(copy) >= real
    out["chance_of_this_much_order_in_a_shuffle"] = round((beaten + 1) / (shuffles + 1), 4)
    if period:
        return {**out, "result": "repeats", "repeats_every": period, "why": "The same block returns again and again. Many natural and man-made things do this, including spinning stars."}
    if beaten / shuffles < 0.01:
        return {**out, "result": "has order", "why": "Neighbouring symbols are linked more than in shuffled copies. Text, music, weather and computer files all do this."}
    return {**out, "result": "no order found", "why": "It looks like its shuffled copies. Noise looks like this. So do encrypted messages, so this does not rule out a message."}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    data = Path(p.parse_args().file).read_bytes()
    try:
        data = data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    print(json.dumps(study(data), ensure_ascii=False, indent=1))
