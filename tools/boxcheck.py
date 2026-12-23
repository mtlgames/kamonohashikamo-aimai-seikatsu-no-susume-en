"""Width gate: every text group has a measured box with a shot (docs/boxes.tsv), and every English line fits its box.

    python -X utf8 tools/boxcheck.py                      the gate; exit 1 on any problem
    python -X utf8 tools/boxcheck.py --text FILE          only write the export for the skill's boxes.py (id, group, jp, en)
    python -X utf8 tools/boxcheck.py fit GROUP "text"     pixels of each line against the group's box

Pixels come from the built font. A $NNN word counts as seven W, the most the keyboard takes; printf conversions as in SAMPLE.
"""
import re
import subprocess
import sys
from pathlib import Path

import ndspy.rom

import extract
import insert
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "work" / "boxes_text.tsv"
SKIP = {"unused"}  # names no code reads (docs/re/strings.md)
WORD = "W" * 7
# what a printf conversion can become; %s: an item name, which has a line budget of its own (item_name, snack_name)
SAMPLE = {"count": "99", "price": "9999999", "dialog": "88", "save_slot": "88", "memo_dialog": WORD, "memo_label": WORD}


class Fit:
    def __init__(self, font=None):
        if font is None:
            dump = ndspy.rom.NintendoDSRom(next((ROOT / "rom").glob("*.nds")).read_bytes())
            font = insert.latin(dump.getFileByName("kamo.NFTR"))
        self.boxes, self.metrics = insert.boxes(), insert.Metrics(font)

    def expand(self, group, text):
        """Lines as drawn, at their widest; None where an item name stands."""
        text = re.sub(r"\$\d{3}", WORD, re.sub(insert.CODES, "", text))
        if group in SAMPLE:
            text = re.sub(insert.PRINTF, SAMPLE[group], text)
        if group in ("dialog", "save_slot") and text.startswith("  "):
            text = WORD + text  # "  Cleared": the game appends it to the player's name
        return text.split("[n]")

    def px(self, group, line):
        names = len(re.findall(insert.PRINTF, line))  # only balloons have any left
        line = insert.condensed(group, re.sub(insert.PRINTF, "", line), self.metrics, self.boxes[group].px)
        return self.metrics.line(line) + names * self.boxes["snack_name"].px

    def problems(self, entry, en):
        box, out = self.boxes[entry["box"]], []
        lines = self.expand(entry["box"], en)
        if missing := self.metrics.missing(re.sub(r"\[[0-9A-F]{2}\]", "", "".join(lines))):
            return [f"no glyph for {''.join(missing)!r}"]
        out += [f"{px} px, box has {box.px}: {line!r}" for line in lines if (px := self.px(entry["box"], line)) > box.px]
        if len(lines) > box.lines:
            out.append(f"{len(lines)} lines, box has {box.lines}")
        if box.bytes and (size := len("\n".join(lines).encode("cp932"))) > box.bytes:
            out.append(f"{size} bytes, limit {box.bytes}")
        return out


def export(path):
    path.parent.mkdir(exist_ok=True)
    rows = [f"{e['id']}\t{e['box']}\t{e['jp'].replace('[n]', chr(92) + 'n')}\t{e['en'].replace('[n]', chr(92) + 'n')}"
            for e in insert.entries() if e["box"] not in SKIP | {"banner"}]  # no emulator shot of the console's menu
    path.write_text("\n".join(rows).replace("[09]", "") + "\n", encoding="utf-8")


def main(argv):
    if argv[:1] == ["--text"]:
        export(Path(argv[1]))
        return 0
    fit = Fit()
    if argv[:1] == ["fit"]:
        for line in fit.expand(argv[1], argv[2]):
            print(f"{fit.px(argv[1], line)}/{fit.boxes[argv[1]].px} {line}")
        return 0
    if argv:
        sys.exit(__doc__)
    export(TEXT)
    gate = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/boxes.py", str(TEXT), str(ROOT / "docs/boxes.tsv"),
                           "--root", str(ROOT)])
    bad = [f"{e['id']}: {p}" for e in insert.entries() if e["en"] and e["box"] not in SKIP for p in fit.problems(e, e["en"])]
    print("\n".join(bad + [f"boxcheck: {len(bad)} problems"]))
    return 1 if bad or gate.returncode else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
