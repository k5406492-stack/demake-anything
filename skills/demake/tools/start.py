#!/usr/bin/env python3
"""Sets up a new project:  python start.py ../my-game --consoles nes,gba

One small working game for each console you name: a thing that moves, a score, a sound, a save, and a proof that already runs.
The rules are written once, in C, for all of them. --rust is for a game that is only for the Game Boy Advance: rules in Rust."""
import argparse, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; TEMPLATES = HERE.parent / "templates"
FOLDER = dict(gb="gbdk", gbc="gbdk", nes="gbdk", sms="gbdk", gg="gbdk", md="md", snes="snes", gba="gba")

KIT = dict(gba="agb (MPL 2.0, https://agbrs.dev)", md="SGDK (MIT, https://github.com/Stephane-D/SGDK)", snes="PVSnesLib (MIT, https://github.com/alekmaul/pvsneslib)") | dict.fromkeys(("gb", "gbc", "nes", "sms", "gg"), "GBDK-2020 (GPL 2 with an exception for the games made with it, https://github.com/gbdk-2020/gbdk-2020)")

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("folder", type=Path); a.add_argument("--consoles", required=True, help=" ".join(FOLDER)); a.add_argument("--rust", action="store_true"); o = a.parse_args()
    names = ["snes" if n == "sfc" else n for n in o.consoles.lower().replace(",", " ").split()]; wrong = [n for n in names if n not in FOLDER]
    if wrong: sys.exit(f"unknown: {' '.join(wrong)}. Known: {' '.join(FOLDER)}")
    if o.rust and names != ["gba"]: sys.exit("--rust is for the Game Boy Advance alone")
    if o.folder.exists() and any(o.folder.iterdir()): sys.exit(f"{o.folder} is not empty")
    copy = lambda a, b=None: shutil.copytree(TEMPLATES / a, o.folder / (b or Path(a).name), dirs_exist_ok=True, ignore=shutil.ignore_patterns("target", "__pycache__", "out"))
    def swap(f, a, b): f = o.folder / f; s = f.read_text(encoding="utf-8"); assert a in s, (f, a); f.write_text(s.replace(a, b), encoding="utf-8", newline="\n")
    o.folder.mkdir(parents=True, exist_ok=True); shutil.copytree(HERE, o.folder / "tools", ignore=shutil.ignore_patterns("__pycache__", "start.py", "doctor.py"))
    for f in (".gitignore", "fetch_original.py"): shutil.copy(TEMPLATES / f, o.folder)
    (o.folder / "bake").mkdir(); copy("c/proof")
    if o.rust: copy("gba"); copy("sim"); copy("extras", "gba/extras"); (o.folder / "proof/player.c").unlink(); swap("proof/prove.py", "LAYOUT, SAVES = None, True", 'LAYOUT, SAVES = "tick held pressed x y score", False')
    else:
        copy("c/rules"); copy("c/common"); copy("c/music"); shutil.copy(TEMPLATES / "c/bake/music.py", o.folder / "bake")
        if "gba" in names:
            copy("gba"); copy("extras", "gba/extras"); copy("c/gba"); (o.folder / "gba/src/telemetry.rs").unlink(); swap("gba/Cargo.toml", 'sim = { path = "../sim" }\n', "")
        if names != ["gba"]:
            shutil.copy(TEMPLATES / "c/bake/art.py", o.folder / "bake")
            for f in sorted({FOLDER[n] for n in names} - {"gba"}): copy("c/" + f)
    shutil.copy(TEMPLATES / "c/make.py", o.folder); swap("make.py", "CONSOLES = []", f"CONSOLES = {names!r}")
    (o.folder / "LICENSES.txt").write_text("What this game is made from, whose it is, and under which licence. Hand it over with the ROM: most licences ask for that.\n\nThe original:\n  (name, link, commit)\n  (its copyright line and the full text of its licence)\n\nFonts, art and sound that did not come with it:\n\nThe ROM contains parts of its building kit: " + ", ".join(dict.fromkeys(KIT[n] for n in names)) + ".\n", newline="\n")
    print(f"{o.folder} is ready. Next, in it:" + ("\n  python bake/art.py          pictures" if names != ["gba"] else "") + ("" if o.rust else "\n  python bake/music.py        music") + "\n  python make.py              ROMs, in out/\n  python proof/prove.py       plays them all and checks them")


if __name__ == "__main__": main()
