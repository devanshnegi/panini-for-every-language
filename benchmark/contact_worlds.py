"""Test signals/first_contact.py on made-up senders with random hidden codes.

Usage: python benchmark/contact_worlds.py [--worlds 60] [--seed 5000]
The learner runs as a separate process that cannot open files, use the network or start programs. It gets the scenes
and signals as text, with random names. The code stays here, and is used only to mark the answers.
"""
import argparse
import json
import random
import subprocess
import sys
from multiprocessing.pool import ThreadPool
from pathlib import Path

LEARNER = Path(__file__).resolve().parent.parent / "signals" / "first_contact.py"
LOCK = """import sys, json, random
code = compile(sys.argv[1], "learner", "exec"); sys.argv = ["learner"]
def guard(event, args):
    if event in ("open", "import") or event.startswith(("socket", "subprocess", "os.", "ctypes")):
        raise PermissionError("blocked: " + event)
sys.addaudithook(guard)
exec(code, {"__name__": "__main__"})"""
HAS_MEANING = {"one symbol each": {}, "10% wrong symbols": {"noise": 0.1}, "20% wrong symbols": {"noise": 0.2}, "40% wrong symbols": {"noise": 0.4},
               "two-symbol words": {"length": 2}, "two words for each thing": {"words": 2}, "extra empty symbols": {"filler": 3}, "repeats to show how many": {"repeats": True}}
NO_MEANING = ("random symbols", "random, some symbols common", "a repeating pattern", "real signals, wrong scenes")


def world(kind, seed, n=200, tests=100):
    rng = random.Random(f"{kind}/{seed}")
    o = HAS_MEANING.get(kind, {})
    things = [f"t{rng.randrange(10 ** 9)}" for _ in range(rng.randint(5, 10))]
    alphabet = [f"x{rng.randrange(10 ** 9)}" for _ in range(rng.randint(24, 40))]
    length, spare = o.get("length", 1), alphabet[-4:]
    if length == 1:
        pool = [(s,) for s in alphabet[:-4]]
    else:
        pool = [(a, b) for a in alphabet[:8] for b in alphabet[:8] if a != b]  # few symbols, so they are shared between words
    rng.shuffle(pool)
    each = o.get("words", 1)
    code = {t: pool[i * each:(i + 1) * each] for i, t in enumerate(things)}
    order = rng.sample(things, len(things))
    weights = [1 / (i + 1) for i in range(len(alphabet))]

    def signal(scene, i):
        if kind == "random symbols":
            return rng.choices(alphabet, k=rng.randint(2, 6))
        if kind == "random, some symbols common":
            return rng.choices(alphabet, weights, k=rng.randint(2, 6))
        if kind == "a repeating pattern":
            return [alphabet[(i + k) % 7] for k in range(4)]
        out = []
        for t in sorted(scene, key=order.index):
            for _ in range(scene[t] if o.get("repeats") else 1):
                out += rng.choice(code[t])
        for _ in range(rng.randint(0, o.get("filler", 0))):
            out.insert(rng.randint(0, len(out)), rng.choice(spare))
        return [rng.choice(alphabet) if rng.random() < o.get("noise", 0) else s for s in out]
    scenes = [{t: rng.randint(1, 4) for t in rng.sample(things, rng.randint(1, 3))} for _ in range(n + tests)]
    signals = [signal(s, i) for i, s in enumerate(scenes)]
    if kind == "real signals, wrong scenes":
        rng.shuffle(signals)
    rows = [{"in_view": s, "signal": x} for s, x in zip(scenes, signals)]
    return rows[:n], rows[n:], code


def ask(rows, new):
    """Run the learner in its locked process."""
    text = json.dumps({"observations": rows, "describe": [r["signal"] for r in new]})
    done = subprocess.run([sys.executable, "-I", "-S", "-c", LOCK, LEARNER.read_text(encoding="utf-8")], input=text, capture_output=True, text=True, env={}, cwd="/")
    if done.returncode:
        raise RuntimeError(done.stderr[-500:])
    return json.loads(done.stdout)


def mark(job):
    kind, seed = job
    rows, new, code = world(kind, seed)
    got = ask(rows, new)
    right = sum(all(tuple(f) in code[t] or len(f) == 1 and any(f[0] in w for w in code[t]) for f in m["signs"]) for t, m in got["meanings"].items()) if kind in HAS_MEANING else 0
    said = [(t in d, t in r["in_view"]) for r, d in zip(new, got["described"]) for t in code]
    return kind, {"things": len(code), "claimed": len(got["meanings"]), "right": right, "number": got["repeating_shows_how_many"],
                  "found": sum(a and b for a, b in said), "present": sum(b for _, b in said), "false": sum(a and not b for a, b in said), "absent": sum(not b for _, b in said)}


def measure(worlds, seed):
    out = {}
    with ThreadPool(4) as pool:
        rows = pool.map(mark, [(k, seed + i) for k in [*HAS_MEANING, *NO_MEANING] for i in range(worlds)])
    for kind in [*HAS_MEANING, *NO_MEANING]:
        v = [r for k, r in rows if k == kind]
        s = lambda key: sum(r[key] for r in v)
        out[kind] = {"worlds": worlds, "should_find_meaning": kind in HAS_MEANING, "worlds_with_a_claim": sum(r["claimed"] > 0 for r in v), "things": s("things"), "claimed": s("claimed"),
                     "claims_right": s("right"), "missed_on_new_signals": round(100 - 100 * s("found") / s("present"), 1), "false_alarms_on_new_signals": round(100 * s("false") / s("absent"), 1),
                     "said_repeating_shows_how_many": s("number")}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--worlds", type=int, default=60)
    ap.add_argument("--seed", type=int, default=5000)
    a = ap.parse_args()
    print(json.dumps(measure(a.worlds, a.seed), indent=1))
