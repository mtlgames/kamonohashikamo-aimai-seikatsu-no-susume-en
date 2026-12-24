"""Put text into the ROM: scripts, ARM9/overlay strings, the banner title, and the font that draws Latin letters.

build.py calls this. A text is in the format of script/ ([n] = new line, tools/extract.py). A string of ARM9 or an overlay
stays in its slot when it fits; a longer one goes to a new block of RAM at 0x0215FE60, and every pointer to it is
rewritten (docs/re/strings.md, Memory map).
"""
import collections
import json
import re
import struct
from pathlib import Path

import ndspy.code
from PIL import Image, ImageChops

import codestr
import extract
import nftr
from gava import Gava

ROOT = Path(__file__).resolve().parent.parent
BLOCK = 0x0215FE60     # end of the largest overlay with its BSS, where the main arena starts in the dump
BLOCK_MAX = 0x18000    # taken from a 2.5 MB arena
ARENA_LO = 0x02009984  # the literal OS_GetInitArenaLo returns
SPACE = 5              # advance of U+0020, which the dump's font lacks
MARKER = "The quick brown fox jumps over the lazy dog. "
CODES = r"@[a-z]\d+"
PRINTF = r"%[0-9]*l?[ds]"
# a second, condensed Latin alphabet for names too long for their list, in the cells of the first 95 kanji (no text left
# uses them): U+0020-U+007E -> 亜...
NARROW = {0x20 + i: ord(c) for i, c in enumerate(bytes(b for i in range(94) for b in (0x88, 0x9F + i)).decode("cp932") + "院")}
NARROW_BOXES = {"item_name", "snack_name"}
NARROW_SCALE = 0.67


def entries():
    return [e for p in sorted(extract.SCRIPT.rglob("*.json")) for e in json.loads(p.read_text(encoding="utf-8"))]


def condensed(group, text, metrics, px):
    """The text in condensed letters if it is a name wider than px, else as it is."""
    return text.translate(NARROW) if group in NARROW_BOXES and metrics.line(text) > px else text


def english(metrics):
    """id -> English as it goes into the ROM, only where there is some."""
    box = boxes()
    return {e["id"]: condensed(e["box"], e["en"], metrics, box[e["box"]].px) for e in entries() if e["en"]}


Box = collections.namedtuple("Box", "px shot lines bytes note")


def boxes():
    """group -> its box in docs/boxes.tsv; bytes None = no limit of its own."""
    rows = [ln.split("\t") for ln in (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines()
            if ln and not ln.startswith("#")]
    return {g: Box(int(px), shot, int(lines), None if size == "-" else int(size), note)
            for g, _, px, shot, lines, size, note in rows}


# ---- font ----

# the dump's 100 reads as "loo" and its comma as a full stop: first row, rows
REDRAWN = {
    "0": (3, ("  ####+", " ######", " ##  ##", "##   ##", "##   ##", "##   ##", "##   ##", "##  ##+", "######", " ####")),
    "1": (3, ("  #+", " ###", "#+##", "  ##", "  ##", "  ##", "  ##", "  ##", "  ##", "  ##")),
    ",": (10, ("##", "##", " #", "#+")),
    # the arms of the dump's K start three rows below its top: "Kamo" read as "kamo"
    "K": (2, ("+#    ##", "##   ##+", "##  ##+", "## ##+", "####+", "####", "## ##", "##  ##", "##  +##", "##   ##+", "##    ##")),
}


def latin(data):
    """kamo.NFTR with proportional Latin letters, ASCII and full-width (typed names hold those): each one's advance is
    its ink plus one pixel. ' and " are the comma raised to the capitals' height; the dump's are thin and too high. - is drawn
    two pixels longer: the dump's reads as a dot."""
    f = nftr.Nftr(data)
    comma = f.glyph(f.map[ord(",")])
    left, top, right, bottom = comma.getbbox()
    dash = f.glyph(f.map[ord("-")])
    cells = {}
    for code, marks in ((ord("'"), 1), (ord('"'), 2)):
        cells[code] = Image.new("L", comma.size)
        for k in range(marks):
            cells[code].paste(comma.crop((left, top, right, bottom)), (k * (right - left + 1), 2))
    cells[ord("-")] = ImageChops.lighter(dash, ImageChops.lighter(ImageChops.offset(dash, 1, 0), ImageChops.offset(dash, 2, 0)))
    for char, (y0, rows) in REDRAWN.items():
        cell = Image.new("L", comma.size)
        for y, row in enumerate(rows, y0):
            for x, p in enumerate(row):
                cell.putpixel((x, y), " .+#".index(p) * 85)
        cells[ord(char)] = cells[ord(char) + 0xFEE0] = cell
    for char in "TUVWX":  # as low as small letters in the dump ("use" for "Use"): pulled up to the other capitals' height
        glyph = f.glyph(f.map[ord(char)])
        left, top, right, bottom = glyph.getbbox()
        cell = Image.new("L", comma.size)
        cell.paste(glyph.crop((left, top, right, bottom)).resize((right - left, 11), Image.NEAREST), (left, 2))
        cells[ord(char)] = cells[ord(char) + 0xFEE0] = cell
    for code in range(0x21, 0x7F):
        cell = cells.get(code) or f.glyph(f.map[code])
        slim = Image.new("L", cell.size)
        if ink := cell.getbbox():
            wide = ink[2] - ink[0]
            stem = cell.crop((ink[0], 0, ink[2], f.ch)).resize((round(wide * NARROW_SCALE) if wide > 3 else wide, f.ch), Image.BOX)
            slim.paste(stem.point(lambda p: min(255, int(p * 1.25) + 42)), (0, 0))  # thinned strokes back to full weight
        cells[NARROW[code]] = slim
    for code, cell in cells.items():
        value = 0
        for p in cell.getdata():
            value = value << 2 | p // 85
        at = f.map[code] * f.cell
        f.bits = f.bits[:at] + (value << -2 * f.cw * f.ch % 8).to_bytes(f.cell, "big") + f.bits[at + f.cell:]
    f.widths[f.map[NARROW[0x20]]] = (0, 0, SPACE - 2)
    # × too: a full-width one before "99" touched the longest snack names
    for code in [0xD7, *range(0x21, 0x7F), *range(0xFF01, 0xFF5F), *(NARROW[c] for c in range(0x21, 0x7F))]:
        g = f.map.get(code)
        if g is None:
            continue
        ink = f.glyph(g).getbbox()
        if ink:
            f.widths[g] = (-ink[0], ink[2], ink[2] - ink[0] + 1)
    space = len(f.widths)
    f.bits = f.bits[:space * f.cell] + bytes(f.cell)
    f.widths[space] = (0, 0, SPACE)
    f.cmaps.insert(0, (0x20, 0x20, 0, [(0x20, space)]))
    return f.save()


class Metrics:
    """Pixel widths of text in the built font. `words` = what a $NNN or a printf conversion counts as."""
    def __init__(self, font, words=None):
        self.f, self.words = nftr.Nftr(font), words or {}

    def missing(self, text):
        """Characters the font lacks or maps to a blank cell (accented letters)."""
        return sorted(c for c in set(text) - set("\n \u3000")
                      if ord(c) not in self.f.map or not self.f.glyph(self.f.map[ord(c)]).getbbox())

    def line(self, text):
        text, px = re.sub(CODES, "", text), 0
        for pattern, width in self.words.items():
            text, n = re.subn(pattern, "", text)
            px += n * width
        return px + sum(self.f.widths[self.f.map[ord(c)]][2] for c in text)


# ---- marker text ----

def marker(entry, metrics, px):
    """Every line of the entry's Japanese as marker text that fills px pixels; the first line starts with a short id:
    <2F4D> offset in the script or last digits of the address, <178n> <178d> name and description of an item."""
    rest = entry["id"].split(":")[1]
    tag, out = rest[:6].replace(".", "").lstrip("0") if "." in rest else rest[-4:], []
    for line in entry["jp"].split("[n]"):
        text = "".join(re.findall(CODES, line)[:1])
        if line.strip("\u3000"):
            text, tag = text + (f"<{tag}>" if tag else ""), ""
            conversions = re.findall(PRINTF, line)
            text += " ".join(conversions)
            for c in " " + MARKER * 5 if not conversions else "":
                if metrics.line(text + c) > px:
                    break
                text += c
        out.append(text.rstrip())
    return "[n]".join(out)


# ---- the three writers ----

def script(stem, data, texts):
    g = Gava(data)
    for off in g.strings:
        text = texts.get(f"{stem}:{off:04X}")
        if text is not None:
            g.strings[off] = extract.encode(text, "utf16").decode("utf-16le")
    return g.save()


def code(arm9, overlays, texts):
    """Write the strings of ARM9 (its first section) and of the overlays. Returns the bytes used in the new block."""
    main = arm9.sections[0]
    secs = [("arm9", main.ramAddress, main.data)] + [(f"ov{i:03d}", o.ramAddress, o.data) for i, o in overlays.items()]
    at = {name: (base, d) for name, base, d in secs}
    # ov.data and main.data are edited below, so find everything first
    strings, ids = list(extract.code_strings([(n, b, bytes(d)) for n, b, d in secs])), extract.item_ids(bytes(main.data))
    block, placed = bytearray(), {}
    for sec, addr, enc, raw, refs in strings:
        text = texts.get(sec == "arm9" and ids.get(addr) or f"{sec}:{addr:08X}")
        if text is None:
            continue
        unit = 1 if enc == "sjis" else 2
        new = extract.encode(text, enc) + bytes(unit)
        base, d = at[sec]
        o = addr - base
        end = o + len(raw) + unit
        while end % 4 and not any(d[end:end + unit]):  # padding up to the next word
            end += unit
        if len(new) <= end - o:
            d[o:end] = new.ljust(end - o, b"\0")
            continue
        d[o:end] = bytes(end - o)
        if new not in placed:
            block += bytes(-len(block) % 4)
            placed[new] = BLOCK + len(block)
            block += new
        for ref in refs:
            rsec, site = ref.split(":")
            rbase, rd = at[rsec]
            site = int(site, 16) - rbase
            if struct.unpack_from("<I", rd, site)[0] != addr:
                raise ValueError(f"{ref} does not point at {sec}:{addr:08X}")
            struct.pack_into("<I", rd, site, placed[new])
    if block:
        block += bytes(-len(block) % 32)
        if len(block) > BLOCK_MAX:
            raise ValueError(f"new strings take {len(block):#x} bytes, more than {BLOCK_MAX:#x}")
        lo = ARENA_LO - main.ramAddress
        if struct.unpack_from("<I", main.data, lo)[0] != BLOCK:
            raise ValueError("arena literal not found: another dump?")
        struct.pack_into("<I", main.data, lo, BLOCK + len(block))
        arm9.sections.append(ndspy.code.MainCodeFile.Section(bytes(block), BLOCK, 0))
    return len(block)


def banner(data, title):
    """Icon/title block with the title in all six languages and its checksum."""
    raw = extract.encode(title, "utf16")
    if len(raw) > 0xFE:
        raise ValueError("banner title over 127 characters")
    data = bytearray(data)
    for o in range(0x240, 0x840, 0x100):
        data[o:o + 0x100] = raw.ljust(0x100, b"\0")
    struct.pack_into("<H", data, 2, ndspy._common.crc16(data[0x20:0x840]))
    return bytes(data)
