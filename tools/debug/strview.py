"""String viewer: show any string id of a built ROM in the game's own box, from cold boots, one shot per string.

    python -X utf8 tools/debug/strview.py ROM --out work/qa/strview [--ids REGEX] [--jobs 3] [--per 900] [--list]

ids   GAVA_opening:021B        script string: file, u16 offset of the text in that file in the ORIGINAL ROM
      item:0178                item name + description (record number in the item table), in the sell dialog
      ov006:02150DA0           overlay or ARM9 string: section and address in the ORIGINAL ROM, the id in script/;
                               the built text is found through its pointer
Texts and script offsets come from ROM, so it works on the original and on every build. Each run directory gets a shot
per string (<id>.png, ':' as '_') and a log.txt with "TEXT <address> <id>" lines; OUT/strings.tsv is the id/address
table textcover.py wants (script strings have made-up addresses: (0x100 + file number) << 16 | offset).
Exit 1 when any string asked for was not shown.
"""
import argparse
import re
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))
import codestr  # noqa: E402
import extract  # noqa: E402
from gava import Gava  # noqa: E402
from skill import SCRIPTS  # noqa: E402
sys.path.append(str(SCRIPTS))
from scene_states import emu_run  # noqa: E402

ITEM_TABLE, ITEM_SIZE, ITEMS = 0x02087660, 24, 511
SHOP_ITEM = 178  # the first item of the sell shop's first list: the record the viewer rewrites
# section -> (scene of warp.lua, text window number). The notices of ov000, ov023 and ov024 use the same balloon routine
# (0x0205F2DC) as the snack search, whose balloon is up as the game starts.
BOXES = {
    "arm9": ("ev_opening", 0),
    "ov000": ("game_oyatsu_play", 17),
    "ov001": ("memo_mine", 17),
    "ov002": ("system_save", 16),  # the title's dialogs have the same box, but only open over an existing save
    "ov003": ("system_save", 16),
    "ov004": ("system_save", 16),
    "ov005": ("password", 17),
    "ov006": ("cook", 17),
    "ov008": ("shop_sell_list", 18),  # prices and counts: right-aligned plates
    "ov009": ("shop_sell_list", 18),
    "ov013": ("cook_recipes", 18),
    "ov014": ("dressup_list", 17),
    "ov021": ("game_oyatsu_play", 17),
    "ov023": ("game_oyatsu_play", 17),
    "ov024": ("game_oyatsu_play", 17),
}


def lua(v):
    if isinstance(v, dict):
        return "{" + ",".join(f"{k}={lua(x)}" for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        return "{" + ",".join(map(lua, v)) + "}"
    return f'"{v}"' if isinstance(v, str) else str(v).lower()


def units(text):
    return list(memoryview(text.encode("utf-16le")).cast("H"))


def dump():
    return ndspy.rom.NintendoDSRom(next((ROOT / "rom").glob("*.nds")).read_bytes())


def script_jobs(rom):
    """One entry per file: its name and its message/choice ops with every jump set to 0."""
    folder, orig = rom.filenames["script"], dump()
    for n, name in enumerate(sorted(folder.files, key=str.lower)):
        g = Gava(rom.files[folder.firstID + folder.files.index(name)])
        # a build lays the text out again in the same order: ids keep the dump's offsets, as in script/
        was = dict(zip(g.strings, Gava(orig.getFileByName(f"script/{name}")).strings, strict=True))
        stem, ops, seen = name.rsplit(".", 1)[0], [], set()
        for _, op, args in g.ops():
            loop = len(args) + 1  # word offset of a jump to itself placed after the op
            if op in (0x30, 0x32):
                offs, loop, words = args[-1:], 2, [op | 0x200, args[-1], 0x201, 2]
            elif op in (0x57, 0x58):
                offs = args[1::2]
                words = [op | loop << 8, args[0], *(w for o in offs for w in (o, loop)), 0x201, loop]
            else:
                continue
            new = [o for o in offs if o not in seen]
            if not new:
                continue
            seen.update(new)
            ops.append({"ids": [f"{stem}:{was[o]:04X}" for o in new], "addrs": [(0x100 + n) << 16 | o for o in new],
                        "texts": [units(g.strings[o]) + [0] for o in new], "words": words, "loop": loop, "choice": op >= 0x57})
        if ops:
            yield stem, ops


class Code:
    """ARM9 and overlays of the ROM as loaded in RAM."""
    def __init__(self, rom):
        self.secs = {"arm9": [(s.ramAddress, bytes(s.data)) for s in rom.loadArm9().sections]}
        for i, ov in rom.loadArm9Overlays().items():
            self.secs[f"ov{i:03d}"] = [(ov.ramAddress, bytes(ov.data))]

    def at(self, sec, addr):
        for base, d in self.secs[sec] + self.secs["arm9"]:
            if base <= addr < base + len(d):
                return d, addr - base
        raise ValueError(f"{sec}: {addr:08X} is outside the code")

    def word(self, sec, addr):
        d, o = self.at(sec, addr)
        return struct.unpack_from("<I", d, o)[0]

    def text(self, sec, addr, enc):
        d, o = self.at(sec, addr)
        if enc == "sjis":
            return d[o:d.index(b"\0", o)].decode("cp932")
        e = o
        while d[e:e + 2] != b"\0\0":
            e += 2
        return d[o:e].decode("utf-16le")


def item_jobs(code):
    for i in range(1, ITEMS):  # 0 is an empty record
        rec = ITEM_TABLE + ITEM_SIZE * i
        name, desc = code.word("arm9", rec + 8), code.word("arm9", rec + 16)
        yield {"ids": [f"item:{i:04d}"], "addrs": [name], "name": name, "desc": desc}


def sample(text):
    """The string as printf would leave it, with wide sample values."""
    text = re.sub(r"%0?(\d*)d", lambda m: "8" * int(m[1] or 2), text)
    return re.sub(r"%l?s", "ＷＷＷＷＷＷＷ", text)


def code_jobs(code):
    for sec, addr, enc, _, refs in extract.code_strings(list(codestr.sections(dump()))):
        rsec, site = refs[0].split(":")
        site = int(site, 16)
        if rsec == "arm9" and ITEM_TABLE <= site < ITEM_TABLE + ITEM_SIZE * ITEMS:
            continue  # shown as item:
        now = code.word(rsec, site)
        yield sec, {"ids": [f"{sec}:{addr:08X}"], "addrs": [now], "units": units(sample(code.text(sec, now, enc)))}


def chunks(jobs, per):
    for i in range(0, len(jobs), per):
        yield jobs[i:i + per]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default="", help="regex: only the ids it matches")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--per", type=int, default=900, help="messages per emulator run (items: a quarter of it)")
    ap.add_argument("--list", action="store_true", help="write strings.tsv, print the counts and stop")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rom = ndspy.rom.NintendoDSRom(Path(a.rom).read_bytes())
    code = Code(rom)
    pick = lambda jobs: [j for j in jobs if any(re.search(a.ids, i) for i in j["ids"])]  # noqa: E731

    runs, table, part, size = [], [], [], 0  # runs: (name, scene, mode, extra globals, LIST)
    for stem, ops in script_jobs(rom):
        for piece in chunks(pick(ops), a.per):
            if part and size + len(piece) > a.per:
                runs.append((f"script{len(runs):02d}", "ev_opening", "scripts", {}, part))
                part, size = [], 0
            part.append((stem, piece))
            size += len(piece)
    if part:
        runs.append((f"script{len(runs):02d}", "ev_opening", "scripts", {}, part))
    rec = {"ITEM_REC": ITEM_TABLE + ITEM_SIZE * SHOP_ITEM}
    for n, piece in enumerate(chunks(pick(item_jobs(code)), a.per // 4)):
        runs.append((f"item{n:02d}", "shop_sell_list", "items", rec, piece))
    by_sec = {}
    for sec, job in code_jobs(code):
        by_sec.setdefault(sec, []).append(job)
    for sec, jobs in by_sec.items():
        if jobs := pick(jobs):
            scene, window = BOXES[sec]
            runs.append((f"code_{sec}", scene, "code", {"WINDOW": window}, jobs))

    want = {}
    for name, _, mode, _, jobs in runs:
        flat = [j for _, ops in jobs for j in ops] if mode == "scripts" else jobs
        want[name] = [i for j in flat for i in j["ids"]]
        table += [f"{i}\t{x:X}" for j in flat for i, x in zip(j["ids"], j["addrs"])]
    (out / "strings.tsv").write_text("\n".join(table) + "\n", encoding="utf-8")
    print(f"{len(table)} strings in {len(runs)} runs")
    if a.list:
        return 0

    def entry(j):
        return {**j, "addrs": [f"{x:X}" for x in j["addrs"]]}

    def run(r):
        name, scene, mode, extra, jobs = r
        d = out / name
        d.mkdir(exist_ok=True)
        if mode == "scripts":
            rows = [f"{{name={lua(s)},{','.join(lua(entry(j)) for j in ops)}}}" for s, ops in jobs]
        else:
            rows = [lua(entry(j)) for j in jobs]
        glob = "".join(f"{k}={v}\n" for k, v in {**extra, "SCENE": f'"{scene}"', "MODE": f'"{mode}"'}.items())
        (d / "list.lua").write_text(glob + "LIST={\n" + ",\n".join(rows) + "}\n", encoding="utf-8")
        (d / "log.txt").unlink(missing_ok=True)  # an old log would count as shown
        rc, text = emu_run(a.rom, str(d), "--script", str(d / "list.lua"), "--script", str(ROOT / "tools/debug/warp.lua"),
                           "--script", str(ROOT / "tools/debug/strview.lua"), "--frames", "200000", "--timeout", "1200")
        (d / "emu.txt").write_text(text, encoding="utf-8")
        log = (d / "log.txt").read_text(encoding="utf-8", errors="replace") if (d / "log.txt").exists() else ""
        got = set(re.findall(r"^TEXT \S+ (\S+)", log, re.M))
        miss = [i for i in want[name] if i not in got]
        print(f"{name}: {len(want[name]) - len(miss)}/{len(want[name])} shown, emu exit {rc}", flush=True)
        if rc:
            print("  " + " | ".join(text.strip().splitlines()[-2:]), flush=True)
        return miss

    with ThreadPoolExecutor(a.jobs) as ex:
        miss = [i for m in ex.map(run, runs) for i in m]
    print(f"{len(table) - len(miss)}/{len(table)} strings shown -> {out}")
    for i in miss[:20]:
        print("MISS", i)
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
