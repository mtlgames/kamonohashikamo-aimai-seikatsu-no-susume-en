"""NFTR fonts: print the header, widths and charset; --sheet draws every glyph with its code.

    python -X utf8 tools/nftr.py work/unpacked/fs/kamo.NFTR [--sheet work/fonts]
"""
import argparse
import struct
from pathlib import Path

import ndspy.lz10
from PIL import Image, ImageDraw


class Nftr:
    def __init__(self, d):
        if d[:4] == b"PMOC":  # the game's own wrapper: tag + LZ10
            d = ndspy.lz10.decompress(d[4:])
        if d[:4] != b"RTFN":
            raise ValueError("not an NFTR")
        # FINF: type, line feed, default glyph, default (left, glyph, advance), encoding, CGLP/CWDH/CMAP pointers
        self.finf = struct.unpack_from("<4sIBBHbBBB3I", d, 0x10)
        _, _, self.type, self.linefeed, self.default, *self.defwidth, self.encoding, cg, cw, cm = self.finf
        _, size, self.cw, self.ch, self.cell, self.baseline, self.maxw, self.bpp, self.flags = \
            struct.unpack_from("<4sIBBHbBBB", d, cg - 8)
        self.bits = d[cg + 8:cg - 8 + size]
        self.count = len(self.bits) // self.cell
        self.widths = {}
        while cw:
            first, last, nxt = struct.unpack_from("<HHI", d, cw)
            for i in range(first, last + 1):
                self.widths[i] = struct.unpack_from("<bBb", d, cw + 8 + (i - first) * 3)
            cw = nxt
        self.map = {}
        self.cmaps = []
        while cm:
            first, last, kind, nxt = struct.unpack_from("<HHII", d, cm)
            n = last - first + 1
            if kind == 0:
                g = struct.unpack_from("<H", d, cm + 12)[0]
                pairs = [(first + i, g + i) for i in range(n)]
            elif kind == 1:
                pairs = [(first + i, g) for i, g in enumerate(struct.unpack_from(f"<{n}H", d, cm + 12)) if g != 0xFFFF]
            else:
                k = struct.unpack_from("<H", d, cm + 12)[0]
                pairs = [struct.unpack_from("<HH", d, cm + 14 + i * 4) for i in range(k)]
            self.cmaps.append((first, last, kind, pairs))
            self.map.update(pairs)
            cm = nxt

    def save(self):
        """Plain NFTR bytes from bits, widths and cmaps (self.map is only a lookup copy)."""
        def chunk(tag, body):
            body += bytes(-len(body) % 4)
            return tag + struct.pack("<I", len(body) + 8) + body

        glyphs = chunk(b"PLGC", struct.pack("<BBHbBBB", self.cw, self.ch, self.cell, self.baseline, self.maxw, self.bpp,
                                            self.flags) + self.bits)
        if sorted(self.widths) != list(range(len(self.widths))):
            raise ValueError("widths must cover glyphs 0..n without holes")
        widths = chunk(b"HDWC", struct.pack("<HHI", 0, len(self.widths) - 1, 0)
                       + b"".join(struct.pack("<bBb", *self.widths[i]) for i in range(len(self.widths))))
        cg = 0x10 + 0x1C + 8  # chunk pointers skip the 8-byte chunk header
        cw = cg + len(glyphs)
        at = cm = cw + len(widths)
        maps = b""
        for k, (first, last, kind, pairs) in enumerate(self.cmaps):
            if kind == 0:
                body = struct.pack("<H", pairs[0][1])
            elif kind == 1:
                by = dict(pairs)
                body = struct.pack(f"<{last - first + 1}H", *(by.get(c, 0xFFFF) for c in range(first, last + 1)))
            else:
                body = struct.pack("<H", len(pairs)) + b"".join(struct.pack("<HH", *p) for p in pairs)
            size = 8 + -(-(12 + len(body)) // 4) * 4
            at += size
            maps += chunk(b"PAMC", struct.pack("<HHII", first, last, kind, at if k + 1 < len(self.cmaps) else 0) + body)
        finf = struct.pack("<4sIBBHbBBB3I", *self.finf[:2], self.type, self.linefeed, self.default, *self.defwidth,
                           self.encoding, cg, cw, cm)
        out = finf + glyphs + widths + maps
        return struct.pack("<4sHHIHH", b"RTFN", 0xFEFF, 0x101, 0x10 + len(out), 0x10, 3 + len(self.cmaps)) + out

    def char(self, code):
        """encoding: 0 UTF-8, 1 UTF-16, 2 Shift-JIS, 3 CP1252"""
        if self.encoding == 2:
            return code.to_bytes(2 if code > 0xFF else 1, "big").decode("cp932", "replace")
        return chr(code)

    def glyph(self, g):
        im = Image.new("L", (self.cw, self.ch))
        cell = self.bits[g * self.cell:(g + 1) * self.cell]
        v = int.from_bytes(cell, "big")
        total = len(cell) * 8
        top = (1 << self.bpp) - 1
        for i in range(self.cw * self.ch):
            p = v >> (total - (i + 1) * self.bpp) & top
            im.putpixel((i % self.cw, i // self.cw), p * 255 // top)
        return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fonts", nargs="+")
    ap.add_argument("--sheet")
    a = ap.parse_args()
    for f in a.fonts:
        n = Nftr(Path(f).read_bytes())
        adv = sorted({w[2] for w in n.widths.values()})
        print(f"{Path(f).name}: encoding {n.encoding}, cell {n.cw}x{n.ch} {n.bpp}bpp, line feed {n.linefeed}, baseline "
              f"{n.baseline}, {n.count} glyphs, {len(n.map)} codes, advances {adv}, default width {n.defwidth}, "
              f"default glyph {n.default}, flags {n.flags}")
        print("  cmaps", [(hex(a), hex(b), k, len(p)) for a, b, k, p in n.cmaps][:12])
        chars = "".join(n.char(c) for c in sorted(n.map))
        print("  chars", chars[:400], "..." if len(chars) > 400 else "")
        if a.sheet:
            out = Path(a.sheet)
            out.mkdir(parents=True, exist_ok=True)
            per, sx, sy = 32, n.cw * 2 + 6, n.ch * 2 + 14
            codes = sorted(n.map)
            sheet = Image.new("L", (per * sx, (len(codes) + per - 1) // per * sy), 60)
            dr = ImageDraw.Draw(sheet)
            for i, c in enumerate(codes):
                x, y = i % per * sx, i // per * sy
                dr.text((x, y), f"{c:X}", fill=160)
                sheet.paste(n.glyph(n.map[c]).resize((n.cw * 2, n.ch * 2), 0), (x, y + 11))
            sheet.save(out / f"{Path(f).stem}.png")


if __name__ == "__main__":
    main()
