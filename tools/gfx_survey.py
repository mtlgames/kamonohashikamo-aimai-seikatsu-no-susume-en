"""Check docs/re/graphics.tsv (the graphics-text survey) against the texture index.

    python -X utf8 tools/tex.py list && python -X utf8 tools/gfx_survey.py [work/ocr/*.tsv]

Fails when a row names no texture, a row is short, or an unlisted texture holds the same image as a listed one.
With OCR results (scripts/ocr_jp.py) it also prints flagged textures that have no row: look at each.
"""
import collections
import glob
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SURVEY = ROOT / "docs" / "re" / "graphics.tsv"


def rows():
    head, *lines = SURVEY.read_text(encoding="utf-8").splitlines()
    return [dict(zip(head.split("\t"), x.split("\t"), strict=True)) for x in lines]


def main():
    listed = [r["id"] for r in rows()]
    bad = [f"listed twice: {i}" for i, n in collections.Counter(listed).items() if n > 1]
    same = collections.defaultdict(list)
    index = ROOT / "work" / "tex" / "index.tsv"
    if not index.is_file():
        sys.exit("no texture index: run tools/tex.py list")
    for line in index.read_text(encoding="utf-8").splitlines()[1:]:
        *_, w, h, png, sha = line.split("\t")
        same[w, h, sha].append(png.removesuffix(".png"))
    have = {i for g in same.values() for i in g}
    want = set(listed)
    bad += [f"no such texture: {i}" for i in listed if i not in have]
    for g in same.values():
        if want & set(g):
            bad += [f"same image as {min(want & set(g))}, not listed: {i}" for i in g if i not in want]
    print(*bad, sep="\n")
    for f in (x for a in sys.argv[1:] for x in glob.glob(a)):
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            p, *rest = line.split("\t")
            i = "/".join(Path(p).with_suffix("").parts[-2:])
            if i in have and i not in want:
                print("OCR, no row:", i, *rest)
    print(f"{len(listed)} rows, {len(have)} textures, {len(bad)} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
