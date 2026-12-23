# Graphics and graphics text

The survey is `graphics.tsv`: 357 textures with Japanese on them (`id` = `<folder>/<file>__<texture>`, `group`, Japanese
text). `tools/gfx_survey.py` checks it: every row exists and no unlisted texture repeats a listed image.

**How it was made** (static, complete for the file system): `tools/tex.py export` decodes all 2,253 textures in the ROM
(no decode errors), `tools/texsheet.py` lays every distinct one out on 24 sheets, all 24 were read, and `ocr_jp.py` ran over
every texture: each extra hit it gave was a picture without text. Screens seen in the emulator (title, save files, opening)
match their textures. Not covered: drawing the game might do outside texture files; phase 5's marker tour checks that.

## Formats (verified: all files parse, the sheets show clean pictures)

- **Archive** (`acc chara cook deco event icon kbd menu mini saien/*.bin`, `param.bin`): u32 count, u16 0x20, u16 0x20, then
  32-byte entries `{u32 offset, u32 size, char name[24]}`. Members: `.mdl` BMD0, `.tex` BTX0, `.mot` BCA0, `.mta` BTA0,
  `.mtp` BTP0, `.mat` BMA0. Not compressed.
- **All 2D art is textures on 3D models**, both screens. TEX0 formats used: 5 (4x4 compressed, most backgrounds and
  icons), 1 (A3I5, most labels), 2, 3, 4, 6. An importer needs encoders for all of them, format 5 included.
- Models map parts of a texture to polygons, so a label can be **cut and packed**: `mini/mgi011`-`mgi018` and `chara/iti001`
  hold a banner in three pieces, turned 90 degrees; `menu/idi009`, `idi131`, `idi142`-`idi146` and `cook/coi021`, `coi022`
  repeat strips of the notice for its right and bottom parts. `mini/???001_00` titles run on to a second row. Read
  the UVs in MDL0 (or shoot the screen) before drawing.
- The same image is often stored twice (`deco/dmi016.bin` has it in two members): change every copy, `tex.py` prints one.

## Groups

| Group | Rows are |
|---|---|
| logo | the game logo (7) and the San-X company name; D5: kept only without an official English logo |
| title, system, password, move | title menu, save and return, password screen, travel menu |
| shop, shop-notice, shop-category | shops |
| keyboard | text entry |
| mini-common, mini-menu, mini-*xxx* | mini-games; `*_01` and `*002` are the rules pages (long text) |
| field, cook, room, item, icon, deco | the rest of the menus |
| event | the press-conference banner in the melon bread event |
| scenery | text on objects: `賀正` scroll, the はたけ sign, the magazine poster キャラぱふぇ, a wall menu |
| placeholder | leftover development pictures (`tyi003`, `api003`, `omi003`); translate only if a tour shows them |

Never named by ARM9 or an overlay (the names are plain strings, only `%s` paths are built from them), so never shown, drawn in
English all the same: `tyi003`, `idi132`, `moi009`, `moi010`, `mhi016`, `mhi017`, `iti014`, `iti015`, `api003`. Every other row was seen
in the running game: `tools/debug/gfxcover.py` paints each texture in its own colour and names the scene it shows in.

Already in English: `ABC` tabs, `KAMO`/`DASU` name plates, `AM`/`PM`, `OK`, `TANE` seed packets, company logos.
