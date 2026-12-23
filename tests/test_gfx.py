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
