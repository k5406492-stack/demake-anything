#!/usr/bin/env python3
"""Plays the ROM with no window and checks it:  python proof/prove.py [--runs 24] [--seconds 300] [--seed 300]

    python proof/prove.py --pc --runs 40        no console: only the rules on this computer against the original
    python proof/many.py                        the same, longer, and everything in the world instead of a sum of it

Each run has two parts, with the power switched off in between. It presses buttons, reads back what the game really did on every tick, gives
the same buttons to the rules on the PC and to the original's own program (proof/original.js), and compares. Results: proof/result.json.

Now and then a picture takes longer than a sixtieth of a second. The next one then takes the step that is missing too, with the same buttons, so
no time is lost; what the game was like in between is not seen, but every later number depends on it."""
import argparse, json, os, random, re, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
import make, play

ORIGINAL = ["node", str(ROOT / "proof/original.js")]           # a program that runs the original's own code
# Values that need not be the same to the last bit, and how far off they may be. Everything else original.py prints must be equal.
TOLERANCE = {}
# What the runs must have come across, or the proof says little. Each looks at one state, from the ROM.
won = lambda n: lambda s: s["won"] >> n & 1
heard = lambda n: lambda s: s["sound"] >> n & 1
place = lambda x, y: lambda s: s["there"] and x <= s["x"] >> 4 < x + 30 and y <= s["y"] >> 4 < y + 14
REACH = {**{f"the achievement {n}": won(i) for n, i in dict(warrior=1, wild=2, rats=3, talk=4, armour=5, shore=7, coward=8, alive=14, power=18, science=19, underground=6, tomb=9, skulls=10, desert=12, hot=16, hero=17, singer=20).items()},
         **{f"the sound {n}": heard(i) for i, n in enumerate("loot hit hurt heal revive death power won kill noloot teleport chest talk talked".split())},
         **{f"the {n}": place(*at) for n, at in {"king's hall": (112, 132), "coder's room": (140, 132), "crab cave": (112, 156), "rat cellar": (140, 276), "scientist's house": (112, 288), "cave": (140, 300)}.items()},
         "the village": lambda s: s["music"] == 1, **{f"the music of the {n}": (lambda i: lambda s: s["music"] == i)(i) for i, n in enumerate("beach forest cave desert lava king".split(), 2)}, "a sliding screen": lambda s: s["sliding"], "a second sword": lambda s: s["weapon"] == 2, "an axe": lambda s: s["weapon"] == 3,
         "leather armour": lambda s: s["armor"] == 2, "mail armour": lambda s: s["armor"] == 3, "plate armour": lambda s: s["armor"] == 4, "ruby armour": lambda s: s["armor"] == 5, "golden armour": lambda s: s["armor"] == 6, "a magic sword": lambda s: s["weapon"] == 5, "a blazing sword": lambda s: s["weapon"] == 6, "the ultimate sword": lambda s: s["weapon"] == 7, "back after the power was off": lambda s: s["note"] == 2, "everything in flames": lambda s: s["power"]}
OWN = {"load", "steps", "steps_before", "held_before", "dark"}      # filled in by the console's own code
LOST_ALLOWED = .0001                                             # and so many of the steps may never be made up for (a step longer than six pictures)
LATE_ALLOWED = .05                                                # so many of the pictures may be late
UP, RIGHT, DOWN, LEFT, ACT, START = 1, 2, 4, 8, 16, 32
BUTTONS = {UP: "UP", RIGHT: "RIGHT", DOWN: "DOWN", LEFT: "LEFT", ACT: "A", START: "START"}
LAYOUT, SAVES = None, True                                        # LAYOUT: names of the telemetry's words, if there is no rules/rules.h


# ---- players. Odd runs press at random, the others are played by player.c, which goes places
def mash(rng, frames):
    """Presses at random: {frame: action bits}. It finds the corners you did not think of."""
    out, f = {20: START, 24: 0}, 60
    while f < frames - 60:
        keys = rng.choice((UP, RIGHT, DOWN, LEFT)) if rng.random() < .8 else 0
        if rng.random() < .3: keys |= rng.choice((UP, DOWN) if keys & (LEFT | RIGHT) else (LEFT, RIGHT))        # never two opposite ones: a real pad cannot
        if rng.random() < .3: keys |= ACT
        out[f] = keys; f += rng.randint(3, 80)
        if rng.random() < .5: out[f] = 0; f += rng.randint(2, 20)
    out[f] = 0; out[frames - 30] = START; out[frames - 22] = 0; return out                                    # stopped at the end, so that everything is written down
def player(number, seed, ticks, card=None): return [ROOT / "out/proof/player.exe", seed, (4, 0, 4, 1, 4, 2)[number // 2 % 6] if number % 2 == 0 else 3, ticks, "live" if card else 0, *([card] if card else [])]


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
    zig = make.build.zig()
    return [zig, "cc"] if zig else [shutil.which("cc") or shutil.which("gcc") or sys.exit("no C compiler: set ZIG, or install one")]
def build_player():
    if not LAYOUT: (ROOT / "out/proof").mkdir(parents=True, exist_ok=True); subprocess.run([*compiler(), "-O2", "-I", str(ROOT / "rules"), "-I", str(ROOT / "gen"), str(ROOT / "proof/player.c"), "-o", str(ROOT / "out/proof/player.exe")], check=True)


def rules_on_pc(sources=None, out=None):
    """Builds rules/ for this computer. Returns the program."""
    if LAYOUT:
        if subprocess.run(["cargo", "build", "--release", "-q", "--features", "host", "--bin", "trace"], cwd=ROOT / "sim").returncode: sys.exit("the rules do not build")
        return ROOT / ("sim/target/release/trace" + (".exe" if os.name == "nt" else ""))
    out = Path(out or ROOT / "out/proof/trace.exe"); out.parent.mkdir(parents=True, exist_ok=True); folder = Path(sources or ROOT / "rules")
    p = subprocess.run([*compiler(), "-O2", "-Wall", "-Wextra", "-Wno-misleading-indentation", "-I", str(ROOT / "gen"), *sorted(map(str, folder.glob("*.c"))), "-o", str(out)], capture_output=True, text=True)
    if p.returncode or "warning" in p.stderr: print(p.stderr)
    if p.returncode: raise RuntimeError("the rules do not build")
    return out


def ask(program, lines):
    """Gives a program lines, returns the state after each."""
    p = subprocess.run([str(c) for c in (program if isinstance(program, list) else [program])], input="\n".join(lines) + "\n", capture_output=True, text=True, cwd=ROOT); got = p.stdout.splitlines()
    if p.returncode or len(got) != len(lines): raise RuntimeError(f"{Path(str(program[-1] if isinstance(program, list) else program)).name} answered {len(got)} of {len(lines)} lines. {p.stderr[-1500:]}")
    value = lambda t: [value(x) for x in t.split(",") if x] if "," in t else float(t) if "." in t or "e" in t else int(t)
    return [state([int(w, 16) for w in l.split()[1:]]) if l.startswith("W") else {k: value(v) for k, v in (p.split("=") for p in l.split())} for l in got]


def deep(trace, lines):
    """Everything there is in the world, not only what the console reports: where the original and the rules on this computer first differ, or None."""
    a, b = ([l.split("deep=")[-1] for l in subprocess.run([str(c) for c in (*p, "deep")], input="\n".join(lines) + "\n", capture_output=True, text=True, cwd=ROOT).stdout.split("\n")] for p in (ORIGINAL, [trace]))
    return next((i for i in range(len(lines)) if i >= len(a) or i >= len(b) or not a[i] or int(a[i]) != int(b[i] or -1)), None)


def differ(a, b, r):
    """Compares lists of states by the names both have. Adds to r: the number that differ, the first one, and the widest gap."""
    for i, (x, y) in enumerate(zip(a, b)):
        bad = []
        for k in x.keys() & y.keys() - OWN:
            if k in TOLERANCE: gap = max(abs(p - q) for p, q in zip(x[k], y[k])) if isinstance(x[k], list) else abs(x[k] - y[k]); r["gaps"][k] = max(r["gaps"].get(k, 0), gap); same = gap <= TOLERANCE[k]
            else: same = x[k] == y[k]
            if not same: bad.append(k)
        if bad:
            r["different"] += 1
            if not r["first"]: r["first"] = f"state {i}: " + ", ".join(f"{k} {x[k]} / {y[k]}" for k in sorted(bad)[:4])


HEIRS = {4: "king", 8: "king", 12: "skulls", 16: "skulls", 20: "gold"}      # these runs go on from the cartridge of a long game, played on this computer. What was reached in that game does not count
def heir(seed, wish, out):
    """A long game up to the wish: its lines for the programs (the original plays it all, too), and the cartridge it leaves behind."""
    for s in range(seed * 100, seed * 100 + 100):
        said = subprocess.run([str(c) for c in (ROOT / "out/proof/player.exe", s, 4, 300000, "until", 36000, out / "player.sav", wish)], capture_output=True, text=True, check=True).stdout.splitlines()
        if not said[-1].endswith(" -1"): continue
        plan, off, held, lines = {}, set(), 0, ["B"]
        for _, t, k in (map(int, l.split()) for l in said): (off.add(t), plan.__setitem__(t, 0)) if k < 0 else plan.__setitem__(t, k)
        for t in range(int(said[-1].split()[1])):
            if t in off: lines.append("P"); held = 0
            now = plan.get(t, held); lines.append(f"K {now} {now & ~held}"); held = now
        kept = struct.pack(">IHH8B", *struct.unpack("<IHH8B", (out / "player.sav").read_bytes())); card = kept + b"DK01" + struct.pack(">H", 0x5A5A + sum(kept) & 0xffff); (out / "card.sav").write_bytes(b"".join(b"\xff" + bytes([b]) for b in card)); return lines
    raise RuntimeError(f"no game with seed {seed} got to the {wish}")


def one(job):
    x, number, seed, frames, trace = job; out = ROOT / f"out/proof/{x}-{number}"; out.mkdir(parents=True, exist_ok=True); card, mind = out / "card.sav", out / "player.sav"; card.unlink(missing_ok=True); mind.unlink(missing_ok=True)
    gaps, amiss = [], []; lines, rom_states, late, lost, pictures, wrong, keys_used, loads = [], [], 0, 0, 0, 0, 0, []
    if number in HEIRS: lines = heir(seed, HEIRS[number], out); rom_states = [None] * len(lines)
    before_it = len(lines)
    for part in range(2):                                         # the second part goes on from the first one's save
        plan = mash(random.Random(seed * 2 + part), frames) if number % 2 else None; names = lambda v: {n for b, n in BUTTONS.items() if v & b}
        rows = play.run(make.rom(x), frames, out, keys={f: names(v) for f, v in plan.items()} if plan else None, telemetry=True, save=card, player=None if plan else player(number, seed + part * 1000, frames, mind))
        rows = [(r[0], state(r[1:], x == "md")) for r in rows]; start = next((i for i, r in enumerate(rows) if 1 <= r[1]["tick"] <= 9), None)
        if start is None: return x, dict(error=f"run {number}: the game never got to its first tick")
        if not plan: plan = {int(f): sum(b for b, n in BUTTONS.items() if n in k.split("+")) for f, k in (l.split() for l in (out / "played.txt").read_text().splitlines())}
        rows = rows[start:]; end = max(s["tick"] for _, s in rows); at = dict(rows); loads += [s["load"] for _, s in rows[2:]]
        points = sorted(plan)                                     # in the middle of each longer press, the game must have seen just those keys
        for a, b in zip(points, points[1:] + [frames]): amiss += [(part, a, f, plan[a], at[f]["held"]) for f in range(a + 24, b) if f in at and f - 1 in at and at[f]["tick"] > at[f - 1]["tick"] and at[f]["steps"] == 1 and at[f]["tick"] < end and at[f]["held"] != plan[a]]; wrong = len(amiss); keys_used += bool(plan[a])
        seen = {}; [seen.setdefault(s["tick"], (f, s)) for f, s in rows]; ticks = sorted(seen); pictures += len(ticks); late += sum(b - a > 1 for a, b in zip(ticks, ticks[1:]))
        lines.append("P" if lines else "B"); rom_states.append(None); last = before = gone = 0
        for t in ticks:
            f, s = seen[t]; held = s["held"]; paused = last and held & START and not s["pressed"] and s["steps"] == 1 and f - seen[last][0] > 2        # START closed the list of achievements: the game goes on where it was
            if last and t - last > s["steps"] + s["steps_before"]: raise RuntimeError(f"run {number}, part {part}, tick {t}: more than one picture went by unseen")
            for u in range(last + 1, t + 1):                      # a late picture: the ticks before it had the same buttons, or those of the picture before
                k = held if u > t - s["steps"] else s["held_before"]; lines.append(f"K {k} {0 if paused else k & ~before}"); before = k; rom_states.append(s if u == t else None)
            if t - last == 1 and s["pressed"] != int(lines[-1].split()[2]): raise RuntimeError(f"run {number}, part {part}, tick {t}: the game and the test do not agree on what was pressed")
            if last and not paused and s["dark"] == seen[last][1]["dark"]: gone += f - seen[last][0] - (t - last); gaps.append((f - seen[last][0] - (t - last), part, t))                                       # pictures for which the game's clock stood still for good. One can be made up for by the next
            elif last and not paused: gone -= s["steps"] - 1          # the screen went dark, and the game waits for that. But first it still made up for the picture before
            last = t
        lost += max(0, gone - 3)                                  # the last few can still be on their way when the run ends
    (out / "gaps.txt").write_text('\n'.join(map(str, [g for g in gaps if abs(g[0]) > 1]))); (out / "amiss.txt").write_text(str(amiss)); (out / "keys.txt").write_text("\n".join(lines) + "\n"); (out / "states.json").write_text(json.dumps(rom_states))
    r = dict(different=0, first="", gaps={}); own = dict(different=0, first="", gaps={}); pc, original = ask(trace, lines), ask(ORIGINAL, lines)
    pairs = lambda other: zip(*[(a, b) for a, b in zip(rom_states, other) if a]); differ(*pairs(original), r); exact(pairs(pc), own); bad = deep(trace, lines); r["different"] += bad is not None; r["first"] = r["first"] or (f"in the world behind the screen, state {bad}" if bad is not None else ""); mine = [s for s in rom_states if s]
    return x, dict(states=len(mine), keys=keys_used, late=late, lost=lost, wrong=wrong, load=max(loads), trouble=max(s["trouble"] for s in mine), kills=max(s["kills"] for s in mine), damage=max(s["damage"] for s in mine), original=r, rules=own, reached=reached(pc[before_it:]))


def reached(states):
    """What was seen. An achievement counts only if it was not already on the cartridge."""
    old = states[1]["won"]; states = [{**s, "won": s["won"] & ~old} for s in states]; return [n for n, f in REACH.items() if any(f(s) for s in states)]


def exact(pairs, r):
    """ROM and PC run the same rules: they must agree to the last bit, whatever TOLERANCE says."""
    for i, (a, b) in enumerate(zip(*pairs)):
        bad = [k for k in a.keys() & b.keys() - OWN if a[k] != b[k]]
        if bad: r["different"] += 1; r["first"] = r["first"] or f"state {i}: " + ", ".join(f"{k} {a[k]} / {b[k]}" for k in sorted(bad)[:4])


def by_player(number, seed, ticks):
    """Lines for the programs: a game played on this computer alone."""
    lines, held, plan = ["B"], 0, {}
    if number % 2: plan = mash(random.Random(seed), ticks)
    else: plan = {int(f): int(k) for _, f, k in (l.split() for l in subprocess.run(list(map(str, player(number, seed, ticks))), capture_output=True, text=True, check=True).stdout.splitlines())}
    for t in range(ticks): now = plan.get(t, held); lines.append(f"K {now} {now & ~held}"); held = now
    return lines
def on_pc(job):
    number, seed, ticks, trace = job; lines = by_player(number, seed, ticks); r = dict(different=0, first="", gaps={}); mine = ask(trace, lines); differ(mine, ask(ORIGINAL, lines), r); return len(lines), r, [n for n, f in REACH.items() if any(f(s) for s in mine)]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("consoles", nargs="*"); a.add_argument("--runs", type=int, default=24); a.add_argument("--seconds", type=int, default=300); a.add_argument("--seed", type=int, default=300); a.add_argument("--pc", action="store_true"); o = a.parse_args(); workers = max(2, (os.cpu_count() or 4) - 2)
    if o.pc:
        trace = rules_on_pc(); build_player()
        with ThreadPoolExecutor(workers) as pool: got = list(pool.map(on_pc, [(n, o.seed + n, o.seconds * 60, trace) for n in range(o.runs)]))
        bad = sum(r["different"] for _, r, _ in got); print(f"{o.runs} runs, {sum(g[0] for g in got)} ticks, {bad} not as the original"); [print(f"     run {n}: {r['first']}") for n, (_, r, _) in enumerate(got) if r["first"]]
        for k in TOLERANCE: print(f"     {k}: at most {max(r['gaps'].get(k, 0) for _, r, _ in got):g} apart, {TOLERANCE[k]:g} allowed")
        unseen = [n for n in REACH if not any(n in g[2] for g in got)]; [print(f"     never seen: {n}") for n in unseen]; print("FAILED" if bad or unseen else "PASSED"); sys.exit(bool(bad or unseen))
    names = o.consoles or make.CONSOLES; missing = [str(make.rom(x)) for x in names if not make.rom(x).exists()]
    if missing: sys.exit(f"no {', '.join(missing)}. Run python make.py")
    trace = rules_on_pc(); build_player(); result, good = {}, True
    with ThreadPoolExecutor(workers) as pool: got = list(pool.map(one, [(x, n, o.seed + n, o.seconds * 60, trace) for x in names for n in range(o.runs)]))
    print(f"{'':5}{'states':>8}{'keys':>6}{'not as original':>17}{'not as rules':>14}{'wrong keys':>12}{'late':>14}{'time lost':>11}")
    for x in names:
        mine = [r for n, r in got if n == x]; bad = [r["error"] for r in mine if "error" in r]
        if bad: print(f"{x:5}{bad[0]}"); good = False; continue
        t = {k: sum(r[k] for r in mine) for k in ("states", "keys", "late", "lost", "wrong", "trouble")}; t["different"] = sum(r["original"]["different"] for r in mine); t["rules_different"] = sum(r["rules"]["different"] for r in mine)
        t["most_kills"] = max(r["kills"] for r in mine); t["most_damage"] = max(r["damage"] for r in mine); t["not_reached"] = [n for n in REACH if not any(n in r["reached"] for r in mine)]; result[x] = t
        print(f"{x:5}{t['states']:8}{t['keys']:6}{t['different']:17}{t['rules_different']:14}{t['wrong']:12}{t['late']:7} ({t['late'] / t['states']:4.1%}){t['lost']:11}")
        for n, r in enumerate(mine):
            for who in ("original", "rules"):
                if r[who]["first"]: print(f"     run {n}, {x} / {who}, {r[who]['first']}")
        if t["trouble"]: print("     a list in the game was too short")
        for n in t["not_reached"]: print(f"     never seen: {n}")
        good &= not (t["different"] or t["rules_different"] or t["wrong"] or t["lost"] > LOST_ALLOWED * t["states"] or t["trouble"] or t["not_reached"] or t["late"] > LATE_ALLOWED * t["states"])
    (ROOT / "proof/result.json").write_text(json.dumps(dict(seed=o.seed, runs=o.runs, seconds=o.seconds, consoles=result), indent=1) + "\n", newline="\n"); print("PASSED" if good else "FAILED"); sys.exit(not good)


if __name__ == "__main__": main()
