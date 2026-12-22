"""tools/debug: warp.lua and scenes.tsv name the same scenes, and save edits keep a valid checksum."""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save  # noqa: E402


def test_scene_lists_agree():
    lua = (ROOT / "tools/debug/warp.lua").read_text(encoding="utf-8")
    table = lua[lua.index("SCENES = {"):lua.index("if EXTRA then")]
    names = set(re.findall(r"^  (\w+) = \{ id = ", table, re.M))
    for games, body in re.findall(r"^for name, \w+ in pairs\(\{ (.*?) \}\) do(.*?)^end", table, re.M | re.S):
        ends = re.findall(r'^  SCENES\["game_" \.\. name(?: \.\. "(\w+)")?\] = ', body, re.M)
        names |= {f"game_{g}{end}" for g in re.findall(r"(\w+) = \w+", games) for end in ends}
    tsv = [ln.split("\t")[0] for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
           if ln and ln[0] != "#"]
    assert len(tsv) == len(set(tsv)) and set(tsv) == names and len(names) > 70


def test_save_edit():
    blank = save.MAGIC + bytes(save.SIZE - 4)
    s = save.edit(blank, "Wwwwwww", 123, {1: 2, 510: 127}, {0x14: -1, 0x16F: 7}, {0x1000: 1, 0x100F: 1})
    d = bytes(0x800) + s
    assert save.slot_state(d, 0x800) == "ok"
    assert (s[0x1481], s[0x1480 + 510]) == (2, 127)
    assert struct.unpack_from("<i", s, 0x17C0)[0] == -1 and struct.unpack_from("<i", s, 0x1958 + 4 * (0x16F - 0x2D))[0] == 7
    assert s[0x1E64:0x1E68] == b"\x01\x80\xff\xff"  # flag words are stored sign-extended
    assert save.slot_state(d[:0x900] + b"\x01" + d[0x901:], 0x800) == "BAD CHECKSUM"
