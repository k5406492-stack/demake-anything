#!/usr/bin/env python3
"""Run a GBA ROM in the official mGBA app, unattended, and record what happened.

    python gbarun.py game.gba --frames 600 --input drive.txt --shots 60,300 --telemetry run.csv --out out/

Input files hold one line per change: "<frame> <keys>", for example "120 A+LEFT" or "180 NONE".
Telemetry is read from a struct the game keeps in RAM (see references/proving.md).
On Windows mGBA runs on its own hidden desktop, so no window appears and no key press leaks in.
On Linux without a display, install xvfb and this script uses xvfb-run by itself.
"""
import argparse, csv, itertools, os, re, shutil, struct, subprocess, sys, tempfile, time
from pathlib import Path

KEYS = {k: 1 << i for i, k in enumerate(["A", "B", "SELECT", "START", "RIGHT", "LEFT", "UP", "DOWN", "R", "L"])}
_COUNT = itertools.count()

LUA = r'''
local CLEAN, SAVE = %(clean)s, %(save)s
local F, SHOTS, EVERY, OUT, TELE = %(frames)d, {%(shots)s}, %(every)d, [[%(out)s]], %(tele)s
local INPUT = {%(input)s}
local log = io.open(OUT .. "/run.log", "w")
local tf = TELE and io.open(OUT .. "/telemetry.hex", "w") or nil
local n, keys, at, len = 0, 0, nil, 0
local function find()
  for _, r in ipairs({{0x03000000, 0x8000}, {0x02000000, 0x40000}}) do
    local s = emu:readRange(r[1], r[2])
    local from = 1
    while true do
      local i = s:find("DEMAKE02", from, true)
      if not i then break end
      local a = r[1] + i - 1
      local words = emu:read32(a + 8)
      if a %% 4 == 0 and words > 0 and words <= 64 then return a, 16 + words * 8 end
      from = i + 1
    end
  end
end
local function hex(s) return (s:gsub(".", function(c) return string.format("%%02x", c:byte()) end)) end
-- The emulator may have run on before this script attached: restart so frame 1 is power-on.
emu:setKeys(INPUT[0] or 0)
-- It may also have saved by then. Put the save memory back first: the given file, or empty.
if CLEAN then
  local given = SAVE and io.open(SAVE, "rb"); local bytes = given and given:read("a") or ""
  if given then given:close() end
  for i = 0, 0x7fff do emu:write8(0x0e000000 + i, bytes:byte(i + 1) or 0xff) end
end
emu:reset()
callbacks:add("frame", function()
  n = n + 1
  if TELE then
    if not at then at, len = find() end
    if at then tf:write(n, " ", hex(emu:readRange(at, len)), "\n") end
  end
  if SHOTS[n] or (EVERY > 0 and n %% EVERY == 0) then emu:screenshot(string.format("%%s/f%%05d.png", OUT, n)) end
  if INPUT[n] then keys = INPUT[n]; emu:setKeys(keys) end
  if n >= F then
    if tf then tf:close() end
    log:write("done ", n, "\n"); log:close(); os.exit(0)
  end
end)
callbacks:add("crashed", function() log:write("crashed at frame ", n, "\n"); log:close(); os.exit(3) end)
'''


def find_mgba(given):
    for c in [given, os.environ.get("MGBA"), shutil.which("mgba-qt"), shutil.which("mGBA"), shutil.which("mgba"),
              r"C:\Program Files\mGBA\mGBA.exe", "/Applications/mGBA.app/Contents/MacOS/mGBA"]:
        if c and Path(c).exists():
            return str(c)
    sys.exit("mGBA 0.11 or newer not found. Pass --mgba PATH or set MGBA. Get it from https://mgba.io/downloads.html")


def parse_input(path):
    """Return {frame: mask}."""
    out = {}
    if not path:
        return out
    for line in Path(path).read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        frame, keys = line.split(None, 1)
        mask = 0
        for k in re.split(r"[+\s]+", keys.upper()):
            if k not in ("NONE", ""):
                mask |= KEYS[k]
        out[int(frame)] = mask
    return out


def panic(game_log):
    """The game's own crash message, if it has printed one. mGBA would otherwise wait on an error box."""
    try:
        text = Path(game_log).read_text(errors="replace")
    except OSError:
        return ""
    return "\n".join(l for l in text.splitlines() if "FATAL" in l.upper())


def launch(cmd, timeout, game_log):
    """Run cmd where nobody can see it. Returns the exit code, or None on timeout."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes as w
        u, k = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
        class SI(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("r1", w.LPWSTR), ("desk", w.LPWSTR), ("title", w.LPWSTR)] + \
                       [(f"d{i}", w.DWORD) for i in range(8)] + [("show", w.WORD), ("r2", w.WORD), ("r3", ctypes.c_void_p),
                        ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]
        class PI(ctypes.Structure):
            _fields_ = [("p", w.HANDLE), ("t", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]
        u.CreateDesktopW.restype = w.HANDLE
        u.CreateDesktopW.argtypes = [w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
        u.CloseDesktop.argtypes = [w.HANDLE]
        k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        k.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
        k.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
        k.CloseHandle.argtypes = [w.HANDLE]
        name = f"demake{os.getpid()}_{next(_COUNT)}"
        desk = u.CreateDesktopW(name, None, None, 0, 0x10000000, None)
        if not desk:
            raise OSError(ctypes.get_last_error(), "could not create a hidden desktop")
        si, pi = SI(), PI()
        si.cb, si.desk = ctypes.sizeof(SI), name
        line = ctypes.create_unicode_buffer(subprocess.list2cmdline(cmd))
        if not k.CreateProcessW(None, line, None, None, False, 0, None, None, ctypes.byref(si), ctypes.byref(pi)):
            err = ctypes.get_last_error(); u.CloseDesktop(desk)
            raise OSError(err, "could not start mGBA")
        end, done = time.time() + timeout, False
        while not done and time.time() < end and not panic(game_log):
            done = k.WaitForSingleObject(pi.p, 100) == 0
        code = w.DWORD()
        if done:
            k.GetExitCodeProcess(pi.p, ctypes.byref(code))
        else:
            k.TerminateProcess(pi.p, 1); k.WaitForSingleObject(pi.p, 5000)
        for h in (pi.t, pi.p):
            k.CloseHandle(h)
        u.CloseDesktop(desk)
        return code.value if done else None
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a"] + cmd
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); end = time.time() + timeout
    while p.poll() is None and time.time() < end and not panic(game_log):
        time.sleep(0.05)
    if p.poll() is None:
        p.kill(); p.wait(); return None
    return p.returncode


def run(rom, frames, out, input_file=None, shots=(), every=0, telemetry=False, mgba=None, timeout=None, keys=None, save=None):
    """Run the ROM and return telemetry rows as [frame, word0, word1, ...] (signed 32-bit)."""
    out = Path(out).resolve(); out.mkdir(parents=True, exist_ok=True)
    for name in ("run.log", "telemetry.hex"):
        (out / name).unlink(missing_ok=True)
    keys = keys if keys is not None else parse_input(input_file)
    # mGBA on Windows can stall on a ROM opened from the temp folder, so work beside the output or beside the ROM.
    temp = Path(tempfile.gettempdir()).resolve(); homes = [d for d in (out, Path(rom).resolve().parent) if temp not in (d, *d.parents)]
    if not homes and os.name == "nt": raise RuntimeError("mGBA stalls on files in the temp folder. Give --out a folder outside it.")
    work = (homes or [out])[0] / f".gbarun-{os.getpid()}-{next(_COUNT)}"; work.mkdir()
    try:
        # A private copy keeps save files from one run out of the next.
        copy = work / ("game" + (Path(rom).suffix or ".elf")); shutil.copy(rom, copy)
        if save and Path(save).exists():
            shutil.copy(save, copy.with_suffix(".sav")); shutil.copy(save, work / "given.sav")
        sram = b"SRAM_V" in Path(rom).read_bytes()   # flash and EEPROM chips take writes differently: left alone
        lua = work / "run.lua"
        lua.write_text(LUA % dict(clean=str(sram).lower(), save=f"[[{(work / 'given.sav').as_posix()}]]" if (work / "given.sav").exists() else "nil", frames=frames, shots=",".join(f"[{s}]=true" for s in shots), every=every,
                                  out=out.as_posix(), tele="true" if telemetry else "false",
                                  input=",".join(f"[{f}]={m}" for f, m in keys.items())))
        cmd = [find_mgba(mgba)]
        for c in ("mute=1", "audioSync=0", "videoSync=0", "rewindEnable=0", "pauseOnFocusLost=0", "updateAutoCheck=0",
                  "logToFile=1", f"logFile={work / 'game.log'}", "logLevel=127", "logLevel.gba.debug=127"):
            cmd += ["-C", c]
        cmd += ["--script", str(lua), str(copy)]
        code = launch(cmd, timeout or 20 + frames / 60, work / "game.log")
        if panic(work / "game.log"):
            raise RuntimeError("the game crashed: " + panic(work / "game.log"))
        log = (out / "run.log").read_text() if (out / "run.log").exists() else ""
        if not log.startswith("done"):
            raise RuntimeError(f"mGBA did not finish (exit {code}): {log.strip() or 'no log written'}")
        if save and copy.with_suffix(".sav").exists():
            shutil.copy(copy.with_suffix(".sav"), save)
        rows = []
        if telemetry:
            for line in (out / "telemetry.hex").read_text().splitlines():
                f, h = line.split(); b = bytes.fromhex(h)
                count, live = struct.unpack_from("<2I", b, 8); rows.append([int(f), *struct.unpack_from(f"<{count}i", b, 16 + 4 * count * (live & 1))])
            (out / "telemetry.hex").unlink()
            if not rows:
                raise RuntimeError("the game never published telemetry (magic DEMAKE02 not found in RAM)")
        return rows
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("rom"); a.add_argument("--frames", type=int, default=300); a.add_argument("--input")
    a.add_argument("--shots", default="", help="frames to save as PNG, e.g. 60,300")
    a.add_argument("--every", type=int, default=0, help="also save every Nth frame")
    a.add_argument("--telemetry", help="write telemetry to this CSV"); a.add_argument("--out", default="gbarun-out")
    a.add_argument("--save", help="battery save file to start from and write back, to test saving")
    a.add_argument("--mgba"); a.add_argument("--timeout", type=float)
    o = a.parse_args(); t = time.time()
    rows = run(o.rom, o.frames, o.out, o.input, [int(s) for s in o.shots.split(",") if s], o.every, bool(o.telemetry), o.mgba, o.timeout, save=o.save)
    if o.telemetry:
        with open(o.telemetry, "w", newline="") as f:
            csv.writer(f).writerows([["frame"] + [f"w{i}" for i in range(len(rows[0]) - 1)]] + rows)
    print(f"ran {o.frames} frames in {time.time() - t:.1f}s; output in {o.out}")


if __name__ == "__main__":
    main()
