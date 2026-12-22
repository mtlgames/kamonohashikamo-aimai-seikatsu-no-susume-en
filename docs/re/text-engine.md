# Text drawing and fonts

Addresses from the decompressed ARM9 (`work/unpacked/arm9.bin`, base 0x02000000); `tools/disall.py` writes the listing.

## Fonts

| File | Cell | Glyphs | Use |
|---|---|---|---|
| `kamo.NFTR` | 14x14, 2bpp, line feed 14 | 3,771: ASCII 0x21-0x7E, kana, JIS kanji, UTF-16 codes | all text (0x02032F20 loads it, spacing 0) |
| `smallfont.NFTR` | 13x13, 2bpp | 82: hiragana only | ruby font (0x02032F78); not needed for English. Stored as `PMOC` + LZ10 data, the only file packed so |
| `kamo_o.NFTR`, `test.NFTR`, `kamo_text.txt` | | | no code names them: unused |

- **The game already has a handwritten Latin alphabet** (A-Z a-z 0-9, punctuation) in the style of its kana.
- **Variable width works without code changes** (verified, `work/qa/w/final.png`): the pen moves by the glyph's CWDH
  advance (0x02033D70) plus the font object's spacing (+0x0C). Every glyph has advance 14 now, so an English build only
  rewrites the CWDH bytes. The glyphs sit inside the cell with a left bearing: set left, width and advance together.
- **No glyph for U+0020**: it falls back to glyph 0, `!` (verified, same test before the fix). Add one or map it; the
  typewriter already treats U+0020 as a character that takes no time (0x02035624). The game uses U+3000.
- Some ASCII cells are blank or odd (0x22 `"`, 0x27 `'`, 0x5C is `¥`): check the punctuation in phase 5.

## Text windows

32 objects of 0x430 bytes at 0x02093F70, updated each frame by 0x02035668 -> 0x02035180:

| Offset | Field |
|---|---|
| +0 | colour, +1 flags (bit 1: `@` codes on), +3 finished |
| +4 | s16 x, y, w, h |
| +0xC | s16 pen x, y |
| +0x14 | frames per character (20.12), 0 = draw at once |
| +0x18 | text buffer, 0x200 units: **512 characters after `$NNN` is expanded** |
| +0x418 | read position, +0x41C timer, +0x428 font, +0x42C ruby font |

- 0x02034DD4: set text (expands `$NNN` in a 0x200-unit buffer at 0x02093B70, then draws or starts typing).
- 0x0203502C: the same from a Shift-JIS `printf` string. It formats into 0x100 bytes, converts to UTF-16
  (0x02016960) and appends: **a UI string is at most 255 bytes after formatting**.
- At each newline the next line is measured (0x02034AC4) and placed by the window's alignment (0x02034CB8),
  so centred text should recentre by itself with new widths (guess, not yet seen on screen).
- 0x02035D08: draws a UTF-16 string directly on a canvas (memo screens, overlay 1).
- 0x02035C78: one character: newline adds the line feed, else draw and advance.

No automatic line wrap: the translation supplies `\n`.

Text is drawn into BG tiles on the lower part of the picture; window frames, buttons and icons are textures
(`graphics.md`). Box sizes per text group are measured in phase 5.

## Keyboard

Name, memo and password entry (guess, from the layout data and the `kbd/` textures; not opened in the emulator yet): ARM9
code around 0x0205E600, layout strings at 0x020688DE (UTF-16). Tabs かな, カナ, ABC, 1/きごう: letters can be typed already. Conversion lists (dakuten, small kana) at 0x020692E4-0x02069466. None of these
are translatable text. Passwords (overlay 5, 19 strings of 7 mixed kana, letters and digits at 0x02149D2C) are data to
**leave as they are**: the keyboard must keep every tab they need.
