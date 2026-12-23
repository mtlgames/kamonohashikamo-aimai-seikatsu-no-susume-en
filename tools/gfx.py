"""Redraw textures in English from gfx/<group>.tsv into gfx/out/<group>/<folder>/<file>__<texture>.png (tools/texin.py puts them in).

    python -X utf8 tools/gfx.py draw GROUP ..      write the PNGs of these groups
    python -X utf8 tools/gfx.py sheet GROUP .. --out FILE.png [--zoom 3] [--ids REGEX]   original beside English as the ROM will
                                                   show it (after the palette limits), one pair per texture; pieces joined for
                                                   groups that use `strip - auto`
    python -X utf8 tools/gfx.py colours ID [x,y,w,h]   the colours of a texture or a part of it, commonest first
    python -X utf8 tools/gfx.py check              every survey row (docs/re/graphics.tsv) is drawn or has a reason in gfx/keep.tsv,
                                                   and gfx/out is what the tsv files give; exit 1 otherwise

A group file has one operation per line, tab-separated: id, operation, rectangle x,y,w,h, arguments, text. A line with only a
new id's operations starts from that texture's original picture; # starts a comment line. Operations, in order of the file:
  clear  rect  MODE     none = transparent; #rrggbb; row = each pixel row takes the colour just left of the rect (right with
                        `row right`); col = each column takes the colour just above (`col below`); mix = blend from all sides;
                        from X,Y = copy the original's pixels at X,Y (same size); from X,Y ID [#old>#new ..] = from another
                        texture (joined, if it is a banner in pieces), with colours swapped: the same drawing without letters
  letters rect #rrggbb [DIST [EDGE]]   finds the outlined letters in the rect by their outline colour (within DIST, 40) and EDGE (1)
                        pixels around them, clears just those, and until the next text the operations above and below change only them, so the artwork around stays as it was
  fill   -     #rrggbb[aa]      a polygon through the points in the text column (x,y x,y ..): artwork that stood behind letters
  pen    -     #rrggbb WIDTH    the same as an open line
  text   rect  STYLE [key=value ..]  the text, centred in the rect, narrowed and then shrunk until it fits. | = new line.
                        STYLES below; keys: size, min (smallest size), weight 300-700, fill, line, px (outline width), line2,
                        px2 (a second outline), align left/centre/right, valign top/middle/bottom, gap (line height), rot (degrees),
                        fills=#..,#.. (one colour per letter, in turn)
  strip  W,H   sx,sy,w,h>dx,dy[,rot] ..   a banner stored in pieces: join the pieces of the texture on a W x H strip (rot 90 =
                        the piece is stored turned clockwise), work on the strip, and
  strip  -     auto     the same, W, H and the pieces read from the model (tools/uv.py lists them)
  end                   cut the strip up again; lines beside a piece that repeated its neighbour in the original do so again
draw and check complain about text outside the part of a texture that the game's models show.
Font: Fredoka (OFL, fonts/), the only one. Needs work/tex (tools/tex.py export).
"""
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import tex
import texin
import uv

ROOT = Path(__file__).resolve().parent.parent
GFX = ROOT / "gfx"
SURVEY = ROOT / "docs" / "re" / "graphics.tsv"
SS = 8  # text is drawn this much larger, then averaged down
BASE = dict(size=12, min=8, weight=600, fill="#ffffff", line="", px=0, line2="", px2=0, align="centre", valign="middle",
            gap=0, rot=0, fills="")
STYLES = {  # label classes; colours from the originals
    "label": dict(size=13, min=9, line="#7b4a21", px=1.5),              # under an icon: white, brown outline
    "title": dict(size=20, min=13, line="#632921", px=2),               # screen title on a yellow plate
    "prompt": dict(size=15, min=10, line="#632921", px=2),              # "Choose ..." bar on the lower screen
    "button": dict(size=13, min=9, fill="#632921"),                     # plain dark letters on a button or tab
    "page": dict(size=14, min=11, fill="#6b4231", weight=500, align="left", valign="top", gap=18),  # rules pages
}


@lru_cache(None)
def font(px, weight, width):
    f = ImageFont.truetype(str(ROOT / "fonts/Fredoka-wdth-wght.ttf"), px)
    f.set_variation_by_axes([weight, width])
    return f


def rect(text):
    return tuple(int(v) for v in text.split(","))


def rgba(colour):
    return (*bytes.fromhex(colour[1:].ljust(8, "f")),)


def layout(lines, st, w, h):
    """(size, width axis) that fits the box: the full width first, then narrower letters, then smaller ones."""
    edge = 2 * max(st["px"], st["px2"])
    size = float(st["size"])
    while size >= st["min"]:
        gap = st["gap"] or size * 1.1
        for width in (100, 94, 88, 82, 75):
            f = font(round(size * SS), int(st["weight"]), width)
            if max(f.getlength(t) for t in lines) / SS + edge <= w and gap * (len(lines) - 1) + size * 0.95 + edge <= h + 1:
                return size, width
        size -= 0.5
    return None


def draw_text(im, box, st, text):
    """Text into the box; returns a complaint or None."""
    x, y, w, h = box
    lines = text.split("|")
    turned = int(st["rot"]) % 180 == 90
    bw, bh = (h, w) if turned else (w, h)
    found = layout(lines, st, bw, bh)
    if not found:
        return f"{text!r} does not fit {w}x{h} at size {st['min']}"
    size, width = found
    f = font(round(size * SS), int(st["weight"]), width)
    gap = st["gap"] or size * 1.1
    edge = max(st["px"], st["px2"])
    cap = -f.getbbox("H", anchor="ls")[1] / SS  # height of capitals
    total = gap * (len(lines) - 1) + cap
    top = {"top": edge + (size - cap) / 2, "middle": (bh - total) / 2, "bottom": bh - total - edge - size * 0.2}[st["valign"]]
    layer = Image.new("RGBA", (bw * SS, bh * SS))
    fills = [rgba(c) for c in st["fills"].split(",")] if st["fills"] else [rgba(st["fill"])]
    for colour, px in ((st["line2"], st["px2"]), (st["line"], st["px"]), (None, 0)):
        if colour == "" or colour is None and px:
            continue
        part = Image.new("RGBA", layer.size, (rgba(colour) if colour else fills[0])[:3] + (0,))
        d = ImageDraw.Draw(part)
        k = 0
        for i, t in enumerate(lines):
            long = f.getlength(t) / SS
            left = {"left": edge, "centre": (bw - long) / 2, "right": bw - long - edge}[st["align"]]
            base = (top + cap + i * gap) * SS
            if colour or len(fills) == 1:
                c = rgba(colour) if colour else fills[0]
                wide = round(px * SS)
                for w in range(wide, 0, -SS) if px >= 3 else (wide,):  # a wide outline alone leaves a hole in the middle of "o"
                    d.text((left * SS, base), t, font=f, fill=c, anchor="ls", stroke_width=w, stroke_fill=c)
            else:
                for n, ch in enumerate(t):
                    d.text((left * SS + f.getlength(t[:n]), base), ch, font=f, fill=fills[k % len(fills)], anchor="ls")
                    k += ch != " "
        layer.alpha_composite(part)
    a = np.asarray(layer, float).reshape(bh, SS, bw, SS, 4)
    alpha = a[..., 3:].sum((1, 3))
    colour = (a[..., :3] * a[..., 3:]).sum((1, 3)) / np.maximum(alpha, 1)
    small = Image.fromarray(np.dstack([colour, alpha / SS ** 2]).round().astype(np.uint8))
    if st["rot"]:
        small = small.rotate(-float(st["rot"]), expand=turned, resample=Image.NEAREST if turned else Image.BICUBIC)
    im.alpha_composite(small, (x, y))
    return None


def clear(im, box, mode, orig):
    x, y, w, h = box
    a = np.asarray(im).copy()
    part = a[y:y + h, x:x + w]
    word, _, arg = mode.partition(" ")
    if word == "none":
        part[:] = 0
    elif word.startswith("#"):
        part[:] = rgba(word)
    elif word == "row":
        part[:] = a[y:y + h, x + w if arg == "right" else x - 1][:, None]
    elif word == "col":
        part[:] = a[y + h if arg == "below" else y - 1, x:x + w][None]
    elif word == "from":
        at, *more = arg.split()
        sx, sy = rect(at)
        if more:
            orig = original(more[0])
            if uv.strip(*more[0].split("__", 1))[1][1:]:  # a banner in pieces
                orig = assembled(orig, more[0])
        new = np.asarray(orig)[sy:sy + h, sx:sx + w].copy()
        for swap in more[1:]:
            old, colour = (rgba(c) for c in swap.split(">"))
            new[(np.abs(new.astype(int) - old) < 8).all(-1)] = colour
        part[:] = new
    elif word == "mix":
        big = a[max(y - 1, 0):y + h + 1, max(x - 1, 0):x + w + 1].astype(float)
        oy, ox = y - max(y - 1, 0), x - max(x - 1, 0)
        hole = np.zeros(big.shape[:2], bool)
        hole[oy:oy + h, ox:ox + w] = True
        big[hole] = big[~hole].mean(0)
        for _ in range(4 * max(w, h)):
            p = np.pad(big, ((1, 1), (1, 1), (0, 0)), "edge")
            big[hole] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[hole]
        part[:] = big[oy:oy + h, ox:ox + w].round().astype(np.uint8)
    else:
        raise ValueError(f"unknown clear mode {mode!r}")
    im.paste(Image.fromarray(a))


def grow(m, corners=True):
    p = np.pad(m, 1)
    out = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    if corners:
        out |= p[:-2, :-2] | p[2:, 2:] | p[:-2, 2:] | p[2:, :-2]
    return out


def letters(im, box, args):
    """The pixels of outlined letters in the box: the outline colour, everything it encloses and the soft edge around it."""
    colour, dist, edge = (args.split() + ["40", "1"][len(args.split()) - 1:])[:3]
    x, y, w, h = box
    a = np.asarray(im)[y:y + h, x:x + w].astype(float)
    line = (((a[..., :3] - rgba(colour)[:3]) ** 2).sum(-1) < float(dist) ** 2) & (a[..., 3] > 100)
    free, out = np.pad(~line, 1, constant_values=True), np.pad(np.zeros_like(line), 1, constant_values=True)
    while (new := grow(out, False) & free).sum() > out.sum():
        out = new
    mask = np.zeros((im.height, im.width), bool)
    mask[y:y + h, x:x + w] = line | ~out[1:-1, 1:-1]
    for _ in range(int(edge)):
        mask = grow(mask)
    return mask


def shape(im, args, points):
    """A polygon (args: colour) or an open line (args: colour width) through the points, smoothed at the edges."""
    colour, *width = args.split()
    pts = [tuple(float(v) * SS for v in p.split(",")) for p in points.split()]
    mask = Image.new("L", (im.width * SS, im.height * SS))
    if width:
        ImageDraw.Draw(mask).line(pts, 255, round(float(width[0]) * SS), "curve")
    else:
        ImageDraw.Draw(mask).polygon(pts, 255)
    layer = Image.new("RGBA", im.size, rgba(colour))
    layer.putalpha(mask.resize(im.size, Image.BOX).point(lambda v: v * rgba(colour)[3] // 255))
    im.alpha_composite(layer)


def style(args):
    name, *pairs = args.split()
    st = BASE | STYLES[name]
    for p in pairs:
        k, v = p.split("=")
        if k not in BASE:
            raise ValueError(f"unknown key {k!r}")
        st[k] = float(v) if isinstance(BASE[k], (int, float)) else v
    return st


def pieces(args):
    out = []
    for p in args.split():
        src, dst = p.split(">")
        dx, dy, rot = (rect(dst) + (0,))[:3]
        out.append((rect(src), (dx, dy), rot))
    return out


def original(key):
    return Image.open(tex.OUT / f"{key}.png").convert("RGBA")


def group_rows(group):
    """id -> [(line number, op, rect text, args, text)]"""
    out = {}
    for n, line in enumerate((GFX / f"{group}.tsv").read_text(encoding="utf-8").splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            key, op, box, args, text = (line.split("\t") + [""] * 5)[:5]
            out.setdefault(key, []).append((n, op, box, args, text))
    return out


def hidden(ink, boxes):
    """How many inked pixels (alpha image) lie outside all boxes."""
    a = np.asarray(ink).copy()
    for x, y, w, h in boxes:
        a[max(int(y), 0):int(np.ceil(y + h)), max(int(x), 0):int(np.ceil(x + w))] = 0
    return int((a > 96).sum())


def guards(whole, old_whole, im, old, cuts):
    """The line of texture just outside a piece often repeats the neighbouring piece, and a squeezed or rounded model
    draws it: wherever the original texture did that, the new texture (`whole`) repeats the new strip (`im`)."""
    new, was = np.asarray(whole).copy(), np.asarray(old_whole)
    on_strip, in_piece = Image.new("L", im.size), np.zeros(was.shape[:2], bool)
    for x, y, dx, dy, w, h, rot in cuts:
        on_strip.paste(1, (dx, dy, dx + w, dy + h))
        w, h = (h, w) if rot % 180 else (w, h)
        in_piece[y:y + h, x:x + w] = True
    for x, y, dx, dy, w, h, rot in cuts:
        around = (dx - 1, dy - 1, dx + w + 1, dy + h + 1)
        a, b, there = (np.asarray(p.crop(around).rotate(-rot, expand=True)) for p in (old, im, on_strip))
        h, w = there.shape
        for rows, cols in ((range(1, h - 1), [0]), (range(1, h - 1), [w - 1]), ([0], range(1, w - 1)), ([h - 1], range(1, w - 1))):
            at = [(r, c, y - 1 + r, x - 1 + c) for r in rows for c in cols if there[r, c]]
            at = [p for p in at if 0 <= p[2] < was.shape[0] and 0 <= p[3] < was.shape[1] and not in_piece[p[2:]]]
            # In this game such lines differ in at most 11% of their pixels, all others in 60% or more
            if at and 4 * sum((a[r, c] != was[ty, tx]).any() for r, c, ty, tx in at) <= len(at):
                for r, c, ty, tx in at:
                    if (a[r, c] != b[r, c]).any():
                        new[ty, tx] = b[r, c]
    whole.paste(Image.fromarray(new))


def shown(key):
    """Parts of the texture its models draw; None when no model names it."""
    rel, name = key.split("__", 1)
    rows = [r[:4] for (_, t), rs in uv.table(rel).items() if t == name for r in rs]
    return rows or None


def render(key, ops):
    """(image, complaints)"""
    im, bad, whole = original(key), [], None
    orig, ink = im.copy(), Image.new("RGBA", im.size)
    hole = None  # the pixels of the last `letters`: until the next text only these are drawn on
    for n, op, box, args, text in ops:
        before = np.asarray(im).copy()
        try:
            if op == "letters":
                hole = letters(im, rect(box), args)
                im.paste((0, 0, 0, 0), None, Image.fromarray(hole))
                continue
            if op == "text":
                hole = None
            if op == "clear":
                clear(im, rect(box), args, orig)
            elif op in ("fill", "pen"):
                if (len(args.split()) == 2) != (op == "pen"):
                    raise ValueError(f"{op} takes {'a colour and a width' if op == 'pen' else 'one colour'}")
                shape(im, args, text)
            elif op == "text":
                if said := draw_text(im, rect(box), style(args), text):
                    bad.append(f"line {n}: {said}")
                else:
                    draw_text(ink, rect(box), style(args), text)
            elif op == "strip":
                size, parts = uv.strip(*key.split("__", 1)) if args == "auto" else (rect(box), pieces(args))
                whole, base, im, ink = im, ink, Image.new("RGBA", size), Image.new("RGBA", size)
                for (x, y, w, h), to, rot in parts:
                    im.paste(whole.crop((x, y, x + w, y + h)).rotate(rot, expand=True), to)
                orig = im.copy()
            elif op == "end":
                cuts = [(x, y, dx, dy, *((h, w) if rot % 180 else (w, h)), rot) for (x, y, w, h), (dx, dy), rot in parts]
                if lost := hidden(ink.getchannel("A"), [c[2:6] for c in cuts]):
                    bad.append(f"line {n}: {lost} pixels of the text are outside the pieces of the strip")
                for x, y, dx, dy, w, h, rot in cuts:
                    for part, to in ((im, whole), (ink, base)):
                        to.paste(part.crop((dx, dy, dx + w, dy + h)).rotate(-rot, expand=True), (x, y))
                guards(whole, original(key), im, orig, cuts)
                im, ink, whole = whole, base, None
                orig = original(key)
            else:
                raise ValueError(f"unknown operation {op!r}")
            if hole is not None and op in ("clear", "fill", "pen"):
                im.paste(Image.fromarray(np.where(hole[..., None], np.asarray(im), before)))
        except (ValueError, KeyError, IndexError, StopIteration) as e:
            bad.append(f"line {n}: {e!r}")
    if whole is not None:
        bad.append("strip without end")
    elif (parts := shown(key)) and (lost := hidden(ink.getchannel("A"), parts)):
        bad.append(f"{lost} pixels of the text are where the game doesn't show the texture; shown: "
                   + " ".join(",".join(f"{v:g}" for v in p) for p in parts))
    return im, bad


def draw(groups):
    bad = []
    for g in groups:
        for key, ops in group_rows(g).items():
            im, said = render(key, ops)
            bad += [f"{g}.tsv {key} {s}" for s in said]
            path = GFX / "out" / g / f"{key}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            im.save(path)
    print("\n".join(bad + [f"{len(bad)} problems"]))
    return 1 if bad else 0


def as_stored(keys, pngs):
    """id -> the picture the game will show, after encoding"""
    return {f"{f}__{s.name}": Image.fromarray(im) for f, (files, _) in texin.encode_all(pngs).items()
            for _, data in files if data[:4] in (b"BMD0", b"BTX0") for s, im in tex.slots(data)}


def assembled(im, key):
    """A banner stored in pieces, joined as the model shows it"""
    size, parts = uv.strip(*key.split("__", 1))
    whole = Image.new("RGBA", size)
    for (x, y, w, h), to, rot in parts:
        whole.paste(im.crop((x, y, x + w, y + h)).rotate(rot, expand=True), to)
    return whole


def sheet(groups, out, zoom, ids):
    pngs = texin.redrawn()
    rows = {k: ops for g in groups for k, ops in group_rows(g).items() if re.search(ids, k)}
    keys = list(rows)
    stored = as_stored(keys, {k: pngs[k] for k in keys})
    cells = []
    for k in keys:
        pair = [original(k), stored[k].convert("RGBA")]
        if any(op == "strip" and args == "auto" for _, op, _, args, _ in rows[k]):
            pair = [assembled(im, k) for im in pair]
        w, h = pair[0].size
        cell = Image.new("RGB", ((2 * w + 6) * zoom, h * zoom + 13), (70, 90, 110))
        for i, im in enumerate(pair):
            im = im.resize((w * zoom, h * zoom), 0)
            cell.paste(im, (i * (w + 6) * zoom, 13), im)
        ImageDraw.Draw(cell).text((0, 0), k, fill=(255, 255, 0))
        cells.append(cell)
    width = max(1500, max(c.width for c in cells))
    page, x, y, row = Image.new("RGB", (width, sum(c.height + 6 for c in cells)), (30, 30, 30)), 0, 0, 0
    for c in cells:
        if x + c.width > width:
            x, y, row = 0, y + row + 6, 0
        page.paste(c, (x, y))
        x, row = x + c.width + 10, max(row, c.height)
    page.crop((0, 0, width, y + row)).save(out)
    print(f"{len(cells)} pairs, {width}x{y + row}: {out}")
    return 0


def colours(key, box=None):
    im = original(key)
    if box:
        x, y, w, h = rect(box)
        im = im.crop((x, y, x + w, y + h))
    for (r, g, b, a), n in Counter(im.getdata()).most_common(16):
        print(f"#{r:02x}{g:02x}{b:02x} alpha {a}: {n}")
    return 0


def check():
    want = [ln.split("\t")[0] for ln in SURVEY.read_text(encoding="utf-8").splitlines()[1:]]
    keep = dict(ln.split("\t") for ln in (GFX / "keep.tsv").read_text(encoding="utf-8").splitlines() if ln[:1] not in ("", "#"))
    have, bad, seen = texin.redrawn(), [], set()
    for f in sorted(GFX.glob("*.tsv")):
        if f.name == "keep.tsv":
            continue
        for key, ops in group_rows(f.stem).items():
            im, said = render(key, ops)
            bad += [f"{f.name} {key} {s}" for s in said]
            if key in seen:
                bad.append(f"{key}: in two group files")
            seen.add(key)
            png = GFX / "out" / f.stem / f"{key}.png"
            if not png.is_file() or Image.open(png).convert("RGBA").tobytes() != im.tobytes():
                bad.append(f"{key}: gfx/out is out of date (gfx.py draw {f.stem})")
    bad += [f"{k}: not redrawn, no reason in gfx/keep.tsv" for k in want if k not in seen and k not in keep]
    bad += [f"{k}: PNG without a line in a group file" for k in have.keys() - seen]
    bad += [f"{k}: kept without a reason" for k, why in keep.items() if not why.strip()]
    print("\n".join(bad + [f"{len(seen)} redrawn, {len(keep)} kept, {len(want)} in the survey, {len(bad)} problems"]))
    return 1 if bad else 0


def main(argv):
    opts = {}
    for flag, default in (("--out", None), ("--zoom", "3"), ("--ids", "")):
        opts[flag] = default
        if flag in argv:
            i = argv.index(flag)
            opts[flag] = argv[i + 1]
            argv = argv[:i] + argv[i + 2:]
    cmd, args = (argv or [""])[0], argv[1:]
    if cmd == "draw" and args:
        return draw(args)
    if cmd == "sheet" and args and opts["--out"]:
        return sheet(args, opts["--out"], int(opts["--zoom"]), opts["--ids"])
    if cmd == "colours" and args:
        return colours(*args)
    if cmd == "check":
        return check()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
