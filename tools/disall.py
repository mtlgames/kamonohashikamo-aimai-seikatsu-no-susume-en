"""Disassemble ARM9 and every overlay (ARM mode) to work/dis/<section>.s, literals resolved, callers in work/dis/calls.tsv.

Linear sweep: data inside code shows up as odd instructions. Run tools/unpack.py first.
"""
import collections
import re
import struct
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent
U = ROOT / "work" / "unpacked"
OUT = ROOT / "work" / "dis"


def main():
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    OUT.mkdir(parents=True, exist_ok=True)
    calls = collections.defaultdict(list)
    for line in (U / "map.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        name, ram = line.split("\t")[:2]
        ram = int(ram, 16)
        if name == "arm9" and ram != 0x02000000:
            continue
        d = (U / f"{name}.bin").read_bytes()
        end = 0x69000 if name == "arm9" else len(d)  # data after it (docs/re/README.md)
        out = []
        for o in range(0, min(end, len(d)) // 4 * 4, 4):
            a = ram + o
            w = struct.unpack_from("<I", d, o)[0]
            ins = next(md.disasm(d[o:o + 4], a, 1), None)
            t = f"{ins.mnemonic} {ins.op_str}" if ins else "?"
            if ins:
                m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", t)
                if m:
                    p = o + 8 + int(m[1], 0)
                    if 0 <= p <= len(d) - 4:
                        v = struct.unpack_from("<I", d, p)[0]
                        t += f"  ; ={v:08X}"
                        if ram <= v < ram + len(d):
                            s = d[v - ram:v - ram + 40].split(b"\0")[0]
                            if len(s) > 3 and s.isascii() and s.decode().isprintable():
                                t += f" '{s.decode()}'"
                if ins.mnemonic.startswith("bl") and ins.op_str.startswith("#"):
                    calls[int(ins.op_str[1:], 0)].append(f"{name}:{a:08X}")
            out.append(f"{a:08X} {w:08X} {t}")
        (OUT / f"{name}.s").write_text("\n".join(out) + "\n", encoding="utf-8")
    rows = [f"{t:08X}\t{len(c)}\t{','.join(c)}" for t, c in sorted(calls.items())]
    (OUT / "calls.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
