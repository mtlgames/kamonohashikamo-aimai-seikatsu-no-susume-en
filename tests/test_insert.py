"""Text put into the ROM is found again through the pointers the game follows, and nothing else changes."""
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest
from ndspy import _common

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
import build  # noqa: E402
import boxcheck  # noqa: E402
import codestr  # noqa: E402
import extract  # noqa: E402
import gava  # noqa: E402
import insert  # noqa: E402
import nftr  # noqa: E402
import patches  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump (clone without ROM)")


@pytest.fixture(scope="module")
def dump():
    return ndspy.rom.NintendoDSRom(build.ROM.read_bytes())


@pytest.fixture(scope="module")
def texts():
    return build.markers(None)


def test_every_code_string_is_reached_through_its_pointers(dump, texts):
    before = list(codestr.sections(dump))
    ids = extract.item_ids(before[0][2])
    arm9, overlays = dump.loadArm9(), dump.loadArm9Overlays()
    used = insert.code(arm9, overlays, texts)
    main, block = arm9.sections[0], arm9.sections[-1]
    assert (block.ramAddress, len(block.data)) == (insert.BLOCK, used) and used % 32 == 0
    at = {"arm9": (main.ramAddress, main.data), **{f"ov{i:03d}": (o.ramAddress, o.data) for i, o in overlays.items()}}
    allowed = {name: set() for name in at}
    allowed["arm9"] = {(insert.ARENA_LO, 4), (0x02000BB0, 4)}  # the second: compressed size, written on save
    moved = 0
    for sec, addr, enc, raw, refs in extract.code_strings(before):
        want = extract.encode(texts[sec == "arm9" and ids.get(addr) or f"{sec}:{addr:08X}"], enc) + bytes(1 + (enc != "sjis"))
        for ref in refs:
            rsec, site = ref.split(":")
            base, d = at[rsec]
            ptr, = struct.unpack_from("<I", d, int(site, 16) - base)
            base, d = (insert.BLOCK, block.data) if ptr >= insert.BLOCK else at[sec]
            assert d[ptr - base:ptr - base + len(want)] == want, (sec, hex(addr))
            moved += ptr != addr
            allowed[rsec].add((int(site, 16), 4))
        allowed[sec].add((addr, len(raw) + 4))
    assert moved > 100
    for name, base, old in before:  # nothing but strings, pointers and the arena literal changed
        new = at[name][1]
        ok = {a for start, n in allowed[name] for a in range(start, start + n)}
        assert not [hex(base + i) for i, (a, b) in enumerate(zip(old, new)) if a != b and base + i not in ok], name


def test_strings_that_fit_stay_and_need_no_block(dump):
    arm9, overlays = dump.loadArm9(), dump.loadArm9Overlays()
    assert insert.code(arm9, overlays, {"item:0178.name": "Box", "ov024:0214E864": "Cut it?"}) == 0
    assert len(arm9.sections) == len(dump.loadArm9().sections)
    assert struct.unpack_from("<I", arm9.sections[0].data, insert.ARENA_LO - 0x02000000)[0] == insert.BLOCK


def test_script_text_keeps_its_operand(dump, texts):
    data = dump.getFileByName("script/GAVA_opening.GAVA")
    old, new = gava.Gava(data), gava.Gava(insert.script("GAVA_opening", data, texts))
    for a, b in zip(old.string_args(), new.string_args(), strict=True):
        key = f"GAVA_opening:{old.words[a]:04X}"
        want = extract.encode(texts[key], "utf16").decode("utf-16le") if key in texts else old.strings[old.words[a]]
        assert new.strings[new.words[b]] == want


def test_latin_font(dump):
    data = dump.getFileByName("kamo.NFTR")
    old, new = nftr.Nftr(data), nftr.Nftr(insert.latin(data))
    for code in [*range(0x20, 0x7F), 0xFF21, 0xFF5A]:
        left, _, advance = new.widths[new.map[code]]
        ink = new.glyph(new.map[code]).getbbox()
        assert advance == (ink[2] - ink[0] + 1 if ink else insert.SPACE) and left == (-ink[0] if ink else 0), hex(code)
    assert new.widths[new.map[0x3042]] == old.widths[old.map[0x3042]]
    changed = [g for g in range(old.count) if old.bits[g * old.cell:(g + 1) * old.cell] != new.bits[g * new.cell:(g + 1) * new.cell]]
    slim = set(insert.NARROW.values())
    assert len(slim) == 95 and set(changed) - {new.map[c] for c in slim} == {new.map[ord(c)] for c in "'\"-,01，０１KTUVWXＫＴＵＶＷＸ"}


def test_only_a_name_over_its_box_is_condensed():
    m = build.latin_metrics()
    long = "Headphones Kamo Sticker"
    slim = insert.condensed("item_name", long, m, 166)
    assert m.line(long) > 166 >= m.line(slim) and slim != long and len(slim.encode("cp932")) == 2 * len(long)
    assert insert.condensed("item_name", "Blue Vase", m, 166) == "Blue Vase"
    assert insert.condensed("message", long * 3, m, 166) == long * 3


def test_patches_go_in_once(dump):
    arm9, overlays = dump.loadArm9(), dump.loadArm9Overlays()
    patches.code(arm9, overlays)
    with pytest.raises(ValueError):
        patches.code(arm9, overlays)
    frame = dump.getFileByName("chara/hai011.bin")
    new = patches.choice_frame(frame)
    assert len(new) == len(frame) and 0 < sum(a != b for a, b in zip(frame, new)) <= 44 * 2 + 4
    with pytest.raises(ValueError):
        patches.choice_frame(new)


def test_banner_title(dump):
    new = insert.banner(dump.iconBanner, "A[n]B")
    assert struct.unpack_from("<H", new, 2)[0] == _common.crc16(new[0x20:0x840])
    assert new[0x340:0x348] == "A\nB\0".encode("utf-16le") and new[:2] + new[4:0x240] == dump.iconBanner[:2] + dump.iconBanner[4:0x240]


def test_a_text_too_wide_too_long_or_without_glyphs_is_reported():
    fit = boxcheck.Fit()
    e = {"box": "balloon"}
    assert fit.problems(e, "Short.") == []
    assert "px" in fit.problems(e, "W" * 40)[0]
    assert "lines" in fit.problems(e, "[n]" * 9)[0]
    assert "bytes" in fit.problems(e, "[n]".join(["i" * 45] * 3))[0]
    assert "glyph" in fit.problems(e, "\U0001F600")[0] and "glyph" in fit.problems(e, "caf\u00e9")[0]  # a blank cell
    assert fit.px("balloon", "%s!") > fit.boxes["snack_name"].px
