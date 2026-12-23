"""Build build/kamonohashikamo_en.nds from the checked dump.

    python -X utf8 build.py               the build
    python -X utf8 build.py --recompress  build/recompressed.nds: no edits, but ARM9 and every overlay packed again by our
                                          compressor (boot it to prove that path, docs/re/README.md "Rebuild")

Scripts, archives and the font are always parsed and written again. With no edits the result is the dump, byte for byte
(tests/test_identity.py).
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.code
import ndspy.codeCompression
import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import gava  # noqa: E402
import ndsrom  # noqa: E402
import nftr  # noqa: E402
import tex  # noqa: E402

ROM = ROOT / "rom" / "Kamonohashikamo. - Aimai Seikatsu no Susume (Japan).nds"
OUT = ROOT / "build" / "kamonohashikamo_en.nds"


def repack_file(path, data):
    if path.endswith(".GAVA"):
        return gava.Gava(data).save()
    if path.endswith(".bin"):
        return tex.pack([(name, data[o:o + size]) for name, o, size in tex.members(data)])
    if path == "kamo.NFTR":  # the only font drawn with, besides the ruby font
        return nftr.Nftr(data).save()
    return data


def repack_code(rom, recompress):
    """Sections nobody edited keep the dump's bytes: its packer left garbage in padding that is never read."""
    arm9, overlays = rom.loadArm9(), rom.loadArm9Overlays()
    before = arm9.save(compress=False), {i: bytes(ov.data) for i, ov in overlays.items()}

    # edits to arm9.sections and overlays[i].data go here

    changed = [ov for i, ov in overlays.items() if recompress or ov.data != before[1][i]]
    if changed:
        with ProcessPoolExecutor(6) as pool:
            for ov, packed in zip(changed, pool.map(ndspy.codeCompression.compress, [bytes(ov.data) for ov in changed])):
                rom.files[ov.fileID], ov.compressedSize = packed, len(packed)
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(overlays)
    if recompress or arm9.save(compress=False) != before[0]:
        rom.arm9 = arm9.save(compress=True)


def build(recompress=False):
    orig = ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    for fid, data in enumerate(rom.files):
        path = rom.filenames.filenameOf(fid)
        if path:  # None: an overlay
            rom.files[fid] = repack_file(path, data)
    repack_code(rom, recompress)
    return ndsrom.save(rom, orig)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--recompress"]):
        sys.exit(__doc__)
    check_rom.check()
    out = OUT.with_name("recompressed.nds") if sys.argv[1:] else OUT
    out.parent.mkdir(exist_ok=True)
    data = build(recompress=bool(sys.argv[1:]))
    if not out.is_file() or out.read_bytes() != data:  # same bytes keep their date: scene_states.py --resume goes by it
        out.write_bytes(data)
    print(f"built {out.relative_to(ROOT)}")
