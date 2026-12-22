"""Unpack the original ROM to work/unpacked/: files by path, arm9.bin, arm7.bin, overlays (decompressed)."""
import sys
from pathlib import Path

import ndspy.rom
import ndspy.code

ROOT = Path(__file__).resolve().parent.parent
ROM = next((ROOT / "rom").glob("*.nds"))
OUT = ROOT / "work" / "unpacked"


def main():
    rom = ndspy.rom.NintendoDSRom(ROM.read_bytes())
    OUT.mkdir(parents=True, exist_ok=True)
    arm9 = rom.loadArm9()
    (OUT / "arm9.bin").write_bytes(arm9.save(compress=False))
    (OUT / "arm7.bin").write_bytes(rom.arm7)
    rows = ["name\tram\tsize\tbss"]
    for s in arm9.sections:
        rows.append(f"arm9\t{s.ramAddress:08X}\t{len(s.data):X}\t{s.bssSize:X}")
    for i, ov in rom.loadArm9Overlays().items():
        (OUT / f"ov{i:03d}.bin").write_bytes(ov.data)
        rows.append(f"ov{i:03d}\t{ov.ramAddress:08X}\t{len(ov.data):X}\t{ov.bssSize:X}\t"
                    f"file{ov.fileID}\tcompressed={ov.compressed}")
    (OUT / "map.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    index = ["id\tpath\tsize\thead"]
    for fid, data in enumerate(rom.files):
        path = rom.filenames.filenameOf(fid)
        if path is None:
            continue  # overlays: written above
        dst = OUT / "fs" / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        index.append(f"{fid}\t{path}\t{len(data)}\t{data[:8].hex()}")
    (OUT / "files.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"{len(index) - 1} files, {len(rows) - 1} code sections -> {OUT}")


if __name__ == "__main__":
    sys.exit(main())
