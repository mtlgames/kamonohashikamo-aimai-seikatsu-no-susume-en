"""Pick the OK table of warp.lua: RAM bytes that tell a scene from the other scenes of the same overlay.

    python tools/debug/okfields.py TOURDIR.. [--skip ADDR,..]    reads the <scene>.a.ram, .b.ram, log.txt of TOUR runs
Only bytes equal in all dumps of a scene count: give two or more tours of every scene, or random values get picked.
Prints one Lua row per scene, with as few bytes as set it apart from all its siblings; an address below 0x02000000 is an
offset into the scene object.
Bytes that change from run to run show up as SCENE_FAIL in scene_states.py: name them in --skip and pick again.
"""
import argparse
import collections
import re
import sys
from pathlib import Path

import numpy as np

OBJ, BASE = 0x800, 0x0208C620  # as in warp.lua's dump()
# text buffer and windows (they change with the translation), pads, stylus, sound, RTC, the scene manager
SKIP = [(0x02093900, 0x0209C900), (0x02141690, 0x02141730), (0x02148034, 0x0214803C),
        (0x02148040, 0x0214804C)]  # 0214803C in between is the shop picked in the move menu

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("dirs", nargs="+")
ap.add_argument("--skip", default="", help="hex addresses to leave out")
a = ap.parse_args()
listed = {ln.split("\t")[0] for ln in Path(__file__).with_name("scenes.tsv").read_text(encoding="utf-8").splitlines()}
ram, groups = collections.defaultdict(list), collections.defaultdict(list)
for d in map(Path, a.dirs):
    log = (d / "log.txt").read_text(encoding="utf-8", errors="replace")
    for name, sid in re.findall(r"^TOUR_OK (\w+) scene (\w+)", log, re.M):
        two = [d / f"{name}.{x}.ram" for x in "ab"]
        if name in listed and all(p.exists() for p in two):
            if name not in ram:
                groups[int(sid, 16)].append(name)
            ram[name] += [np.frombuffer(p.read_bytes(), np.uint8) for p in two]
skip = SKIP + [(int(x, 16), int(x, 16) + 1) for x in a.skip.split(",") if x]
alone = []
for sid, names in sorted(groups.items()):
    names.sort()
    if len(names) < 2:
        continue
    addr = np.arange(len(ram[names[0]][0]))
    addr[OBJ:] += BASE - OBJ
    usable = np.ones(len(addr), bool)
    for m in names:
        for x in ram[m]:
            usable &= x <= 0x80  # not pointers
    for lo, hi in skip:
        usable &= ~((addr >= lo) & (addr < hi))
    for k, n in enumerate(names):
        mine = ram[n][0]
        steady = usable & np.all([x == mine for x in ram[n]], axis=0)
        # other scene, byte: differs from mine in every dump of the other scene
        far = np.stack([steady & np.all([x != mine for x in ram[m]], axis=0) for m in names])
        left, picked = [i for i in range(len(names)) if i != k], []
        while left:
            apart = far[left]
            best = int(apart.sum(0).argmax())
            if not apart[:, best].any():
                break
            picked.append(f"{{ 0x{addr[best]:X}, {mine[best]} }}")
            left = [i for i, x in zip(left, apart[:, best]) if not x]
        print(f"  {n} = {{ {', '.join(picked)} }}," if picked else f"  -- {n}: nothing")
        alone += [f"{n} looks like {names[i]}" for i in left]
if alone:
    sys.exit("\n".join(alone))
