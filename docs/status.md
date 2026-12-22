# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build: next, not started. Phases 0 (setup), 1 (recon) and 2 (debug tool) passed 2026-12-23. `build.py` still copies the dump unchanged.
- **Done:** recon, in `docs/re/` (start at its README): script format with 0 parse errors over 42 files, every ARM9/overlay string with its pointers, text engine and fonts, memory map and free space, archive and texture formats, graphics-text survey (`docs/re/graphics.tsv`, 357 textures). `tools/phase1_check.py` reruns it (about 25 s).
- **Debug tool** (commands in `AGENTS.md`, addresses and save layout in `docs/re/debug.md`): `warp.lua` lands on 99 scenes by name from a cold boot (every event, menu, shop, list, item card and mini-game with its result); `strview.py` shows any of the 3,079 strings in a game box, one shot each; `save.py` edits saves. The phase check uses `--resume`: it only reruns scenes older than the build, so drop that flag to force all of them.
- **Size of the job:** 2,486 script messages and 39 choices with 96 options (47,000 characters; 2,477 different strings), about 1,080 ARM9/overlay strings (16,800 characters, mostly 512 items with descriptions), 357 textures.
- **Good news for the engine:** variable-width text needs only new advances in `kamo.NFTR` (seen working in the opening); the font already has handwritten Latin letters. Missing: a glyph for U+0020.
- **Next:** phase 3: `build.py` unpacks and repacks the ROM (scripts, ARM9, overlays, fonts, archives) and gives back the same bytes. Then phase 4, extract. Limit to remember for the translation: balloon notices (furniture, planting, harvest, cooking) hold at most 126 Shift-JIS bytes; longer text is dropped silently.
- **Open bugs:** none.
- **Not reached by the debug tool:** wireless memo exchange past its first question (needs a second DS); talking to a character in the room (its lines are in the scripts, so the string viewer shows them); the win screen of six mini-games (same screen as the two that are covered). The title menu and the save dialog need a save: routes in `docs/re/debug.md`.
- **Not verified:** the items marked guess in `docs/re/`, above all free RAM for longer ARM9 strings (needed in phase 5), and whether anything outside texture files draws Japanese (phase 5 marker tour). Keyboard input in the DeSmuME GUI (`tools/desmume/desmume-qa/DeSmuME.exe`): injected test keys never reached any window on this desktop, scripted input works. The dump's SHA-1 was not compared with No-Intro.
- **Waiting on the user:** when convenient, open that DeSmuME GUI, load the ROM and check that Enter/X respond (needed only for playing by hand).
