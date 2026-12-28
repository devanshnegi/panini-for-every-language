"""Work out what an unknown sender's signals go with, from scenes both sides can see. No AI.

Usage: python signals/first_contact.py < observations.json
Input:  {"observations": [{"in_view": {"rock": 2}, "signal": ["a", "b"]}, ...], "describe": [["a"], ...]}
Output: a tested idea for each thing, and for each signal in "describe" the things it seems to mention.
This file holds only the learner. The made-up senders used to test it are in benchmark/contact_worlds.py, and the
learner never sees their code. It has been tested on made-up senders only, never on a real unknown signal.
"""
import json
import random
import sys

SHUFFLES, FLOOR, GAIN, PARTS = 99, 0.70, 0.05, 3


def features(signal):
    """Single symbols, and pairs of neighbours, since a word may be longer than one symbol."""
    return {(s,) for s in signal} | set(zip(signal, signal[1:]))


def masks(signals):
    out = {}
    for i, s in enumerate(signals):
        for f in features(s):
            out[f] = out.get(f, 0) | 1 << i
    return out


def balanced(found, here, every):
    """How often "found" is right about what is in view, counting present and absent equally."""
    away = every & ~here
    return ((found & here).bit_count() / here.bit_count() + (away & ~found).bit_count() / away.bit_count()) / 2


def learn(here, seen, every):
    """The signs that go best with one thing: one sign, or a few that share the work."""
    signs, found, best = [], 0, 0.5
    while len(signs) < PARTS:
        top = max(((balanced(found | m, here, every), -len(f), f) for f, m in seen.items() if f not in signs), default=None)
        if top is None or top[0] < best + (GAIN if signs else 0):
            break
        best, found = top[0], found | seen[top[2]]
        signs.append(top[2])
    return signs


def study(observations, seed=0):
    n, cut = len(observations), len(observations) * 2 // 3
    signals = [o["signal"] for o in observations]
    teach, test = masks(signals[:cut]), masks(signals[cut:])
    every = ((1 << cut) - 1, (1 << n - cut) - 1)
    things = sorted({t for o in observations for t in o["in_view"]})

    def run(order):
        out = {}
        for t in things:
            here = [sum(1 << i for i, k in enumerate(part) if t in observations[k]["in_view"]) for part in (order[:cut], order[cut:])]
            if all(h.bit_count() >= 3 and (e & ~h).bit_count() >= 3 for h, e in zip(here, every)):
                signs, found = learn(here[0], teach, every[0]), 0
                for f in signs:
                    found |= test.get(f, 0)
                out[t] = (signs, balanced(found, here[1], every[1]))
        return out
    real, rng, luck = run(list(range(n))), random.Random(seed), [FLOOR]
    for _ in range(SHUFFLES):  # pair signals with the wrong scenes: any success is luck
        order = list(range(n))
        rng.shuffle(order)
        luck.append(max((v for _, v in run(order).values()), default=0))
    bar, kept = max(luck), {}
    for t, (signs, v) in real.items():
        if v > bar:
            kept[t] = {"signs": [list(f) for f in signs], "right_on_new_scenes": round(100 * v)}
    counts = [(o["in_view"][t], sum(tuple(o["signal"][i:i + len(f)]) == f for f in map(tuple, k["signs"]) for i in range(len(o["signal"]))))
              for o in observations[cut:] for t, k in kept.items() if t in o["in_view"]]
    many = len(counts) >= 20 and len({m for m, _ in counts}) > 1 and sum(a == b for a, b in counts) / len(counts) >= 0.8
    todo = [t for t in things if t not in kept]
    return {"level": 4 if kept else 0, "meanings": kept, "no_meaning_found_for": todo, "repeating_shows_how_many": many, "bar_set_by_shuffled_pairs": round(100 * bar),
            "next": f"Show {todo[0]} alone, then the same scene without it." if todo else "Show two known things in both orders, to learn whether order matters.",
            "note": "Tested guesses about what a sign goes with. Not proof of a language, or of what the sender intends."}


def describe(result, signal):
    has = features(signal)
    return sorted(t for t, k in result["meanings"].items() if any(tuple(f) in has for f in k["signs"]))


def main():
    data = json.load(sys.stdin)
    result = study(data["observations"])
    print(json.dumps({**result, "described": [describe(result, s) for s in data.get("describe", [])]}))


if __name__ == "__main__":
    main()
