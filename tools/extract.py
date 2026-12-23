"""Extract every text of the dump to script/, and prove that nothing is left out.

    python -X utf8 tools/extract.py           write script/ (keeps the English and any other field already there)
    python -X utf8 tools/extract.py check     script/ still holds the dump's Japanese, the text encodes back to the same
                                              bytes, and no Japanese outside it is unexplained; exit 1 otherwise

script/gava/<stem>.json  one GAVA file, in code order    id GAVA_opening:021B  file and string offset (u16 units)
script/items.json        item names and descriptions     id item:0178.name     record number in the item table
script/system.json       other ARM9/overlay strings, banner   id ov006:02150DA0  section and address in the dump
Entry: id, speaker (who talks; "choice" = an option the player picks), label (scene inside the file), box (text group),
jp, en. Line breaks are [n], other control characters [XX] hex; $NNN and @cN stay as the game writes them.
"""
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom

import codestr
import tex
from gava import Gava

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "script"
ITEM_TABLE, ITEM_SIZE, ITEMS = 0x02087660, 24, 511
SPEAKERS = {0: "Kamo", 1: "Dasu", 2: "Kana", 3: "Na", 4: "No", 5: "narrator"}  # first operand of opcode 49
CODECS = {"sjis": "cp932", "utf16": "utf-16le"}

# strings without kana that reach the screen, picked by hand from what codestr.py prints (the rest of that is code)
NO_KANA = {("ov000", a) for a in range(0x02150C80, 0x02150D29, 0x1C)} | {
    ("arm9", 0x0208AC3C), ("arm9", 0x0208AC40), ("arm9", 0x0208AC44), ("arm9", 0x0208B25C), ("ov002", 0x02150420),
    ("ov005", 0x0214A06C), ("ov006", 0x02150F08), ("ov006", 0x02150F5C), ("ov008", 0x021509D4), ("ov009", 0x0214DDCC),
    ("ov009", 0x0214DDD4), ("ov013", 0x02153498), ("ov024", 0x0214E85C)}
# Japanese in the dump that is not text to translate: section or file -> (first, end), addresses or file offsets
NOT_TEXT = {
    "arm9": [codestr.NOT_TEXT,           # JIS <-> Unicode tables
             (0x02068278, 0x02068C00),   # keyboard layouts and dakuten cycles
             (0x020692E4, 0x02069468),   # keyboard conversion lists
             (0x0206C580, 0x0206C640)],  # a table of rising numbers
    "ov005": [(0x02149D2C, 0x02149E6C)],  # the passwords
}
# text group (the box a string is drawn in, docs/boxes.tsv) of the strings of a section, and the exceptions by address
GROUPS = {"arm9": "unused", "ov000": "balloon", "ov001": "memo_dialog", "ov002": "dialog", "ov003": "dialog", "ov004": "dialog",
          "ov005": "count", "ov006": "balloon", "ov008": "price", "ov009": "price", "ov013": "count", "ov014": "dressup",
          "ov021": "balloon", "ov023": "crop_name", "ov024": "balloon"}
GROUP_OF = {
    ("arm9", 0x0208ABAC): "dialog", ("arm9", 0x0207CF6C): "comm_lost",
    ("ov001", 0x0215BEB0): "memo_title", ("ov001", 0x0215C5D4): "memo_title", ("ov001", 0x0215C2F0): "memo_label",
    ("ov002", 0x02150404): "save_slot", ("ov002", 0x02150410): "save_slot", ("ov002", 0x02150420): "save_slot",
    ("ov005", 0x0214A084): "password_error", ("ov006", 0x02150F08): "count", ("ov006", 0x02150F5C): "count",
    ("ov009", 0x0214DDCC): "count", ("ov023", 0x0214E198): "balloon", ("ov023", 0x0214E1B8): "balloon",
    ("ov024", 0x0214E85C): "count", ("ov024", 0x0214E864): "cut_question",
    **{("ov000", a): "count" for a in range(0x02150C80, 0x02150D29, 0x1C)}}
SNACKS = range(427, 480)  # items of the room's snack list (table at 0x0207D8E0), a narrower row than any other list
SKIPPED = re.compile(r"param\.bin|kamo_text\.txt|kamo_viewer\.txt"  # unused: docs/re/strings.md, text-engine.md
                     r"|.*\.NFTR|sound_data\.sdat")  # character maps; audio
G3D = {b"BMD0", b"BTX0", b"BCA0", b"BTA0", b"BTP0", b"BMA0"}  # models, textures, animations: docs/re/graphics.md


def encode(text, enc):
    text = re.sub(r"\[([0-9A-F]{2})\]", lambda m: chr(int(m[1], 16)), text.replace("[n]", "\n"))
    if re.search(r"[\[\]\0]", text):
        raise ValueError(f"unknown code in {text!r}")
    return text.encode(CODECS[enc])


def decode(data, enc):
    text = re.sub(r"[\x01-\x1f]", lambda m: "[n]" if m[0] == "\n" else f"[{ord(m[0]):02X}]", data.decode(CODECS[enc]))
    if encode(text, enc) != data:
        raise ValueError(f"does not encode back: {data.hex()}")
    return text


def entry(key, box, jp, speaker="", label=""):
    e = {"id": key, "speaker": speaker, "label": label, "box": box, "jp": jp, "en": ""}
    return {k: v for k, v in e.items() if v or k in ("jp", "en")}


def script_entries(stem, data):
    """One entry per text string, where the code first uses it. Raises on a string that is neither text nor a name."""
    g = Gava(data)
    names = {s for s, _ in g.labels} | {a[0] for _, op, a in g.ops() if op == 2}
    label_at = {}
    for s, at in g.labels:
        label_at.setdefault(at, g.strings[s])
    out, speaker, label = {}, "", ""
    for i, op, args in g.ops():
        label = label_at.get(i, label)
        if op == 0x49:
            speaker = SPEAKERS.get(args[0], "")
        elif op in (0x30, 0x32, 0x57, 0x58):
            choice = op >= 0x57
            who = "choice" if choice else speaker
            for off in args[1::2] if choice else args:
                if off in out:  # the same string in another scene
                    if who and who not in out[off].get("speaker", "").split("/"):
                        out[off]["speaker"] = "/".join(filter(None, (out[off].get("speaker"), who)))
                    continue
                box = "choice" if choice else "credits" if stem == "GAVA_staff" else "message"
                out[off] = entry(f"{stem}:{off:04X}", box, decode(g.strings[off].encode("utf-16le"), "utf16"), who, label)
    lost = [s for off, s in g.strings.items() if off not in out and off not in names]
    if lost or names & out.keys():
        raise ValueError(f"{stem}: strings nobody uses {lost}, or used as name and text {names & out.keys()}")
    return list(out.values())


def code_strings(secs):
    """(section, address, encoding, text, pointer sites) of every string to translate in ARM9 and the overlays."""
    for sec, addr, enc, _, refs, _, kana in codestr.scan(secs):
        if any(a <= addr < b for a, b in NOT_TEXT.get(sec, ())) or not (refs and kana or (sec, addr) in NO_KANA):
            continue
        d, o = next((d, addr - ram) for name, ram, d in secs if name == sec)
        end = d.index(b"\0", o) if enc == "sjis" else next(e for e in range(o, len(d), 2) if d[e:e + 2] == b"\0\0")
        yield sec, addr, enc, d[o:end], refs


def item_ids(arm9):
    """address of a name or description -> id of the first item that uses it."""
    ids = {}
    for i in range(ITEMS):
        rec = struct.unpack_from("<6I", arm9, ITEM_TABLE - 0x02000000 + ITEM_SIZE * i)
        for ptr, kind in ((rec[2], "name"), (rec[4], "desc")):
            if ptr:
                ids.setdefault(ptr, f"item:{i:04d}.{kind}")
    return ids


def banner(rom):
    """The Japanese title; the five other languages hold the same text."""
    titles = {rom.iconBanner[o:o + 0x100].decode("utf-16le").rstrip("\0") for o in range(0x240, 0x840, 0x100)}
    title, = titles
    return title.encode("utf-16le")


def extract(rom):
    """{path under script/: entries}, and {section or file: [(first, end)]} for the bytes they came from."""
    out, spans = {}, {}
    for n, name in enumerate(rom.filenames["script"].files):
        stem = name.rsplit(".", 1)[0]
        data = rom.files[rom.filenames["script"].firstID + n]
        entries = script_entries(stem, data)
        spans[f"script/{name}"] = [(Gava(data).text_at, len(data))]
        if entries:
            out[f"gava/{stem}.json"] = entries
    secs = list(codestr.sections(rom))
    ids = item_ids(secs[0][2])
    items, system = {}, []
    for sec, addr, enc, raw, _ in code_strings(secs):
        spans.setdefault(sec, []).append((addr, addr + len(raw)))
        if sec == "arm9" and addr in ids:
            key = ids[addr]
            kind = "snack_name" if key.endswith("name") and int(key[5:9]) in SNACKS else "item_" + key[10:]
            items[key] = entry(key, kind, decode(raw, enc))
        else:
            system.append(entry(f"{sec}:{addr:08X}", GROUP_OF.get((sec, addr), GROUPS[sec]), decode(raw, enc)))
    if items.keys() != set(ids.values()):
        raise ValueError(f"item texts not found: {sorted(set(ids.values()) - items.keys())}")
    out["items.json"] = [items[k] for k in ids.values()]
    out["system.json"] = system + [entry("banner:title", "banner", decode(banner(rom), "utf16"))]
    return out, spans


SCANS = {  # unmasked and unaligned; hiragana and katakana with the punctuation and full-width characters between them
    "cp932": re.compile(rb"(?:\x82[\x4f-\xf1]|\x83[\x40-\x96]|\x81[\x40-\xac]|\n){3,}"),
    "utf-16le": re.compile(rb"(?:[\x00-\x02\x41-\xff]\x30|[\x01-\x5e]\xff|\x26\x20|\n\0){3,}", re.S),
    "utf-8": re.compile(rb"(?:\xe3[\x80-\x83][\x80-\xbf]|\xef[\xbc\xbd][\x80-\xbf]|\n){3,}")}


def stray(data, known, base=0):
    """(address, encoding, text) of runs outside the known spans with three or more different kana. Shorter words drown
    in code bytes; codestr.scan finds those through their pointers."""
    for enc, pattern in SCANS.items():
        for m in pattern.finditer(data):
            if any(a - base < m.end() and m.start() < b - base for a, b in known):
                continue
            text = m[0].decode(enc, "replace")
            if len(set(re.findall("[\u3041-\u3096\u30a1-\u30f6]", text))) >= 3:
                yield base + m.start(), enc, text


def coverage(rom, spans):
    """Japanese anywhere in the dump that is neither extracted nor in NOT_TEXT."""
    places = [*codestr.sections(rom), ("arm7", 0, rom.arm7)]
    for i, data in enumerate(rom.files):
        name = rom.filenames.filenameOf(i)
        if not name or SKIPPED.fullmatch(name):  # no name: an overlay
            continue
        if name.endswith(".bin"):  # an archive: nothing but G3D files, which hold no text
            yield from (f"{name}: {m} is not a G3D file" for m, o, _ in tex.members(data) if bytes(data[o:o + 4]) not in G3D)
        else:
            places.append((name, 0, data))
    for name, base, data in places:
        for at, enc, text in stray(data, spans.get(name, []) + NOT_TEXT.get(name, []), base):
            yield f"{name} {at:08X} {enc} {text!r}"


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def main(argv):
    if argv not in ([], ["check"]):
        sys.exit(__doc__)
    rom = ndspy.rom.NintendoDSRom(next((ROOT / "rom").glob("*.nds")).read_bytes())
    files, spans = extract(rom)
    bad = list(coverage(rom, spans))
    known = {p.relative_to(SCRIPT).as_posix() for p in SCRIPT.rglob("*.json")}
    bad += [f"script/{n}: not an extracted file" for n in sorted(known - files.keys())]
    for name, entries in files.items():
        path = SCRIPT / name
        old = load(path)
        if argv:
            if [(e["id"], e["jp"]) for e in old] != [(e["id"], e["jp"]) for e in entries]:
                bad.append(f"script/{name}: ids or Japanese differ from the dump")
            continue
        kept = {(e["id"], e["jp"]): e for e in old}
        lost = [e["id"] for e in old if e.get("en") and (e["id"], e["jp"]) not in {(x["id"], x["jp"]) for x in entries}]
        if lost:
            sys.exit(f"FAILED: script/{name} would lose the English of {lost}")
        path.parent.mkdir(parents=True, exist_ok=True)
        merged = [e | {k: v for k, v in kept.get((e["id"], e["jp"]), {}).items() if v and not e.get(k)} for e in entries]
        path.write_text(json.dumps(merged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(bad))
    entries = [e for es in files.values() for e in es]
    print(f"{len(files)} files, {len(entries)} texts, {sum(len(e['jp']) for e in entries)} characters, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
