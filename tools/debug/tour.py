"""Shoot every scene of tools/debug/scenes.tsv on one ROM: a few emulator runs, each going through its scenes from the title.

    python -X utf8 tools/debug/tour.py ROM --out DIR [--only REGEX] [--jobs 4]

Writes DIR/<scene>.png (both screens). Much faster than scene_states.py's cold boot per scene, and as fresh: each run
boots cold and keeps one state of its own, taken at the title. Prints the scenes whose proof bytes differ (warp.lua's OK:
recorded on the original, so look at the picture). Exit 1 when a scene has no new shot.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402
from scene_states import read_scenes  # noqa: E402


def groups(rows, n):
    """rows (name, frames) in n groups of about the same length"""
    out = [[0, []] for _ in range(max(1, min(n, len(rows))))]
    for name, frames in sorted(rows, key=lambda r: -r[1]):
        g = min(out, key=lambda x: x[0])
        g[0] += frames
        g[1].append(name)
    return out


def write_list(rom, out):
    code = run_cmd([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", rom, "--out", str(out), "--frames", "10", "--script",
                    str(ROOT / "tools/debug/warp.lua"), "--var", "LIST_SCENES=true"], out / "list.txt", 7200)
    rows = re.findall(r"^SCENE (\w+) (0x\w+) (\d+)", (out / "log.txt").read_text(encoding="utf-8"), re.M)
    if code or not rows:
        sys.exit(f"no scene list: see {out / 'list.txt'}")
    path = ROOT / "tools/debug/scenes.tsv"
    head = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.startswith("#")]
    rows.sort(key=lambda r: (r[1], r[0]))
    path.write_text("\n".join(head + [f"{n}\t0x02093944={i}\t{f}" for n, i, f in rows]) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} scenes -> {path}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="", help="regex: scenes whose name it matches")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--list", action="store_true", help="only write scenes.tsv from warp.lua's scenes")
    ap.add_argument("--script", action="append", default=[], help="Lua to load before warp.lua (its EXTRA hook)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.list:
        return write_list(a.rom, out)
    rows = [(r[0], int(r[-1])) for r in read_scenes(ROOT / "tools/debug/scenes.tsv") if re.search(a.only, r[0])]
    if not rows:
        sys.exit("no scene matches")
    for name, _ in rows:
        (out / f"{name}.png").unlink(missing_ok=True)
    work = {f"g{i}": g for i, g in enumerate(groups(rows, a.jobs))}

    def run(key):
        frames, names = work[key]
        d = out / "_run" / key
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        tour = "{" + ",".join(f"'{n}'" for n in names) + "}"
        limit = frames + 2000
        return run_cmd([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", a.rom, "--out", str(d), "--frames", str(limit),
                        *(x for s in a.script for x in ("--script", s)),
                        "--script", str(ROOT / "tools/debug/warp.lua"), "--var", f"TOUR={tour}", "--var", "NODUMP=true",
                        "--timeout", str(300 + limit // 20)], out / "_run" / f"{key}.txt", 7200)

    codes = run_pool(list(work), run, workers=a.jobs)
    print("exit codes:", codes)
    odd, lost = [], []
    for key, (_, names) in work.items():
        log = out / "_run" / key / "log.txt"
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        for n in names:
            shot = out / "_run" / key / f"{n}.png"
            if shot.exists():
                shot.replace(out / f"{n}.png")
            else:
                lost.append(n)
            if f"TOUR_MISS {n} " in text:
                odd.append(n)
    print(f"{len(rows) - len(lost)} of {len(rows)} scenes shot -> {out}")
    print("proof bytes differ:", " ".join(sorted(odd)) or "none")
    if lost:
        print("NO SHOT:", " ".join(sorted(lost)))
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
