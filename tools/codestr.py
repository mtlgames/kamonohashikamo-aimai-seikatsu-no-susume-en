"""Recon: every Japanese string in ARM9 + overlays with the words that point at it.

Writes work/codestr.tsv: section, ram, enc, slot bytes, pointer sites, text. A string without a pointer is listed with
'-' (part of a fixed-stride array, or a false hit). Strings with wide characters but no kana are only printed: most are
code; the real ones are listed in tools/extract.py.
"""
import collections
import re
import struct
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent.parent
KANA_KANJI = re.compile("[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff5e\u3000-\u3002\u300c-\u300f\u2026\u00d7]")
# the JIS <-> Unicode conversion tables, not text (ram range in arm9)
NOT_TEXT = (0x0206F000, 0x0207A800)


def sections(rom):
    """(name, RAM address, bytes) of ARM9 (whole, autoload blocks included) and every overlay, decompressed."""
    yield "arm9", 0x02000000, rom.loadArm9().save(compress=False)
    for i, ov in rom.loadArm9Overlays().items():
        yield f"ov{i:03d}", ov.ramAddress, bytes(ov.data)


def sjis_strings(d):
    """(offset, slot length, text) for each NUL-terminated cp932 run that starts after a NUL."""
    i = 0
    while i < len(d):
        if d[i] == 0:
            i += 1
            continue
        j = d.find(b"\0", i)
        if j < 0:
            return
        k = j
        while k < len(d) and d[k] == 0:
            k += 1
        # code before the first string can run into it, so also try every aligned start inside the run
        for s in range(i, j - 1):
            if s != i and s % 4:
                continue
            try:
                t = d[s:j].decode("cp932")
            except UnicodeDecodeError:
                continue
            if KANA_KANJI.search(t) and all(c.isprintable() or c in "\n\r\t\x1b\u3000" for c in t) \
                    and not re.search("[\uff61-\uff9f\ue000-\uf8ff]", t):
                yield s, k - s, t
                break
        i = j + 1


def utf16_strings(d):
    i = 0
    n = len(d) // 2 * 2
    while i < n:
        j = i
        while j < n and d[j:j + 2] != b"\0\0":
            j += 2
        t = d[i:j].decode("utf-16le", "replace")
        m = re.search(r"[\u3000-\u30ff\uff01-\uff5e\u2026\n0-9A-Za-z$%:/!?. ]+$", t)  # no kanji: the game's has none
        if m and len(re.findall("[\u3040-\u30ff]", m.group())) >= 2 or (m and m.start() == 0 and len(m.group()) >= 2 and re.search("[\u3040-\u30ff]", m.group())):
            k = j
            while k < n and d[k:k + 2] == b"\0\0":
                k += 2
            s = i + m.start() * 2
            yield s, k - s, m.group()
        i = j + 2


def scan(secs):
    """(section, address, encoding, slot bytes, pointer sites, text, has enough kana to be text) per string found."""
    refs = collections.defaultdict(list)
    for name, ram, d in secs:
        for o, w in enumerate(struct.unpack_from(f"<{len(d) // 4}I", d)):
            if 0x02000000 <= w < 0x02170000:
                refs[w].append((name, ram + o * 4))
    for name, ram, d in secs:
        for enc, it in (("sjis", sjis_strings(d)), ("utf16", utf16_strings(d))):
            for o, slot, t in it:
                a = ram + o
                if name == "arm9" and NOT_TEXT[0] <= a < NOT_TEXT[1]:
                    continue
                if enc == "utf16" and not refs[a] and refs[a + 2]:
                    a, slot, t = a + 2, slot - 2, t[1:]  # the unit before it is the tail of a Shift-JIS string
                r = [f"{n}:{x:08X}" for n, x in refs[a] if n in (name, "arm9")]
                yield name, a, enc, slot, r, t, len(re.findall("[\u3040-\u30ff]", t)) >= (1 if r else 3)


def main():
    rows = ["section\tram\tenc\tslot\trefs\ttext"]
    stat = collections.Counter()
    rom = ndspy.rom.NintendoDSRom(next((ROOT / "rom").glob("*.nds")).read_bytes())
    for name, a, enc, slot, r, t, kana in scan(list(sections(rom))):
        if kana:
            stat[name, enc, "ptr" if r else "none"] += 1
            rows.append(f"{name}\t{a:08X}\t{enc}\t{slot}\t{','.join(r) or '-'}\t{t!r}")
        elif r:  # pointed at but no kana: code that looks like kanji, printed so a real one is seen
            print("no kana, skipped:", name, f"{a:08X}", repr(t), r[:2])
    (ROOT / "work" / "codestr.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    for k, v in sorted(stat.items()):
        print(*k, v)


if __name__ == "__main__":
    main()
