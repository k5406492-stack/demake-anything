#!/usr/bin/env python3
"""Play a ROM for any console with no window, and record what happened.

    python play.py game.nes --frames 600 --input keys.txt --shots 60,300 --telemetry run.csv --sound run.wav --out out/

The console is chosen by the file name. Emulators are libretro cores: single files, looked for in $CORES, then in
~/.demake/cores. tools/doctor.py says which ones are missing and where to get them.
Input files hold one line per change: "<frame> <keys>", for example "120 A+LEFT" or "180 NONE". Frame 1 is power-on.
Telemetry is read from a block the game keeps in RAM (see references/proving.md).
"""
import argparse, csv, ctypes as c, json, os, pickle, platform, re, struct, subprocess, sys, tempfile, wave
from pathlib import Path

PAD = dict(B=0, Y=1, SELECT=2, START=3, UP=4, DOWN=5, LEFT=6, RIGHT=7, A=8, X=9, L=10, R=11)
# name: (core, frames a second, big-endian numbers, buttons that differ from the pad, core settings)
CONSOLES = {
    ".gba": ("mgba", 59.7275, False, {}, {}),
    ".gb": ("sameboy", 59.7275, False, {}, {"sameboy_model": "Game Boy"}),
    ".gbc": ("sameboy", 59.7275, False, {}, {"sameboy_model": "Game Boy Color"}),
    ".nes": ("mesen", 60.0988, False, {}, {}),
    ".sms": ("genesis_plus_gx", 59.9227, False, {"1": "B", "2": "A"}, {}),
    ".gg": ("genesis_plus_gx", 59.9227, False, {"1": "B", "2": "A"}, {}),
    ".md": ("genesis_plus_gx", 59.9227, True, {"A": "Y", "B": "B", "C": "A"}, {}),
    ".sfc": ("bsnes", 60.0988, False, {}, {}),
}
if sys.platform == "linux" and platform.machine() == "aarch64":                 # nobody hands out SameBoy for these computers
    for k, model in ((".gb", "Game Boy"), (".gbc", "Game Boy Color")): CONSOLES[k] = ("mgba", 59.7275, False, {}, {"mgba_gb_model": model, "mgba_sgb_borders": "OFF"})
SUFFIX = {".bin": ".md", ".gen": ".md", ".smc": ".sfc", ".elf": ".gba", "": ".gba"}
MAGIC = b"DEMAKE02"


def console(rom):
    s = Path(rom).suffix.lower(); s = SUFFIX.get(s, s)
    if s not in CONSOLES: raise ValueError(f"no console is known for {Path(rom).name}. Known: {' '.join(CONSOLES)}")
    return s


def core_file(name):
    end = {"win32": "dll", "darwin": "dylib"}.get(sys.platform, "so")
    for folder in (os.environ.get("CORES"), Path.home() / ".demake/cores"):
        if folder and (Path(folder) / f"{name}_libretro.{end}").exists(): return Path(folder) / f"{name}_libretro.{end}"
    raise FileNotFoundError(f"the emulator core {name}_libretro.{end} is missing. Run tools/doctor.py.")


def parse_input(path):
    """Return {frame: set of key names}."""
    out = {}
    for line in Path(path).read_text().splitlines() if path else ():
        line = line.split("#")[0].strip()
        if line:
            frame, keys = line.split(None, 1); out[int(frame)] = {k for k in re.split(r"[+\s]+", keys.upper()) if k not in ("", "NONE")}
    return out


def boot_roms(folder):
    """The Game Boy starts from a small ROM inside the console. This stands in for it: set the registers, switch the screen on, begin."""
    dmg = bytes.fromhex("31feff 3efc e047 3e91 e040 011300 11d800 214d01 c3fc00"); cgb = bytes.fromhex("31feff fa4301 e04c 3e91 e040 010000 1156ff 210d00 c3fc00")
    (folder / "dmg_boot.bin").write_bytes(dmg.ljust(0xfc, b"\0") + bytes.fromhex("3e01e050")); (folder / "cgb_boot.bin").write_bytes((cgb.ljust(0xfc, b"\0") + bytes.fromhex("3e11e050")).ljust(0x900, b"\0"))


class Core:
    """A libretro core with one game in it. One per process: cores keep their state in globals."""
    ENV, VIDEO = c.CFUNCTYPE(c.c_bool, c.c_uint, c.c_void_p), c.CFUNCTYPE(None, c.c_void_p, c.c_uint, c.c_uint, c.c_size_t)
    AUDIO, BATCH = c.CFUNCTYPE(None, c.c_int16, c.c_int16), c.CFUNCTYPE(c.c_size_t, c.c_void_p, c.c_size_t)
    POLL, STATE = c.CFUNCTYPE(None), c.CFUNCTYPE(c.c_int16, c.c_uint, c.c_uint, c.c_uint, c.c_uint)

    class Info(c.Structure): _fields_ = [("path", c.c_char_p), ("data", c.c_void_p), ("size", c.c_size_t), ("meta", c.c_char_p)]
    class System(c.Structure): _fields_ = [("name", c.c_char_p), ("version", c.c_char_p), ("ext", c.c_char_p), ("fullpath", c.c_bool), ("block", c.c_bool)]
    class AV(c.Structure): _fields_ = [("size", c.c_uint * 4), ("aspect", c.c_float), ("fps", c.c_double), ("rate", c.c_double)]
    class Var(c.Structure): _fields_ = [("key", c.c_char_p), ("value", c.c_char_p)]
    class Area(c.Structure): _fields_ = [("flags", c.c_uint64), ("ptr", c.c_void_p), ("offset", c.c_size_t), ("start", c.c_size_t), ("select", c.c_size_t), ("off", c.c_size_t), ("len", c.c_size_t), ("space", c.c_char_p)]
    LOG = c.CFUNCTYPE(None, c.c_int, c.c_char_p, *[c.c_void_p] * 5)
    class Map(c.Structure): _fields_ = [("areas", c.c_void_p), ("count", c.c_uint)]

    def __init__(self, rom, folder):
        self.kind = console(rom); name, self.fps, self.big, self.buttons, self.settings = CONSOLES[self.kind]
        self.options, self.areas, self.pixels, self.frame, self.sound, self.held, self.keep = {}, [], 0, None, bytearray(), set(), True
        if name == "sameboy": boot_roms(Path(folder))
        self.said = []; self.log = self.LOG(self.hear)
        self.folder = str(folder).encode(); self.lib = c.CDLL(str(core_file(name)))
        self.lib.retro_get_memory_data.restype = c.c_void_p; self.lib.retro_serialize.argtypes = [c.c_void_p, c.c_size_t]; self.lib.retro_serialize.restype = c.c_bool
        self.lib.retro_get_memory_size.restype = self.lib.retro_serialize_size.restype = c.c_size_t; self.lib.retro_load_game.restype = c.c_bool
        self.hooks = [self.ENV(self.env), self.VIDEO(self.video), self.AUDIO(lambda l, r: self.sound.extend(struct.pack("<2h", l, r))), self.BATCH(self.batch), self.POLL(lambda: None), self.STATE(self.state)]
        self.lib.retro_set_environment(self.hooks[0]); self.lib.retro_init()       # some cores crash if the other hooks come before init
        for f, h in zip(("video_refresh", "audio_sample", "audio_sample_batch", "input_poll", "input_state"), self.hooks[1:]): getattr(self.lib, "retro_set_" + f)(h)
        if Path(rom).read_bytes()[:4] == b"\x7fELF":                                 # a GBA game straight from the compiler
            import mkgba
            made = Path(folder) / (Path(rom).stem + ".gba"); mkgba.convert(rom, made); rom = made
        self.data = Path(rom).read_bytes(); info = self.Info(str(Path(rom).resolve()).encode(), c.cast(c.c_char_p(self.data), c.c_void_p), len(self.data), None)
        if not self.lib.retro_load_game(c.byref(info)): raise RuntimeError(f"{name} would not load {Path(rom).name}")
        av = self.AV(); self.lib.retro_get_system_av_info(c.byref(av)); self.rate = round(av.rate)
        for port in (0, 1): self.lib.retro_set_controller_port_device(port, 1)

    def env(self, cmd, data):
        cmd &= 0xffff
        if cmd in (9, 31): c.cast(data, c.POINTER(c.c_char_p))[0] = self.folder; return True      # system and save folders
        if cmd == 10: self.pixels = c.cast(data, c.POINTER(c.c_int))[0]; return True
        if cmd == 3: c.cast(data, c.POINTER(c.c_bool))[0] = True; return True                       # a frame may repeat the last one
        if cmd == 16:                                                                              # settings, first choice is the default
            v, i = c.cast(data, c.POINTER(self.Var)), 0
            while v[i].key: self.options[v[i].key] = v[i].value.split(b"; ", 1)[-1].split(b"|")[0]; i += 1
            self.options.update({k.encode(): x.encode() for k, x in self.settings.items()}); return True
        if cmd == 15:
            v = c.cast(data, c.POINTER(self.Var))[0]; got = self.options.get(v.key); c.cast(data, c.POINTER(self.Var))[0].value = got; return got is not None
        # The core's messages, to catch a game's own crash report. Skipped where numbers after the "..." of a C function arrive differently.
        if cmd == 27 and not (sys.platform == "darwin" and os.uname().machine == "arm64"): c.cast(data, c.POINTER(c.c_void_p))[0] = c.cast(self.log, c.c_void_p); return True
        if cmd == 17: c.cast(data, c.POINTER(c.c_bool))[0] = False; return True
        if cmd == 36:
            m = c.cast(data, c.POINTER(self.Map))[0]; a = c.cast(m.areas, c.POINTER(self.Area))
            self.areas = [(a[i].ptr + a[i].offset, a[i].len) for i in range(m.count) if a[i].ptr and a[i].len and not a[i].flags & 1]; return True
        return False

    def hear(self, level, text, *values):
        values = list(values)
        def one(m):
            v = values.pop(0) if values else 0
            return (c.string_at(v).decode(errors="replace") if v else "") if m[1] == "s" else format((v or 0) & 0xffffffff, "x" if m[1] in "xXp" else "d")
        try: self.said.append(re.sub(r"%[-0-9.]*(?:l|ll|z|h)*([sduxXpc])", one, text.decode(errors="replace").replace("%%", "%")).strip())
        except (ValueError, OSError): pass

    def video(self, data, w, h, pitch):
        if data and self.keep: self.frame = (c.string_at(data, pitch * h), w, h, pitch)
    def batch(self, data, n): self.sound += c.string_at(data, n * 4); return n
    def state(self, port, device, index, button):
        if port or device & 0xff != 1: return 0
        if button == 256: return sum(1 << b for b in self.held)
        return button in self.held

    def hold(self, keys):
        for k in keys:
            if self.buttons.get(k, k) not in PAD: raise ValueError(f"there is no {k} button here")
        self.held = {PAD[self.buttons.get(k, k)] for k in keys}

    def picture(self):
        import numpy as np
        from PIL import Image
        raw, w, h, pitch = self.frame
        if self.pixels == 1: a = np.frombuffer(raw, np.uint8).reshape(h, pitch)[:, :w * 4].reshape(h, w, 4)[:, :, 2::-1]
        else:
            v = np.frombuffer(raw, np.uint16).reshape(h, pitch // 2)[:, :w].astype(np.uint32); g = 6 if self.pixels == 2 else 5
            r, gr, b = v >> (g + 5) & 31, v >> 5 & (1 << g) - 1, v & 31; a = np.stack([r * 255 // 31, gr * 255 // ((1 << g) - 1), b * 255 // 31], 2).astype(np.uint8)
        return Image.fromarray(np.ascontiguousarray(a))

    def memory(self, which): return self.lib.retro_get_memory_data(which), self.lib.retro_get_memory_size(which)

    def ram(self):
        """Where the console's memory can be read. A core that does not show it (bsnes) is asked for a saved state, which holds a copy."""
        shown = [(p, n) for p, n in [self.memory(2), *self.areas] if p and n]
        if shown: return shown
        n = self.lib.retro_serialize_size(); self.state_copy = getattr(self, "state_copy", None) or c.create_string_buffer(n); self.lib.retro_serialize(self.state_copy, n)
        return [(c.addressof(self.state_copy), n)]

    def find(self):
        """Where the game keeps its telemetry: (address, bytes, swapped in pairs)."""
        for p, n in self.ram():
            ram = c.string_at(p, n)
            for swapped in (False, True):
                magic = b"".join(MAGIC[i + 1:i + 2] + MAGIC[i:i + 1] for i in range(0, 8, 2)) if swapped else MAGIC; i = ram.find(magic)
                while i >= 0:
                    head = self.read(p + i, 16, swapped); words = struct.unpack((">" if self.big else "<") + "I", head[8:12])[0]
                    if 0 < words <= 64 and i + 16 + words * 8 <= n: return p + i, 16 + words * 8, swapped
                    i = ram.find(magic, i + 1)

    @staticmethod
    def read(p, n, swapped):
        b = c.string_at(p, n)
        if swapped: b = bytearray(b); b[::2], b[1::2] = b[1::2], b[::2]
        return bytes(b)


def work(job):
    """Runs in its own process, so that a core that crashes cannot take the caller with it."""
    out = Path(job["out"]); out.mkdir(parents=True, exist_ok=True); shots, keys, rows, block = set(job["shots"]), job["keys"], [], None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        save = job["save"]; own = Path(folder) / (Path(job["rom"]).stem + ".srm")          # some cores (bsnes) keep the save in a file of their own
        if save and Path(save).exists(): own.write_bytes(Path(save).read_bytes())
        g = Core(job["rom"], folder); at, size = g.memory(0)
        if save and Path(save).exists() and at: b = Path(save).read_bytes()[:size]; c.memmove(at, b, len(b))
        g.hold(keys.get(0, ())); mind = subprocess.Popen(job["player"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) if job["player"] else None; does = {}
        for f in range(1, job["frames"] + 1):
            if f in keys: g.hold(keys[f])
            crash = next((t for t in g.said if "FATAL" in t.upper() or "panicked" in t), None)
            if crash: raise RuntimeError(f"the game crashed at frame {f - 1}: {crash}")
            g.keep = f in shots or bool(job["every"]) and f % job["every"] == 0; g.lib.retro_run()
            if g.keep and g.frame: g.picture().save(out / f"f{f:05d}.png")
            if job["telemetry"]:
                block = block or g.find()
                if block:
                    g.ram(); b = g.read(*block); e = ">" if g.big else "<"; n, live = struct.unpack_from(e + "2I", b, 8); at = 16 + 4 * n * (live & 1)
                    rows.append((f, b[at:at + 4 * n]) if job["raw"] else [f, *struct.unpack_from(f"{e}{n}i", b, at)])
                    if mind and f not in keys:
                        mind.stdin.write(f"{f} " + " ".join(map(str, struct.unpack_from(f"{e}{n}I", b, at))) + "\n"); mind.stdin.flush(); said = mind.stdout.readline().split()
                        if not said: raise RuntimeError("the player stopped answering")
                        g.hold([] if said == ["NONE"] else said[0].split("+")); does[f + 1] = said[0]
        if mind: mind.stdin.close(); mind.wait(20); (out / "played.txt").write_text("".join(f"{f} {k}\n" for f, k in does.items() if does.get(f - 1) != k))
        if job["sound"]:
            with wave.open(str(job["sound"]), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(g.rate); w.writeframes(bytes(g.sound))
        if save:
            p, n = g.memory(0)
            if p and n: Path(save).write_bytes(c.string_at(p, n))
            else:
                g.lib.retro_unload_game()
                if own.exists(): Path(save).write_bytes(own.read_bytes())
    return rows


def run(rom, frames, out, input_file=None, shots=(), every=0, telemetry=False, keys=None, save=None, sound=None, raw=False, timeout=None, player=None):
    """Play a ROM. Returns telemetry rows as [frame, word0, word1, ...] (signed 32-bit), or (frame, bytes) with raw=True.
    `keys` is {frame: names}, `save` a file carried from run to run, `sound` a .wav to write. Safe to call from many threads.
    `player` is a program that plays: after every frame it gets a line "frame word0 word1 ..." and answers with the keys for the next one, "A+LEFT" or "NONE". They end up in out/played.txt."""
    keys = {f: sorted(k) for f, k in (keys if keys is not None else parse_input(input_file)).items()}
    job = dict(rom=str(Path(rom).resolve()), frames=frames, out=str(Path(out).resolve()), shots=list(shots), every=every, telemetry=telemetry, keys=keys, save=str(save) if save else None, sound=str(Path(sound).resolve()) if sound else None, raw=raw, player=[str(a) for a in player] if player else None)
    core_file(CONSOLES[console(rom)][0])
    p = subprocess.run([sys.executable, __file__, "--job"], input=pickle.dumps(job), capture_output=True, timeout=timeout or 60 + frames / 30)
    if p.returncode or not p.stdout.startswith(b"ROWS"):
        said = p.stderr.decode(errors="replace").strip(); at = said.rfind("RuntimeError: the game crashed"); raise RuntimeError(said[at + 14:] if at >= 0 else f"the emulator stopped (exit {p.returncode}): {said.splitlines()[-1] if said else 'no message'}")
    rows = pickle.loads(p.stdout[4:])
    if telemetry and not rows: raise RuntimeError(f"the game never published telemetry ({MAGIC.decode()} not found in RAM)")
    return rows


def listen(wav, start=0.0, end=None):
    """What can be said about a sound without ears: loudness, peak, share of silent time and of clipped samples, main pitch in Hz."""
    import numpy as np
    with wave.open(str(wav)) as w: rate = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    a = a[int(start * rate):int(end * rate) if end else None] / 32768; a = a - a.mean() if len(a) else a
    if len(a) < 64: return dict(seconds=0)
    size = rate // 50; loud = np.sqrt((a[:len(a) // size * size].reshape(-1, size) ** 2).mean(1)); s = np.abs(np.fft.rfft(a * np.hanning(len(a)))); s[:int(30 * len(a) / rate)] = 0
    return dict(seconds=round(len(a) / rate, 2), loudness=round(float(np.sqrt((a ** 2).mean())), 4), peak=round(float(np.abs(a).max()), 3), silent=round(float((loud < 0.002).mean()), 3), clipped=round(float((np.abs(a) > 0.995).mean()), 5), pitch=round(float(s.argmax() * rate / len(a)), 1))



def likeness(wav, original, at, wait=0.12):
    """Is the sound that begins `at` seconds into a recording the original's? `original` is a WAV or, with ffmpeg, any sound file.
    Returns how long after `at` it is heard, in ms, and how alike the waves are: 1 is the same, over 0.7 is the same sound on another chip,
    under 0.4 is not it. Speeds up to 0.2 % off are tried too, as sound drivers are not that steady; `speed` says which fitted best."""
    import numpy as np, samples
    with wave.open(str(wav)) as w: rate = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1) / 32768
    b = samples.load(original, rate); b = b[:np.flatnonzero(np.abs(b) > .01)[-1] + 1]; return alike(a[int(at * rate):int((at + wait) * rate) + len(b)], b, rate)


def alike(x, b, rate):
    """likeness() for sounds already loaded as numbers: x the piece of the recording, b the original."""
    import numpy as np
    x = x - x.mean(); n = 1 << (len(x) + len(b)).bit_length(); fx = np.fft.rfft(x, n); best = (-1, 0, 1)
    for speed in np.arange(.998, 1.0021, .0005):
        y = np.interp(np.arange(int(len(b) / speed)) * speed, np.arange(len(b)), b); y = y - y.mean(); c = np.fft.irfft(fx * np.conj(np.fft.rfft(y, n)), n)[:max(len(x) - len(y), 1)]; i = int(c.argmax()); z = x[i:i + len(y)]
        best = max(best, (float(c[i] / (np.sqrt((z ** 2).sum() * (y[:len(z)] ** 2).sum()) or 1)), i, float(speed)))
    return dict(after_ms=round(best[1] / rate * 1000, 1), likeness=round(best[0], 3), speed=round(best[2], 4))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("rom"); a.add_argument("--frames", type=int, default=300); a.add_argument("--input"); a.add_argument("--shots", default="", help="frames to save as PNG, e.g. 60,300")
    a.add_argument("--every", type=int, default=0, help="also save every Nth frame"); a.add_argument("--telemetry", help="write the game's numbers to this CSV"); a.add_argument("--sound", help="write what it plays to this .wav")
    a.add_argument("--save", help="save file to start from and update"); a.add_argument("--out", default="out"); o = a.parse_args()
    try: rows = run(o.rom, o.frames, o.out, o.input, [int(s) for s in o.shots.split(",") if s], o.every, bool(o.telemetry), save=o.save, sound=o.sound)
    except (RuntimeError, OSError, ValueError) as e: sys.exit(str(e))
    if o.telemetry:
        with open(o.telemetry, "w", newline="") as f: w = csv.writer(f); w.writerow(["frame", *(f"w{i}" for i in range(len(rows[0]) - 1))]); w.writerows(rows)
    print(f"ran {o.frames} frames of {Path(o.rom).name}" + (f", {len(rows)} rows of telemetry" if rows else "") + (f", sound {json.dumps(listen(o.sound))}" if o.sound else ""))


if __name__ == "__main__":
    if sys.argv[1:] == ["--job"]:
        job = pickle.loads(sys.stdin.buffer.read()); out = os.dup(1); os.dup2(2, 1)     # whatever a core prints must not mix with the answer
        rows = work(job); f = os.fdopen(out, "wb"); f.write(b"ROWS" + pickle.dumps(rows)); f.flush(); os._exit(0)
    main()
