"""script/ holds every text of the dump, and putting that text back gives the dump's bytes."""
import json
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import codestr  # noqa: E402
import extract  # noqa: E402
import gava  # noqa: E402

DUMP = next((ROOT / "rom").glob("*.nds"), None)
needs_dump = pytest.mark.skipif(DUMP is None, reason="no dump (clone without ROM)")


@pytest.fixture(scope="module")
def rom():
    return ndspy.rom.NintendoDSRom(DUMP.read_bytes())


@pytest.fixture(scope="module")
def spans(rom):
    return extract.extract(rom)[1]


@pytest.fixture(scope="module")
def script():
    """id -> Japanese, from the files in the repo."""
    entries = [e for p in extract.SCRIPT.rglob("*.json") for e in json.loads(p.read_text(encoding="utf-8"))]
    out = {e["id"]: e["jp"] for e in entries}
    assert len(out) == len(entries), "an id is used twice"
    return out


def test_codes():
    for raw, text in (("かも。\nダス\t".encode("cp932"), "かも。[n]ダス[09]"), (b"\n%d\x82\x6f", "[n]%dＰ")):
        assert extract.decode(raw, "sjis") == text and extract.encode(text, "sjis") == raw
    for bad in ("[pause]", "a]", "[0]", "[00]"):
        with pytest.raises(ValueError):
            extract.encode(bad, "utf16")


@needs_dump
def test_script_is_the_dump_and_nothing_is_missing():
    assert extract.main(["check"]) == 0


@needs_dump
def test_gava_files_come_back_from_the_text(rom, script):
    folder, used = rom.filenames["script"], 0
    for n, name in enumerate(folder.files):
        data = rom.files[folder.firstID + n]
        g, stem = gava.Gava(data), name.rsplit(".", 1)[0]
        names = {s for s, _ in g.labels} | {a[0] for _, op, a in g.ops() if op == 2}
        for off in g.strings:
            if off not in names:
                g.strings[off] = extract.encode(script[f"{stem}:{off:04X}"], "utf16").decode("utf-16le")
                used += 1
        assert g.save() == data, name
    assert used == sum(i.startswith("GAVA_") for i in script)


@needs_dump
def test_code_strings_come_back_from_the_text(rom, script):
    secs = list(codestr.sections(rom))
    ids, seen = extract.item_ids(secs[0][2]), set()
    for sec, addr, enc, raw, _ in extract.code_strings(secs):
        key = ids.get(addr) if sec == "arm9" else None
        key = key or f"{sec}:{addr:08X}"
        assert extract.encode(script[key], enc) == raw, key
        seen.add(key)
    assert extract.encode(script["banner:title"], "utf16") == extract.banner(rom)
    assert seen | {"banner:title"} == {i for i in script if not i.startswith("GAVA_")}


@needs_dump
def test_coverage_reports_a_text_nobody_extracted(rom, spans):
    names = ["arm9", "ov001", "ov006", "script/GAVA_opening.GAVA"]
    less = dict(spans)
    for name in names:
        longest = max(spans[name], key=lambda s: s[1] - s[0])
        less[name] = [s for s in spans[name] if s != longest]
    assert sorted({x.split()[0] for x in extract.coverage(rom, less)}) == names
