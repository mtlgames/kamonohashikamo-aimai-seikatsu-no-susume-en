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

Tools: `unpack.py` (run first), `gava.py`, `codestr.py`, `extract.py` (text to `script/`, format in its header), `nftr.py`, `tex.py`, `texsheet.py`, `gfx_survey.py`, `disall.py`.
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

## Rebuild (verified: `tests/test_identity.py`)

`build.py` parses and writes again all 42 scripts, 1,910 archives and `kamo.NFTR`, then saves the ROM with `ndsrom.py`:
with no edits the result is the dump, byte for byte.

| Part | Writer | Limits |
|---|---|---|
| scripts | `Gava.save()` | text section up to 65,535 units |
| archives | `tex.pack()` | members on 32-byte boundaries, zero filled; names up to 23 characters |
| `kamo.NFTR` | `Nftr.save()` (from `bits`, `widths`, `cmaps`) | the ruby font `smallfont.NFTR` (`PMOC` + LZ10) is copied, not rewritten |
| ARM9, overlays | ndspy's code compressor, only for sections that were edited | an unedited section keeps the dump's bytes |

Our compressor gives every code file its original size but not its exact bytes (52 bytes differ over the ROM: padding the
original packer left unset, and a few equal-length choices at the start of ARM9 and four overlays).
`build.py --recompress` packs all of them again without edits, to test that path in the emulator.
