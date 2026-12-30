#!/usr/bin/env python3
"""Do the sounds begin when they should, and are they the original's?  python proof/sounds.py [--seconds 240] [--seed 40]. Needs ffmpeg.

Twelve games are played and recorded, with the tunes silent. Every sound the rules ask for is looked up in the recording and compared with all sixteen of
the original's files, a hundredth of a second at a time: the right one must be the most alike, 19 times out of 20. likeness: 1 is the same, as far as 13,400 numbers a second
can tell. Only one sound plays at a time, so each is compared up to the next that takes its place, or for half a second."""
import argparse, json, sys, wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import prove
from prove import ROOT
import make, music, play, samples, tune

SOUNDS = {1: "loot", 2: "hit1 hit2", 4: "hurt", 8: "heal", 16: "revive", 32: "death", 64: "firefox", 128: "achievement", 256: "kill1 kill2", 512: "noloot", 1024: "teleport", 2048: "chest", 4096: "npc", 8192: "npc-end"}
ORDER = [32, 128, 16, 64, 1024, 2048, 8, 1, 512, 8192, 4096, 256, 4, 2]                  # as in md/sound.h: of several at once, the first of these is heard
RANK = {32: 5, 128: 4, 16: 1, 64: 3, 1024: 3, 2048: 3, 8: 3, 1: 3, 512: 3, 8192: 2, 4096: 2, 256: 2, 4: 1, 2: 1}
NAMES = [n for v in SOUNDS.values() for n in v.split()]
QUIET, MOST, SLOW, SAME = ROOT / "out/sounds/quiet.gen", 12, 1.005, {"teleport", "firefox"}         # MOST: so many of a kind from each game. SLOW: the sample player is held up a little on every picture. SAME: the original has one recording under both names
def quiet():
    """The game with its tunes silent."""
    tunes = tune.load(ROOT / "music"); return music.built("md", "quiet", tunes[0].only([]), [t.label for t in tunes])
def band(x, rate): f = np.fft.rfft(x); f[:int(80 * len(x) / rate)] = 0; f[int(5500 * len(x) / rate):] = 0; return np.fft.irfft(f, len(x))       # what this way of playing can do


def alike(x, want, at, rate):
    """How much the recording from `at` on is like `want`, and how much later it begins. Piece by piece, because the speed wavers."""
    size, room = int(.01 * rate), int(.002 * rate); loud = np.sqrt((want ** 2).sum()) + 1e-9; pieces = [(i, want[i:i + size]) for i in range(0, len(want) - size + 1, size)]; pieces = [(i, w, np.sqrt((w ** 2).sum())) for i, w in pieces]; pieces = [p for p in pieces if p[2] > loud * .02]
    k = np.interp(np.arange(0, len(want) - 1, 1 / SLOW), np.arange(len(want)), want); piece = x[at - int(.01 * rate):at + int(.07 * rate) + len(k)]
    if len(piece) < len(k) + int(.08 * rate) or not pieces: return 0., 0
    n = 1 << int(np.ceil(np.log2(len(piece) + len(k)))); late = int(np.fft.irfft(np.fft.rfft(piece, n) * np.conj(np.fft.rfft(k, n)), n)[:len(piece) - len(k)].argmax()) - int(.01 * rate); good = all_ = 0.
    for i, w, e in pieces:
        a = at + late + int(i * SLOW) - room; p = x[a:a + size + 2 * room]; c = np.correlate(p, w, "valid"); q = np.concatenate([[0], np.cumsum(p ** 2)]); good += float((c / (np.sqrt(np.maximum(q[size:] - q[:-size], 0))[:len(c)] * e + 1e-6)).max()) * e; all_ += e
    return good / all_, late


def game(job):
    seed, style, frames = job; out = ROOT / f"out/sounds/{seed}"; out.mkdir(parents=True, exist_ok=True); [(out / f).unlink(missing_ok=True) for f in ("card.sav", "player.sav")]
    rows = play.run(QUIET, frames, out, telemetry=True, sound=out / "game.wav", save=out / "card.sav", player=prove.player(style * 2, seed, frames, out / "player.sav")); rows = [(r[0], prove.state(r[1:], True)) for r in rows]
    with wave.open(str(out / "game.wav")) as w: rate = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).mean(1) / 32768
    clipped = int((np.abs(x) > .999).sum()); picture = len(x) / frames; x = band(x, rate); files = {n: samples.load(str(ROOT / f"ref/client/audio/sounds/{n}.mp3"), rate) for n in NAMES}; waves = {n: band(np.concatenate([w, np.zeros(rate)]), rate) for n, w in files.items()}
    asked = [(f, next(b for b in ORDER if s["sound"] & b)) for (_, q), (f, s) in zip(rows, rows[1:]) if s["sound"] and s["tick"] != q["tick"]]; got, until, rank, many = [], 0, 0, {}; double = [f for f, s in rows if s["steps"] > 1]          # two steps in one picture: the first one's sounds are played, but not reported
    for k, (f, b) in enumerate(asked):
        if f < until and RANK[b] < rank: continue
        names = SOUNDS[b].split(); until, rank = f + len(files[names[0]]) / picture, RANK[b]; cut = next((e - f for e, c in asked[k + 1:] if RANK[c] >= rank), 99); cut = min([cut] + [d - f for d in double if d >= f and b in (2, 4, 256)][:1]); length = int(min(cut - 2, 30) * picture)
        if cut < 8 or many.get(b, 0) == MOST: continue                      # over before anybody could tell
        many[b] = many.get(b, 0) + 1; all_ = {n: alike(x, waves[n][:length], int(f * picture), rate) for n in NAMES}; best = max(names, key=lambda n: all_[n][0]); other = max((n for n in NAMES if n not in names and not {n, *names} >= SAME), key=lambda n: all_[n][0])
        got.append((best, all_[best][0], all_[best][1] / picture, f, other, all_[other][0]))
    return got, clipped


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--seconds", type=int, default=240); a.add_argument("--seed", type=int, default=40); o = a.parse_args(); prove.build_player(); (ROOT / "out/sounds").mkdir(parents=True, exist_ok=True); QUIET.write_bytes(quiet().read_bytes())
    with ProcessPoolExecutor(8) as pool: runs = list(pool.map(game, [(o.seed + i, i, o.seconds * 60) for i in range(12)]))
    got = [g for r, _ in runs for g in r]; good = not sum(c for _, c in runs); out = {}
    print(f"{'':14}{'compared':>9}{'right':>7}{'likeness':>11}{'next best':>11}{'pictures later':>16}")
    for n in NAMES:
        mine = [g for g in got if g[0] == n]
        if not mine: print(f"{n:14} never asked for"); good = False; continue
        ok = [g for g in mine if g[1] > g[5]]; mid = lambda i: float(np.median([g[i] for g in mine])); out[n] = dict(compared=len(mine), right=len(ok), likeness=round(mid(1), 2), next_best=round(mid(5), 2), later=round(mid(2), 1)); good &= len(ok) >= .95 * len(mine)
        print(f"{n:14}{len(mine):9}{len(ok):7}{out[n]['likeness']:11}{out[n]['next_best']:11}{out[n]['later']:16}" + "".join(f"   picture {g[3]}: more like {g[4]} ({g[1]:.2f}, {g[5]:.2f})" for g in mine if g not in ok)[:150])
    print(f"samples cut off: {sum(c for _, c in runs)}"); (ROOT / "proof/sounds.json").write_text(json.dumps(out, indent=1) + "\n", newline="\n"); print("PASSED" if good else "FAILED"); sys.exit(not good)
