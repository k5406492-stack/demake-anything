#!/usr/bin/env python3
"""Listens to the music on every console:  python proof/music.py [consoles] [--tune NAME] [--key A]

Builds the game once for each voice, with the others silent, records it, and measures every note: is it the right one, and does it
begin on time? Then the whole tune: are all voices in it, is it never cut off, is a frame ever late, and does a voice find its way
back after a sound effect borrowed it, in a tune of long notes (--key is the button that makes one)? The recordings stay in out/music/, to listen to."""
import argparse, copy, json, shutil, sys, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "proof"), str(ROOT / "tools"), str(ROOT)]
import make, play, prove, tune

HOP = 0.0025                                             # seconds between two looks
ON_TIME = 0.025                                          # how far from its place a note may begin or end: a frame, and what cannot be measured closer
LONG = "tempo 120\nsteps 4\nsecond hold 9\nsecond: c4 - - - - - - - g4 - - - - - - - | e4 - - - - - - - a4 - - - - - - - | f4 - - - - - - - b4 - - - - - - - | d4 - - - - - - - g4 - - - - - - -\n"      # long notes, to be cut into by sound effects


def sound(file):
    with wave.open(str(file)) as w: x, rate = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1) / 32768, w.getframerate()
    k = max(1, rate // 32000); return x[:len(x) // k * k].reshape(-1, k).mean(1), rate / k                # some emulators record far more finely than anybody hears
def smooth(x, n): y = np.cumsum(np.concatenate([np.zeros(n // 2 + 1), x, np.zeros(n - n // 2)])); return (y[n:] - y[:-n])[:len(x)] / n


def strength(x, rate, f, window):
    """How loud frequency f is, every HOP seconds."""
    n = max(8, int(window * rate)); y = np.concatenate([[0], np.cumsum(x * np.exp(-2j * np.pi * f * np.arange(len(x)) / rate))]); at = (np.arange(int(len(x) / rate / HOP)) * HOP * rate).astype(int); a, b = np.clip(at - n // 2, 0, len(x)), np.clip(at + n // 2, 0, len(x)); return np.abs(y[b] - y[a]) / n * 2


def pitch(x, rate, least=25):
    """The strongest frequency up to 2,500 Hz, and how far from silence it is."""
    if len(x) < 64: return 0., 0.
    n = 1 << 17; s = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(len(x)), n)); lo, hi = int(least * n / rate), int(2500 * n / rate); i = lo + int(s[lo:hi].argmax()); return i * rate / n, float(np.sqrt((x ** 2).mean()))



def colours(x, rate):
    """Loudness (squared) by time and pitch, coarse: to compare what is heard without caring how the waves lie."""
    n = int(.05 * rate); w = np.abs(np.fft.rfft(x[:len(x) // n * n].reshape(-1, n) * np.hanning(n), axis=1)) ** 2; edge = np.unique(np.geomspace(4, w.shape[1] - 1, 40).astype(int)); return np.add.reduceat(w, edge, axis=1).ravel()


def begin(x, rate, notes, step, about=None):
    """When the tune starts in the recording: where the notes, laid over it, fit best. about: when another voice did. Drums repeat, and would fit a bar later too."""
    looks = {}; span = int(3.5 / HOP); score = np.zeros(span)
    for s, n, f in notes[:40]:
        if f not in looks: looks[f] = np.cumsum(strength(x, rate, f, .03) if f else np.sqrt(np.maximum(smooth(x ** 2, int(.005 * rate)), 0))[(np.arange(int(len(x) / rate / HOP)) * HOP * rate).astype(int)])
        c = looks[f]; a = int(s * step / HOP) + np.arange(span); b = a + max(1, int(min(n * step, .1) / HOP)); before = np.maximum(a - int(.03 / HOP), 0); last = len(c) - 1
        score += (c[np.minimum(b, last)] - c[np.minimum(a, last)]) / (b - a) - (c[np.minimum(a, last)] - c[np.minimum(before, last)]) / (.03 / HOP)
    if about is not None: near = np.abs(np.arange(span) * HOP - about) > .06; score[near] = -np.inf
    return int(score.argmax()) * HOP


def voice(file, t, con, v, borrowed=(), about=None):
    """Every note of one voice, played alone. borrowed: times [(from, to)] at which a sound effect has the voice."""
    x, rate = sound(file); drum = v == "drums"; x = x - smooth(x, int(.012 * rate)) if drum else x       # a drum is what moves, not a level some chips rest at
    i = tune.VOICES.index(v); played = [(s, n, 0 if drum else tune.hz(tune.fit(con, i, p)), p) for s, n, p in t.notes(v)]
    if not played: return dict(notes=0, wrong=0, off_ms=0)
    if t.loop:                                                           # and what the loop begins with, a second time
        first = (t.loop - 1) * t.bar; played += [(s - first + len(t), n, f, p) for s, n, f, p in played if first <= s and (s - first + n) * t.step < 1.5]
    start = begin(x, rate, [p[:3] for p in played], t.step, about); wrong, off, ends, said, cents, bright = 0, [], [], [], [], {}
    level = np.sqrt(np.maximum(smooth(x ** 2, int(.006 * rate)), 0)); looks = {}; checked = resumed = 0
    for k, (s, n, f, p) in enumerate(played):
        a, b = start + s * t.step, start + (s + n) * t.step; near = lambda q: level[min(int(max(q, 0) * rate), len(level) - 1)]
        if drum:
            q = np.arange(a - .03, a + .04, .001); l = np.array([near(u) for u in q]); jump = l[8:] - l[:-8]; j = int(jump.argmax()); checked += 1
            if jump[j] < .003 or jump[j] < .1 * l.max(): wrong += 1; said.append(f"no drum at {s * t.step:.2f} s"); continue
            off.append((a, q[j] + .004 - a)); y = x[int(a * rate):int((a + .05) * rate)]; z = np.abs(np.fft.rfft(y)) ** 2; bright.setdefault("ksh"[p - 1], []).append(float((z * np.fft.rfftfreq(len(y), 1 / rate)).sum() / z.sum())); continue
        parts, q = [], a                                                 # when the voice is the music's own, during this note
        for c, d in sorted(borrowed):
            if c < b and d > a: parts.append((q, c)); q = max(q, d)
        parts.append((q, b)); resumed += len(parts) - 1; good = True
        for c, d in parts:
            if d - c < .07: continue
            got, loud = pitch(x[int((c + .012) * rate):int((d - .012) * rate)], rate); far = 1200 * np.log2(max(got, 1) / f); checked += 1
            if loud < .002 or abs(far) > 45: wrong += 1; good = False; said.append(f"{tune.name(p)} at {c - start:.2f} s: heard {got:.1f} Hz, not {f:.1f}" if loud >= .002 else f"{tune.name(p)} at {c - start:.2f} s is silent")
            else: cents.append(far)
        if not good or len(parts) > 1: continue
        if f not in looks: looks[f] = strength(x, rate, f, .02)
        c = looks[f]; w = int(.05 / HOP); before, after = played[k - 1] if k else None, played[k + 1] if k + 1 < len(played) else None
        def turn(c, at, loud, up):                                       # when c rises or falls through half of loud, near `at`
            o = int(at / HOP); piece = c[max(o - w, 0):o + w]; piece = piece if up else -piece; half = loud / 2 if up else -loud / 2; t = np.flatnonzero((piece[1:] >= half) & (piece[:-1] < half)); return (t[np.abs(t - (o - max(o - w, 0))).argmin()] + max(o - w, 0)) * HOP - at if len(t) else None
        o, m = int(a / HOP), int(b / HOP); on = np.median(c[o + int(.015 / HOP):o + max(int(.03 / HOP), int(min(b - a - .015, .06) / HOP))])
        if not (before and before[3] == p and before[0] + before[1] == s):                              # it cannot be told when a note begins after the same one
            if before and before[0] + before[1] == s and before[2] != f:                                # straight from one note to the next: when is as much of the new one there as is gone of the old?
                wide = min(max(.02, 1.5 / abs(before[2] - f)), .15); new, old = strength(x, rate, f, wide), strength(x, rate, before[2], wide); r = int(wide / 2 / HOP) + 1; i1, i0 = max(new[o:m].max(), 1e-6), old[max(o - r, 0)]; t0 = turn(new, a, i1, True) if i0 < i1 * .6 else turn(new / i1 - old / i0, a, 0, True)       # the old one may have faded away
            else: t0 = turn(c, a, on, True)
            if t0 is None: wrong += 1; said.append(f"{tune.name(p)} does not begin at {s * t.step:.2f} s")
            else: off.append((a, t0))
        if t.sound[v][0] == "hold" and after and after[0] > s + n:                                      # silence follows: does it end on time?
            t1 = turn(c, b, np.median(c[m - int(.04 / HOP):m - int(.015 / HOP)]), False)
            if t1 is None: wrong += 1; said.append(f"{tune.name(p)} does not end at {(s + n) * t.step:.2f} s")
            else: ends.append((b, t1))
    speed = 0
    if con == "snes" and len(off) > 9:                                   # its sound chip has a clock of its own, a little off the picture's. A steady drift that small is not heard
        at, by = np.array(off).T; slopes = [(by[j] - by[i]) / (at[j] - at[i]) for i in range(len(at)) for j in range(i) if at[i] - at[j] > 3]; speed = float(np.clip(np.median(slopes or [0]), -.002, .002))
    off = np.concatenate([(lambda e: e - np.median(e))(np.array([d - speed * a for a, d in o])) for o in (off, ends) if o] or [np.zeros(1)]); out = dict(start=round(start, 3), notes=checked, wrong=wrong, off_ms=round(float(np.abs(off).max()) * 1000), loud=round(float(np.sqrt((x[int(start * rate):] ** 2).mean())), 3))
    if speed: out["tempo_percent"] = round(-speed * 100, 2)
    if cents: out["cents"] = round(float(np.abs(cents).max()))
    if bright: out["bright"] = {k: round(float(np.mean(b))) for k, b in bright.items()}
    if borrowed: out["resumed"] = resumed
    if said: out["first"] = said[0]
    return out


def built(con, name, t, labels):
    """The game with this tune under every name."""
    gen, folder = ROOT / "gen" / con, ROOT / "out/music" / con; art = folder / f"gen-{name}"; shutil.rmtree(art, ignore_errors=True); shutil.copytree(gen, art) if gen.exists() else art.mkdir(parents=True); same = []
    for l in labels: c = copy.copy(t); c.label = l; same.append(c)
    tune.write(art, con, same); rom = folder / f"{name}{make.rom(con).suffix}"; ok, said = make.one(con, art, rom)
    if not ok: raise RuntimeError(said)
    return rom


def console(con, t, labels, key):
    folder = ROOT / "out/music" / con; folder.mkdir(parents=True, exist_ok=True); shapes = {v: t.only([v]) for v in tune.VOICES} | {"all": t}; long = tune.Tune(LONG)
    with ThreadPoolExecutor(1 if con == "gba" else 5) as pool: roms = dict(zip([*shapes, "long"], pool.map(lambda n: built(con, n, (shapes | {"long": long})[n], labels), [*shapes, "long"])))
    fps = play.CONSOLES["." + con if con != "snes" else ".sfc"][1]; frames = int((len(t) * t.step + 4.5) * fps); big = con == "md"; keys = {}
    for i, f in enumerate(range(200, frames - 30, 53)): keys[f] = {key}; keys[f + 4] = set()                 # not in step with the music
    def record(n, pressed=False):
        work = folder / (n + "-keys" * pressed); work.mkdir(exist_ok=True); wav = folder / f"{n}{'-with-sounds' * pressed}.wav"
        rows = play.run(roms[n], min(frames, int(12.5 * fps)) if n == "long" else frames, work, keys=keys if pressed else {}, telemetry=True, sound=wav); return wav, [prove.state(r[1:], big) | {"frame": r[0]} for r in rows if r[1]]
    with ThreadPoolExecutor(4) as pool: got = dict(zip([*shapes, "long+", "all+"], pool.map(lambda a: record(*a), [*((n,) for n in shapes), ("long", True), ("all", True)])))
    out = {}; about = None
    for v in tune.VOICES: out[v] = voice(got[v][0], t, con, v, about=about); about = out[v].get("start", about)
    whole, rate = sound(got["all"][0]); parts = [sound(got[v][0])[0] for v in tune.VOICES]; n = min(map(len, [whole, *parts])); body = slice(int(3 * rate), n); a = np.stack([colours(p[body], rate) for p in parts], 1); y = colours(whole[body], rate); heard = [i for i in range(4) if a[:, i].max() > 1e-4]
    share = np.linalg.lstsq(a[:, heard], y, rcond=None)[0]; out["all"] = dict(alike=round(float(np.corrcoef(a[:, heard] @ share, y)[0, 1]), 3), share=[round(float(s), 2) for s in share], loudest=round(float(np.abs(whole).max()), 2), cut_off=int((np.abs(whole) > .999).sum()))
    late = sum(r["tick"] - q["tick"] != r["frame"] - q["frame"] for n in ("all", "all+") for q, r in zip(got[n][1], got[n][1][1:])); out["all"].update(late=late, busiest=max(r["load"] for r in got["all+"][1] if r["tick"] > 2))
    effects = [r["frame"] for q, r in zip(got["long+"][1], got["long+"][1][1:]) if r.get("sound") and r["tick"] != q["tick"]]
    if effects:                                                          # the Mega Drive and the Super Nintendo have a voice of their own for them: the music goes on underneath, and is looked at in between
        x, rate = sound(got["long+"][0]); out["effects"] = voice(got["long+"][0], long, con, "second", [((f - 1) / fps, (f + (24 if con in ("md", "snes") else 13)) / fps) for f in effects]) | dict(sounds=len(effects))
        out["effects"]["pitch"] = round(float(np.median([pitch(x[int(((f - 1) / fps + .045) * rate):int(((f - 1) / fps + .1) * rate)], rate, 600)[0] for f in effects])))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("consoles", nargs="*"); a.add_argument("--tune"); a.add_argument("--key", help="without it UP, which does nothing on the title. The recorded sounds have a voice of their own: proof/sounds.py"); o = a.parse_args(); names = o.consoles or make.CONSOLES
    tunes = tune.load(ROOT / "music"); labels = [t.label for t in tunes]; good = True; result = {}
    if prove.LAYOUT: sys.exit("this is for projects with the C rules")
    for t in tunes:
        if o.tune and t.label != o.tune: continue
        with ThreadPoolExecutor(3) as pool: got = list(pool.map(lambda c: console(c, t, labels, o.key or prove.BUTTONS[prove.UP]), names))
        print(f"{t.label}: {len(t) * t.step:.1f} seconds\n{'':8}" + "".join(f"{v:>22}" for v in tune.VOICES) + "   all together\n" + " " * 8 + "   notes wrong   off by" * 4 + "   alike  cut off   late  busiest")
        for c, g in zip(names, got):
            print(f"{c:8}" + "".join(f"{g[v]['notes']:8}{g[v]['wrong']:6}{g[v]['off_ms']:6} ms" if g[v]["notes"] else f"{'silent':>23}" for v in tune.VOICES) + f"{g['all']['alike']:8}{g['all']['cut_off']:9}{g['all']['late']:7}{g['all']['busiest']:9}" + (f"   {g['effects']['sounds']} sounds at {g['effects']['pitch']} Hz cut into notes {g['effects']['resumed']} times, {g['effects']['wrong']} wrong after them" if "effects" in g else "   no sound effects"))
            said = [f"{v}: {g[v]['first']}" for v in (*tune.VOICES, "effects") if v in g and "first" in g[v]]; [print(f"         {s}") for s in said]
            good &= not said and all(g[v]["off_ms"] <= ON_TIME * 1000 for v in tune.VOICES) and g["all"]["alike"] > .9 and not g["all"]["cut_off"] and not g["all"]["late"] and not g.get("effects", {}).get("wrong")
        result[t.label] = dict(zip(names, got))
    (ROOT / "proof/music.json").write_text(json.dumps(result, indent=1) + "\n", newline="\n"); print("PASSED" if good else "FAILED"); sys.exit(not good)


if __name__ == "__main__": main()
