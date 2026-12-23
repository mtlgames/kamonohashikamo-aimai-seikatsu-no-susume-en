# Graphics brief - Kamonohashikamo. Aimai Seikatsu no Susume (NDS, 2009)

You redraw Japanese text drawn as textures (titles, buttons, labels, rules pages) in English for a fan patch of a cosy
San-X character game that children play.
Work only on the groups named in your dispatch, one at a time in the order given, each one finished before the next.
Do all the drawing yourself; do not dispatch subagents.

## Read first
1. Your rows: `docs/re/graphics.tsv` (id, group, Japanese) where column 2 is your group. Originals: `work/tex/<id>.png`.
2. The docstring and `STYLES` of `tools/gfx.py`, then the finished pilot `gfx/move.tsv` (plate title, icon labels).
   Copy the pilot's approach; don't invent another one.
3. `glossary.md`, and for names of items, foods and stickers `work/tl/b018-b024.out.tsv` (item ids, beside `work/tl/bNNN.tsv`
   with the Japanese): the picture must use the same English as the text. Voices, if a character speaks: `docs/style-reference.md`.

## You may write only
`gfx/<group>.tsv`, `gfx/out/<group>/` (by `gfx.py draw`) and scratch files in `work/gfx/<group>/`. Don't edit tools, `glossary.md`,
`gfx/keep.tsv` or another group's files; don't build, run an emulator or commit. Need a change to `tools/gfx.py`? Say so in the report.

## Steps per group
1. Look at the originals enlarged, several at once (a contact sheet); `gfx.py colours ID x,y,w,h` for exact colours.
2. `python -X utf8 tools/uv.py FOLDER/FILE` prints which rectangles of the texture the game shows, turned or mirrored.
   A banner stored in pieces is worked on as one strip:
   ```
   mini/mgi012__mgi012	strip	-	auto
   mini/mgi012__mgi012	clear	62,5,98,28	#ffff18
   mini/mgi012__mgi012	text	48,3,122,32	title	Pancake Making
   mini/mgi012__mgi012	end
   ```
3. Write the rows (tab-separated), `gfx.py draw GROUP` until it prints 0 problems, then
   `gfx.py sheet GROUP --out work/gfx/GROUP/sheet.png --zoom 3 [--ids REGEX]` and read it: left the original, right what the ROM will show.
4. Fix and repeat until every pair is right: every letter readable, no trace of the Japanese (check edges and tails of strokes),
   no smudge or flat patch where artwork was, nothing touching a frame, same place and weight as the original.

## Style
- Same colours, outline and position as the original's label class; override `STYLES` with keys, not with new styles.
- Clear exactly the letters. Artwork behind them: `mix`, `row`, `col` or `from` (copy a clean part); flat plates: their `#rrggbb`.
- Letters over a character: put the English on the same lines as the Japanese, aligned to the same side, so it covers the same
  pixels; where it is shorter, redraw the outline with `fill` or `pen` (`gfx/shop-notice.tsv`). A face is never covered or cut.
- Where the letters stood on a transparent area, clear with `none`, also under parts the English no longer covers.
- Buttons and labels: Title Case, 1-2 words (Yes, No, Back, Save, Next). Rules pages: short warm sentences, all of the content.
- Same Japanese = same English everywhere. Full words; no abbreviations. If a word can't fit even at the style's `min`, take a
  shorter synonym and report it.
- Character tics in pictures follow the style reference (Kamo "maybe", Dasu "dasu", Kana "I wonder", twins "nano").
- Text that only decorates (a sign, a poster) is translated too when it can be read at game size.

## Report (your final message, nothing else)
Per group: rows done / rows in the survey; rows not done and why (they go to `gfx/keep.tsv`); `NEW TERM: jp -> en`;
`SHORT: id - full wording - used wording`; shared-code changes you need.
