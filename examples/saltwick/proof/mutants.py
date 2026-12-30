#!/usr/bin/env python3
"""Does the proof notice a broken rule?  python proof/mutants.py    (after proof/prove.py, whose games it uses)

Each line below breaks one rule in a copy of rules/rules.c and plays the console's games again with it. proof/prove.py has just shown that the whole
rules agree with the original in everything after every tick of those games. So where a broken copy does something else than the whole one, the proof
would have failed. If it never does, the games never tested that rule."""
import os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import prove
from prove import ROOT

BREAK = [("a blow a little stronger", "weapon * between(5, 10)", "weapon * between(5, 11)"),
         ("armour helps less", "armor * between(1, 3)", "armor * between(1, 2)"),
         ("a blow too weak for the armour does nothing", "d <= 0 ? between(0, 3) : d", "d <= 0 ? 0 : d"),
         ("a rat has one point more", "350, 50, 700, 100, 800, 25,", "350, 50, 700, 100, 800, 26,"),
         ("a goblin strikes a little less often", "150, 60, 600, 100, 700, 90,", "150, 60, 600, 100, 720, 90,"),
         ("a crab walks a little slower", "200, 40, 500, 100, 800, 60,", "210, 40, 500, 100, 800, 60,"),
         ("the player walks a little slower", "120, 50, 450, 100, 800, 80,", "125, 50, 450, 100, 800, 80,"),
         ("rats leave burgers half as often", "{FLASK, 40}, {BURGER, 10}", "{FLASK, 40}, {BURGER, 5}"),
         ("an axe is no better than a sword", "{0, 1, 5, 6, 3, 2, 4}", "{0, 1, 5, 6, 3, 1, 4}"),
         ("a health potion heals 45", "k == FLASK ? 40 : 100", "k == FLASK ? 45 : 100"),
         ("armour gives 25 more health, not 30", "most_hp = HIM->hp = 80 + rank * 30; waiting", "most_hp = HIM->hp = 80 + rank * 25; waiting"),
         ("health comes back a beat later", "if (regen_count < 100)", "if (regen_count < 101)"),
         ("rats attack first", "50, 700, 100, 800, 25, 1, 1, 1, 0,", "50, 700, 100, 800, 25, 1, 1, 1, 1,"),
         ("goblins notice you from two cells", "700, 90, 2, 2, 1, 1,", "700, 90, 2, 2, 1, 2,"),
         ("the dead come back after 29 seconds", "alarm(T_RESPAWN, who, 0, 0, 30000)", "alarm(T_RESPAWN, who, 0, 0, 29000)"),
         ("they come back where they died", "b->hp = sort_of(who)->hp; b->x = b->home_x; b->y = b->home_y;", "b->hp = sort_of(who)->hp;"),
         ("they never give up a chase", "(a > b ? a : b) > 50", "0"),
         ("a chase ends sooner", "(a > b ? a : b) > 50", "(a > b ? a : b) > 20"),
         ("what they leave lies for 11 seconds", "alarm(T_BLINK, 0, i->number, 0, 10000)", "alarm(T_BLINK, 0, i->number, 0, 11000)"),
         ("it blinks for three seconds, not four", "alarm(T_GONE, 0, a->n, 0, 4000)", "alarm(T_GONE, 0, a->n, 0, 3000)"),
         ("things kept in the world do not come back", "if (i->stays) alarm(T_BACK, 0, i->number, 0, 30000);", ""),
         ("the guarded chest never comes", "&& guards[g].all_back)", "&& 0)"),
         ("a chest always holds the first thing", "chance(i->holds[1] ? 2 : 1)", "(chance(i->holds[1] ? 2 : 1) & 0)"),
         ("fire lasts 14 seconds", "alarm(T_POWER, 0, 0, 0, 15000)", "alarm(T_POWER, 0, 0, 0, 14000)"),
         ("fire does not protect", "&& ME->known && !game.power) server_hurt", "&& ME->known) server_hurt"),
         ("a worse weapon can be picked up", "(s8)rank <= mine", "(s8)rank < mine"),
         ("the way there prefers down to up", "LOOK_AT(0, ABOVE(at), x, y - 1, y > to_y) LOOK_AT(1, at + 1, x + 1, y, x < to_x) LOOK_AT(2, BELOW(at), x, y + 1, y < to_y)", "LOOK_AT(2, BELOW(at), x, y + 1, y < to_y) LOOK_AT(1, at + 1, x + 1, y, x < to_x) LOOK_AT(0, ABOVE(at), x, y - 1, y > to_y)"),
         ("two in one place do not make room", "away = who != PLAYER && step_off(who);", "away = 0;"),
         ("the screen slides a picture ahead", "slide.moving = 1; slide.at = now;", "slide.moving = 1; slide.at = now - 16;"),
         ("doors do not shake anybody off", "beings[i].attacks = 0; TAKE_OUT(attack_set, i); attackers--; forget(i, 1000);", "forget(i, 1000);"),
         ("doors do not move the camera", "if (!d->portal) { focus(); hush(); }", "if (!d->portal) hush();"),
         ("the high ground can be clicked from below", "|| !(cells[cell(x, y)] & HIGH) != !on_high) return;", ") return;"),
         ("people say the same line twice", "n->talk++; won(WON_TALK);", "n->talk += n->talk != 1; won(WON_TALK);"),
         ("a bubble stays for six seconds", "now - s->said_at > 5000", "now - s->said_at > 6000"),
         ("the last place is forgotten", "last_place = i + 1; break;", "break;"),
         ("death comes with one point left", "if (my_hp <= 0) die();", "if (my_hp <= 1) die();"),
         ("getting up again counts twice", "game.revives++; changed = 1;", "game.revives += 2; changed = 1;"),
         ("nine rats are enough", "if (game.rats >= 10) won", "if (game.rats >= 9) won"),
         ("the west end is a cell further", "case 179: case 266:", "case 180: case 267:"),
         ("a tune goes on for one more row", "y < (s16)m->y + m->h) return m->tune", "y <= (s16)m->y + m->h) return m->tune"),
         ("the weapon is not kept", "saved_weapon = s->weapon;", ""),
         ("the armour is not kept", "saved_armor = s->armor;", ""),
         ("the achievements are not kept", "game.won = s->won;", ""),
         ("the numbers rise a tick longer", "++o->ticks == 15", "++o->ticks == 16"),
         ("a bat has one point more", "120, 90, 90, 85, 800, 80,", "120, 90, 90, 85, 800, 81,"),
         ("a skeleton walks a little faster", "350, 100, 800, 100, 1300, 110,", "340, 100, 800, 100, 1300, 110,"),
         ("a snake is as weak as a rat", "250, 100, 800, 150, 2, 3, 2,", "250, 100, 800, 150, 2, 3, 1,"),
         ("an ogre strikes a little less often", "600, 100, 800, 200, 1, 3, 2,", "600, 100, 820, 200, 1, 3, 2,"),
         ("an eye sees you from one cell only", "800, 200, 2, 3, 3, 1,", "800, 200, 2, 3, 3, 0,"),
         ("a spectre is a little less well armoured", "900, 250, 2, 2, 4,", "900, 250, 2, 1, 4,"),
         ("the skeleton king has one point more", "400, 100, 2000, 700,", "400, 100, 2000, 701,"),
         ("the skeleton king sees you too late", "700, 1, 6, 7, 3,", "700, 1, 6, 7, 2,"),
         ("the skeleton king leaves a lesser sword", "{GOLDSWORD, 100}", "{REDSWORD, 100}"),
         ("a magic sword is no better than a star", "{0, 1, 5, 6, 3, 2, 4}", "{0, 1, 5, 6, 3, 2, 3}"),
         ("ruby armour is no better than plate", "kind - LEATHER + 1 : 0", "kind - LEATHER + 1 - (kind == RUBY) : 0"),
         ("nine skeletons are enough", "if (game.skulls >= 10) won", "if (game.skulls >= 9) won"),
         ("the desert begins a cell further", "case 100: won(WON_DESERT)", "case 101: won(WON_DESERT)"),
         ("the lava begins a cell further", "case 51: won(WON_HOT)", "case 52: won(WON_HOT)"),
         ("whoever is hurt never gets well", "PUT_IN(hurt_set, who); hate(who);", "hate(who);")]


def one(n):
    name, a, b = BREAK[n]; b = b or " "; work = ROOT / f"out/proof/mutant{n}"; shutil.rmtree(work, ignore_errors=True); shutil.copytree(ROOT / "rules", work); f = work / "rules.c"; s = f.read_text(encoding="utf-8")
    if s.count(a) != 1: return name, f"cannot be made: {a!r} is there {s.count(a)} times"
    f.write_text(s.replace(a, b), encoding="utf-8"); trace = prove.rules_on_pc(work, work / "trace.exe")
    for game, (keys, right) in enumerate(games):
        got = play(trace, keys)
        for i, (x, y) in enumerate(zip(got, right)):
            if x != y: return name, (game, i)
        if len(got) != len(right): return name, (game, len(got))
    return name, None


def play(trace, keys): return subprocess.run([str(trace), "deep"], input=keys, capture_output=True, text=True).stdout.splitlines()


files = sorted((ROOT / "out/proof").glob("md-*/keys.txt"), key=lambda f: int(f.parent.name[3:])) or sys.exit("run proof/prove.py first"); whole = prove.rules_on_pc(out=ROOT / "out/proof/whole.exe")
with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 4)) as pool:
    texts = [f.read_text() for f in files]; games = list(zip(texts, pool.map(lambda t: play(whole, t), texts))); got = list(pool.map(one, range(len(BREAK))))
for name, n in got: print(f"{'caught' if isinstance(n, tuple) else 'MISSED'}   {name}" + (f"   (game {n[0]}, tick {n[1]})" if isinstance(n, tuple) else f"   {n or ''}"))
missed = sum(not isinstance(n, tuple) for _, n in got); print(f"{len(got) - missed} of {len(got)} caught"); sys.exit(bool(missed))
