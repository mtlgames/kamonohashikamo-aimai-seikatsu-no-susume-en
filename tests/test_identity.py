"""Unpack and repack with no edits gives the dump back, and the writers still work once something is edited."""
import struct
import sys
from pathlib import Path

import ndspy.codeCompression as cc
import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
import build  # noqa: E402
import gava  # noqa: E402
import nftr  # noqa: E402
import tex  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump (clone without ROM)")


@pytest.fixture(scope="module")
def rom():
    return ndspy.rom.NintendoDSRom(build.ROM.read_bytes())


def test_repack_without_edits_is_the_dump(monkeypatch):
    seen = {}
    real = build.repack_file

    def spy(path, data):
        out = real(path, data)
        seen[path.rsplit(".", 1)[-1]] = seen.get(path.rsplit(".", 1)[-1], 0) + (out is not data)
        assert out == data, path
        return out
    monkeypatch.setattr(build, "repack_file", spy)
    assert build.build() == build.ROM.read_bytes()
    assert (seen["GAVA"], seen["bin"], seen["NFTR"]) == (42, 1910, 1)  # written again, not passed through


def test_overlays_survive_our_compressor(rom):
    for i, ov in rom.loadArm9Overlays().items():
        packed = cc.compress(ov.data)
        assert cc.decompress(packed) == ov.data and len(packed) == len(rom.files[ov.fileID]), i


def test_longer_script_text_moves_every_reference(rom):
    data = rom.getFileByName("script/GAVA_opening.GAVA")
    old = gava.Gava(data)
    edited = gava.Gava(data)
    names = {s for s, _ in old.labels} | {a[0] for _, op, a in old.ops() if op == 2}
    for k in edited.strings:
        if k not in names:
            edited.strings[k] += " longer"
    new = gava.Gava(edited.save())
    assert [new.strings[s] for s, _ in new.labels] == [old.strings[s] for s, _ in old.labels]
    args = list(zip(old.string_args(), new.string_args(), strict=True))
    assert args
    for a, b in args:
        was = old.words[a]
        assert new.strings[new.words[b]] == old.strings[was] + ("" if was in names else " longer")


def test_edited_archive_and_font(rom):
    d = rom.getFileByName("menu/idi009.bin")
    files = [(n, d[o:o + s]) for n, o, s in tex.members(d)]
    files[0] = (files[0][0], files[0][1] + b"more")
    new = tex.pack(files)
    assert [(n, new[o:o + s]) for n, o, s in tex.members(new)] == files

    f = nftr.Nftr(rom.getFileByName("kamo.NFTR"))
    g = len(f.widths)
    f.bits = f.bits[:g * f.cell] + bytes(f.cell)
    f.widths[g] = (0, 0, 4)
    f.cmaps.insert(0, (0x20, 0x20, 0, [(0x20, g)]))
    f = nftr.Nftr(f.save())
    assert f.map[0x20] == g and f.widths[g] == (0, 0, 4) and f.map[ord("A")] and f.count == g + 1


def test_script_text_past_16_bits_is_refused():
    g = gava.Gava(struct.pack("<4s3I", b"GAVA", 0x10, 0x10, 0x10))
    g.strings = {0: "a" * 0x10000, 1: "b"}
    with pytest.raises(ValueError):
        g.save()
