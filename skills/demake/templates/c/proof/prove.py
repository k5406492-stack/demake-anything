#!/usr/bin/env python3
"""Plays the ROMs with no window and checks them:  python proof/prove.py [consoles] [--runs 4] [--seconds 40] [--seed 100]

    python proof/prove.py --pc --runs 200       no console: only the rules on this computer against the original. Do this first

For each run it presses keys, reads back what the game really did on every frame, gives the same keys to the rules on the PC and
to the original, and compares. Runs, consoles and seeds are independent and go side by side. Results: proof/result.json.

Yours to change: original.py (or ORIGINAL below), REACH, TOLERANCE, and choose() in player.c, which plays well where random keys do not.
A game that builds up slowly needs longer runs: --seconds 300."""
import argparse, json, os, random, re, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
import make, play

ORIGINAL = [sys.executable, str(ROOT / "proof/original.py")]      # a program that runs the original's own rules. See original.py
# Values that need not be the same to the last bit, and how far off they may be. Everything else original.py prints must be equal.
TOLERANCE = {}
# What the runs must have come across, or the proof says little. Each looks at one state, from the ROM.
REACH = {"a point is scored": lambda s: s["score"] > 0}
UP, RIGHT, DOWN, LEFT, ACT, START = 1, 2, 4, 8, 16, 32
BUTTONS = {UP: "UP", RIGHT: "RIGHT", DOWN: "DOWN", LEFT: "LEFT", ACT: "A", START: "START"}
OTHER = dict(sms={ACT: "1", START: None}, gg={ACT: "2"}, md={ACT: "A"})       # where a console's button differs. None: it has none
LINES = dict(gba=228, gb=154, gbc=154)                            # the rest have 262
LAYOUT, SAVES = None, True                                        # LAYOUT: names of the telemetry's words, if there is no rules/rules.h


# ---- players. Keys as {frame: action bits}. Frame 1 is power-on; the game starts some frames later.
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
def plans(number, seed, frames, first):
    """The keys of a run's two parts. Odd runs press at random; the others are played by player.c, some of them badly now and then."""
    rng = random.Random(seed)
    if number % 2 or LAYOUT: return [mash(rng, frames), mash(rng, frames)]
    said = subprocess.run([str(ROOT / "out/proof/player.exe"), str(seed), str((0, 15, 40)[number // 2 % 3]), str(frames), *map(str, first)], capture_output=True, text=True, check=True).stdout; out = [{}, {}]
    for l in said.splitlines(): part, f, keys = map(int, l.split()); out[part][f] = keys
    return out
def first_frames(x, folder):
    """The frame whose keys the first tick uses, without and with a save. It differs between consoles and changes with every build."""
    folder.mkdir(parents=True, exist_ok=True); card = folder / "probe.sav"; card.unlink(missing_ok=True); out = []; f = 150
    for _ in range(2):
        rows = [state(r[1:], x == "md") for r in play.run(make.rom(x), f + 10, folder, keys={f: {"DOWN"}}, telemetry=True, save=card if SAVES else None)]; s = next((s for s in rows if s["held"]), None)
        if s is None: raise RuntimeError(f"{x}: a key pressed on frame {f} never arrived. Is the game running by then?")
        out.append(f + 1 - s["tick"])
    return out


# ---- reading the state
SIZE = dict(u8="B", s8="b", u16="H", s16="h", u32="I", s32="i")
def layout():
    """[(name, format, how many)] from game_t in rules.h."""
    text = re.sub(r"/\*.*?\*/", "", (ROOT / "rules/rules.h").read_text(encoding="utf-8"), flags=re.S); out = []
    values = {k: int(v) for k, v in re.findall(r"#define\s+(\w+)\s+(\d+)\s", text)}
    for kind, names in re.findall(r"(\w+)\s+([^;]+);", re.search(r"typedef struct \{([^}]*)\} game_t;", text)[1]):
        for n in names.split(","): name, _, many = n.strip().partition("["); many = many.rstrip("]"); out.append((name, SIZE[kind], (values[many] if many in values else int(many)) if many else 0))
    size = struct.calcsize("<" + "".join(f"{n or 1}{k}" for _, k, n in out))
    if size % 4 or size > 256: sys.exit(f"game_t has {size} bytes. It must be a multiple of 4, and at most 256: add a u8 spare[{-size % 4}]" if size % 4 else f"game_t has {size} bytes, and 256 is the most")
    return out
if LAYOUT is None:
    FIELDS = layout(); FORMAT = "".join(f"{n or 1}{k}" for _, k, n in FIELDS); assert struct.calcsize("<" + FORMAT) == struct.calcsize("@" + FORMAT), "game_t has gaps: put bigger numbers first"
def state(words, big=False):
    """Telemetry words to {name: value}."""
    if LAYOUT: s = {n: v - (v >> 31 << 32) for n, v in zip(LAYOUT.split(), (w & 0xffffffff for w in words))}; s["load"] = words[-1]; return s
    v = iter(struct.unpack((">" if big else "<") + FORMAT, struct.pack(f"{'>' if big else '<'}{len(words)}I", *(w & 0xffffffff for w in words))))
    return {name: [next(v) for _ in range(n)] if n else next(v) for name, _, n in FIELDS}


def compiler():
    zig = os.environ.get("ZIG") or shutil.which("zig")
    return [zig, "cc"] if zig else [shutil.which("cc") or shutil.which("gcc") or sys.exit("no C compiler: set ZIG, or install one")]
def build_player():
    if not LAYOUT: (ROOT / "out/proof").mkdir(parents=True, exist_ok=True); subprocess.run([*compiler(), "-O2", "-I", str(ROOT / "rules"), str(ROOT / "proof/player.c"), "-o", str(ROOT / "out/proof/player.exe")], check=True)


def rules_on_pc(sources=None, out=None):
    """Builds rules/ for this computer. Returns the program."""
    if LAYOUT:
        if subprocess.run(["cargo", "build", "--release", "-q", "--features", "host", "--bin", "trace"], cwd=ROOT / "sim").returncode: sys.exit("the rules do not build")
        return ROOT / ("sim/target/release/trace" + (".exe" if os.name == "nt" else ""))
    out = Path(out or ROOT / "out/proof/trace.exe"); out.parent.mkdir(parents=True, exist_ok=True); folder = Path(sources or ROOT / "rules")
    p = subprocess.run([*compiler(), "-O2", "-Wall", "-Wextra", *sorted(map(str, folder.glob("*.c"))), "-o", str(out)], capture_output=True, text=True)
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
    names = BUTTONS | OTHER.get(x, {}); both = plans(number, seed, frames, first); lines, rom_states, late, wrong, loads, keys_used = [], [], 0, 0, [], 0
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


def on_pc(job):
    number, seed, ticks, trace = job; lines = []
    for part, plan in enumerate(plans(number, seed, ticks, (1, 1))[:2 if SAVES else 1]):
        lines.append("P" if part else "B"); held = 0
        for t in range(1, ticks): now = plan.get(t, held); lines.append(f"K {now} {now & ~held}"); held = now
    r = dict(different=0, first="", gaps={}); mine = ask(trace, lines); differ(mine, ask(ORIGINAL, lines), r); return len(lines), r, [n for n, f in REACH.items() if any(f(s) for s in mine)]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("consoles", nargs="*"); a.add_argument("--runs", type=int, default=4); a.add_argument("--seconds", type=int, default=40); a.add_argument("--seed", type=int, default=100); a.add_argument("--pc", action="store_true"); o = a.parse_args(); workers = max(2, (os.cpu_count() or 4) - 2)
    if o.pc:
        trace = rules_on_pc(); build_player()
        with ThreadPoolExecutor(workers) as pool: got = list(pool.map(on_pc, [(n, o.seed + n, o.seconds * 60, trace) for n in range(o.runs)]))
        bad = sum(r["different"] for _, r, _ in got); print(f"{o.runs} runs, {sum(g[0] for g in got)} ticks, {bad} not as the original"); [print(f"     run {n}: {r['first']}") for n, (_, r, _) in enumerate(got) if r["first"]]
        for k in TOLERANCE: print(f"     {k}: at most {max(r['gaps'].get(k, 0) for _, r, _ in got):g} apart, {TOLERANCE[k]:g} allowed")
        unseen = [n for n in REACH if not any(n in g[2] for g in got)]; [print(f"     never seen: {n}") for n in unseen]; print("FAILED" if bad or unseen else "PASSED"); sys.exit(bool(bad or unseen))
    names = o.consoles or make.CONSOLES; missing = [str(make.rom(x)) for x in names if not make.rom(x).exists()]
    if missing: sys.exit(f"no {', '.join(missing)}. Run python make.py")
    trace = rules_on_pc(); build_player(); result, good = {}, True
    with ThreadPoolExecutor(workers) as pool: first = dict(zip(names, pool.map(lambda x: first_frames(x, ROOT / "out/proof" / f"probe-{x}"), names))); got = list(pool.map(one, [(x, n, o.seed + n, o.seconds * 60, trace, first[x]) for x in names for n in range(o.runs)]))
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
