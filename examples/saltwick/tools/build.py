#!/usr/bin/env python3
"""Build a ROM from C files for one console. (The Game Boy Advance is built with cargo; see references/gba.md.)

    python build.py game.nes rules.c main.c art.c --include gen/nes --title "MY GAME" --save

The console is chosen by the name of the ROM: .gb .gbc .nes .sms .gg .gen .sfc (.md is a Mega Drive ROM too, but websites take it for text)
Kits are looked for in $GBDK, $SGDK and $PVSNESLIB, then in ~/.demake. tools/doctor.py says what is missing.
Each build defines one of CONSOLE_GB, CONSOLE_GBC, CONSOLE_NES, CONSOLE_SMS, CONSOLE_GG, CONSOLE_MD, CONSOLE_SNES.
"""
import argparse, importlib.util, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path

KITS = dict(gbdk=("GBDK", ("bin/lcc.exe", "bin/lcc")), sgdk=("SGDK", ("inc/genesis.h",)), pvsneslib=("PVSNESLIB", ("devkitsnes/bin/816-tcc.exe", "devkitsnes/bin/816-tcc")))
KIT_OF = {".gb": "gbdk", ".gbc": "gbdk", ".nes": "gbdk", ".sms": "gbdk", ".gg": "gbdk", ".md": "sgdk", ".sfc": "pvsneslib"}
NAME_OF = {".gb": "GB", ".gbc": "GBC", ".nes": "NES", ".sms": "SMS", ".gg": "GG", ".md": "MD", ".sfc": "SNES"}


def kit(name):
    var, marks = KITS[name]
    for folder in (os.environ.get(var), Path.home() / ".demake" / name):
        if folder:
            for mark in marks:
                if (Path(folder) / mark).exists(): return Path(folder).resolve()
    raise FileNotFoundError(f"{name} is missing. Set {var} to its folder, or run tools/doctor.py.")



def zig():
    """The Zig program: $ZIG, the one on the path, or the one from `pip install ziglang`. None if there is none."""
    spec = importlib.util.find_spec("ziglang"); own = Path(spec.origin).parent / ("zig.exe" if os.name == "nt" else "zig") if spec and spec.origin else None
    return os.environ.get("ZIG") or shutil.which("zig") or (str(own) if own and own.exists() else None)


def m68k():
    """How the names of the Mega Drive compiler's programs begin, on a Mac or Linux: Homebrew's m68k-elf-gcc, or Debian's and Ubuntu's gcc-m68k-linux-gnu."""
    return os.environ.get("SGDK_PREFIX") or next((p for p in ("m68k-elf-", "m68k-linux-gnu-") if shutil.which(p + "gcc")), "m68k-elf-")


def sh(cmd, cwd, env=None):
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, errors="replace", env=env)
    said = "\n".join(l for l in (p.stdout + p.stderr).splitlines() if l.strip())
    if p.returncode: raise RuntimeError(f"{Path(cmd[0]).name} failed:\n{said}")
    return said


def gbdk(kind, files, includes, work, title, save, options):
    root = kit("gbdk"); lcc = next(root / m for m in KITS["gbdk"][1] if (root / m).exists())
    port = {".gb": "sm83:gb", ".gbc": "sm83:gb", ".nes": "mos6502:nes", ".sms": "z80:sms", ".gg": "z80:gg"}[kind]
    cmd = [lcc, f"-m{port}", f"-DCONSOLE_{NAME_OF[kind]}", "-Wf--opt-code-speed", "-Wf--max-allocs-per-node20000", *(f"-I{i}" for i in includes), *options]
    if kind in (".gb", ".gbc"): cmd += [*(["-Wm-yC"] if kind == ".gbc" else []), *(["-Wl-yt0x1B", "-Wm-yt0x1B", "-Wm-ya1"] if save else [])]
    if kind in (".sms", ".gg") and save: cmd.append("-Wm-yo4")                 # a cartridge of 64 KB or more has the chip that switches save memory in
    rom = work / ("game" + kind); said = sh([*cmd, "-o", rom.name, *(f.name for f in files)], work); b = bytearray(rom.read_bytes())
    if kind in (".gb", ".gbc"):                                                # the kit's own option cannot take a name with a space in it
        size = 16 if kind == ".gb" else 11; b[0x134:0x134 + size] = title.upper()[:size - (kind == ".gb")].encode("ascii", "replace").ljust(size, b"\0")
        x = 0
        for v in b[0x134:0x14d]: x = x - v - 1 & 255
        b[0x14d] = x; b[0x14e] = b[0x14f] = 0; struct.pack_into(">H", b, 0x14e, sum(b) & 0xffff)
    if kind == ".nes" and save: b[6], b[7] = 0x23, b[7] & 15                       # the kit's cartridge (mapper 30) has no memory at 0x6000; this one (mapper 2 with a battery) has 8 KB, and two screens side by side
    return bytes(b), said


def sgdk(kind, files, includes, work, title, save, options):
    root = kit("sgdk"); here = root / "bin/gcc.exe"; own = os.name == "nt" and here.exists()
    tool = lambda n: root / f"bin/{n}.exe" if own else m68k() + n
    # The kit is written for the C of 2017, and its library holds code for its own compiler's last step (LTO), which another version cannot read.
    flags = ["-std=gnu17", *([] if own else ["-fno-lto", "-fno-pic"]), "-DSGDK_GCC", "-DCONSOLE_MD", "-m68000", "-O2", "-Wall", "-Wextra", "-Wno-shift-negative-value", "-Wno-main", "-Wno-unused-parameter", "-fno-builtin", "-ffunction-sections", "-fdata-sections", "-fms-extensions", "-fomit-frame-pointer",
             "-I.", *(f"-I{i}" for i in includes), f"-I{root / 'inc'}", f"-I{root / 'res'}", f"-I{root / 'src'}", *([f"-B{root / 'bin'}"] if own else []), *options]
    (work / "out").mkdir(exist_ok=True); shutil.copy(root / "src/boot/sega.s", work / "sega.s"); said = []
    sh([tool("gcc"), *flags, "-c", root / "src/boot/rom_head.c", "-o", "head.o"], work); sh([tool("objcopy"), "-O", "binary", "head.o", "out/rom_head.bin"], work)
    sh([tool("gcc"), "-x", "assembler-with-cpp", "-Wa,--register-prefix-optional,--bitwise-or", *flags, "-c", "sega.s", "-o", "sega.o"], work)
    for f in files: said.append(sh([tool("gcc"), *flags, "-c", f.name, "-o", f.stem + ".o"], work))
    sh([tool("gcc"), "-m68000", *([f"-B{root / 'bin'}"] if own else ["-fno-lto", "-fno-use-linker-plugin", "-static", "-Wl,--build-id=none"]), "-n", "-T", root / "md.ld", "-nostdlib", "sega.o", *(f.stem + ".o" for f in files), root / "lib/libmd.a", root / "lib/libgcc.a", "-o", "game.elf", "-Wl,--gc-sections"], work)
    sh([tool("objcopy"), "-O", "binary", "game.elf", "game.bin"], work); b = bytearray((work / "game.bin").read_bytes()); b += bytes(-len(b) % 131072)
    name = title.upper()[:48].ljust(48).encode("ascii", "replace"); b[0x110:0x120] = b"(C)DEMAKE       "; b[0x120:0x150] = name; b[0x150:0x180] = name; b[0x1a4:0x1a8] = struct.pack(">I", len(b) - 1)
    b[0x1b0:0x1bc] = b"RA\xf8\x20" + struct.pack(">2I", 0x200001, 0x203fff) if save else b" " * 12
    b[0x1c8:0x1f0] = b" " * 40; b[0x18e:0x190] = struct.pack(">H", sum(struct.unpack(f">{(len(b) - 512) // 2}H", b[512:])) & 0xffff)
    return bytes(b), "\n".join(filter(None, said))


def shifts(asm):
    # The compiler and its own library use different names for shifting a 32-bit number by a variable amount.
    t = asm.read_text(); n = t
    for a, b in (("ashldi3", "shldi3"), ("lshrdi3", "shrdi3"), ("ashrdi3", "sardi3")): n = n.replace("tcc__" + a, "tcc__" + b)
    if n != t: asm.write_text(n, newline="\n")


def zeros(asms):
    """C promises that variables start at 0. The Super Nintendo kit's start-up code does not see to it, so main() does here."""
    head = '.RAMSECTION ".bss" BANK $7e SLOT 2\n'; clear = ""; mains = []
    for f in asms:
        t = f.read_text(); n = f.stem
        if head in t:
            a = t.index(head) + len(head); b = t.index(".ENDS", a)
            if t[a:b].strip():
                t = t[:a] + f"zero_from_{n} dsb 2\n" + t[a:b].rstrip() + f"\nzero_to_{n} dsb 2\n" + t[b:]; f.write_text(t, newline="\n")
                clear += f"ldx.w #zero_from_{n}\nzero_{n}:\nsta.l $7e0000,x\ninx\ninx\ncpx.w #zero_to_{n}\nbcc zero_{n}\n"
        if "\nmain:\n" in t: mains.append(f)
    if len(mains) != 1: raise RuntimeError("exactly one file must have a main()")
    f = mains[0]; f.write_text(f.read_text().replace("\nmain:\n", "\nmain:\nrep #$30\nlda.w #0\n" + clear), newline="\n")


def snes(kind, files, includes, work, title, save, options):
    root = kit("pvsneslib"); end = ".exe" if os.name == "nt" else ""; dev = root / "devkitsnes"; lib = root / "pvsneslib/lib/LoROM_FastROM"; said = []
    head = (dev / "include/hdr.asm.in").read_text(); size = 8
    for k, v in dict(HIROMDEF="", FASTROMDEF=".DEFINE FASTROM 1", ROMTITLE=title.upper()[:21].ljust(21), CARTRIDGETYPE="02" if save else "00", ROMSIZE="08", SRAMSIZE="03" if save else "00", COUNTRY="01", LICENSEECODE="00", VERSION="00", ROMBANKS=str(size), ROMBANKSIZE="8000", ROMMODE="LOROM", ROMSPEED="FASTROM").items(): head = head.replace(f"@{k}@", v)
    (work / "hdr.asm").write_text(head); objects = []
    tunes = [f.name for f in files if f.suffix == ".it"]; files = [f for f in files if f.suffix != ".it"]
    if tunes: said.append(sh([dev / f"tools/smconv{end}", "-s", "-o", "soundbank", "-b", "5", *tunes], work))
    for f in files:
        s = f.stem
        said.append(sh([dev / f"bin/816-tcc{end}", f"-I{root / 'pvsneslib/include'}", f"-I{dev / 'include'}", "-I.", *(f"-I{i}" for i in includes), "-DCONSOLE_SNES", *options, "-Wall", "-c", f.name, "-F", "-o", s + ".ps"], work))
        sh([dev / f"tools/816-opt{end}", "-i", s + ".ps", "-o", s + ".asp"], work); shifts(work / (s + ".asp")); sh([dev / f"tools/constify{end}", f.name, s + ".asp", s + ".asm"], work); objects.append(s)
    zeros([work / (s + ".asm") for s in objects])
    if tunes: objects.append("soundbank")
    for s in objects + ["hdr"]: sh([dev / f"bin/wla-65816{end}", "-d", "-s", "-x", "-o", s + ".obj", s + ".asm"], work)
    (work / "linkfile").write_text("[objects]\n" + "\n".join([*(s + ".obj" for s in objects), "hdr.obj", *(str(p) for p in sorted(lib.glob("*.obj")))]) + "\n")
    said.append(sh([dev / f"bin/wlalink{end}", "-d", "-s", "-A", "-c", "-L", lib, "linkfile", "game.sfc"], work)); return (work / "game.sfc").read_bytes(), "\n".join(l for s in said for l in s.splitlines() if "warn" in l.lower() and "DUPLICATE" not in l.upper())


def build(rom, files, includes=(), title="DEMAKE", save=False, options=(), keep=None):
    """Returns what the compiler had to say. `keep` is a folder for the files made on the way, to look at when something is odd."""
    rom = Path(rom).resolve(); kind = rom.suffix.lower(); kind = ".md" if kind in (".gen", ".bin") else kind
    if kind not in KIT_OF: raise ValueError(f"no kit builds {rom.name}. Known: {' '.join(KIT_OF)}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        work = Path(keep).resolve() if keep else Path(folder); work.mkdir(parents=True, exist_ok=True)
        # Everything is built from copies in one folder: the older compilers trip over long paths and spaces, and no path ends up in the ROM.
        files = [Path(f).resolve() for f in files]
        for d in {*(f.parent for f in files), *(Path(i).resolve() for i in includes)}:
            for h in d.glob("*.h"): shutil.copy(h, work / h.name)
        for f in files: shutil.copy(f, work / f.name)
        make = dict(gbdk=gbdk, sgdk=sgdk, pvsneslib=snes)[KIT_OF[kind]]; data, said = make(kind, [work / f.name for f in files], ["."], work, title, save, list(options))
    home = Path.home().name.encode()
    if any(t in data for t in (home + b"\\", home + b"/")): raise RuntimeError("the ROM holds a path with your user name. Remove uses of __FILE__ and asserts.")
    rom.parent.mkdir(parents=True, exist_ok=True); rom.write_bytes(data); return said


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("rom"); a.add_argument("files", nargs="+"); a.add_argument("--include", action="append", default=[])
    a.add_argument("--title", default="DEMAKE"); a.add_argument("--save", action="store_true", help="a cartridge that keeps a save"); a.add_argument("--define", action="append", default=[]); a.add_argument("--keep", help="keep the files made on the way in this folder"); o = a.parse_args()
    try: said = build(o.rom, o.files, o.include, o.title, o.save, [f"-D{d}" for d in o.define], o.keep)
    except (RuntimeError, OSError, ValueError) as e: sys.exit(str(e))
    print(said + ("\n" if said else "") + f"built {o.rom}, {Path(o.rom).stat().st_size // 1024} KB")
