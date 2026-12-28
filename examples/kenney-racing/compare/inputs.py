"""Turns a recorded drive (one [steer, gas] per tick) into a gbarun input script, after pressing START on the title."""
import json, sys
def script(drive, start=60, lead=20):
    """Returns gbarun input lines. The race loads for a few frames after START; keys begin `lead` frames later."""
    out = [f"{start} START", f"{start + 3} NONE"]; last = (0, 0)
    for i, (x, z) in enumerate(drive):
        if (x, z) != last:
            keys = [k for k, on in (("LEFT", x < 0), ("RIGHT", x > 0), ("A", z > 0), ("B", z < 0)) if on]
            out.append(f"{start + lead + i} {'+'.join(keys) or 'NONE'}"); last = (x, z)
    return "\n".join(out) + "\n"
if __name__ == "__main__":
    open(sys.argv[2], "w").write(script(json.load(open(sys.argv[1]))))
