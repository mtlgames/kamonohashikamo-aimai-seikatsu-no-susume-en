"""Format parsers on small hand-made data (no dump needed)."""
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gava  # noqa: E402
import tex  # noqa: E402


def script(code):
    text = "start\0かも\0".encode("utf-16le")
    return struct.pack("<4s3I2H", b"GAVA", 0x10, 0x14, 0x14 + len(code) * 2, 0, 0) + struct.pack(f"<{len(code)}H", *code) + text


def test_gava_reads_instructions_and_strings():
    g = gava.Gava(script([0x0230, 6, 0x014A]))
    assert list(g.ops()) == [(0, 0x30, (6,)), (2, 0x4A, ())]
    assert g.strings == {0: "start", 6: "かも"}


def test_gava_rejects_instruction_past_the_end():
    with pytest.raises(ValueError):
        list(gava.Gava(script([0x0530, 6])).ops())


def test_a3i5_full_alpha_is_opaque():
    im = tex.decode(bytes([0xE1] * 64), 1, 8, 8, np.array([0, 0x7FFF], np.uint16), 0)
    assert im.shape == (8, 8, 4) and (im == 255).all()


def test_4x4_mode1_blends_and_clears():
    pal = np.array([0, 0x7FFF, 0, 0], np.uint16)
    im = tex.decode(struct.pack("<4I", 0b11100100, 0, 0, 0), 5, 8, 8, pal, 0, struct.pack("<4H", *[0x4000] * 4))
    assert [tuple(int(v) for v in p) for p in im[0, :4]] == [(0, 0, 0, 255), (255, 255, 255, 255), (127, 127, 127, 255), (0, 0, 0, 0)]
