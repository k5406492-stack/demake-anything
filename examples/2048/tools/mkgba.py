#!/usr/bin/env python3
"""Turn a built ELF into a .gba file:  python mkgba.py target/thumbv4t-none-eabi/release/mygame out.gba --title MYGAME

Emulators and most flash carts accept the result. For a cartridge booted by a real console's own BIOS, use
`cargo install agb-gbafix` instead: it also writes the logo data that the BIOS checks for.
"""
import argparse, struct
from pathlib import Path

def convert(elf, out, title="DEMAKE", code="ZDMK"):
    b = Path(elf).read_bytes(); assert b[:4] == b"\x7fELF", "not an ELF file"
    at, = struct.unpack_from("<I", b, 28); size, n = struct.unpack_from("<HH", b, 42); rom = bytearray()
    for i in range(n):
        kind, offset, _, load, length = struct.unpack_from("<5I", b, at + i * size)
        if kind == 1 and length and 0x08000000 <= load < 0x0A000000:
            start = load - 0x08000000; rom.extend(b"\xff" * (start + length - len(rom))); rom[start:start + length] = b[offset:offset + length]
    rom[0xA0:0xAC] = title.upper().encode()[:12].ljust(12, b"\0"); rom[0xAC:0xB0] = code.encode()[:4]; rom[0xB2] = 0x96
    rom[0xBD] = -(0x19 + sum(rom[0xA0:0xBD])) & 0xff
    home = Path.home(); private = [w for w in (str(home), home.as_posix(), "/" + home.as_posix()[0].lower() + home.as_posix()[2:]) if len(w) > 5 and w.encode() in rom]
    if private: raise SystemExit(f"Not written: the game contains your folder name ({private[0]}), from the compiler's crash messages.\nSet trim-paths as templates/gba does in Cargo.toml and .cargo/config.toml, then build again.")
    rom.extend(b"\xff" * (-len(rom) % 4)); Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_bytes(rom); return len(rom)

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("elf"); a.add_argument("out"); a.add_argument("--title", default="DEMAKE"); a.add_argument("--code", default="ZDMK"); o = a.parse_args()
    print(f"{o.out}: {convert(o.elf, o.out, o.title, o.code) / 1024:.0f} KB")
