# Visual-QA reviewer brief - Kamonohashikamo. A Guide to the Vague Life (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, look at the original beside it (right half of a pair, or the same id in `tour_jp/`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters, leftover strokes of the Japanese
  lettering, art that is torn or smeared where the original is clean;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line of 1-2 letters;
- an empty box where text belongs;
- a cursor or icon covering a letter that it doesn't cover in the original; two choices joined on one line; a page whose first
  row is blank; text left over from the previous entry or screen; a line cut at a page edge;
- a name that differs from `glossary.md`;
- wrong English: a typo, a missing word, a button whose label can't mean what it does.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

What the ids are:
- `scene/<name>`: both DS screens of one scene (top screen above, touch screen below), beside the original's.
- `gfx/<n>`: crops around redrawn pictures, two or more per sheet, each with its texture name in small white letters
  above it (the sheet's label, not the game's). Judge the lettering and the art around it against the original's crop.
- `text/<group>_<n>`: many text boxes of the game, one string each, id in small white letters above (the sheet's label).
- `stress/<name>`: menus with the biggest numbers (or none) and a seven-letter name (or one letter). In `ram_*` every item carries
  the same widest name and description on purpose, whatever its picture: judge whether they fit, not whether they match.

Standing non-bugs, `ok`:
- text still typing out, a box or balloon mid-slide or mid-fade, a cursor caught mid-blink;
- anything identical in the original's picture, and pictures that differ from it only in random things: which rice balls, pizzas or
  clouds are shown, a character's pose or place, scores, the clock and date, sky colour;
- `WWWWWWW` stands for the longest player's name, `88` for any number: they are test values. A line that holds one may
  be nearly as wide as its box, but must stay inside it;
- the game's logo (かものはしかも。 あいまい生活のすすめ) stays Japanese on purpose, on every screen;
- signs painted on scenery in brush strokes too small to read (the shop wall in the dango game, the scroll on the room's wall),
  and the title of the poster on that wall, some 25 pixels wide: the original's can't be read there either;
- the tiny Latin brand on ingredient packs ("kamo ..." on the flour bag): the original's own texture, unchanged;
- the keyboard opens on its ABC page (the original on hiragana), and a Deco Memo's text and cursor start at the top left and run
  left to right (the original: top right, downwards); `memo_draw_vertical` forces a heading "Vertical" that never shows in play;
- the purple swirls behind "Too BAD!": background art, half hidden by the wider Japanese letters in the original;
- the game's handwriting font looks plain in short round letters ("Hello,"): it is one font;
- the camera icon of "Zoom" with a black dash above its right side: that is the game's minus sign; spinning items at another angle;
- decided short labels: "Furn." on the furniture list's last tab (26 pixels wide), "Store" for the convenience store, "Received" and
  "Memo" (for デコメモ) under menu icons, "Berry" and "Azuki" on the field's wooden signs (32 pixels wide); a word that fills its narrow tab without crossing the border;
- a pop-up notice over part of a label that lies behind it in the Travel menu;
- keyboard keys that type kana: the character pages of the keyboard are the game's, only the labels are translated;
- "dasu" and "nano" are speech tics, "maybe" and "I wonder" belong to Kamo and Kana: all on purpose;
- "Momo?", "Momomo!?" is Kamo's puzzled noise (ももっ？), not a name;
- item names follow the item's number, not the glossary's order: "Stylish Nano Sticker" and "Sharing Nano Sticker" are two items;
- `gfx/` crops may cut into what stands beside the picture, such as the test name `WWWWWWW` on the save file card;
- on `text/` sheets of code strings (ids `arm9:`, `ov...:`) the string is typed in a borrowed window: judge the words, not the place;
- in that borrowed window a string can also overprint what the window held, and `credits` headings are white on cream: in the
  staff roll they stand on the picture (scenes `ev_*`);
- that window shows 3 or 4 rows, so a text of 5 rows (`credits` with four names, the password error `ov005:0214A084`) runs over
  its edge there: the original has 5 rows too, and their own windows hold 5;
- item cards on `text/item` sheets all show the same picture and price: only name and description change;
- its keyboard has no letters on the keys there; in play they are drawn (scenes `password*`);
- on `text/` sheets `WWWWWWW` also stands for every other word the player typed (hobby, favorite color, treasure): look the
  id up in `script/`, where `$001` is the player's name and the other `$NNN` are listed in `docs/style-reference.md`;
- `text/message` boxes, dialog `ov004:02149E38` and balloon `ov006:02150F68` whose first row is blank: the Japanese text starts with the same line break;
- a sentence that runs on into the next box ("..." at the end, lower case in the next): the original splits it there too;
- the slightly lighter patch behind the labels of the shops' tan panel ("Points Needed", "To Sell"): the original has it.

## Verdicts
One line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
