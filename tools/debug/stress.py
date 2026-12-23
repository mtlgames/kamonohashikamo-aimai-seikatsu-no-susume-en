"""Stress cases: the menus with the biggest numbers and widest names, and with nothing at all.

    python -X utf8 tools/debug/stress.py ROM --out work/qa/stress [--jobs 4] [--only REGEX]

ram_full   menu scenes of warp.lua: every item owned as often as the game allows, 99,999,999 points, the player's name seven
           wide W, and every item carrying the widest name of its box and the widest description
ram_poor   the same scenes with 1 of each item, no points, a one-letter name
sav_full   three saves (work/saves/stress_full.dsv, written by save.py from base.dsv) through the title's menus and dialogs
sav_poor   one save with nothing in it (stress_poor.dsv) and two empty slots
Shots: OUT/<case>/<scene or step>.png. Exit 1 when one is missing.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[1:1] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import insert  # noqa: E402
import strview  # noqa: E402
from skill import SCRIPTS  # noqa: E402

SAVES = ROOT / "work/saves"
MENUS = r"^(room|dressup|furniture|plant|field|memo|shop|cook|move|system|game_menu|game_\w+_end$)"
PLAIN = {"shop_nothing_new", "shop_soldout"}  # their stock is the point

# Runs in warp.lua's EXTRA hook: after each scene's own setup, before the scene reads anything.
LUA = """
local r8, r32 = memory.readbyte, memory.readdword
local w8, w16, w32 = memory.writebyte, memory.writeword, memory.writedword
local TABLE, ITEMS, POINTS, NAME = 0x02087660, 0x02148164, 0x02141670, 0x0207C674
local FULL, NAMES, DESC = %s, {%s}, %s
function EXTRA(scenes)
  for _, sc in pairs(scenes) do
    local setup = sc.setup
    sc.setup = function()
      if setup then setup() end
      for i = 1, 510 do
        local rec = TABLE + 24 * i
        if r8(ITEMS + i) > 0 then w8(ITEMS + i, FULL and r8(rec + 20) or 1) end
        if FULL then
          w32(rec + 8, NAMES[i]); w32(rec + 16, DESC)
        end
      end
      w32(POINTS, FULL and 99999999 or 0)
      for k = 0, 7 do w16(NAME + 2 * k, FULL and k < 7 and 0xFF37 or k == 0 and 0xFF49 or 0) end
    end
  end
end
"""

# the title's screens, one route each; LIST ends at the list of saves (slots at y 58, 100, 142)
LIST = "600 -;6 t128,60;120 -;6 t128,60;150 -"
FILE = LIST + ";6 t128,58;150 -"
SAV_STEPS = {
    "files": LIST,
    "file1": FILE,
    "file2": LIST + ";6 t128,100;150 -",
    "file3": LIST + ";6 t128,142;150 -",
    "menu": FILE + ";6 t56,140;250 -",
    "copy": FILE + ";6 t105,140;200 -",
    "copy_ask": FILE + ";6 t105,140;200 -;6 t128,100;200 -",
    "copy_run": FILE + ";6 t105,140;200 -;6 t128,100;200 -;6 t85,146;60 -",
    "copy_done": FILE + ";6 t105,140;200 -;6 t128,100;200 -;6 t85,146;500 -",
    "delete": FILE + ";6 t156,140;200 -",
    "delete_run": FILE + ";6 t156,140;200 -;6 t85,146;60 -",
    "delete_done": FILE + ";6 t156,140;200 -;6 t85,146;500 -",
    "room": FILE + ";6 t56,140;250 -;6 t32,130;600 -",
    "room_menu": FILE + ";6 t56,140;250 -;6 t32,130;600 -;6 t236,16;200 -",
    "games": FILE + ";6 t56,140;250 -;6 t90,130;400 -",
    "memo": FILE + ";6 t56,140;250 -;6 t147,130;400 -",
    "password": FILE + ";6 t56,140;250 -;6 t206,130;400 -",
}


def ram_lua(rom, full):
    code, font = strview.Code(rom), insert.Metrics(rom.getFileByName("kamo.NFTR"))
    box = {e["id"]: e["box"] for e in insert.entries()}
    widest, desc = {}, (0, 0)
    names = {}
    for i in range(1, strview.ITEMS):
        rec = strview.ITEM_TABLE + strview.ITEM_SIZE * i
        name, text = code.word("arm9", rec + 8), code.word("arm9", rec + 16)
        kind = names[i] = box.get(f"item:{i:04d}.name", "item_name")
        widest[kind] = max(widest.get(kind, (0, 0)), (font.line(code.text("arm9", name, "sjis")), name))
        desc = max(desc, (max(map(font.line, code.text("arm9", text, "sjis").split("\n"))), text))
    table = ",".join(f"0x{widest[k][1]:X}" for k in names.values())
    return LUA % (str(full).lower(), table, f"0x{desc[1]:X}")


def make_saves():
    def save(*args):
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/save.py"), *map(str, args)], check=True,
                       capture_output=True)
    base, full, poor = SAVES / "base.dsv", SAVES / "stress_full.dsv", SAVES / "stress_poor.dsv"
    big = ("--name", "Ｗ" * 7, "--points", "99999999", "--items", "99")
    save(base, full, *big, "--var", "29=1")  # variable 29: the "Game Cleared" label
    save(full, full, "--slot", "1", "--var", "29=1")
    save(full, full, "--slot", "2", "--var", "29=0")
    save(base, poor, "--name", "ｉ", "--points", "0", "--items", "0")
    return {"sav_full": full, "sav_poor": poor}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="", help="regex on <case>/<scene>")
    a = ap.parse_args()
    out = Path(a.out)
    rom = ndspy.rom.NintendoDSRom(Path(a.rom).read_bytes())
    scenes = [s for s in (ln.split("\t")[0] for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines())
              if re.search(MENUS, s) and s not in PLAIN]
    jobs, want = [], []
    for case, full in (("ram_full", True), ("ram_poor", False)):
        pick = [s for s in scenes if re.search(a.only, f"{case}/{s}")]
        if not pick:
            continue
        (out / case).mkdir(parents=True, exist_ok=True)
        lua = out / case / "stress.lua"
        lua.write_text(ram_lua(rom, full), encoding="utf-8")
        jobs.append(["tools/debug/tour.py", a.rom, "--out", str(out / case), "--only", f"^({'|'.join(pick)})$",
                     "--script", str(lua), "--jobs", str(max(1, a.jobs // 2))])
        want += [out / case / f"{s}.png" for s in pick]
    for case, sav in make_saves().items():
        for step, route in SAV_STEPS.items():
            if re.search(a.only, f"{case}/{step}"):
                d = out / case / "_run" / step
                d.mkdir(parents=True, exist_ok=True)
                jobs.append([f"{SCRIPTS}/emu.py", a.rom, "--out", str(d), "--sav", str(sav), "--route-str", route])
                want.append(out / case / f"{step}.png")
    for p in want:
        p.unlink(missing_ok=True)

    def run(cmd):
        return subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")

    with ThreadPoolExecutor(a.jobs) as ex:
        for cmd, r in zip(jobs, ex.map(run, jobs)):
            if r.returncode:
                print("FAILED", cmd[0], cmd[3], (r.stdout + r.stderr).strip()[-300:])
    for p in want:
        final = p.parent / "_run" / p.stem / "final.png"
        if final.exists() and p.parent.name.startswith("sav"):
            final.replace(p)
    lost = [str(p) for p in want if not p.exists()]
    print(f"{len(want) - len(lost)} of {len(want)} stress shots -> {out}")
    print("\n".join(lost))
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
