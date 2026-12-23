"""The English build: only what should change changed, and no Japanese text is left in it."""
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
import build  # noqa: E402
import extract  # noqa: E402
import gava  # noqa: E402
import insert  # noqa: E402
import patches  # noqa: E402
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


def test_scripts_changed_only_in_their_text(dump, english):
    """Every script: the same instructions and labels, and each string operand shows the text of script/ (or the dump's)."""
    texts = insert.english(build.latin_metrics())
    seen = 0
    for path in [f"script/{f}" for f in dump.filenames["script"].files if f.endswith(".GAVA")]:
        old, new = (gava.Gava(rom.getFileByName(path)) for rom in (dump, english))
        stem = Path(path).stem
        text = set(old.string_args())
        assert text == set(new.string_args()) and len(old.words) == len(new.words), path
        assert not [hex(i) for i, (a, b) in enumerate(zip(old.words, new.words)) if a != b and i not in text], path
        assert [(old.strings[s], c) for s, c in old.labels] == [(new.strings[s], c) for s, c in new.labels], path
        assert old.tail == new.tail, path
        for i in text:
            key = f"{stem}:{old.words[i]:04X}"
            want = extract.encode(texts[key], "utf16").decode("utf-16le") if key in texts else old.strings[old.words[i]]
            assert new.strings[new.words[i]] == want, key
            seen += key in texts
    assert seen > 2000


def test_code_changed_only_in_strings_their_pointers_and_patches(dump, english):
    """No write outside the allowed ranges of ARM9 and the overlays, and each moved pointer lands on the start of a string."""
    def parts(rom):
        arm9 = rom.loadArm9()
        return arm9, {f"ov{i:03d}": (o.ramAddress, bytes(o.data)) for i, o in rom.loadArm9Overlays().items()}

    (arm9, old), (arm9_en, new) = parts(dump), parts(english)
    old["arm9"], new["arm9"] = [(a.sections[0].ramAddress, bytes(a.sections[0].data)) for a in (arm9, arm9_en)]
    rest = [(s.ramAddress, bytes(s.data)) for s in arm9_en.sections[1:]]
    block, = [s for s in rest if s[0] == insert.BLOCK]
    assert [s for s in rest if s != block] == [(s.ramAddress, bytes(s.data)) for s in arm9.sections[1:]]
    assert (dump.arm7, dump.arm7OverlayTable) == (english.arm7, english.arm7OverlayTable)

    allowed = {name: bytearray(len(d)) for name, (_, d) in old.items()}

    def allow(sec, addr, size):
        o = addr - old[sec][0]
        allowed[sec][o:o + size] = b"\1" * size

    allow("arm9", insert.ARENA_LO, 4)
    for field in (0, 4, 0x14):  # start-up code: autoload list start and end (one block more), end of the compressed ARM9
        allow("arm9", arm9.ramAddress + arm9.codeSettingsOffs + field, 4)
    for sec, addr, *_ in patches.CODE:
        allow(sec, addr, 4)
    allow("arm9", patches.KEYS_AT, 4 * len(patches.KEYS))
    moved = 0
    for sec, addr, enc, raw, refs in extract.code_strings([(n, *old[n]) for n in sorted(old)]):
        base, d = old[sec]
        size = len(raw) + (1 if enc == "sjis" else 2)
        while (addr + size) % 4 and not d[addr - base + size]:  # and the zeros that fill up its last word
            size += 1
        allow(sec, addr, size)
        for ref in refs:
            rsec, site = ref.split(":")
            site = int(site, 16)
            o = site - old[rsec][0]
            target = int.from_bytes(new[rsec][1][o:o + 4], "little")
            if target != addr:
                at = target - insert.BLOCK
                assert 0 <= at < len(block[1]) and at % 4 == 0 and not any(block[1][max(at - 1, 0):at]) and any(block[1][at:at + 2]), ref
                allow(rsec, site, 4)
                moved += 1
    assert moved
    assert old.keys() == new.keys()
    for sec, (base, a) in old.items():
        b = new[sec][1]
        assert (base, len(a)) == (new[sec][0], len(b)), sec
        assert not [f"{sec}:{base + i:08X}" for i, (x, y, ok) in enumerate(zip(a, b, allowed[sec])) if x != y and not ok][:10]


def test_no_japanese_text_is_left(english):
    assert list(extract.coverage(english, {})) == []
