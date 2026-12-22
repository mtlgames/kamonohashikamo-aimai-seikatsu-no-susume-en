# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: next, not started. Phases 0 (setup) and 1 (recon) passed 2026-12-23. `build.py` still copies the dump unchanged.
- **Done:** recon, in `docs/re/` (start at its README): script format with 0 parse errors over 42 files, every ARM9/overlay string with its pointers, text engine and fonts, memory map and free space, archive and texture formats, graphics-text survey (`docs/re/graphics.tsv`, 357 textures). `tools/phase1_check.py` reruns it (about 25 s).
- **Size of the job:** 2,486 script messages and 96 choices (47,000 characters), about 1,080 ARM9/overlay strings (16,800 characters, mostly 512 items with descriptions), 357 textures.
- **Good news for the engine:** variable-width text needs only new advances in `kamo.NFTR` (seen working in the opening); the font already has handwritten Latin letters. Missing: a glyph for U+0020.
- **Next:** phase 2: `tools/debug/warp.lua` + `scenes.tsv`. Lead: `GAVA_Boot` picks the event from script variable 0x129A (0 opening ... 13 testEvent1, list in `docs/re/script.md`); find where variables live in RAM through the handler of op 88 (table at 0x0207C02C). Menus, shops and mini-games are one overlay each (`docs/re/strings.md`).
- **Open bugs:** none.
- **Not verified:** the items marked guess in `docs/re/`, above all free RAM for longer ARM9 strings (needed in phase 5), and whether anything outside texture files draws Japanese (phase 5 marker tour). Keyboard input in the DeSmuME GUI (`tools/desmume/desmume-qa/DeSmuME.exe`): injected test keys never reached any window on this desktop, scripted input works. The dump's SHA-1 was not compared with No-Intro.
- **Waiting on the user:** when convenient, open that DeSmuME GUI, load the ROM and check that Enter/X respond (needed only for playing by hand).
