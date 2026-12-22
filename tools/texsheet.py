"""Labelled contact sheets of the exported textures (tools/tex.py export), for the graphics-text survey.

    python -X utf8 tools/texsheet.py menu kbd --out work/sheets        one set of sheets per folder

Identical images are shown once. Each cell: "<file>__<texture>" on a mid-grey background, small images x2.
"""
import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "work" / "tex"
W, H = 1500, 1500


def cells(folder):
    seen = set()
    for p in sorted((TEX / folder).glob("*.png")):
        im = Image.open(p).convert("RGBA")
        key = hashlib.sha1(im.tobytes() + bytes(im.size[0] // 8)).digest()
        if key in seen or im.width * im.height <= 64:
            continue
        seen.add(key)
        if max(im.size) <= 128:
            im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        elif im.width > 256:
            im = im.resize((256, im.height * 256 // im.width))
        bg = Image.new("RGBA", im.size, (120, 130, 140, 255))
        bg.alpha_composite(im)
        yield p.stem, bg.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--out", default="work/sheets")
    a = ap.parse_args()
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    for folder in a.folders:
        todo = sorted(cells(folder), key=lambda c: (c[1].height, c[0]))
        page = 0
        while todo:
            sheet = Image.new("RGB", (W, H), (30, 30, 30))
            dr = ImageDraw.Draw(sheet)
            x = y = row = 0
            while todo:
                name, im = todo[0]
                w = max(im.width, 6 * len(name)) + 6
                if x + w > W:
                    x, y, row = 0, y + row, 0
                if y + im.height + 16 > H:
                    break
                dr.text((x, y), name, fill=(255, 255, 0))
                sheet.paste(im, (x, y + 12))
                x, row = x + w, max(row, im.height + 16)
                todo.pop(0)
            page += 1
            sheet.crop((0, 0, W, y + row if not todo else H)).save(out / f"{folder}_{page:02d}.png")
        print(folder, page, "sheets")


if __name__ == "__main__":
    main()
