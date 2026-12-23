# GAVA scripts (`script/GAVA_*.GAVA`, 42 files)

All story, talk, tutorial and credits text. Parser and disassembler: `tools/gava.py` (`check`, `ops`, `dis NAME`).

**Verified** (`gava.py check`: 42 files, 9,276 instructions, 4,316 strings, 0 errors): every instruction stream ends
exactly at the text section, every label lands on an instruction, every string is used by a label or an operand.
`GAVA_opening` line 1 decoded = the text on screen (`work/play/main/0004.png`).

## File layout (little-endian, uncompressed)

| Offset | Size | Field |
|---|---|---|
| 0x00 | 4 | `GAVA` |
| 0x04 | 4 | offset of the label table, always 0x10 |
| 0x08 | 4 | offset of the code |
| 0x0C | 4 | offset of the text (runs to the end of the file) |
| 0x10 | 4 each | labels: u16 name (string offset), u16 code offset |

- **String offsets** count UTF-16 units from the start of the text section; **code offsets** count u16 words from the
  start of the code. Both are 16-bit: a text section can hold 65,535 units. The largest (`aitu_kamo`) uses 17,072.
- Text is NUL-terminated UTF-16LE. Label names (ASCII) and message text share the section. 1,805 labels.
- Files are found by name (`GAVA_Boot` starts, op 02 switches file), so sizes may change freely.

## Code

One instruction = u16 words. Word 0: low byte opcode, high byte length in words, itself included. The VM loop at
0x02026F98 reads the opcode from byte 0, jumps through the table at 0x0207C02C (every opcode the scripts use has a
handler there) and steps by byte 1. So unknown opcodes never desync a parser.

Operands that are string offsets (all others are numbers or code offsets):

| Op | Operands | Meaning |
|---|---|---|
| 30 | string | message text (2,473 uses) |
| 32 | string | text appended to the message on screen (13; most start with `\n`) |
| 57 | number 0-5, {string, jump} x2-3 | choice (longest option in 57 and 58: 6 characters) |
| 58 | number 0-4, {string, jump} x2-5 | multiple choice |
| 02 | string | run another script file (**not text**) |

The number that opens a choice is the speaker who asks (same numbers as op 49 below: `aitu_das` always 1, `aitu_no` 4), **not**
the option count: count the pairs from the instruction length. `Gava.save()` lays the text out again after an edit and moves every operand above and every label name.

Ops 31, 4B, 52, 5D, 72, 7C have operands that are always 0, which looks like a string offset but is a number.

**Speaker** (verified by how each one talks: 665 lines ending かも, 315 ダス and 270 かな carry the matching speaker, 7 don't):
op 49 opens the message window, first operand 0 Kamo, 1 Dasu, 2 Kana, 3 Na, 4 No, 5 narrator. It holds for the messages
after it in code order. `GAVA_saien` uses FFFF (garden notices, nobody speaks); `GAVA_staff` has no op 49.

Other ops read so far: 01/0A jump; 0B random jump (guess: many targets); 08 call into code (guess); 88 set variable;
8A jump if variable = value; 89 store -1 at start (guess); 8D wait frames (guess); 4A wait/close message (guess).

Variables used by `GAVA_Boot` (from its disassembly): **0x129A = event to run** (0 opening, 1-8 the eight mini-game
endings pz om ho me to od ap oy, 9 ending, 10 staff, 11 af_end, 12 tokutest, 13 testEvent1), 3 = kind of talk,
4 = character (kamo, dasu, kana, na, no), 0x129C = 1 for the `s*` files. This is the phase-2 warp: set 0x129A.
Where variables live in RAM is not known yet.

## Control codes in text

| Code | Meaning | State |
|---|---|---|
| `\n` | new line | verified (screen) |
| `$NNN` | replaced by a saved word, table below | verified (code at 0x02034E54) |
| `@c<n>` | text colour n; `staff` uses `@c10`, `@c1` | verified (code) |
| `@x<n>` `@y<n>` `@w<n>` `@i<n>` | pen x, pen y, wait n frames, frames per character | verified (code); unused in scripts |
| `|` | ruby (furigana) mark, only when the window has a ruby font | verified (code); unused in scripts |
| tab | after one string (`ごきげんかも。`); no glyph | stray, drop it |

**`$NNN` table**: 0x0207C664, 51 records of 0x26 bytes: u16 key[8] (`$001`), u16 value[8] (**7 characters + NUL**),
6 bytes of numbers. `$001` = player name; `$100`-`$510` = words the player teaches the characters (guess, from the
lines that use them).
