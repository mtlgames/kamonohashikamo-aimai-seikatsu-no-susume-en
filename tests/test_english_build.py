"""The English build: only what should change changed, and no Japanese text is left in it."""
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
import build  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import tex  # noqa: E402
import texin  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump (clone without ROM)")


@pytest.fixture(scope="module")
def dump():
    return ndspy.rom.NintendoDSRom(build.ROM.read_bytes())


@pytest.fixture(scope="module")
def english():
    return ndspy.rom.NintendoDSRom(build.build(texts=insert.english(build.latin_metrics()), pictures=True))


def test_only_text_font_and_redrawn_textures_changed(dump, english):
    drawn = {k.split("__")[0] + ".bin" for k in texin.redrawn()}
    assert dump.filenames.files == english.filenames.files and len(dump.files) == len(english.files)
    for i, (old, new) in enumerate(zip(dump.files, english.files)):
        path = dump.filenames.filenameOf(i)
        if old == new or not path or path.endswith(".GAVA") or path in ("kamo.NFTR", "chara/hai011.bin"):
            continue
        assert path in drawn, path
        for (name, o, size), (name2, o2, size2) in zip(tex.members(old), tex.members(new), strict=True):
            assert (name, size) == (name2, size2), path
            a, b = bytes(old[o:o + size]), bytes(new[o2:o2 + size])
            if a != b:  # models, palettes' sizes and formats stay; only slots of this archive with a PNG may differ
                keys = {f"{path[:-4]}__{s.name}" for (s, x), (_, y) in zip(tex.slots(a), tex.slots(b), strict=True) if (x != y).any()}
                assert keys <= texin.redrawn().keys(), path


def test_no_japanese_text_is_left(english):
    assert list(extract.coverage(english, {})) == []
