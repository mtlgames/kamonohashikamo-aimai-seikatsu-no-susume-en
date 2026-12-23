"""Which scene shows which texture of docs/re/graphics.tsv, proven on screen.

    python -X utf8 tools/debug/gfxcover.py paint                       build/painted.nds: the English build with every
                                                                       surveyed texture in one colour of its own
    python -X utf8 tools/debug/gfxcover.py map DIR.. [--min PIXELS]    look for those colours in <scene>.png of each DIR (shots of
                                                                       the painted build); writes work/qa/gfxcover.tsv:
                                                                       id, scene, pixels, box x0,y0,x1,y1; exit 1 while a texture is unseen
Only palettes are changed (shape and transparency stay), so a warp's proof bytes and timing stay as they are.
Textures that share a palette share a colour: each gets the row, marked "shared".
"""
import argparse
import struct
import sys
from pathlib import Path

import ndspy.rom
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))
import ndsrom  # noqa: E402
import tex  # noqa: E402

BUILT, PAINTED = ROOT / "build/kamonohashikamo_en.nds", ROOT / "build/painted.nds"
OUT = ROOT / "work/qa/gfxcover.tsv"
LEVELS = (0, 4, 9, 13, 18, 22, 27, 31)


def survey():
    rows = (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return [r.split("\t")[0] for r in rows]


def colours():
    """id -> (r, g, b), 0-31 each; neighbours in the survey (one screen) get distant colours"""
    ids = survey()
    assert len(ids) < 510
    return {k: tuple(LEVELS[(n * 211 + 77) % 512 >> s & 7] for s in (0, 3, 6)) for n, k in enumerate(ids)}


def shared():
    """id -> ids that end up with its colour: textures of one member with the same palette"""
    rom = ndspy.rom.NintendoDSRom(BUILT.read_bytes())
    col = colours()
    out = {}
    for f in sorted({k.split("__")[0] for k in col}):
        d = bytes(rom.getFileByName(f + ".bin"))
        for _, o, size in tex.members(d):
            if d[o:o + 4] in (b"BMD0", b"BTX0"):
                by = {}
                for s, _ in tex.slots(d[o:o + size]):
                    if f"{f}__{s.name}" in col:
                        by.setdefault(s.palbase, []).append(f"{f}__{s.name}")
                for ids in by.values():
                    out.setdefault(ids[-1], set()).update(ids)  # the last one painted wins
    return out


def paint():
    orig = BUILT.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    col, seen = colours(), set()
    for f in sorted({k.split("__")[0] for k in col}):
        d = bytearray(rom.getFileByName(f + ".bin"))
        for _, o, size in tex.members(d):
            if d[o:o + 4] not in (b"BMD0", b"BTX0"):
                continue
            for s, _ in tex.slots(bytes(d[o:o + size])):
                if c := col.get(f"{f}__{s.name}"):
                    seen.add(f"{f}__{s.name}")
                    n = (s.palend - s.palbase) // 2
                    d[o + s.palbase:o + s.palend] = struct.pack("<H", c[0] | c[1] << 5 | c[2] << 10) * n
        rom.setFileByName(f + ".bin", bytes(d))
    if lost := col.keys() - seen:
        sys.exit(f"FAILED: no such textures: {sorted(lost)}")
    PAINTED.write_bytes(ndsrom.save(rom, orig))
    print(f"{len(seen)} textures painted -> {PAINTED.relative_to(ROOT)}")


def look(dirs, least):
    col, same = colours(), shared()
    best = {}
    for d in dirs:
        for p in sorted(Path(d).glob("*.png")):
            a = np.asarray(Image.open(p).convert("RGB")).astype(int)
            code = (a[..., 0] >> 3) << 10 | (a[..., 1] >> 3) << 5 | a[..., 2] >> 3
            count = np.bincount(code.reshape(-1), minlength=1 << 15)
            for k, (r, g, b) in col.items():
                n = int(count[r << 10 | g << 5 | b])
                if n >= least and n > best.get(k, (0,))[0]:
                    ys, xs = np.nonzero(code == (r << 10 | g << 5 | b))
                    box = np.percentile(xs, 1), np.percentile(ys, 1), np.percentile(xs, 99) + 1, np.percentile(ys, 99) + 1
                    best[k] = n, f"{Path(d).name}/{p.stem}", ",".join(str(int(v)) for v in box)
    rows, miss = [], []
    for k in col:
        via = k if k in best else next((x for x, ids in same.items() if k in ids and x in best), None)
        if via:
            n, scene, box = best[via]
            rows.append(f"{k}\t{scene}\t{n}\t{box}" + ("" if via == k else f"\tshared with {via}"))
        else:
            miss.append(k)
    OUT.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(rows)} of {len(col)} textures seen -> {OUT.relative_to(ROOT)}; not seen:")
    print(" ".join(miss))
    return 1 if miss else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("paint", "map"))
    ap.add_argument("dirs", nargs="*")
    ap.add_argument("--min", type=int, default=60, help="fewest pixels of its colour that count as seen")
    a = ap.parse_args()
    return paint() if a.cmd == "paint" else look(a.dirs, a.min)


if __name__ == "__main__":
    sys.exit(main())
