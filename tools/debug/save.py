"""Save editor for .dsv/.sav files the game wrote (layout: docs/re/debug.md).

    python -X utf8 tools/debug/save.py IN.dsv                              show every slot, check checksums and mirrors
    python -X utf8 tools/debug/save.py IN.dsv OUT.dsv [--slot 0] [--name WWWWWWW] [--points N] [--items N|ID=N,..]
                                       [--var ID=N,..] [--flag ID=0|1,..]

Edits one slot (an empty one starts as a copy of slot 0, which must hold a save) and writes both copies with fresh checksums. Variable and flag ids are hex
(variables 14-16F, flags 1000-13FF), item ids decimal (the item table's record number); --items N sets all of them.
"""
import argparse
import struct
import sys
from pathlib import Path

MAGIC = b"0MAK"
SLOTS, MIRROR, SIZE = (0x800, 0x3000, 0x5800), 0x8000, 0x2800
NAME, POINTS, ITEMS, N_ITEMS = 0x0C, 0x40, 0x1480, 511
MAX_POINTS = 99999999


def checksum(d):
    """Internet checksum over little-endian halfwords (0x02016510)."""
    s = sum(struct.unpack(f"<{len(d) // 2}H", d))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return s ^ 0xFFFF


def var_at(i):
    """Offset of variable (or flag word) i: the load routine 0x02032080 reads 14-2C and 2D-1AF from two places."""
    if 0x14 <= i < 0x2D:
        return 0x17C0 + 4 * (i - 0x14)
    if 0x2D <= i < 0x1B0:
        return 0x1958 + 4 * (i - 0x2D)
    raise ValueError(f"variable {i:X} is not saved (14-16F are)")


def flag_at(i):
    if not 0x1000 <= i < 0x1400:
        raise ValueError(f"flag {i:X}: want 1000-13FF")
    return var_at(0x170 + (i - 0x1000) // 16), 1 << (i % 16)


def slot_state(d, at):
    s = d[at:at + SIZE]
    if s[:4] != MAGIC:
        return "empty"
    return "ok" if struct.unpack_from("<I", s, 4)[0] == checksum(s[8:]) else "BAD CHECKSUM"


def edit(s, name=None, points=None, items=None, vars=None, flags=None):
    """The slot's bytes with the changes and a new checksum."""
    s = bytearray(s)
    if name is not None:
        if not 1 <= len(name) <= 7:
            raise ValueError("a name has 1 to 7 characters")
        s[NAME:NAME + 16] = name.encode("utf-16-le").ljust(16, b"\0")
    if points is not None:
        if not 0 <= points <= MAX_POINTS:
            raise ValueError(f"points: 0 to {MAX_POINTS}")
        struct.pack_into("<I", s, POINTS, points)
    for i, n in (items or {}).items():
        if not (1 <= i < N_ITEMS and 0 <= n <= 127):  # signed byte
            raise ValueError(f"item {i}={n}: want id 1-{N_ITEMS - 1}, count 0-127")
        s[ITEMS + i] = n
    for i, n in (vars or {}).items():
        if i >= 0x170:
            raise ValueError(f"variable {i:X}: 170 and up are flag words, use --flag")
        struct.pack_into("<i", s, var_at(i), n)
    for i, on in (flags or {}).items():
        at, m = flag_at(i)
        w = struct.unpack_from("<H", s, at)[0]
        # the game stores the halfword sign-extended
        struct.pack_into("<i", s, at, struct.unpack("<h", struct.pack("<H", w | m if on else w & ~m))[0])
    struct.pack_into("<I", s, 4, checksum(s[8:]))
    return bytes(s)


def pairs(text, base):
    return {int(k, base): int(v) for k, v in (p.split("=") for p in text.split(","))} if text else None


def show(d):
    for n, at in enumerate(SLOTS):
        a, b = slot_state(d, at), slot_state(d, at + MIRROR)
        line = f"slot {n}: {a}, mirror {b}"
        if a == "ok":
            s = d[at:at + SIZE]
            line += "" if s == d[at + MIRROR:at + MIRROR + SIZE] else " (differs)"
            name = s[NAME:NAME + 16].decode("utf-16-le", "replace").split("\0")[0]
            line += f", name {name}, points {struct.unpack_from('<I', s, POINTS)[0]}"
            line += f", items owned {sum(1 for c in s[ITEMS + 1:ITEMS + N_ITEMS] if c)}"
        print(line)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--slot", type=int, default=0, choices=range(3))
    ap.add_argument("--name")
    ap.add_argument("--points", type=int)
    ap.add_argument("--items")
    ap.add_argument("--var")
    ap.add_argument("--flag")
    a = ap.parse_args()
    d = bytearray(Path(a.src).read_bytes())
    if a.out:
        at = SLOTS[a.slot]
        src = at if slot_state(d, at) != "empty" else SLOTS[0]
        if slot_state(d, src) != "ok":
            sys.exit(f"{a.src}: slot {a.slot} is {slot_state(d, src)}; start from a save the game wrote")
        items = a.items and ({i: int(a.items) for i in range(1, N_ITEMS)} if a.items.isdigit() else pairs(a.items, 10))
        try:
            s = edit(d[src:src + SIZE], a.name, a.points, items, pairs(a.var, 16), pairs(a.flag, 16))
        except ValueError as e:
            sys.exit(f"save.py: {e}")
        d[at:at + SIZE] = d[at + MIRROR:at + MIRROR + SIZE] = s
        Path(a.out).write_bytes(d)
    show(d)


if __name__ == "__main__":
    main()
