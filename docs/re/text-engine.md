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
(`graphics.md`). Box sizes per text group: `docs/boxes.tsv`. y runs over both screens: a y above 192 on a scene whose text
is on the bottom screen means y - 192 there; memo and top-screen windows use the plain y.

**Where windows are set up** (constants stored to +4..+0xA in the code, read by a scan of all sections; positions as x,y wxh):

| Window | Box |
|---|---|
| talk: script opcode 49 at 02029CEC | 30,215 196x56, or 30,311 when the bubble is at the bottom; the loads in overlays 10, 13, 23 set 196x88 |
| choices: 0205FED8 opens (frame, cursor, arrows), 0205F830 reads stylus and keys | three windows 157,82+18n 98x14; x 15 when the menu is on the left |
| balloon 0205F2DC (cooking, snack search, notices) | 24,216 208x88 |
| system dialogs: 02048EB0, overlays 2, 3, 4 | 16,256 224x106 centred |
| memo dialogs, overlay 1 | 24,56 208x96 centred; title field 78,12 154x20 |
| shops, overlays 8 and 9 | list rows 166 wide with name, price and (selling) the count on the name's line; card: name 32,16 196x16 centred, description 30,136 196x32, prices 63,236/280/324 166x32 right |
| furniture (0), planting (24), password (5) cards | name 30,12 (password 30,208) 196x16 with the count right-aligned on the same line, description 30,136 196x32 centred |
| snack list in the room, overlay 13 | four rows 72,50+30n 168x14, count right-aligned on the same line |
| cutting question, overlay 24 | 24,204 232x28 |
| recipe card, overlay 6 | 48,34 197x49: name, then the description |
| link error, 0203A2B8 | 16,224 224x96 centred, on a full-width red band; only when 0x027FFC40 is 2 (download-play boot) |

## Patches (`tools/patches.py`, every English build)

- **Talk window 23,211 210 wide** instead of 30,215 196: four lines fit the bubble, the game's own text has three at most.
- **Choice frame 24 pixels wider** (`chara/hai011.bin`: a nine-slice model, vertices moved in its display lists; a vertex x
  can't pass 8.0 = 64 pixels), its middle moved from 71 to 59 pixels off the screen's centre, text and stylus area to match.
- **Three options in an event**: overlay 10 takes the tall choice frame only above three options (`cmp r0, #3` at 021493E4,
  then `movgt`), so a third one was drawn below the frame. Now from three, as the room (13) and field (23) do.
- **Font**: Latin letters, ASCII and full-width, advance by their ink + 1; U+0020 added, 5 wide; `'` and `"` redrawn from the
  comma; `0`, `1`, `,`, `K` redrawn (the dump's K read as "k") and T U V W X pulled up to the other capitals' height (the dump's read as small letters).
  `#` (U+0023) is a weight in this font and accented letters are blank: don't use them (`boxcheck.py` refuses blanks).
- **Keyboard keys**: the loop at 0205E62C is rewritten in place (`patches.KEYS`). It drew each character at its key's left
  edge and left the centring to the width table's left bearing, which the Latin letters no longer have; now x also gets half
  of what the glyph's advance lacks to 14. The font's method at +0x10 (r0 font, r1 out, r2 character) returns a pointer to
  the glyph's widths (left, ink, advance) in the first word of `out`.

- **Deco Memo text runs left to right**: the keyboard object draws both ways (bit 5 of its first halfword: vertical, used by
  memos only); 02148960 in overlay 1 sets the memo's place and size for the editor and for every view of a memo. The text
  layer shows x 16-248. The heading's texture hangs on the same bit (0205CA14).

## Keyboard

Name, word, memo and password entry (verified in the emulator): the object is on the heap, +E0 the page shown (0 かな, 1 カナ,
2 ABC, 3 symbols); constructor ends at 0x0205CBE4, 0x0205CC34 runs it, 0x0205DEB0 (r0 object, r1 page) switches pages. The
English build switches to page 2 at the first drawing (0x0205CD74). Keys are drawn at 0x0205E604; layout strings at 0x020688DE (UTF-16). Tabs かな, カナ, ABC, 1/きごう: letters can be typed already. Conversion lists (dakuten, small kana) at 0x020692E4-0x02069466. None of these
are translatable text. Passwords (overlay 5, 19 strings of 7 mixed kana, letters and digits at 0x02149D2C) are data to
**leave as they are**: the keyboard must keep every tab they need.
