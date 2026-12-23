"""Review sheets for qa_gate.py from the shots of tour.py, strview.py and gfxcover.py.

    python -X utf8 tools/qa_sheets.py

Reads  work/qa/tour_raw, work/qa/tour_jp_raw   <scene>.png of the English build and of the original (tour.py)
       work/qa/gfxcover.tsv                    where each redrawn texture shows (gfxcover.py map)
       work/qa/strview                         one shot per string (strview.py)
       work/qa/stress, stress_jp/<case>/*.png  stress saves (stress.py), on the build and (sav cases) on the original;
                                               its painted sav_full shots go to work/qa/paint_sav for gfxcover.py map
Writes work/qa/tour/{scene,gfx,text,stress}/*.png and the original's twins in work/qa/tour_jp. Sheets of older rounds go.
"""
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import insert

ROOT = Path(__file__).resolve().parent.parent
QA = ROOT / "work/qa"
EN, JP = QA / "tour", QA / "tour_jp"
TOP, BOTH = (0, 0, 256, 192), (0, 0, 256, 384)
TALK = (0, 192, 256, 292)  # the talk box; the bubble's tail and the speaker's head below it


def grid(tiles, cols, path):
    """tiles: [(label, image)]; each row as high as its highest tile"""
    w = max(im.width for _, im in tiles)
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    high = [max(im.height for _, im in r) + 16 for r in rows]
    out = Image.new("RGB", (cols * (w + 8), sum(high)), (40, 40, 40))
    pen, y = ImageDraw.Draw(out), 0
    for r, h in zip(rows, high):
        for i, (label, im) in enumerate(r):
            pen.text((i * (w + 8) + 4, y + 2), label, fill="white")
            out.paste(im, (i * (w + 8) + 4, y + 14))
        y += h
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def zoom(im, n):
    return im.resize((im.width * n, im.height * n), Image.NEAREST)


def scenes():
    for src, dst in ((QA / "tour_raw", EN), (QA / "tour_jp_raw", JP)):
        (dst / "scene").mkdir(parents=True, exist_ok=True)
        for p in sorted(src.glob("*.png")):
            shutil.copy(p, dst / "scene" / p.name)


def pictures(per=6):
    """Crops of the scene around each redrawn texture, the same crop of the original in the twin."""
    kept = {ln.split("\t")[0] for ln in (ROOT / "gfx/keep.tsv").read_text(encoding="utf-8").splitlines()}
    rows = [ln.split("\t") for ln in (QA / "gfxcover.tsv").read_text(encoding="utf-8").splitlines()]
    tiles = {EN: [], JP: []}
    for tid, scene, _, box, *_ in rows:
        if tid in kept:
            continue
        x0, y0, x1, y1 = map(int, box.split(","))
        x0, y0, x1, y1 = max(0, x0 - 10), max(0, y0 - 10), min(256, x1 + 10), min(384, y1 + 10)
        n = 3 if max(x1 - x0, y1 - y0) <= 130 else 2
        saves = scene.startswith("paint_sav/")  # the painted build's stress shots
        for dst, src in ((EN, "stress/sav_full" if saves else "tour_raw"), (JP, "stress_jp/sav_full" if saves else "tour_jp_raw")):
            shot = Image.open(QA / src / (scene.split("/")[1] + ".png")).convert("RGB")
            tiles[dst].append((f"{tid} [{scene.split('/')[1]}]", zoom(shot.crop((x0, y0, x1, y1)), n)))
    for dst, ts in tiles.items():
        for i in range(0, len(ts), per):
            grid(ts[i:i + per], 2, dst / f"gfx/{i // per:03d}.png")
    return len(tiles[EN])


def strings():
    box = {e["id"]: e["box"] for e in insert.entries()}
    groups = {}
    for p in sorted((QA / "strview").glob("*/*.png")):
        if p.stem == "final" or re.fullmatch(r"f\d+", p.stem):
            continue
        sid = re.sub(r"_(?=[0-9A-F]+$)", ":", p.stem)
        kind = "item" if sid.startswith("item:") else box.get(sid, "message")
        groups.setdefault(kind, []).append((sid, p))
    for kind, shots in groups.items():
        # code strings: both screens, as the window they borrow is on either
        per, cols, crop, n = {"message": (24, 3, TALK, 2), "item": (12, 3, TOP, 2)}.get(kind, (6, 3, BOTH, 2))
        for i in range(0, len(shots), per):
            grid([(sid, zoom(Image.open(p).convert("RGB").crop(crop), n)) for sid, p in shots[i:i + per]], cols,
                 EN / f"text/{kind}_{i // per:03d}.png")
    return {k: len(v) for k, v in groups.items()}


def stress():
    for src, dst in (("stress", EN), ("stress_jp", JP)):
        for p in sorted((QA / src).glob("*/*.png")):
            if not re.fullmatch(r"f\d+|final", p.stem):
                (dst / "stress").mkdir(parents=True, exist_ok=True)
                shutil.copy(p, dst / f"stress/{p.parent.name}_{p.stem}.png")
                twin = JP / f"stress/{p.parent.name}_{p.stem}.png"
                if dst is EN and (JP / f"scene/{p.name}").is_file():  # no original stress shot: its plain scene
                    twin.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(JP / f"scene/{p.name}", twin)


def main():
    for d in (EN, JP):
        shutil.rmtree(d, ignore_errors=True)
    scenes()
    print("pictures:", pictures())
    print("strings:", strings())
    stress()
    for d in (EN, JP):
        print(d.name, {s.name: len(list(s.glob("*.png"))) for s in sorted(d.iterdir())})


if __name__ == "__main__":
    sys.exit(main())
