"""Archives (fs/*/*.bin) and their BMD0/BTX0 textures.

    python -X utf8 tools/tex.py list                      work/tex/index.tsv only
    python -X utf8 tools/tex.py export                    every texture as work/tex/<dir>/<file>__<texture>.png
    python -X utf8 tools/tex.py names                     archive member extensions and counts

Format: docs/re/graphics.md. A texture is paired with the palette its material names (MDL0), else with
"<texture>_pl", else the palette of the same index.
"""
import collections
import hashlib
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FS = ROOT / "work" / "unpacked" / "fs"
OUT = ROOT / "work" / "tex"
BPP = {1: 8, 2: 2, 3: 4, 4: 8, 5: 2, 6: 8, 7: 16}


def members(d):
    """[(name, offset, size)] of an archive: u32 count, u16 0x20, u16 0x20, then {u32 offset, u32 size, char[24]}."""
    n, a, b = struct.unpack_from("<IHH", d)
    if (a, b) != (0x20, 0x20):
        raise ValueError("not an archive")
    out = []
    for i in range(n):
        o, s = struct.unpack_from("<II", d, 8 + i * 32)
        out.append((d[16 + i * 32:40 + i * 32].split(b"\0")[0].decode("ascii"), o, s))
    return out


def pack(files):
    """Archive bytes from [(name, data)]; every member starts and ends on a 32-byte boundary."""
    head, body = struct.pack("<IHH", len(files), 0x20, 0x20), b""
    start = -(-(8 + 32 * len(files)) // 32) * 32
    for name, data in files:
        if len(name) > 23:
            raise ValueError(f"member name too long: {name}")
        head += struct.pack("<II24s", start + len(body), len(data), name.encode("ascii"))
        body += data + bytes(-len(data) % 32)
    return head.ljust(start, b"\0") + body


def rdict(d, o):
    """Nitro resource dictionary at o: [(name, element bytes)]."""
    n = d[o + 1]
    _, entry = struct.unpack_from("<HH", d, o + 4)
    p = o + entry
    size, names = struct.unpack_from("<HH", d, p)
    return [(d[p + names + i * 16:p + names + i * 16 + 16].rstrip(b"\0").decode("ascii", "replace"),
             d[p + 4 + i * size:p + 4 + (i + 1) * size]) for i in range(n)]


def blocks(d):
    hdr, n = struct.unpack_from("<HH", d, 12)
    return {d[o:o + 4]: o for o in struct.unpack_from(f"<{n}I", d, hdr)}


def pairs(d, mdl):
    """texture name -> palette names, from each model's material dictionaries."""
    out = collections.defaultdict(list)
    for _, e in rdict(d, mdl + 8):
        m = mdl + struct.unpack_from("<I", e)[0]
        mat = m + struct.unpack_from("<I", d, m + 8)[0]
        to, po = struct.unpack_from("<HH", d, mat)
        bymat = collections.defaultdict(lambda: ([], []))
        for k, off in ((0, to), (1, po)):
            for name, el in rdict(d, mat + off):
                lst, cnt = struct.unpack_from("<HB", el)
                for x in d[mat + lst:mat + lst + cnt]:
                    bymat[x][k].append(name)
        for t, p in bymat.values():
            for name in t:
                out[name] += [x for x in p if x not in out[name]]
    return out


def rgb(c):
    c = np.asarray(c, dtype=np.uint32)
    f = lambda v: (v << 3 | v >> 2)
    return np.stack([f(c & 31), f(c >> 5 & 31), f(c >> 10 & 31)], -1).astype(np.uint8)


def decode(tex, fmt, w, h, pal, c0, info=None):
    """RGBA array. pal: u16 colours from this texture's palette base onwards."""
    a = np.full(w * h, 255, np.uint8)
    pal = np.append(pal, np.zeros(max(0, 256 - len(pal)), np.uint16))
    if fmt == 7:
        v = np.frombuffer(tex[:w * h * 2], "<u2")
        return np.dstack([rgb(v).reshape(h, w, 3), np.where(v >> 15, 255, 0).astype(np.uint8).reshape(h, w)])
    b = np.frombuffer(tex, np.uint8).astype(np.int64)  # wide: alpha * 255 overflows uint8
    if fmt == 5:
        n = w * h // 16
        words = np.frombuffer(tex, "<u4")[:n]
        inf = np.frombuffer(info, "<u2")[:n].astype(np.int64)
        mode = inf >> 14
        at = (inf & 0x3FFF)[:, None] * 2 + np.arange(4)
        c = np.where(at < len(pal), pal[np.minimum(at, len(pal) - 1)], 0)
        r = np.concatenate([rgb(c), np.full((n, 4, 1), 255, np.uint8)], -1).astype(np.int64)
        r[mode <= 1, 3, 3] = 0
        m = mode == 1
        r[m, 2, :3] = (r[m, 0, :3] + r[m, 1, :3]) // 2
        m = mode == 3
        a0, a1 = r[m, 0, :3], r[m, 1, :3]
        r[m, 2, :3], r[m, 3, :3] = (a0 * 5 + a1 * 3) // 8, (a0 * 3 + a1 * 5) // 8
        idx = words[:, None] >> np.arange(0, 32, 2, dtype=np.uint32) & 3
        px = r[np.arange(n)[:, None], idx].astype(np.uint8)  # block, texel, rgba
        return px.reshape(h // 4, w // 4, 4, 4, 4).swapaxes(1, 2).reshape(h, w, 4)
    if fmt == 1:
        idx, al = b & 31, b >> 5
        a = (al * 255 // 7).astype(np.uint8)
    elif fmt == 6:
        idx, al = b & 7, b >> 3
        a = (al * 255 // 31).astype(np.uint8)
    elif fmt == 4:
        idx = b
    else:
        n = 4 if fmt == 2 else 2
        bits = 8 // n
        idx = np.stack([b >> i * bits & (1 << bits) - 1 for i in range(n)], -1).reshape(-1)
    if c0 and fmt in (2, 3, 4):
        a = np.where(idx[:w * h] == 0, 0, 255).astype(np.uint8)
    return np.dstack([rgb(pal[idx[:w * h]]).reshape(h, w, 3), a[:w * h].reshape(h, w)])


Slot = collections.namedtuple("Slot", "name pal fmt w h base size info c0 palbase palend")


def textures(d):
    """(name, palette name, format, width, height, texture data offset in d, RGBA array or None)"""
    for s, im in slots(d):
        yield s.name, s.pal, s.fmt, s.w, s.h, s.base, im


def slots(d):
    """(Slot, RGBA array) per texture; Slot's base, info (block data of format 5), palbase and palend are offsets in d."""
    b = blocks(d)
    if b"TEX0" not in b:
        return
    t = b[b"TEX0"]
    texdict = t + struct.unpack_from("<H", d, t + 0x0E)[0]
    data = t + struct.unpack_from("<I", d, t + 0x14)[0]
    data4, info4 = (t + x for x in struct.unpack_from("<II", d, t + 0x24))
    paldict = t + struct.unpack_from("<I", d, t + 0x34)[0]
    paldata = t + struct.unpack_from("<I", d, t + 0x38)[0]
    pals = [(n, struct.unpack_from("<H", e)[0] * 8) for n, e in rdict(d, paldict)] if paldata > t else []
    byname = dict(pals)
    use = pairs(d, b[b"MDL0"]) if b"MDL0" in b else {}
    for i, (name, e) in enumerate(rdict(d, texdict)):
        p = struct.unpack_from("<I", e)[0]
        off, fmt = (p & 0xFFFF) * 8, p >> 26 & 7
        w, h, c0 = 8 << (p >> 20 & 7), 8 << (p >> 23 & 7), p >> 29 & 1
        size = w * h * BPP[fmt] // 8
        want = [x for x in use.get(name, []) if x in byname] or [x for x in (name + "_pl", name) if x in byname] \
            or [n for n, _ in pals[i:i + 1] or pals[:1]]
        base = (data4 if fmt == 5 else data) + off
        info = d[info4 + off // 2:info4 + off // 2 + size // 2] if fmt == 5 else None
        for pn in want or [""]:
            pal = np.frombuffer(d[paldata + byname.get(pn, 0):len(d) // 2 * 2], "<u2") if pn else np.zeros(256, "<u2")
            at = byname.get(pn, 0)
            end = min([o for o in byname.values() if o > at] + [t + struct.unpack_from("<I", d, t + 4)[0] - paldata])
            yield Slot(name, pn, fmt, w, h, base, size, info4 + off // 2, c0, paldata + at, paldata + end), \
                decode(d[base:base + size], fmt, w, h, pal, c0, info)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("list", "export", "names"):
        sys.exit(__doc__)
    exts = collections.Counter()
    seen = {}
    rows = ["file\tmember\ttexture\tpalette\tformat\tw\th\tpng\tsha1"]
    for f in sorted(FS.glob("*/*.bin")):
        d = f.read_bytes()
        for name, o, s in members(d):
            m = d[o:o + s]
            exts[name.rsplit(".")[-1], m[:4]] += 1
            if cmd == "names" or m[:4] not in (b"BMD0", b"BTX0"):
                continue
            for tn, pn, fmt, w, h, base, im in textures(m):
                rel = f"{f.parent.name}/{f.stem}__{tn}" + (f"__{pn}" if pn not in (tn, tn + "_pl") else "") + ".png"
                if seen.setdefault(rel, im.tobytes()) != im.tobytes():  # same name, other image: keep both
                    rel = rel.replace(".png", f"__{name.rsplit('.')[0]}.png")
                rows.append(f"{f.parent.name}/{f.name}\t{name}\t{tn}\t{pn}\t{fmt}\t{w}\t{h}\t{rel}\t"
                            + hashlib.sha1(im.tobytes()).hexdigest())
                if cmd == "export":
                    p = OUT / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    Image.fromarray(im, "RGBA").save(p)
    for (e, m), n in sorted(exts.items()):
        print(e, m, n)
    if cmd != "names":
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "index.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
        print(len(rows) - 1, "textures")


if __name__ == "__main__":
    main()
