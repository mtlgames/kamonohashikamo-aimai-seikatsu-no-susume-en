"""GAVA script files (fs/script/*.GAVA): parse, disassemble, check the format over every file.

    python -X utf8 tools/gava.py check            parse all files; exit 1 on any word that breaks the format
    python -X utf8 tools/gava.py ops              per opcode: length, count, which arguments can be string offsets
    python -X utf8 tools/gava.py dis NAME         disassemble one file (GAVA_af_end or af_end)

Format: docs/re/script.md. All fields little-endian. String and jump offsets count u16 units.
"""
import collections
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FS = ROOT / "work" / "unpacked" / "fs"


class Gava:
    def __init__(self, data):
        magic, self.labels_at, self.code_at, self.text_at = struct.unpack_from("<4s3I", data)
        if magic != b"GAVA" or self.labels_at != 0x10:
            raise ValueError("not a GAVA file")
        if not self.labels_at <= self.code_at <= self.text_at <= len(data) or len(data) % 2:
            raise ValueError("section offsets out of order")
        self.labels = [struct.unpack_from("<HH", data, o) for o in range(self.labels_at, self.code_at, 4)]
        self.words = struct.unpack_from(f"<{(self.text_at - self.code_at) // 2}H", data, self.code_at)
        units = struct.unpack_from(f"<{(len(data) - self.text_at) // 2}H", data, self.text_at)
        self.strings = {}
        start = 0
        for i, u in enumerate(units):
            if u == 0:
                self.strings[start] = struct.pack(f"<{i - start}H", *units[start:i]).decode("utf-16le")
                start = i + 1
        self.tail = units[start:]

    def ops(self):
        """(word offset, opcode, args). The opcode word is length << 8 | op; the length counts itself."""
        i = 0
        while i < len(self.words):
            n = self.words[i] >> 8
            if n == 0 or i + n > len(self.words):
                raise ValueError(f"bad instruction length {n} at word {i:#x}")
            yield i, self.words[i] & 0xFF, self.words[i + 1:i + n]
            i += n

    def string_args(self):
        """Word indexes of every operand that is a string offset (docs/re/script.md, Code)."""
        for i, op, a in self.ops():
            if op in (0x02, 0x30, 0x32):
                yield i + 1
            elif op in (0x57, 0x58):  # a number, then pairs {string, jump} to the end of the instruction
                yield from range(i + 2, i + 1 + len(a), 2)

    def save(self):
        """File bytes, with the text section laid out again from self.strings (keys stay the original offsets)."""
        moved, text, at = {}, [], 0
        for old, s in self.strings.items():
            moved[old] = at
            text.append(s.encode("utf-16le") + b"\0\0")
            at += len(text[-1]) // 2
        if max(moved.values(), default=0) > 0xFFFF:
            raise ValueError(f"text section too long for 16-bit string offsets: {at:#x} units")
        words = list(self.words)
        for k in self.string_args():
            words[k] = moved[words[k]]
        labels = [x for s, c in self.labels for x in (moved[s], c)]
        return (struct.pack("<4s3I", b"GAVA", self.labels_at, self.code_at, self.text_at)
                + struct.pack(f"<{len(labels)}H", *labels) + struct.pack(f"<{len(words)}H", *words)
                + b"".join(text) + struct.pack(f"<{len(self.tail)}H", *self.tail))


def files():
    return sorted((FS / "script").glob("*.GAVA"))


def check():
    bad = 0
    n_ops = n_str = 0
    for f in files():
        try:
            g = Gava(f.read_bytes())
            starts = {i for i, _, _ in g.ops()}
            n_ops += len(starts)
            n_str += len(g.strings)
            errs = [f"label {g.strings.get(s, s)!r} -> {c:#x} not on an instruction" for s, c in g.labels
                    if c not in starts and c != len(g.words)]
            errs += [f"label name offset {s:#x} is not a string start" for s, _ in g.labels if s not in g.strings]
            if g.tail:
                errs.append(f"text section does not end in NUL: {g.tail}")
        except ValueError as e:
            errs = [str(e)]
        for e in errs:
            print(f"{f.name}: {e}")
        bad += len(errs)
    print(f"{len(files())} files, {n_ops} instructions, {n_str} strings, {bad} errors")
    return bad


def opstats():
    count = collections.Counter()
    lens = collections.defaultdict(set)
    hit = collections.Counter()
    jump = collections.Counter()
    sample = collections.defaultdict(list)
    used = collections.defaultdict(set)
    for f in files():
        g = Gava(f.read_bytes())
        names = {s for s, _ in g.labels}
        starts = {i for i, _, _ in g.ops()}
        for i, op, a in g.ops():
            count[op] += 1
            lens[op].add(len(a))
            for k, v in enumerate(a):
                if v in g.strings:
                    hit[op, k] += 1
                    if v not in names and len(sample[op, k]) < 3:
                        sample[op, k].append(g.strings[v])
                if v in starts:
                    jump[op, k] += 1
    for op in sorted(count):
        line = f"{op:02X} args={sorted(lens[op])} n={count[op]}"
        for k in range(max(lens[op], default=0)):
            if hit[op, k] == count[op]:
                line += f" | a{k}=string {sample[op, k]}"
            elif jump[op, k] == count[op]:
                line += f" | a{k}=jump?"
            else:
                line += f" | a{k} str {hit[op, k]} jmp {jump[op, k]}"
        print(line)


def dis(name):
    f = FS / "script" / (name if name.endswith(".GAVA") else f"GAVA_{name.removeprefix('GAVA_')}.GAVA")
    g = Gava(f.read_bytes())
    at = collections.defaultdict(list)
    for s, c in g.labels:
        at[c].append(g.strings[s])
    for i, op, a in g.ops():
        for lab in at[i]:
            print(f"{lab}:")
        print(f"  {i:04X} {op:02X}", " ".join(f"{x:04X}" for x in a),
              *(repr(g.strings[x]) for x in a if len(a) == 1 and x in g.strings and x))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        sys.exit(1 if check() else 0)
    elif cmd == "ops":
        opstats()
    elif cmd == "dis":
        dis(sys.argv[2])
    else:
        sys.exit(__doc__)
