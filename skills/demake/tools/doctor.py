#!/usr/bin/env python3
"""Checks that what a console needs is here, and says how to get what is not.

    python doctor.py nes md            what those consoles need (all of them without a name)
    python doctor.py nes md --fetch    also downloads what is missing into ~/.demake: ask the user first

Kits and emulator cores are other people's work, under their own licences. They are downloaded from their makers, never passed on."""
import argparse, importlib.util, io, os, platform, re, shutil, subprocess, sys, tarfile, urllib.request, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import build, play

HOME = Path.home() / ".demake"; ARM = platform.machine().lower() in ("arm64", "aarch64"); OS = {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux")
GB = "https://github.com/gbdk-2020/gbdk-2020/releases/download/4.6.0/"; PV = "https://github.com/alekmaul/pvsneslib/releases/download/4.8.0/pvsneslib_480_64b_"
KITS = {
    "gbdk": ("GBDK-2020 4.6.0, about 9 MB", GB + {"windows": "gbdk-win64.zip", "mac": "gbdk-macos-arm64.tar.gz" if ARM else "gbdk-macos.tar.gz", "linux": "gbdk-linux-arm64.tar.gz" if ARM else "gbdk-linux64.tar.gz"}[OS]),
    "sgdk": ("SGDK 2.11, about 51 MB", "https://github.com/Stephane-D/SGDK/releases/download/v2.11/sgdk211.7z"),
    "pvsneslib": ("PVSnesLib 4.8.0, about 14 MB", PV + {"windows": "windows", "mac": "darwin", "linux": "linux"}[OS] + "_release.zip"),
}
NO_SNES = OS == "mac" and not ARM or OS == "linux" and ARM       # its makers have no compiler for these: only for Macs with an Apple chip, and for Intel Linux
CORES = {"windows": "windows/x86_64", "mac": "apple/osx/arm64" if ARM else "apple/osx/x86_64", "linux": "linux/aarch64" if ARM else "linux/x86_64"}[OS]
END = {"windows": "dll", "mac": "dylib", "linux": "so"}[OS]
SUFFIX = dict(gba=".gba", gb=".gb", gbc=".gbc", nes=".nes", sms=".sms", gg=".gg", md=".md", snes=".sfc")
CHANNEL = re.search(r'channel\s*=\s*"([^"]+)"', (Path(__file__).parent / "../templates/gba/rust-toolchain.toml").read_text())[1]


def says(*cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return ""
def there(find, *a):
    try: find(*a); return True
    except OSError: return False
def program(var, *names): return any(shutil.which(n) for n in (os.environ.get(var), *names) if n)
def module(n): return importlib.util.find_spec(n) is not None


def fetch(url, folder):
    print(f"         getting {url}"); folder.mkdir(parents=True, exist_ok=True); data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "demake"}), timeout=60).read()
    if url.endswith(".7z"):
        f = folder / "kit.7z"; f.write_bytes(data)         # tar on Windows 10 and later, and on a Mac, opens these
        tar = Path(os.environ.get("SystemRoot", "")) / "System32/tar.exe"; tool = [str(tar), "-xf"] if OS == "windows" else ["7z", "x"] if shutil.which("7z") else ["bsdtar", "-xf"] if shutil.which("bsdtar") else ["tar", "-xf"]
        try: ok = subprocess.run([*tool, f.name], cwd=folder, stdout=subprocess.DEVNULL).returncode == 0
        except OSError: ok = False
        if not ok: raise OSError(f"could not open {f}: unpack it there yourself")
        f.unlink()
    elif url.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for i in z.infolist():
                at = z.extract(i, folder); mode = i.external_attr >> 16
                if mode & 0o111 and not i.is_dir(): os.chmod(at, mode & 0o777)
    else:
        with tarfile.open(fileobj=io.BytesIO(data)) as t: t.extractall(folder, filter="data")


def settle(name):
    """The kit was unpacked beside its place, often one folder down. Move it there."""
    side = HOME / (name + ".new")
    for m in build.KITS[name][1]:
        for f in sorted(side.glob("**/" + m), key=lambda f: len(f.parts)):
            shutil.move(str(f.parents[len(Path(m).parts) - 1]), str(HOME / name)); shutil.rmtree(side, ignore_errors=True); return


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("consoles", nargs="*"); a.add_argument("--fetch", action="store_true"); o = a.parse_args()
    names = ["snes" if n == "sfc" else n for n in re.split(r"[,\s]+", " ".join(o.consoles).lower()) if n] or list(SUFFIX); wrong = [n for n in names if n not in SUFFIX]
    if wrong: sys.exit(f"unknown: {' '.join(wrong)}. Known: {' '.join(SUFFIX)}")
    need = [("Python 3.12 or newer", sys.version_info >= (3, 12), "install from https://python.org"), ("numpy", module("numpy"), "python -m pip install numpy"), ("Pillow", module("PIL"), "python -m pip install pillow"), ("git", program("GIT", "git"), "install from https://git-scm.com"),
            ("a C compiler for this computer (Zig, or cc)", build.zig() or "gba" not in names and program("CC", "cc", "gcc"), "Zig is one download: https://ziglang.org/download, or python -m pip install ziglang; ZIG can name the program if it is elsewhere" + ("" if "gba" not in names else " (the GBA needs Zig itself)"))]
    if "gba" in names: need += [("Rust", program("CARGO", "cargo"), "install from https://rustup.rs"), (f"Rust {CHANNEL}", CHANNEL in says("rustup", "toolchain", "list"), f"rustup toolchain install {CHANNEL} --component rust-src")]
    if "md" in names and OS != "windows": need.append(("m68k-elf-gcc (SGDK brings its own only for Windows)", program("M68K", build.m68k() + "gcc"), "brew install m68k-elf-gcc" if OS == "mac" else "sudo apt install gcc-m68k-linux-gnu, or a m68k-elf GCC; set SGDK_PREFIX if it is called something else"))
    if "snes" in names and NO_SNES and not there(lambda: build.kit("pvsneslib")): need.append(("a Super Nintendo kit for this computer", False, "PVSnesLib is made only for Windows, Macs with an Apple chip, and Intel Linux. Choose another console, or build it from its source and set PVSNESLIB"))
    get = []
    for k in dict.fromkeys(build.KIT_OF[SUFFIX[n]] for n in names if n != "gba" and not (n == "snes" and NO_SNES)): get.append((KITS[k][0], lambda k=k: build.kit(k), KITS[k][1], HOME / k, k))
    for c in dict.fromkeys(play.CONSOLES[SUFFIX[n]][0] for n in names): get.append((f"emulator core {c}, about 1 MB", lambda c=c: play.core_file(c), f"https://buildbot.libretro.com/nightly/{CORES}/latest/{c}_libretro.{END}.zip", HOME / "cores", None))
    missing = 0
    for name, ok, how in need: print(("ok       " if ok else "MISSING  ") + name + ("" if ok else f"  ->  {how}")); missing += not ok
    for name, find, url, folder, kit in get:
        ok = there(find)
        if not ok and o.fetch:
            try:
                if kit and folder.exists(): raise OSError(f"{folder} is there already, but not complete: move it away first")
                fetch(url, HOME / (kit + ".new") if kit else folder); kit and settle(kit); ok = there(find)
            except (OSError, zipfile.BadZipFile, tarfile.TarError) as e: print(f"         {e}")
        print(("ok       " if ok else "MISSING  ") + name + ("" if ok else f"  ->  {url}\n         unpack into {folder}" + ("" if o.fetch else ", or run this again with --fetch"))); missing += not ok
    chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chrome") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    for name, ok, how in (("Node.js, to run a web game's own code", program("NODE", "node"), "install from https://nodejs.org"), ("ffmpeg, to read mp3 and ogg sounds", program("FFMPEG", "ffmpeg"), "install from https://ffmpeg.org"), ("Chrome, for pictures of a web game", Path(chrome).exists(), "install it, or set CHROME to the browser")): print(("ok       " if ok else "optional ") + name + ("" if ok else f"  ->  {how}"))
    sys.exit(bool(missing))


if __name__ == "__main__": main()
