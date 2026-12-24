"""Build build/kamonohashikamo_en.nds from the checked dump, the English in script/ and the redrawn textures in gfx/out/.

    python -X utf8 build.py                   the build: text without English stays Japanese
    python -X utf8 build.py --marker          build/marker.nds: every text is its id plus filler as wide as its box
                                              (docs/boxes.tsv)
    python -X utf8 build.py --qa FILE         build/qa.nds: marker build with single texts replaced, id<TAB>text lines
    python -X utf8 build.py --recompress      build/recompressed.nds: no edits, but ARM9 and every overlay packed again by
                                              our compressor (boot it to prove that path, docs/re/README.md "Rebuild")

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
import insert  # noqa: E402
import ndsrom  # noqa: E402
import nftr  # noqa: E402
import patches  # noqa: E402
import tex  # noqa: E402
import texin  # noqa: E402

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


def repack_code(rom, recompress, texts):
    """Sections nobody edited keep the dump's bytes: its packer left garbage in padding that is never read."""
    arm9, overlays = rom.loadArm9(), rom.loadArm9Overlays()
    before = arm9.save(compress=False), {i: bytes(ov.data) for i, ov in overlays.items()}

    if texts is not None:
        patches.code(arm9, overlays)
        used = insert.code(arm9, overlays, texts)
        print(f"new RAM block: {used:#x} bytes of strings")

    changed = [ov for i, ov in overlays.items() if recompress or ov.data != before[1][i]]
    if changed:
        with ProcessPoolExecutor(6) as pool:
            for ov, packed in zip(changed, pool.map(ndspy.codeCompression.compress, [bytes(ov.data) for ov in changed])):
                rom.files[ov.fileID], ov.compressedSize = packed, len(packed)
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(overlays)
    if recompress or arm9.save(compress=False) != before[0]:
        rom.arm9 = arm9.save(compress=True)


def build(recompress=False, texts=None, pictures=False):
    """texts: id -> text (tools/insert.py), with the Latin font and the engine patches; None: no edits at all.
    pictures: with the redrawn textures of gfx/out."""
    if not (tex.FS.parent / "files.tsv").is_file():  # unpack.py writes it last
        import unpack  # here, not at the top: it needs the dump, and tests import this file without one
        unpack.main()
    orig = ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    drawn = {f"{rel}.bin": files for rel, (files, _) in texin.encode_all(texin.redrawn()).items()} if pictures else {}
    for fid, data in enumerate(rom.files):
        path = rom.filenames.filenameOf(fid)
        if path:  # None: an overlay
            data = tex.pack(drawn.pop(path)) if path in drawn else repack_file(path, data)
            if texts is not None and path.endswith(".GAVA"):
                data = insert.script(Path(path).stem, data, texts)
            if texts is not None and path == "kamo.NFTR":
                data = insert.latin(data)
            if texts is not None and path == "chara/hai011.bin":
                data = patches.choice_frame(data)
            rom.files[fid] = data
    if drawn:
        sys.exit(f"FAILED: redrawn textures of no file in the ROM: {sorted(drawn)}")
    repack_code(rom, recompress, texts)
    if texts and "banner:title" in texts:
        rom.iconBanner = insert.banner(rom.iconBanner, texts["banner:title"])
    return ndsrom.save(rom, orig)


def latin_metrics():
    return insert.Metrics(insert.latin(ndspy.rom.NintendoDSRom(ROM.read_bytes()).getFileByName("kamo.NFTR")))


def markers(qa):
    """Marker text for every entry, but for those the file `qa` gives."""
    metrics, boxes = latin_metrics(), insert.boxes()
    group = {e["id"]: e["box"] for e in insert.entries()}
    out = {e["id"]: insert.marker(e, metrics, boxes[e["box"]].px) for e in insert.entries()}
    rows = [ln.split("\t") for ln in Path(qa).read_text(encoding="utf-8").splitlines() if ln] if qa else []
    if unknown := {i for i, _ in rows} - out.keys():
        sys.exit(f"FAILED: no such ids: {sorted(unknown)}")
    return out | {i: insert.condensed(group[i], text, metrics, boxes[group[i]].px) for i, text in rows}


def main(argv):
    check_rom.check()
    out, texts = OUT, None
    if argv == ["--recompress"]:
        out = OUT.with_name("recompressed.nds")
    elif argv == ["--marker"] or argv[:1] == ["--qa"] and len(argv) == 2:
        out, texts = OUT.with_name("qa.nds" if argv[1:] else "marker.nds"), markers(*argv[1:] or [None])
    elif argv:
        sys.exit(__doc__)
    else:
        texts = insert.english(latin_metrics())
    out.parent.mkdir(exist_ok=True)
    data = build(recompress=argv == ["--recompress"], texts=texts, pictures=not argv)
    if not out.is_file() or out.read_bytes() != data:  # same bytes keep their date: scene_states.py --resume goes by it
        out.write_bytes(data)
    print(f"built {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
