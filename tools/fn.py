"""Print functions from work/dis (tools/disall.py), short form: `fn.py [ovNNN] ADDR..` one function each,
`fn.py [ovNNN] ADDR-END` a range, `fn.py x VALUE..` every caller and every literal that names VALUE."""
import re
import sys
from pathlib import Path

DIS = Path(__file__).resolve().parent.parent / "work" / "dis"


def load(name):
    rows = [ln.split(" ", 2) for ln in (DIS / f"{name}.s").read_text(encoding="utf-8").splitlines()]
    return [(int(a, 16), t) for a, _, t in rows]


def show(rows, lo, hi=None):
    for a, t in rows:
        if a < lo:
            continue
        if hi is None and a > lo and re.match(r"(push|stmdb sp!)", t) or hi is not None and a >= hi:
            break
        print(f"{a:08X} {t}")


def main(args):
    if args[0] == "x":
        for v in args[1:]:
            pat = re.compile(rf"(bl?x?(eq|ne|lt|gt|le|ge|lo|hs|hi|ls)? #0x{int(v, 16):x}$|; ={int(v, 16):08X})")
            for f in sorted(DIS.glob("*.s")):
                for ln in f.read_text(encoding="utf-8").splitlines():
                    if pat.search(ln):
                        print(f.stem, ln[:8], ln[18:])
        return
    name = args.pop(0) if args[0].startswith("ov") else "arm9"
    rows = load(name)
    for a in args:
        lo, _, hi = a.partition("-")
        show(rows, int(lo, 16), int(hi, 16) if hi else None)
        print()


if __name__ == "__main__":
    main(sys.argv[1:])
