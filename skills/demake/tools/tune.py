#!/usr/bin/env python3
"""Music: a tune is written once, as text, and turned into data for every console.

    python tune.py check music/song.txt                     length, size on each console, notes it cannot reach
    python tune.py import song.mid music/song.txt           from a MIDI file (--parts lists what is in it)

A tune has four voices. Each letter group is one step in time, and bars must all be equally long:

    tempo 120              beats a minute
    steps 4                steps in a beat: 4 for sixteenth notes, 3 for triplets
    loop 5                 after the last bar go on from bar 5 (loop 1: from the start; "once": then silence)
    lead   hold 12         how a voice sounds: hold, or pluck (fades away), and how loud, 0 to 15
    second pluck 8
    bass   hold 13
    drums  11

    lead:   e5 - g5 - | a5 - - .      c4 is middle C, c#4 and db4 the same black key, - holds the note on, . is silence
    second: ...
    bass:   ...
    drums:  k . h . | s . h h         k bass drum, s snare, h hi-hat

After an empty line the next four lines go on where the last ones ended. A voice may be left out. # begins a comment, at the start of a line."""
import argparse, math, re, struct, sys
from pathlib import Path

VOICES = ("lead", "second", "bass", "drums"); NAMES = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11); DRUMS = dict(k=1, s=2, h=3)
LOWEST, HIGHEST = 24, 108                                # MIDI numbers in the tables: 60 is middle C, 69 is 440 Hz
HOLD, END = 254, 255


def hz(note): return 440 * 2 ** ((note - 69) / 12)
def name(note): return "c c# d d# e f f# g g# a a# b".split()[note % 12] + str(note // 12 - 1)
def number(word):
    m = re.fullmatch(r"([a-g])([#b]?)(-?\d)", word)
    if not m: raise ValueError(f"{word!r} is not a note")
    return 12 * (int(m[3]) + 1) + NAMES[m[1]] + (m[2] == "#") - (m[2] == "b")


class Tune:
    """steps: for each voice a list with a note (MIDI number, or 1 2 3 for a drum), "-" or "." for every step."""
    def __init__(self, text, label="tune"):
        self.label, self.tempo, self.beat, self.loop, self.bar = label, 120., 4, 1, 0
        self.sound = dict(lead=("hold", 12), second=("pluck", 8), bass=("hold", 13), drums=("", 11)); self.steps = {v: [] for v in VOICES}; block = {}
        def close():
            if not block: return
            bars = {v: [b.split() for b in t.strip().strip("|").split("|")] for v, t in block.items()}; first = next(iter(bars))
            self.bar = self.bar or len(bars[first][0])
            for v, bs in bars.items():
                if len(bs) != len(bars[first]): raise ValueError(f"{label}: {v} has {len(bs)} bars where {first} has {len(bars[first])}")
                for i, b in enumerate(bs):
                    if len(b) != self.bar: raise ValueError(f"{label}: bar {len(self.steps['lead']) // self.bar + i + 1} of {v} has {len(b)} steps, the first bar has {self.bar}")
            for v in VOICES:
                for w in (w for b in bars.get(v, [["."] * self.bar] * len(bars[first])) for w in b): self.steps[v].append(w if w in "-." else DRUMS[w] if v == "drums" and w in DRUMS else number(w))
            block.clear()
        for line in [*text.lower().splitlines(), ""]:
            line = line.strip(); w = line.split()
            if line.startswith("#"): continue
            if not w: close()
            elif w[0].rstrip(":") in VOICES and ":" in line:
                v, notes = line.split(":", 1)
                if v in block: raise ValueError(f"{label}: two lines of {v} with no empty line between")
                block[v] = notes
            elif w[0] in VOICES: self.sound[w[0]] = ("pluck" if "pluck" in w else "hold" if w[0] != "drums" else "", int(w[-1]))
            elif w[0] == "tempo": self.tempo = float(w[1])
            elif w[0] == "steps": self.beat = int(w[1])
            elif w[0] == "loop": self.loop = int(w[1])
            elif w[0] == "once": self.loop = 0
            else: raise ValueError(f"{label}: what is {line!r}?")
        if not self.bar: raise ValueError(f"{label}: no notes")
        if self.loop > len(self) // self.bar: raise ValueError(f"{label}: there is no bar {self.loop} to loop from")
        for v, (_, loud) in self.sound.items():
            if not 0 <= loud <= 15: raise ValueError(f"{label}: {v} can be 0 to 15 loud")

    def __len__(self): return len(self.steps["lead"])
    @property
    def step(self): return 60 / self.tempo / self.beat
    def notes(self, voice):
        """[(first step, steps long, note)] with no silences."""
        out = []
        for i, w in enumerate(self.steps[voice]):
            if w == "-":
                if out and out[-1][0] + out[-1][1] == i: out[-1][1] += 1
            elif w != ".": out.append([i, 1, w])
        return [tuple(n) for n in out]
    def only(self, voices):
        """The same tune with the other voices silent, to listen to one at a time."""
        import copy
        t = copy.deepcopy(self); t.steps = {v: s if v in voices else ["."] * len(self) for v, s in self.steps.items()}; return t


# ---- what the consoles can play
LOW = {"gb": (36, 36, 24), "nes": (33, 33, 24), "sms": (45, 45, 45), "md": (24, 24, 24), "snes": (24, 24, 24)}       # lowest note of lead, second, bass
LIKE = dict(gbc="gb", gba="gb", gg="sms")
def fit(con, v, note):
    """The note this console plays for it: itself, or some octaves away if it does not reach that far."""
    low = LOW[LIKE.get(con, con)][v]
    while note < low: note += 12
    while note > HIGHEST - 12: note -= 12
    return note


def pitches(con):
    """What to write into the sound chip for each note."""
    k = LIKE.get(con, con); out = []
    for n in range(LOWEST, HIGHEST + 1):
        f = hz(n)
        if k == "gb": v = 2048 - 131072 / f
        elif k == "nes": v = 1789773 / 16 / f - 1
        elif k == "sms": v = 3579545 / 32 / f
        else:
            block = max(0, n // 12 - 1); v = 144 * f * 2 ** 20 / 7670453 / 2 ** (block - 1); v = block << 11 | round(v)       # FM: an octave and a place in it
        out.append(min(max(round(v), 0), 65535 if k == "md" else 2047 if k != "sms" else 1023))
    return out


def stream(tune, con, fps):
    """For each voice: bytes in pairs, what begins and for how many frames; and where the loop begins."""
    out = []; at = lambda s: round(s * tune.step * fps); half = LIKE.get(con, con) in ("gb", "nes")
    for v, voice in enumerate(VOICES):
        cuts = {0: 0}; notes = tune.notes(voice); start = (tune.loop - 1) * tune.bar if tune.loop else None
        for i, (s, n, note) in enumerate(notes):
            a, b = at(s), at(s + n); cuts[a] = note if voice == "drums" else fit(con, v, note) - LOWEST + 1 + (12 if voice == "bass" and half else 0)     # these play the bass an octave down
            if voice == "drums": continue
            again = i + 1 < len(notes) and notes[i + 1][0] == s + n and notes[i + 1][2] == note
            if again and b - a > 3 and tune.sound[voice][0] == "hold": b -= 1                    # a breath, or two equal notes sound like one
            cuts.setdefault(b, 0)
            if not again and i + 1 < len(notes) and notes[i + 1][0] == s + n: del cuts[b]
        end = at(len(tune)); cuts.pop(end, None)
        if start is not None and at(start) not in cuts: cuts[at(start)] = HOLD
        times = sorted(t for t in cuts if t < end); data = bytearray(); loop = 0
        for t, u in zip(times, [*times[1:], end]):
            if start is not None and t == at(start): loop = len(data)
            what, left = cuts[t], u - t
            while left: k = min(left, 255); data += bytes((what, k)); what = HOLD; left -= k
        if start is None: loop = len(data); data += bytes((0, 255))
        out.append((bytes(data + bytes((END, 0))), loop))
    return out


def c_code(tunes, con, fps):
    """tune.c and tune.h for every console but the Super Nintendo."""
    say = lambda kind, n, d: f"const {kind} {n}[{len(d)}] = {{\n" + "".join("  " + ",".join(map(str, d[i:i + 32])) + ",\n" for i in range(0, len(d), 32)) + "};\n"
    c = '#include "rules.h"\n#include "tune.h"\n' + say("u16", "music_pitch", pitches(con)); h = "/* Made by bake/music.py. */\n#ifndef TUNE_H\n#define TUNE_H\n" + f"#define TUNES {len(tunes)}\n" + "typedef struct { const u8 *voice[4], *loop[4]; u8 loud[4], pluck[4]; } tune_t;\nextern const u16 music_pitch[];\n"; size = 0
    for t in tunes:
        s = stream(t, con, fps); size += sum(len(d) for d, _ in s)
        for v, (d, _) in zip(VOICES, s): c += say("u8", f"tune_{t.label}_{v}", d)
        c += f"const tune_t tune_{t.label} = {{ {{ " + ", ".join(f"tune_{t.label}_{v}" for v in VOICES) + " }, { " + ", ".join(f"tune_{t.label}_{v} + {l}" for v, (_, l) in zip(VOICES, s)) + " }, { " + ", ".join(str(t.sound[v][1]) for v in VOICES) + " }, { " + ", ".join(str(int(t.sound[v][0] == "pluck")) for v in VOICES) + " } };\n"; h += f"extern const tune_t tune_{t.label};\n#define TUNE_{t.label.upper()} (&tune_{t.label})\n"
    return c, h + "#endif\n", size


def it_file(tune):
    """The Super Nintendo's kit plays Impulse Tracker files with samples. This writes one, samples and all."""
    import numpy as np
    turn = np.arange(32) / 32 * 2 * np.pi; wave = lambda *a: sum(k * np.sin(n * turn) for n, k in a); u = np.random.default_rng(1)
    t = np.arange(2048) / 16000; noise = lambda n, fall: u.uniform(-1, 1, n) * np.exp(-np.arange(n) / fall)
    kick = np.sin(2 * np.pi * (50 * t + 90 * .03 * (1 - np.exp(-t / .03)))) * np.exp(-t / .035); snare = noise(1600, 300) * .8 + np.pad(np.sin(2 * np.pi * 190 * t[:900]) * np.exp(-t[:900] / .015), (0, 700)) * .5
    samples = [(wave((1, 1), (3, .33), (5, .18), (7, .1)), 1), (wave((1, 1), (2, .6), (3, .3), (5, .12)), 1), (wave((1, 1), (2, .25), (3, .15)), 1), (kick, 0), (snare, 0), (noise(640, 130), 0)]
    # The driver's clock: a tick is 20480 / tempo, rounded down, in 8,000ths of a second, and must stay under 256 of them. A step is `speed` ticks.
    speed, bpm = min(((a, b) for a in range(1, 32) for b in range(81, 256)), key=lambda x: (round(abs(x[0] * (20480 // x[1]) / 8000 / tune.step - 1), 4), x[0])); tick = 20480 // bpm / 8000
    first = (tune.loop - 1) * tune.bar if tune.loop else 0; size = max(1, 64 // tune.bar) * tune.bar; starts = [*range(0, first, size), *range(first, len(tune), size)]; ends = [*starts[1:], len(tune)]; pats = []
    lists = [{s: (n, k) for s, k, n in tune.notes(v)} for v in VOICES]; stops = [{s + k for s, k, n in tune.notes(v)} for v in VOICES[:3]]
    for a, b in zip(starts, ends):
        rows = b""
        for s in range(a, b):
            for v, voice in enumerate(VOICES):
                if s in lists[v]:
                    n = lists[v][s][0]; loud = min(64, round(tune.sound[voice][1] * 64 / 15)); note, ins = (60, 3 + n) if v == 3 else (fit("snes", v, n), v + 1); rows += bytes((129 + v, 7, note, ins, loud))
                elif v < 3 and s in stops[v]: rows += bytes((129 + v, 1, 254))
            if s == b - 1 and b == len(tune) and tune.loop: rows += bytes((129 + 4, 8, 2, starts.index(first)))           # go on from there
            rows += b"\0"
        pats.append((b - a, rows))
    if not tune.loop: pats.append((32, bytes((129, 1, 254, 130, 1, 254, 131, 1, 254)) + b"\0" * 31 + bytes((133, 8, 2, len(pats))) + b"\0"))
    def envelope(points): return bytes((1 if points else 0, len(points) or 2, 0, 0, 0, 0)) + b"".join(struct.pack("<bH", y, x) for x, y in (points or [(0, 64), (1, 64)])).ljust(75, b"\0") + b"\0"
    def instrument(i):
        voice = VOICES[min(i, 3)]; e = [] if i > 2 else [(0, 64), (max(1, round(.5 / tick)), 0)] if tune.sound[voice][0] == "pluck" else [(0, 64), (max(1, round(.03 / tick)), 52)]
        return (b"IMPI" + bytes(13) + bytes(3) + struct.pack("<H", 0) + bytes((0, 60, 128, 32 | 128, 0, 0)) + struct.pack("<HBB", 0x214, 1, 0) + bytes(26) + bytes(6) + b"".join(bytes((n, i + 1)) for n in range(120)) + envelope(e) + envelope([]) * 2).ljust(554, b"\0")
    order = bytes([*range(len(pats)), 255]); head = 192 + len(order) + 4 * (12 + len(pats)); ins = [instrument(i) for i in range(6)]; at = head; where = []
    for d in ins: where.append(at); at += len(d)
    smp = at; at += 80 * 6; bodies, heads = [], []
    for i, (w, loops) in enumerate(samples):
        d = (np.clip(w / np.abs(w).max(), -1, 1) * 30000).astype("<i2").tobytes(); n = len(d) // 2; rate = round(32 * hz(60)) if loops else 16000
        heads.append(b"IMPS" + bytes(13) + bytes((64, 1 | 2 | (16 if loops else 0), 64)) + bytes(26) + bytes((1, 32)) + struct.pack("<7I", n, 0, n if loops else 0, rate, 0, 0, at) + bytes(4)); where.append(smp + 80 * i); bodies.append(d); at += len(d)
    for n, r in pats: where.append(at); bodies.append(struct.pack("<HHI", len(r), n, 0) + r); at += 8 + len(r)
    return b"IMPM" + tune.label.encode()[:25].ljust(26, b"\0") + bytes((4, 16)) + struct.pack("<8H", len(order), 6, 6, len(pats), 0x214, 0x214, 13, 0) + bytes((128, 48, speed, bpm, 128, 0)) + struct.pack("<HII", 0, 0, 0) + bytes([32] * 64) + bytes([64] * 64) + order + struct.pack(f"<{len(where)}I", *where) + b"".join(ins) + b"".join(heads) + b"".join(bodies)


def load(folder): return [Tune(f.read_text(encoding="utf-8"), re.sub(r"\W", "_", f.stem.lower())) for f in sorted(Path(folder).glob("*.txt"))]


def write(folder, con, tunes):
    """tune.c and tune.h, or for the Super Nintendo a numbered .it file for each tune. Returns the bytes the notes take."""
    import play
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    for f in [*folder.glob("tune*.it"), folder / "tune.c"]: f.unlink(missing_ok=True)
    if con == "snes":
        (folder / "tune.h").write_text("/* Made by bake/music.py. */\n#ifndef TUNE_H\n#define TUNE_H\n" + f"#define TUNES {len(tunes)}\n" + "".join(f"#define TUNE_{t.label.upper()} {i}\n" for i, t in enumerate(tunes)) + "#endif\n", newline="\n"); size = 0
        for i, t in enumerate(tunes): d = it_file(t); size += len(d); (folder / f"tune{i:02}.it").write_bytes(d)
        return size
    c, h, size = c_code(tunes, con, play.CONSOLES["." + con][1]); (folder / "tune.c").write_text(c, newline="\n"); (folder / "tune.h").write_text(h, newline="\n"); return size


# ---- MIDI
def midi(data):
    """Returns (ticks in a beat, beats a minute, notes, names). A note is (part, start, end, pitch); a part is (track, channel)."""
    if data[:4] != b"MThd": raise ValueError("not a MIDI file")
    kind, tracks, beat = struct.unpack(">3H", data[8:14]); p = 8 + struct.unpack(">I", data[4:8])[0]; notes, tempos, names = [], [], {}
    if beat & 0x8000: raise ValueError("this MIDI file counts in film frames, not in beats")
    for track in range(tracks):
        if data[p:p + 4] != b"MTrk": break
        end = p + 8 + struct.unpack(">I", data[p + 4:p + 8])[0]; p += 8; now, last, on = 0, 0, {}
        def length():
            nonlocal p
            v = 0
            while True:
                b = data[p]; p += 1; v = v << 7 | b & 127
                if b < 128: return v
        while p < end:
            now += length(); b = data[p]
            if b >= 128: p += 1
            else: b = last                                       # the same kind of message as before is not said again
            if b == 255:
                what = data[p]; p += 1; n = length(); d = data[p:p + n]; p += n
                if what == 0x51: tempos.append((now, 6e7 / int.from_bytes(d, "big")))
                if what == 3: names[track] = d.decode("latin-1").strip()
            elif b >= 240: n = length(); p += n
            else:
                last = b; n = 1 if b >> 4 in (12, 13) else 2; a = data[p:p + n]; p += n; key = (track, b & 15)
                if b >> 4 == 9 and a[1]: on.setdefault((key, a[0]), []).append(now)
                elif b >> 4 in (8, 9) and on.get((key, a[0])): notes.append((key, on[key, a[0]].pop(0), now, a[0]))
        p = end
    return beat, sorted(tempos), sorted(notes, key=lambda n: n[1]), names


def from_midi(data, label="tune", pick={}, steps=0, bars=0):
    """A tune as text from a MIDI file, and what to tell the user. pick: {"lead": number of a part, ...}"""
    beat, tempos, notes, names = midi(data); said = []
    if not notes: raise ValueError("there are no notes in it")
    drums = [n for n in notes if n[0][1] == 9]; rest = [n for n in notes if n[0][1] != 9]; parts = sorted({n[0] for n in rest}); of = {k: [n for n in rest if n[0] == k] for k in parts}; mean = {k: sum(n[3] for n in of[k]) / len(of[k]) for k in parts}
    tempo = tempos[0][1] if tempos else 120.
    if len({round(t) for _, t in tempos}) > 1: said.append(f"the tempo changes along the way ({min(t for _, t in tempos):.0f} to {max(t for _, t in tempos):.0f}); this uses the one that lasts longest"); ends = [*(t for t, _ in tempos[1:]), notes[-1][2]]; tempo = max(zip(ends, tempos), key=lambda x: x[0] - x[1][0])[1][1]
    listing = [f"part {i + 1}: {names.get(k[0], '') or 'no name'}, {len(of[k])} notes, {name(min(n[3] for n in of[k]))} to {name(max(n[3] for n in of[k]))}" for i, k in enumerate(parts)] + ([f"drums: {len(drums)} hits"] if drums else [])
    def error(s): return sum(abs(n[1] * s / beat - round(n[1] * s / beat)) / s for n in notes) / len(notes)
    if not steps: steps = min((4, 3, 2, 6, 8, 12), key=lambda s: (error(s) > .012, (4, 3, 2, 6, 8, 12).index(s) if error(s) <= .012 else error(s)))
    late = sum(abs(n[1] * steps / beat - round(n[1] * steps / beat)) > .25 for n in notes)
    if late: said.append(f"{late} of {len(notes)} notes do not fall on a step and were moved to the nearest one")
    voices = {}
    if parts:
        busy = [k for k in parts if len(of[k]) >= max(map(len, of.values())) / 12] or parts; low = min(busy, key=mean.get); tuneful = lambda k: mean[k] + 4 * math.log2(len(of[k])); named = next((k for k in busy if re.search("melod|lead|vocal|voice|solo", names.get(k[0], ""), re.I)), None)
        lead = named or max((k for k in busy if k != low), key=tuneful, default=low); second = max((k for k in busy if k not in (low, lead)), key=lambda k: len(of[k]), default=lead); voices = dict(lead=lead, second=second, bass=low); voices.update({v: parts[i - 1] for v, i in pick.items()})
    grid = {}; end = max(max(1, round(n[2] * steps / beat)) for n in notes); bar = 4 * steps; end = -(-end // bar) * bar
    for v, k in voices.items():
        line = ["."] * end; sounding = [[] for _ in range(end)]
        for i, (_, a, b, p) in enumerate(of[k]):
            a, b = round(a * steps / beat), round(b * steps / beat)
            for s in range(a, min(max(b, a + 1), end)): sounding[s].append((p, i, s == a))
        rank = 1 if v == "second" and voices["second"] == voices["lead"] else 0; was = None
        for s, now in enumerate(sounding):
            now = sorted({(p, i): (p, i, f) for p, i, f in now}.values(), key=lambda n: (n[0], n[1]), reverse=v != "bass")
            if voices["bass"] == k and v != "bass": now = now[:-1] if len(now) > 1 else now if v == "lead" and mean[k] > 0 else []
            if len(now) > rank: p, i, first = now[rank]; line[s] = "-" if was == i and not first else name(p); was = i
            else: was = None
        grid[v] = line
        most = max(map(len, sounding))
        if most > rank + 1 and k != voices["bass"]: said.append(f"{v}: up to {most} notes sound at once; it keeps the {'second' if rank else 'top'} one")
    if drums:
        line = ["."] * end; rank = {"k": 1, "s": 2, "h": 0, ".": -1}
        for _, a, _, p in drums:
            s = round(a * steps / beat); w = "k" if p in (35, 36, 41, 43, 45) else "s" if p in (37, 38, 39, 40, 47, 48, 50) else "h"
            if s < end and rank[w] > rank[line[s]]: line[s] = w
        grid["drums"] = line
    start = min(i for l in grid.values() for i, w in enumerate(l) if w != ".") // bar * bar; stop = min(end, start + bars * bar) if bars else end
    text = f"# {label}, from a MIDI file\ntempo {tempo:g}\nsteps {steps}\nloop 1\nlead   hold 12\nsecond pluck 8\nbass   hold 13\ndrums  11\n"
    for a in range(start, stop, 4 * bar):
        text += "\n" + "".join(f"{v + ':':8}" + " | ".join(" ".join(l[b:b + bar]) for b in range(a, min(a + 4 * bar, stop), bar)) + "\n" for v, l in ((v, grid[v]) for v in VOICES if v in grid))
    for v, k in voices.items(): said.append(f"{v} is part {parts.index(k) + 1}")
    return re.sub(r"\n(\w+:\s+)-", r"\n\1.", text) if start else text, said, listing


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest="do", required=True)
    c = s.add_parser("check"); c.add_argument("tune", type=Path)
    i = s.add_parser("import"); i.add_argument("midi", type=Path); i.add_argument("tune", type=Path, nargs="?"); i.add_argument("--parts", action="store_true", help="only say what is in it"); i.add_argument("--steps", type=int, default=0); i.add_argument("--bars", type=int, default=0, help="only so many bars")
    for v in VOICES[:3]: i.add_argument("--" + v, type=int, help="number of the part to use")
    o = a.parse_args()
    if o.do == "import":
        text, said, parts = from_midi(o.midi.read_bytes(), o.midi.stem, {v: getattr(o, v) for v in VOICES[:3] if getattr(o, v)}, o.steps, o.bars); print("\n".join(parts))
        if o.parts or not o.tune: return
        o.tune.parent.mkdir(parents=True, exist_ok=True); o.tune.write_text(text, encoding="utf-8", newline="\n"); print("\n".join(said)); print(f"\nwrote {o.tune}. Now look it over: a machine's choice of voices is only a start.\n")
    import play
    t = Tune(o.tune.read_text(encoding="utf-8"), re.sub(r"\W", "_", o.tune.stem.lower())); print(f"{t.label}: {len(t) // t.bar} bars, {len(t) * t.step:.1f} seconds, " + ", ".join(f"{len(t.notes(v))} {v}" for v in VOICES))
    for con in ("gb", "gba", "nes", "sms", "md", "snes"):
        size = len(it_file(t)) if con == "snes" else sum(len(d) for d, _ in stream(t, con, play.CONSOLES["." + con][1])); moved = {name(n) for v, voice in enumerate(VOICES[:3]) for _, _, n in t.notes(voice) if fit(con, v, n) != n}
        print(f"  {con:5}{size:6} bytes" + (f"   moved by octaves, out of reach: {' '.join(sorted(moved))}" if moved else ""))


if __name__ == "__main__":
    try: main()
    except (ValueError, OSError) as e: sys.exit(str(e))
