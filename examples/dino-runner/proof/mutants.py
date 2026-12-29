#!/usr/bin/env python3
"""Does the proof notice a broken rule?  python proof/mutants.py    (after proof/prove.py, whose keys it uses)

Each line below breaks one rule in a copy of rules/rules.c. If the original still agrees with it, the runs never tested that rule:
play more, or add a player that goes there. Write one for every rule that matters."""
import shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import prove
from prove import ROOT

BREAK = [("gravity a little weaker", "game.vel += 6000; }\n    }", "game.vel += 5900; }\n    }"),
         ("the jump does not grow with the speed", "-106000L - game.speed", "-106000L"),
         ("a short press jumps as high as a long one", "if (reached && game.vel < -50000L)", "if (0 && reached)"),
         ("a half rounds the other way in a jump", "2 * v < jump_from) n--", "0) n--"),
         ("a fast fall only twice as fast", "drop ? game.vel * 3", "drop ? game.vel * 2"),
         ("a fast fall does not end in a duck", "drop = 0; duck(1); }", "drop = 0; }"),
         ("landing on the line falls on like a jump", "game.vel += 800;", "game.vel += 6000;"),
         ("the ground a pixel slower", "game.line[a] -= (6000 + game.speed) / 1000", "game.line[a] -= (5000 + game.speed) / 1000"),
         ("speed stops one step early", "#define TOP_SPEED 7001", "#define TOP_SPEED 7000"),
         ("no birds until later", "game.speed < 2500", "game.speed < 2600"),
         ("birds all fly with the ground", "? 800 : -800", "? 0 : 0"),
         ("large cactuses in groups too soon", "game.speed < 1000)) size", "game.speed < 900)) size"),
         ("three of a kind in a row", "history[0] == type && history[1] == type", "0"),
         ("gaps between obstacles 10 pixels shorter", ": 72000L", ": 62000L"),
         ("a half gap rounds up at high speed, too", "#define HALF_UP 3200", "#define HALF_UP 7001"),
         ("the duck's box as tall as the runner's", "duck_box = {1, 18, 55, 25}", "duck_box = {1, 0, 55, 43}"),
         ("the dinosaur's head cannot be hit", "{22, 0, 17, 16}", "{22, 0, 0, 0}"),
         ("obstacles from the first second", "obstacles = running >= 180", "obstacles = running >= 60"),
         ("one tick more of night", "inverting >= 720", "inverting >= 721"),
         ("night at 600 points", "n % 700 == 0", "n % 600 == 0"),
         ("the moon keeps its shape", "game.phase++;", ";"),
         ("the score blinks three times", "flashes <= 3", "flashes <= 2"),
         ("points for 41 pixels, not 40", "(px + 20) / 40", "(px + 20) / 41"),
         ("the best score is not kept", "best_set(saved->best)", "(void)saved"),
         ("a lower score replaces the best", "game.dist >= game.best && run()", "run()"),
         ("a crash can be skipped at once", "game.tick - last >= 45", "game.tick - last >= 5"),
         ("held keys do not repeat", "repeat_in = 30; jump_down()", "repeat_in = 0; jump_down()"),
         ("clouds twice as dense", "&& draw() < 0x8000) cloud_add", "&& draw() < 0xFFFF) cloud_add")]


def one(n):
    name, a, b = BREAK[n]; work = ROOT / f"out/proof/mutant{n}"; shutil.rmtree(work, ignore_errors=True); shutil.copytree(ROOT / "rules", work); f = work / "rules.c"; s = f.read_text(encoding="utf-8")
    if s.count(a) != 1: return name, f"cannot be made: {a!r} is there {s.count(a)} times"
    f.write_text(s.replace(a, b), encoding="utf-8"); trace = prove.rules_on_pc(work, work / "trace.exe"); r = dict(different=0, first="", gaps={})
    for lines, original in answers: prove.differ(prove.ask(trace, lines), original, r)
    return name, r["different"]


runs = sorted((ROOT / "out/proof").glob("md-*/keys.txt"))[:12] or sys.exit("run proof/prove.py first")
with ThreadPoolExecutor(8) as pool:
    texts = [k.read_text().splitlines() for k in runs]; answers = list(zip(texts, pool.map(lambda t: prove.ask(prove.ORIGINAL, t), texts)))         # the original's answers, once for all
    got = list(pool.map(one, range(len(BREAK))))
for name, n in got: print(f"{'caught' if n and isinstance(n, int) else 'MISSED'}   {name}" + (f"   ({n} states)" if isinstance(n, int) else f"   {n}"))
sys.exit(not all(n and isinstance(n, int) for _, n in got))
