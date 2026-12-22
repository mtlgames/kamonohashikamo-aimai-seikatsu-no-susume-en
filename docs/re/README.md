# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `script.md` | GAVA script files: layout, opcodes, control codes, `$NNN` words, event variable | verified; opcode meanings partly guesses |
| `text-engine.md` | fonts, text windows, draw routines, buffer limits, keyboard | verified in code; VWF and space glyph on screen |
| `strings.md` | ARM9 and overlay strings, pointers, memory map, free space, overlay roles | verified; free RAM is a guess |
| `graphics.md`, `graphics.tsv` | archive and texture formats, the graphics-text survey | verified |
| `debug.md` | what the debug tool uses: RAM addresses, flags, scene ids, how the warp works, save layout | verified |

Tools: `unpack.py` (run first), `gava.py`, `codestr.py`, `nftr.py`, `tex.py`, `texsheet.py`, `gfx_survey.py`, `disall.py`.
`phase1_check.py` reruns the findings above.

No earlier patch, translation or format notes for this game turned up (web search, 2026-12-23).

## Header and boot (verified: read from the dump; boot from `work/qa/boot1`)

- Title `KAMONOHASHI`, game code `BKHJ`, maker `2J`, revision 0; 64 MiB dump. Header CRC-16 (0x15E) is correct.
- Used size (header 0x80) 35,064,096 bytes; everything after it is 0xFF padding. The word at 0x1000 is 0.
- ndspy parses 1,985 files, ARM9 342,144 bytes, 25 ARM9 overlays.
- Banner title: かものはしかも。 / あいまいせいかつのすすめ / アスキー・メディアワークス.
- Boot shows the ASCII Media Works and Cattle Call logos (Cattle Call: developer, from the logo only); title screen by
  frame 400. A tap there leads to a second title page with タッチでスタート.
- Graphics text seen so far: title logo (かものはしかも。 あいまい生活のすすめ) on both screens, タッチでスタート.
