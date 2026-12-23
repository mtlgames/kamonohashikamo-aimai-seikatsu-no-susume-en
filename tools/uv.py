"""Which part of a texture a model shows where: reads the polygons of the MDL0 beside it.

    python -X utf8 tools/uv.py menu/idi009 ..      per material: texture rectangle x,y,w,h -> model rectangle x,y,w,h, turn

Model coordinates are scaled to texture pixels (the first polygon of each texture is 1:1), y down, origin at the top left of
all polygons of that texture. "turn 90": the piece is stored turned clockwise, as in the strip operation of tools/gfx.py.
Bones are ignored: pieces that hang on different bones may be placed wrongly against each other.
"""
import struct
import sys
from functools import lru_cache

import tex

PARAMS = {0x10: 1, 0x11: 0, 0x12: 1, 0x13: 1, 0x14: 1, 0x15: 0, 0x16: 16, 0x17: 12, 0x18: 16, 0x19: 12, 0x1A: 9, 0x1B: 3, 0x1C: 3,
          0x20: 1, 0x21: 1, 0x22: 1, 0x23: 2, 0x24: 1, 0x25: 1, 0x26: 1, 0x27: 1, 0x28: 1, 0x29: 1, 0x2A: 1, 0x2B: 1,
          0x30: 1, 0x31: 1, 0x32: 1, 0x33: 1, 0x34: 32, 0x40: 1, 0x41: 0, 0x50: 1, 0x60: 1, 0x70: 3, 0x71: 2, 0x72: 1}
SBC = {0x00: 0, 0x01: 0, 0x02: 2, 0x03: 1, 0x04: 1, 0x05: 1, 0x06: 3, 0x07: 1, 0x08: 1, 0x0B: 0, 0x0C: 2, 0x0D: 2}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s10(v):
    return v - 0x400 if v & 0x200 else v


def polygons(dl):
    """[[(s, t, x, y, z)] per polygon] of a display list"""
    out, st, pos, kind, run, p = [], (0, 0), [0, 0, 0], 0, [], 0

    def close():
        size = 3 if kind in (0, 2) else 4
        if kind < 2:
            out.extend(run[i:i + size] for i in range(0, len(run) - size + 1, size))
        else:
            step = 1 if kind == 2 else 2
            out.extend(run[i:i + size] for i in range(0, len(run) - size + 1, step))

    while p < len(dl):
        cmds = dl[p:p + 4]
        p += 4
        for c in cmds:
            a = struct.unpack_from(f"<{PARAMS.get(c, 0)}I", dl, p)
            p += 4 * len(a)
            if c == 0x40:
                kind, run = a[0] & 3, []
            elif c == 0x41:
                close()
            elif c == 0x22:
                st = (s16(a[0] & 0xFFFF) / 16, s16(a[0] >> 16) / 16)
            elif 0x23 <= c <= 0x28:
                if c == 0x23:
                    pos = [s16(a[0] & 0xFFFF), s16(a[0] >> 16), s16(a[1] & 0xFFFF)]
                elif c == 0x24:
                    pos = [s16((a[0] >> k & 0x3FF) << 6) for k in (0, 10, 20)]
                elif c == 0x25:
                    pos[0], pos[1] = s16(a[0] & 0xFFFF), s16(a[0] >> 16)
                elif c == 0x26:
                    pos[0], pos[2] = s16(a[0] & 0xFFFF), s16(a[0] >> 16)
                elif c == 0x27:
                    pos[1], pos[2] = s16(a[0] & 0xFFFF), s16(a[0] >> 16)
                else:
                    pos = [v + s10(a[0] >> k & 0x3FF) for v, k in zip(pos, (0, 10, 20))]
                run.append((*st, *pos))
    return out


def model(d):
    """(texture name, polygon) pairs of every model in a BMD0"""
    b = tex.blocks(d)
    if b"MDL0" not in b:
        return
    mdl = b[b"MDL0"]
    for _, e in tex.rdict(d, mdl + 8):
        m = mdl + struct.unpack_from("<I", e)[0]
        sbc, mat, shp = (m + v for v in struct.unpack_from("<III", d, m + 4))
        names = {}
        for name, el in tex.rdict(d, mat + struct.unpack_from("<H", d, mat)[0]):
            lst, cnt = struct.unpack_from("<HB", el)
            names.update(dict.fromkeys(d[mat + lst:mat + lst + cnt], name))
        shapes = [shp + struct.unpack_from("<I", e2)[0] for _, e2 in tex.rdict(d, shp)]
        p, now = sbc, None
        while d[p] & 0x1F != 1:
            op, flag = d[p] & 0x1F, d[p] >> 5
            if op == 4:
                now = d[p + 1]
            elif op == 5:
                at = shapes[d[p + 1]]
                off, size = struct.unpack_from("<II", d, at + 8)
                for poly in polygons(d[at + off:at + off + size]):
                    yield names.get(now, "?"), poly
            size = SBC.get(op, 0)
            if op == 6:
                size = 3 + (flag in (1, 3)) + (flag in (2, 3))
            elif op in (7, 8):
                size = 1 + (flag in (1, 3)) + (flag in (2, 3))
            elif op == 9:
                size = 2 + 3 * d[p + 2]
            p += 1 + size


@lru_cache(None)
def table(rel):
    """{(member, texture): [(s, t, w, h, x, y, model w, model h, turned, mirrored)]} of an archive ("menu/idi009")"""
    data, out = (tex.FS / f"{rel}.bin").read_bytes(), {}
    for name, o, size in tex.members(data):
        if data[o:o + 4] == b"BMD0":
            by = {}
            for t, poly in model(data[o:o + size]):
                by.setdefault(t, []).append(poly)
            for t, polys in by.items():
                rows, unit = [], None
                for poly in polys:
                    s, tt, x, y = ([v[k] for v in poly] for k in range(4))
                    a, b = poly[0], min(poly[1:], key=lambda v: (v[2] != poly[0][2]) + (v[3] != poly[0][3]))
                    turned = (a[2] != b[2]) != (a[0] != b[0])
                    unit = unit or (max(x) - min(x)) / ((max(tt) - min(tt) if turned else max(s) - min(s)) or 1)
                    lo = [v for v in poly if v[2] == min(x)]
                    flip = not turned and len(lo) < len(poly) and min(v[0] for v in lo) > min(s) or max(s) == min(s)
                    rows.append((min(s), min(tt), max(s) - min(s), max(tt) - min(tt), min(x) / unit, -max(y) / unit,
                                 (max(x) - min(x)) / unit, (max(y) - min(y)) / unit, turned, flip))
                ox, oy = min(r[4] for r in rows), min(r[5] for r in rows)
                out[name, t] = [(*r[:4], r[4] - ox, r[5] - oy, *r[6:]) for r in rows]
    return out


def strip(rel, texture):
    """((W, H), [((x, y, w, h), (dx, dy), turn)]) of the pieces shown at their own size, for tools/gfx.py"""
    rows = next(r for (_, t), r in table(rel).items() if t == texture)
    out = []
    for s, t, w, h, x, y, mw, mh, turned, mirrored in rows:
        if turned:
            mw, mh = mh, mw
        if not mirrored and abs(mw - w) < 1.5 and abs(mh - h) < 1.5:
            out.append(((round(s), round(t), round(w), round(h)), (round(x), round(y)), 90 if turned else 0))
    size = [max(at[k] + box[2 + (k ^ (turn == 90))] for box, at, turn in out) for k in (0, 1)]
    return tuple(size), out


def main():
    for rel in sys.argv[1:] or sys.exit(__doc__):
        for (name, t), rows in table(rel).items():
            print(f"{rel} {name} {t}")
            for r in rows:
                print(f"  {r[0]:g},{r[1]:g},{r[2]:g},{r[3]:g} -> {r[4]:.0f},{r[5]:.0f},{r[6]:.0f},{r[7]:.0f}"
                      f"{' turn 90' if r[8] else ''}{' mirrored' if r[9] else ''}")


if __name__ == "__main__":
    main()
