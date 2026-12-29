#!/usr/bin/env python3
"""Do the sounds begin when they should, and are they the original's?  python proof/sounds.py [--seed 700]. Needs ffmpeg.

Every sound the rules begin is looked up in the recording: how long after its frame it is heard, how much its wave is like that of the
original's own file (1 is the same; the sound driver's speed wavers by a tenth of a percent, which is allowed for), its main pitch beside the original's, and that the rest of the recording is silent."""
import argparse, base64, json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
import many, prove
from prove import ROOT
import make, play

a = argparse.ArgumentParser(); a.add_argument("--seed", type=int, default=700); o = a.parse_args(); out = ROOT / "out/sounds"; out.mkdir(parents=True, exist_ok=True); many.build_player()
page = (ROOT / "ref/index.html").read_text(encoding="utf-8"); fps = play.CONSOLES[".md"][1]; names = {**prove.BUTTONS, prove.ACT: "A"}; got, own, loud, silent, clipped = {}, {}, 0, 0, 0
pitch = lambda x: float(np.abs(np.fft.rfft(x * np.hanning(len(x)), rate)).argmax()); first = prove.first_frames("md", out)
for kind in (2, 3):                                                                # one that plays well, one that presses at random: that one crashes on its feet, too
    plan = prove.plans(kind, o.seed, 9000, first)[0]; wav = out / f"run{kind}.wav"
    rows = [(r[0], prove.state(r[1:], True)) for r in play.run(make.rom("md"), 9000, out, keys={f: {names[k] for k in names if v & k} for f, v in plan.items()}, telemetry=True, sound=wav)]
    with wave.open(str(wav)) as w: rate = w.getframerate(); heard = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1) / 32768
    for name, data in re.findall(r'id="offline-sound-(\w+)" src="data:audio/mpeg;base64,([^"]+)"', page):
        b = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], input=base64.b64decode(data), capture_output=True, check=True).stdout, np.float32); own[name] = b[:np.flatnonzero(np.abs(b) > .004)[-1] + 1]
    quiet = np.ones(len(heard), bool); quiet[:rate] = False; begins = [(f, k) for f, s in rows for k, bit in (("press", 1), ("hit", 2), ("reached", 4)) if s["sound"] & bit]; long = lambda name: len(own[name]) / rate * fps + 4
    for n, (f, name) in enumerate(begins):
        at = int((f - 1) / fps * rate); w = own[name]; quiet[at:at + len(w) + rate // 8] = False
        if any(m != n and g < f + long(name) and f < g + long(k) for m, (g, k) in enumerate(begins)): continue        # two at once: not measured
        x = heard[at:at + len(w) + rate // 10]; x = x - x.mean(); like = play.alike(x, w, rate); i = int(like["after_ms"] / 1000 * rate); y = x[i:i + len(w)]
        got.setdefault(name, []).append((like["after_ms"], like["likeness"], pitch(y), float(np.abs(y).max())))
    loud = max(loud, float(np.abs(heard[quiet]).max())); silent += float(quiet.sum() / rate); clipped = max(clipped, play.listen(wav)["clipped"])
r = {k: dict(times=len(v), heard_after_ms=[round(min(p[0] for p in v)), round(max(p[0] for p in v))], likeness=round(min(p[1] for p in v), 3), pitch=round(np.median([p[2] for p in v])), original_pitch=round(pitch(own[k])), peak=round(max(p[3] for p in v), 3)) for k, v in got.items()}
r["loudest_when_silent"] = round(loud, 4); r["seconds_silent"] = round(silent, 1); r["clipped"] = clipped
(ROOT / "proof/sounds.json").write_text(json.dumps(r, indent=1) + "\n", newline="\n"); print(json.dumps(r, indent=1)); sys.exit(not (len(got) == 3 and all(r[k]["likeness"] > .8 for k in got) and r["loudest_when_silent"] < .003))
