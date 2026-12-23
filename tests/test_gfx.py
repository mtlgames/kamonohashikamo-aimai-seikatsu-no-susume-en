"""The fill and pen operations of tools/gfx.py."""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx  # noqa: E402

BLUE, WHITE = (0, 0, 255, 255), (255, 255, 255, 255)


def test_fill_and_pen_touch_only_their_shape():
    im = Image.new("RGBA", (20, 20), WHITE)
    gfx.shape(im, "#0000ff", "2,2 8,2 8,8 2,8")
    assert im.getpixel((2, 2)) == im.getpixel((7, 7)) == BLUE
    assert im.getpixel((9, 5)) == im.getpixel((1, 5)) == WHITE  # (8, 5) has a faint tint: PIL draws the last edge too
    gfx.shape(im, "#0000ff 2", "2,15 18,15")
    assert max(im.getpixel((10, 14))[0], im.getpixel((10, 15))[0]) < 64  # edges are smoothed: nearly full blue
    assert im.getpixel((10, 12)) == im.getpixel((10, 17)) == WHITE


def test_line_beside_a_piece_repeats_its_neighbour_again():
    """A 14 x 4 strip: the first piece upright, the second stored turned below it."""
    def cut(strip):
        tex = Image.new("RGBA", (12, 12))
        tex.paste(strip.crop((0, 0, 9, 4)), (0, 0))  # columns 0-7 are the piece, 8 repeats the neighbour
        tex.paste(strip.crop((7, 0, 14, 4)).rotate(-270, expand=True), (0, 5))  # columns 8-13; 7 is repeated at the end
        return tex

    old, new = (Image.new("RGBA", (14, 4)) for _ in range(2))
    for x in range(14):
        for y in range(4):
            old.putpixel((x, y), (x * 9, y * 9, 0, 255))
            new.putpixel((x, y), (0, x * 9, y * 9, 255))
    want, got = cut(new), cut(new)
    for y in range(4):
        got.putpixel((8, y), cut(old).getpixel((8, y)))
    for x in range(4):
        got.putpixel((x, 11), cut(old).getpixel((x, 11)))
    assert got.tobytes() != want.tobytes()
    gfx.guards(got, cut(old), new, old, [(0, 0, 0, 0, 8, 4, 0), (0, 5, 8, 0, 6, 4, 270)])
    assert got.tobytes() == want.tobytes()
