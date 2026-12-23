# Text in ARM9 and overlays; free space

Found by `tools/codestr.py` (writes `work/codestr.tsv`: address, slot size, every pointer site, text). **Verified:** each
string below has a 32-bit pointer that names its first byte. No string is reached only by position.

| Section | Encoding | Range | Strings | Characters | What |
|---|---|---|---|---|---|
| arm9 | Shift-JIS | 0207DA30-0208B2F4 | 1,026 | 14,967 | item names and descriptions; 4 window names at 0208AD4C |
| arm9 | UTF-16 | 0207CF6C | 1 | 38 | "communication lost" |
| arm9 | UTF-16 | 020688DE, 020692E4-02069466 | 4 | | keyboard tables, **not text** |
| ov000 | Shift-JIS | 02150D70-02150E20 | 4 | 80 | furniture limits |
| ov001 | UTF-16 | 0215B774-0215C5DC | 27 | 770 | memo screens, wireless |
| ov002 | both | 02150404-021507DC | 19 | 420 | save-file menu |
| ov003 | Shift-JIS | 021491B0-021491FC | 1 | 37 | save read error |
| ov004 | both | 02149E00-02149F68 | 7 | 187 | save |
| ov005 | Shift-JIS | 0214A084-0214A0E0 | 1 | 43 | password screen error |
| ov005 | UTF-16 | 02149D2C-02149E6C | 19 | 133 | the passwords, **not text** |
| ov006 | Shift-JIS | 02150DA0-02150FE0 | 7 | 183 | cooking |
| ov014 | Shift-JIS | 0214CCF4-0214D4E8 | 6 | 38 | dress-up |
| ov021 | Shift-JIS | 0214C4D8-0214C550 | 2 | 58 | snack-search mini-game |
| ov023 | Shift-JIS | 0214DED0-0214E1E0 | 10 | 62 | harvest |
| ov024 | Shift-JIS | 0214E864-0214E8C0 | 2 | 46 | planting |

Script text (47,000 characters) is in `script.md`; text drawn as graphics in `graphics.md`.

- **Item table**: 0x02087660, 24-byte records `{icon name*, model name*, name*, price, description*, maximum}` to
  about 0x0208A690; code refers to 02087660, 02087664 and 02087674.
- **Strings without kana**, not in the table above (`NO_KANA` in `tools/extract.py`, picked by hand from every pointed
  string): `×%d` (ov000 seven times, ov005, ov013, ov024), `Ｘ%d` (ov006 twice, ov009), `\n%dＰ` (ov008, ov009), the date line
  `\n%02d/%02d/%02d　%02d:%02d` (ov002 02150420, order Y/M/D), 夜 昼 夕 (0208AC3C-0208AC44, names of the three sky pictures
  in the table at 0208AD00) and 和風窓 (0208B25C). Pointed ASCII strings are file names, labels, `%s` and C library text.
- **Nothing else is Japanese text** (verified, `tools/extract.py check`): an unaligned scan of ARM9, overlays, ARM7 and all
  files for Shift-JIS, UTF-16 and UTF-8 kana finds only the keyboard, the passwords, the character tables and unused
  files. Every archive member is a G3D file, so its text can only be a picture. The scan sees words of 3 or more
  different kana; no unpointed string of 2 or more kana exists in code either (one-off search).
- Overlay 1 uses `%ls` (UTF-16 argument), the others `%s` (Shift-JIS).
- `ゲームクリア` is UTF-16 in the same screens whose other text is Shift-JIS (overlays 2 and 4).
- Window names at 0208AD4C (デフォルトの窓, 和風窓, オフィス窓, ごうかな窓, お菓子の窓) and the sky names are the only strings with kanji
  besides credits: probably never shown (guess). Translate them anyway.
- `param.bin` holds 20 debug-style tables and UTF-8 text about Space Invaders. No code names the file: **unused**.
- The **banner title** (ROM header banner, three lines, also shown by the DS menu) needs English too.

## Memory map and free space

- ARM9 is LZ-compressed in the ROM (0x53880 bytes, 0x8CC20 unpacked). Code to about 0x02069000, then tables and
  strings to 0x0208C620; BSS to 0x02148840. Autoload: ITCM 01FF8000 (0x5C0), DTCM 027E0000 (0x60).
- 25 overlays, all compressed, all loaded at 0x02148840, so one at a time. Largest: overlay 1, ending 0x0215FE60 with
  its BSS.
- **ROM**: 0x02170920 to 0x04000000 is 0xFF padding (30 MB): files, ARM9 and overlays can grow.
- **RAM for longer strings** (verified: the marker build keeps 0xA060 bytes there through all 108 scenes): the main arena starts at the literal at 0x02009984
  (0x0215FE60) and runs to 0x023E0000. `tools/insert.py` adds an autoload block at 0x0215FE60 and raises the literal. Overlay strings could
  grow in place at the end of their overlay while its end stays below 0x0215FE60.

## Overlay roles (from the graphics each one names)

0 furniture placing, 1 deco memo, 2 title and save files, 3 save read, 4 save, 5 password, 6 cooking, 7 move menu, 8 shops
buying, 9 shop selling, 10 events, 11 mini-game menu, 12 model viewer left over from development (`kamo_viewer.txt`),
13 the room, 14 dress-up, 15 rice balls, 16 pizza darts, 17 pancakes, 18 apple pie, 19 dango, 20 toast, 21 snack search,
22 melon bread, 23 field, 24 planting. Buying/selling (8, 9) and field/planting (23, 24) are guesses.
