# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: next, not started. Phase 0 (setup) passed 2026-12-23. `build.py` still copies the dump unchanged.
- **Done:** hooks and guard (in-session canary blocked), `tools/check.py`, `build.py`, DeSmuME QA fork qa-5 with `emu.py --selfcheck` ok on the original dump, xdelta3, boot route to the title screen, decisions and glossary rulings.
- **Next:** phase 1: earlier patches and docs, file system survey, text encoding, pointers, control codes, compression, font, graphics-text survey. Header facts are in `docs/re/README.md`.
- **Open bugs:** none.
- **Not verified:** keyboard input in the DeSmuME GUI (`tools/desmume/desmume-qa/DeSmuME.exe`). Injected test keys never reached any window on this desktop, so the test says nothing about the emulator. Scripted input works. The dump's SHA-1 was not compared with No-Intro.
- **Waiting on the user:** when convenient, open that DeSmuME GUI, load the ROM and check that Enter/X respond (needed only for playing by hand).
