#!/usr/bin/env python3
"""Plays the ROMs with no window and checks them:  python proof/prove.py [consoles] [--runs 4] [--seconds 40] [--seed 100]

For each run it presses keys, reads back what the game really did on every frame, gives the same keys to the rules on the PC and
to the original, and compares. Runs, consoles and seeds are independent and go side by side. Results: proof/result.json.

Yours to change: original.py (or ORIGINAL below), TOLERANCE, REACH, and a player that plays well."""
import argparse, json, os, random, re, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
import make, play

ORIGINAL = ["node", str(ROOT / "proof/original.js")]              # runs the original's own index.js. See there
# Values that need not be the same to the last bit, and how far off they may be. Everything else original.py prints must be equal.
TOLERANCE = {}
# What the runs must have come across, or the proof says little. Each looks at one state, from the ROM.
KINDS = lambda s: [k for k in s["kind"][:s["many"]]]
REACH = {
    "a crash": lambda s: s["crashed"], "a new best score on show": lambda s: s["hi"] > 0 and s["crashed"] and s["hi"] == s["shown"], "100 points, and their sound": lambda s: s["sound"] & 4,
    "the score blinking": lambda s: not s["painted"], "night": lambda s: s["night"], "a second night": lambda s: s["phase"] == 2 and s["night"], "top speed": lambda s: s["speed"] == 7001,
    "three small cactuses": lambda s: 12 in [k & 15 for k in KINDS(s)], "three large cactuses": lambda s: 13 in [k & 15 for k in KINDS(s)], "a bird": lambda s: 2 in [k & 3 for k in KINDS(s)],
    "a crash into a bird": lambda s: s["crashed"] and s["kind"][0] & 3 == 2, "a duck": lambda s: s["ducking"], "a jump and a duck at once": lambda s: s["ducking"] and s["jumping"], "a crash in a duck": lambda s: s["crashed"] and s["ducking"],
    "a pause": lambda s: s["paused"], "the opening": lambda s: s["intro"], "five clouds": lambda s: s["clouds"] == 5, "a best score from the cartridge": lambda s: s["waiting"] and s["best"] > 0}
UP, RIGHT, DOWN, LEFT, ACT, START = 1, 2, 4, 8, 16, 32
BUTTONS = {UP: "UP", RIGHT: "RIGHT", DOWN: "DOWN", LEFT: "LEFT", ACT: "A", START: "START"}
OTHER = dict(sms={ACT: "1", START: None}, gg={ACT: "2"}, md={ACT: "A"})       # where a console's button differs. None: it has none
LINES = dict(gba=228, gb=154, gbc=154)                            # the rest have 262
LAYOUT, SAVES = None, True                                        # LAYOUT: names of the telemetry's words, if there is no rules/rules.h


# ---- players. Each returns {frame: action bits}. Frame 1 is power-on; the game starts some frames later.
def mash(rng, frames):
    """Presses at random. It finds the corners you did not think of."""
    out, f = {}, 60
    while f < frames - 60:
        keys = rng.choice((UP, RIGHT, DOWN, LEFT)) if rng.random() < .8 else 0
        if rng.random() < .3: keys |= rng.choice((UP, DOWN) if keys & (LEFT | RIGHT) else (LEFT, RIGHT))        # never two opposite ones: a real pad cannot
        if rng.random() < .4: keys |= ACT
        out[f] = keys; f += rng.randint(3, 50)
        if rng.random() < .5: out[f] = 0; f += rng.randint(2, 20)
    out[f] = 0; return out
def careful(seed, frames, first, sloppy):
    """player.c plays on the PC, both parts, and the console gets the same keys on the same ticks. Returns two plans."""
    got = subprocess.run([str(ROOT / "out/proof/player.exe"), str(seed), str(sloppy), str(frames), *map(str, first)], capture_output=True, text=True, check=True).stdout; out = [{}, {}]
    for l in got.splitlines(): part, f, keys = map(int, l.split()); out[part][f] = keys
    return out
def plans(number, seed, frames, first):
    """Every fourth run presses at random; the others play well, some of them now and then too late."""
    if number % 4 == 3: rng = random.Random(seed); return [mash(rng, frames), mash(rng, frames)]
    return careful(seed, frames, first, (0, 15, 40)[number % 4])
def first_frames(x, seed_folder):
    """The frame whose keys the first tick uses, without and with a save. It changes with every build."""
    card = seed_folder / "probe.sav"; card.unlink(missing_ok=True); out = []
    for _ in range(2):
        rows = play.run(make.rom(x), 130, seed_folder, keys={100: {"DOWN"}}, telemetry=True, save=card); s = next(state(r[1:], x == "md") for r in rows if state(r[1:], x == "md")["held"]); out.append(101 - s["tick"])
    return out


# ---- reading the state
SIZE = dict(u8="B", s8="b", u16="H", s16="h", u32="I", s32="i")
def layout():
    """[(name, format, how many)] from game_t in rules.h."""
    text = re.sub(r"/\*.*?\*/", "", (ROOT / "rules/rules.h").read_text(encoding="utf-8"), flags=re.S); out = []
    values = {k: int(v) for k, v in re.findall(r"#define\s+(\w+)\s+(\d+)\s", text)}
    for kind, names in re.findall(r"(\w+)\s+([^;]+);", re.search(r"typedef struct \{([^}]*)\} game_t;", text)[1]):
        for n in names.split(","): name, _, many = n.strip().partition("["); many = many.rstrip("]"); out.append((name, SIZE[kind], (values[many] if many in values else int(many)) if many else 0))
    return out
if LAYOUT is None:
    FIELDS = layout(); FORMAT = "".join(f"{n or 1}{k}" for _, k, n in FIELDS); assert struct.calcsize("<" + FORMAT) == struct.calcsize("@" + FORMAT), "game_t has gaps: put bigger numbers first"
def state(words, big=False):
    """Telemetry words to {name: value}."""
    if LAYOUT: s = {n: v - (v >> 31 << 32) for n, v in zip(LAYOUT.split(), (w & 0xffffffff for w in words))}; s["load"] = words[-1]; return s
    v = iter(struct.unpack((">" if big else "<") + FORMAT, struct.pack(f"{'>' if big else '<'}{len(words)}I", *(w & 0xffffffff for w in words))))
    return {name: [next(v) for _ in range(n)] if n else next(v) for name, _, n in FIELDS}


def rules_on_pc(sources=None, out=None):
    """Builds rules/ for this computer. Returns the program."""
    if LAYOUT:
        if subprocess.run(["cargo", "build", "--release", "-q", "--features", "host", "--bin", "trace"], cwd=ROOT / "sim").returncode: sys.exit("the rules do not build")
        return ROOT / ("sim/target/release/trace" + (".exe" if os.name == "nt" else ""))
    zig = os.environ.get("ZIG") or shutil.which("zig"); cc = [zig, "cc"] if zig else [shutil.which("cc") or shutil.which("gcc") or sys.exit("no C compiler: set ZIG, or install one")]
    out = Path(out or ROOT / "out/proof/trace.exe"); out.parent.mkdir(parents=True, exist_ok=True); folder = Path(sources or ROOT / "rules")
    p = subprocess.run([*cc, "-O2", "-Wall", "-Wextra", *sorted(map(str, folder.glob("*.c"))), "-o", str(out)], capture_output=True, text=True)
    if p.returncode or "warning" in p.stderr: print(p.stderr)
    if p.returncode: raise RuntimeError("the rules do not build")
    return out


def ask(program, lines):
    """Gives a program lines, returns the state after each."""
    p = subprocess.run([str(c) for c in (program if isinstance(program, list) else [program])], input="\n".join(lines) + "\n", capture_output=True, text=True, cwd=ROOT); got = p.stdout.splitlines()
    if p.returncode or len(got) != len(lines): raise RuntimeError(f"{Path(str(program[-1] if isinstance(program, list) else program)).name} answered {len(got)} of {len(lines)} lines. {p.stderr[-1500:]}")
    value = lambda t: [value(x) for x in t.split(",") if x] if "," in t else float(t) if "." in t or "e" in t else int(t)
    return [state([int(w, 16) for w in l.split()[1:]]) if l.startswith("W") else {k: value(v) for k, v in (p.split("=") for p in l.split())} for l in got]


def differ(a, b, r):
    """Compares lists of states by the names both have. Adds to r: the number that differ, the first one, and the widest gap."""
    for i, (x, y) in enumerate(zip(a, b)):
        bad = []
        for k in x.keys() & y.keys() - {"load"}:
            if k in TOLERANCE: gap = max(abs(p - q) for p, q in zip(x[k], y[k])) if isinstance(x[k], list) else abs(x[k] - y[k]); r["gaps"][k] = max(r["gaps"].get(k, 0), gap); same = gap <= TOLERANCE[k]
            else: same = x[k] == y[k]
            if not same: bad.append(k)
        if bad:
            r["different"] += 1
            if not r["first"]: r["first"] = f"state {i}: " + ", ".join(f"{k} {x[k]} / {y[k]}" for k in sorted(bad)[:4])


def one(job):
    x, number, seed, frames, trace, first = job; out = ROOT / f"out/proof/{x}-{number}"; out.mkdir(parents=True, exist_ok=True); card = out / "card.sav"; card.unlink(missing_ok=True)
    names = BUTTONS | OTHER.get(x, {}); lines, rom_states, late, wrong, loads, keys_used = [], [], 0, 0, [], 0
    both = plans(number, seed, frames, first)
    for part in range(2 if SAVES else 1):                         # the second part goes on from the first one's save
        plan = {f: sum(k for k in names if v & k and names[k]) for f, v in both[part].items()}
        rows = play.run(make.rom(x), frames, out, keys={f: {names[k] for k in names if v & k} for f, v in plan.items()}, telemetry=True, save=card if SAVES else None)
        rows = [(r[0], state(r[1:], x == "md")) for r in rows]; start = next((i for i, r in enumerate(rows) if 1 <= r[1]["tick"] <= 3), None)
        if start is None: return x, dict(error=f"run {number}: the game never got to its first tick")
        rows = rows[start:]; late += sum(b[1]["tick"] != a[1]["tick"] + 1 for a, b in zip(rows, rows[1:])); loads += [s["load"] for _, s in rows[2:]]
        at = dict(rows); points = sorted(plan)                    # in the middle of each planned press, the game must have seen just those keys
        for a, b in zip(points, points[1:] + [frames]): wrong += sum(at[f]["held"] != plan[a] for f in range(a + 2, b) if f in at); keys_used += bool(plan[a])
        seen = {}; [seen.setdefault(s["tick"], s) for _, s in rows]; rows = [seen[t] for t in sorted(seen)]
        lines += ["P" if part else "B"] + ["K 0 0"] * (rows[0]["tick"] - 1); rom_states += [None] * rows[0]["tick"]        # the very first ticks can pass before the player looks
        for s in rows: lines.append(f"K {s['held']} {s['pressed']}"); rom_states.append(s)
    (out / "keys.txt").write_text("\n".join(lines) + "\n"); (out / "states.json").write_text(json.dumps(rom_states))
    r = dict(different=0, first="", gaps={}); own = dict(different=0, first="", gaps={}); pc, original = ask(trace, lines), ask(ORIGINAL, lines)
    pairs = lambda other: zip(*[(a, b) for a, b in zip(rom_states, other) if a]); differ(*pairs(original), r); exact(pairs(pc), own)
    return x, dict(states=len([s for s in rom_states if s]), keys=keys_used, late=late, wrong=wrong, load=max(loads), original=r, rules=own, reached=[n for n, f in REACH.items() if any(f(s) for s in rom_states if s)])


def exact(pairs, r):
    """ROM and PC run the same rules: they must agree to the last bit, whatever TOLERANCE says."""
    for i, (a, b) in enumerate(zip(*pairs)):
        bad = [k for k in a.keys() & b.keys() - {"load"} if a[k] != b[k]]
        if bad: r["different"] += 1; r["first"] = r["first"] or f"state {i}: " + ", ".join(f"{k} {a[k]} / {b[k]}" for k in sorted(bad)[:4])


def main():
    import many
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("consoles", nargs="*"); a.add_argument("--runs", type=int, default=16); a.add_argument("--seconds", type=int, default=150); a.add_argument("--seed", type=int, default=100); o = a.parse_args()
    names = o.consoles or make.CONSOLES; missing = [str(make.rom(x)) for x in names if not make.rom(x).exists()]
    if missing: sys.exit(f"no {', '.join(missing)}. Run python make.py")
    trace = rules_on_pc(); many.build_player(); first = {x: first_frames(x, ROOT / "out/proof") for x in names}; jobs = [(x, n, o.seed + n, o.seconds * 60, trace, first[x]) for x in names for n in range(o.runs)]; result, good = {}, True
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 2)) as pool: got = list(pool.map(one, jobs))
    print(f"{'':5}{'states':>8}{'keys':>6}{'not as original':>17}{'not as rules':>14}{'wrong keys':>12}{'late':>6}{'busiest':>10}")
    for x in names:
        mine = [r for n, r in got if n == x]; bad = [r["error"] for r in mine if "error" in r]
        if bad: print(f"{x:5}{bad[0]}"); good = False; continue
        t = {k: sum(r[k] for r in mine) for k in ("states", "keys", "late", "wrong")}; t["different"] = sum(r["original"]["different"] for r in mine); t["rules_different"] = sum(r["rules"]["different"] for r in mine)
        t["busiest"] = max(r["load"] for r in mine); t["lines"] = LINES.get(x, 262); t["gaps"] = {k: max(r["original"]["gaps"].get(k, 0) for r in mine) for k in TOLERANCE}; t["not_reached"] = [n for n in REACH if not any(n in r["reached"] for r in mine)]; result[x] = t
        print(f"{x:5}{t['states']:8}{t['keys']:6}{t['different']:17}{t['rules_different']:14}{t['wrong']:12}{t['late']:6}" + (f"{t['busiest']:6}/{t['lines']}" if x != "nes" else "         -"))
        for n, r in enumerate(mine):
            for who in ("original", "rules"):
                if r[who]["first"]: print(f"     run {n}, {x} / {who}, {r[who]['first']}")
        for k, v in t["gaps"].items(): print(f"     {k}: at most {v:g} apart, {TOLERANCE[k]:g} allowed")
        for n in t["not_reached"]: print(f"     never seen: {n}")
        good &= not (t["different"] or t["rules_different"] or t["wrong"] or t["late"] or t["not_reached"])
    (ROOT / "proof/result.json").write_text(json.dumps(dict(seed=o.seed, runs=o.runs, seconds=o.seconds, consoles=result), indent=1) + "\n", newline="\n"); print("PASSED" if good else "FAILED"); sys.exit(not good)


if __name__ == "__main__": main()
