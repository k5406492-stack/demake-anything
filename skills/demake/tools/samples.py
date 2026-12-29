"""Recorded sounds as C arrays:  python samples.py snes|md SOUND OUT.h NAME [--loop] [--louder 1.5]

SOUND is a WAV, or with ffmpeg installed anything else (mp3, ogg). From Python: brr() and pcm() take numbers.
  snes   BRR, nine bytes for sixteen samples, at 8,000 samples a second: play with pitch 4 in spcSetSoundEntry
  md     signed bytes for XGM2_playPCM, at the driver's own 13,267 a second (measured; its manual says 13.3 kHz), on 256-byte pages"""
import argparse, shutil, subprocess, sys, wave
import numpy as np

RATE = dict(snes=8000, md=13267); FILTERS = ((0, 0), (15 / 16, 0), (61 / 32, -15 / 16), (115 / 64, -13 / 16))


def load(file, rate):
    """A sound file as numbers from -1 to 1, mono, at `rate`."""
    if shutil.which("ffmpeg"): return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(file), "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
    if not str(file).lower().endswith(".wav"): sys.exit(f"{file}: install ffmpeg to read this, or turn it into a 16-bit WAV")
    with wave.open(str(file)) as w: assert w.getsampwidth() == 2, "a 16-bit WAV, please"; a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).mean(1) / 32768; own = w.getframerate()
    n = int(len(a) * rate / own); k = max(1, round(own / rate)); a = np.convolve(a, np.ones(k) / k, "same"); return np.interp(np.arange(n) * own / rate, np.arange(len(a)), a)


def pcm(a):
    """-1 to 1 to the Mega Drive's bytes."""
    v = np.clip(np.round(np.asarray(a) * 127), -127, 127).astype(int); return bytes((np.pad(v, (0, -len(v) % 256)) & 255).astype(np.uint8))


def brr(samples, loop=False):
    """16-bit numbers to the Super Nintendo's BRR bytes. Every block tries all packings and keeps the closest."""
    s = np.asarray(samples, float); s = np.concatenate([s, np.zeros(-len(s) % 16)]); s = np.clip(s if loop else np.concatenate([np.zeros(16), s]), -32000, 32000) / 2; out = bytearray(); p1 = p2 = 0.
    for at in range(0, len(s), 16):
        best = None
        for f, (a, b) in enumerate(FILTERS if at else FILTERS[:1]):
            for shift in range(1, 13):
                x, y, err, code = p1, p2, 0., []
                for v in s[at:at + 16]:
                    guess = a * x + b * y; n = min(max(round((v - guess) * 2 / (1 << shift)), -8), 7); got = min(max(guess + n * (1 << shift) / 2, -16384.), 16383.); err += (got - v) ** 2; y, x = x, got; code.append(n & 15)
                if best is None or err < best[0]: best = err, shift, f, code, x, y
        err, shift, f, code, p1, p2 = best; last = at + 16 >= len(s); out.append(shift << 4 | f << 2 | (loop and last) << 1 | last); out += bytes(code[i] << 4 | code[i + 1] for i in range(0, 16, 2))
    return bytes(out)


def array(name, data, console): return f"const unsigned char {name}[{len(data)}]{' __attribute__((aligned(256)))' if console == 'md' else ''} = {{\n" + "".join("  " + ",".join(map(str, data[i:i + 27])) + ",\n" for i in range(0, len(data), 27)) + "};\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("console", choices=RATE); p.add_argument("sound"); p.add_argument("out"); p.add_argument("name"); p.add_argument("--loop", action="store_true"); p.add_argument("--louder", type=float, default=1); o = p.parse_args()
    a = load(o.sound, RATE[o.console]) * o.louder; data = pcm(a) if o.console == "md" else brr(a * 32767, o.loop); open(o.out, "w", newline="\n").write(array(o.name, data, o.console)); print(f"{o.name}: {len(a) / RATE[o.console]:.2f} s, {len(data)} bytes, peak {np.abs(a).max():.2f}")
