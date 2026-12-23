# Debug tool: RAM addresses, scenes, save layout

Behind `tools/debug/` (warp.lua, strview, save.py). Verified = used by a warp, viewer or save edit that worked in the
emulator, or read from the code at the address given.

## RAM (verified)

| Address | What |
|---|---|
| 02093920 | scene manager: +14 requested scene, +18 1 = leave now, +20 previous scene, +24 current scene (u32) |
| 02148044 | pointer to the running scene's own object (the manager's +10 is a stub) |
| 0209077C | script variables, u16 each, ids 000-1AF. Get 0202673C(id), set 0202679C(id, value) |
| flags | id 1000+n = bit n%16 of variable 170 + n/16 |
| variable 5 | event number, an index into GAVA_Boot's table (`script.md`) |
| variable 3F | time of day, 0-5, from the DS clock |
| 02148164 | items owned: signed byte per item id, 1-510 |
| 02087660 | item table, 24 bytes each: +8 name, +10 description (pointers), +14 most you can own (byte) |
| 02141670 | points, u32 |
| 0207C664 | `$NNN` words, 26h bytes each, value at +10; record 0 is the player's name |
| 02093F70 | text windows, 430h bytes each: +4/+6 origin, +C/+E pen, +14 typed so far, +18 text, +418 text pointer |
| 02090768 | -> +1C script VM: +0 state (0 run, 3 typing, 6 wait for a press, 9 choice), +14 script file, +18 program counter |
| 06001760-0600775C | text layer of the touch screen, 32x24 tiles, 4bpp |

**Which text window** (number in the array at 02093F70, measured): 0 events and the talk box (16,256 224x96, set up by
02033070); 16 title and system dialogs; 17 memo dialogs, cooking, snack search, dress-up name line, password message
line; 18-20 the three save slots. The speech balloon of furniture, planting, harvest, cooking and snack search is one routine: 0205F294 sets the text (Shift-JIS,
**at most 126 bytes; longer text is dropped without a message**), 0205F2DC shows it.

| Flags | What |
|---|---|
| 1245-125C | mini-games, three flags each: unlocked, new, cleared |
| 100E | the field is open |
| 1021, 1023, 102F-1035, 104B, the mini-game flags; variables 29, 2C | shop stock: each item in overlay 7's lists (code 02149AE4) names one. A shop with nothing unlocked, or with everything bought (02149874), doesn't open and shows a notice instead |
| 125D-1290 | the 52 recipes (table 0214F7E0, overlay 6) |

## Scenes (ids at 02093944)

2 room, 3 dress-up, 4-11 mini-games (4 rice balls, 5 pizza, 6 pancakes, 7 apple pie, 8 dango, 9 toast, 10 snack search,
11 melon bread), 12 game menu, 13 field, 14 planting, 15 deco memo, 16 furniture, 17 events, 18 move menu, 19 shops,
20 recycle shop, 21 cooking, 22 password, 23 system, 24 title.

**How the warp gets there:** in the title overlay, starting a new game sets the event (`mov r1, #0` at 0214C3F8) and the
scene to go to afterwards (`mov r3, #2` at 0214C410). warp.lua rewrites both once the overlay is loaded, taps through the
title, and writes flags and items when the title is left, before the next scene reads them. Event number 20h is past the
end of the table, so the event scene ends at once and the wanted scene follows.

**Mini-game goals** (easy level, in each game's overlay): 0214B42A rice balls, 0214B834 pizza, 0214C854 melon bread. Set
to 0 while the game loads, any score wins; the apple pie's 0214C8C4 is read too early for that and still loses.
The rice balls are shuffled by the clock, so the same taps give a different score each run, and clearing the board (360
points) wins whatever the goal. 0214B428 is the number of turns (7): set to 1 the game is always lost.

**Telling screens of one overlay apart** (the OK table in warp.lua, picked by okfields.py from two TOUR runs): 0208CAC4 is the
most useful byte; it looks like the number of loaded sprites (guess), so random scenery moves it (a cloud in the field).
0208CBCC is 1Ah while the room or field menu is open. Four pairs of dialogs differ only in their text.

**Best banner:** "Very Well Played!" needs an empty board (table 0214C318 in ov015); result banner table in ARM9 at
020680F4: mhi015 lost, mhi013 won, mhi014 best. `game_omusubi_best` changes the 1 at 0214961C to 2.

**Pictures a scene can't reach** (bonus, fever, seconds lost, notices of one point of the story, a second DS): put the name
pointer of the hidden texture into the layout record (44 bytes, name pointer first) of one that does show, or change the
digits of a file name written out in code (ov001). The game then draws it itself. See the scenes with such a `poke`.

**Field signs:** tap a planted plot in the field; the top screen shows its sign. The planting scene returns to the scene it
was opened from, so those scenes go in by the field's own menu.

**Only with a save present:** the save's own dialog (play, copy, delete) and the title menu (play, games, memo,
password). Boot a save with `emu.py --sav work/saves/edit_full.dsv --route-str`:
- save dialog: `600 -;6 t128,60;120 -;6 t128,60;120 -;6 t128,60;120 -`
- title menu: the same, then `;6 t56,140;200 -`
- into the game: the same, then `;6 t32,130;500 -`

**Not reachable:** wireless exchange past its first question (needs a second DS).

## Save layout (verified: marker values written to RAM, saved by the game, found in the file; load routine 02031FA0-02032270)

Three slots of 2800h bytes at 800, 3000 and 5800, each mirrored 8000h higher.

| Offset | What |
|---|---|
| 0 | `0MAK` |
| 4 | u32: Internet checksum (02016510) of the halfwords from 8 to the end of the slot |
| C | player's name, UTF-16, up to 7 characters |
| 40 | points, u32 |
| 1480 | items owned, byte per id |
| 17C0 | variables 14-2C, 4 bytes each (read as a signed byte) |
| 1958 | variables 2D-1AF, 4 bytes each (read as s16); flags are in here, from variable 170 |
| 1F64 | `$NNN` values 1-50, 10h bytes each, UTF-16 |

Variables 0-13 are not saved, and 5, 1299-129C and 3F are reset on load.
`save.py` edits all of these; `scene_states.py --sav-cases` proves an edited save reaches the room.
