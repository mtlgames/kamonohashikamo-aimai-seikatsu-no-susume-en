# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- setup.md: checking GUI keyboard input with injected keys (`keybd_event`) can be inconclusive: on this desktop `GetAsyncKeyState` never saw an injected key, F15 included. Test injection on its own before blaming the emulator.
- setup.md: `setup_repo.py` on Windows stages `tools/hooks/pre-commit` as mode 100644; `git update-index --chmod=+x` it so Linux clones run the hook.
- platform-nds.md: a game whose 2D is all textures (BMD0/BTX0 in archives) can be surveyed statically: decode every TEX0, dedupe, read contact sheets. 2,253 textures fitted on 24 sheets and found 357 with text, before any tour.
- platform-nds.md: script VMs may keep the instruction length in the opcode word (high byte = words): check that before working out argument counts from the interpreter.
- platform-nds.md: before planning a VWF hook, edit the CWDH advances in the NFTR and look: some games already honour them and only ship every advance at the cell width.
- platform-nds.md: numpy decoding of A3I5/A5I3 alpha (`index * 255 // 7`) overflows uint8 silently and gives washed-out textures; widen first.
- graphics.md: `ocr_jp.py` flagged about 60 text-free pictures as 1-2 hanzi among 2,250 textures and showed no missed text: use it as a cross-check on a hand-read list.
- emulator-qa.md: a string viewer must compare the text in RAM with the ROM's text for that id before counting it as shown. Ours skipped a file load, read one file's offsets out of another, and logged about 25 strings as shown with the wrong text; one empty box gave it away.
- emulator-qa.md: a failure that repeats at the same string is state, not a race: rerun the same batch with a per-frame log of the text window before adding a retry.
- emulator-qa.md: let the warp call `L.stop()` at SCENE_OK: short-lived notices are still on the final shot, and the frame budget only matters for a warp that fails.
- pipeline.md: write the script serializer in the identity phase and let it raise on any operand that is not a string start. It exposed a wrong opcode note (a choice's first number taken for its option count) that a parse-only check with 0 errors had passed.
- platform-nds.md: ndspy's code compressor gave retail-size output for ARM9 and all 25 overlays, but other bytes: Nintendo's packer leaves garbage in the footer padding. Keep the dump's bytes for sections nobody edited, and prove the compressor by booting a ROM with everything recompressed.
- pipeline.md: a pytest failure whose traceback holds an `NintendoDSRom` spends about 20 s printing 64 MB; use `--tb=short`.
- emulator-qa.md: a DS game can seed its random numbers from the clock, and DeSmuME uses the host's: a warp that passed once may fail the next run. Repeat luck-based scenes about 6 times with staggered starts, pin the outcome (turn limit, goal), and leave score or rank bytes out of the proof.
- pipeline.md: test the coverage scan's own sensitivity: run it with no known ranges and count how many extracted strings it finds. Ours found 1,102 of 1,133; the rest were 1-2 kana words and strings without kana, which need the pointer route.
- pipeline.md: a kana filter in the string finder skips real strings that hold only kanji, `×` or full-width letters (夜, `×%d`, `Ｘ%d`: 20 here). List every pointed string it rejects and sort them by hand once.
- pipeline.md: character speech endings (かも, ダス, かな) prove a guessed speaker opcode: count endings per speaker tag.
- pipeline.md: one pytest process per test file, side by side, roughly halves the pre-commit check.
- emulator-qa.md: a menu that ignores taps can be an empty shop. Look for the game's own "nothing in stock" check and set the unlock flags it names, not only money and items.
- graphics.md: view a banner that is stored in pieces joined as the model shows it, not as raw texture: half-erased faces passed a review because the raw pieces look like scraps anyway.
- graphics.md: Japanese letters over a character hide art that is nowhere in the ROM. Set the English on the same lines and the same side, so its outline covers the same pixels, and redraw only the gaps (polygon and line operations).
- translation.md: "same Japanese = same English" also hits short choices (あげる: give / use on a plant). List every choice whose Japanese appears in several scenes and check the question before each one.
- graphics.md: art hidden behind letters: clear only the letter pixels grown by their halo (not a rectangle), then redraw the lines; a second texture with the same drawing at another scale shows the hidden part.
- pipeline.md: NDS write check: diff the decompressed ARM9 and overlays against ranges recomputed from the dump (strings with padding, pointers, patch words); an added ARM9 section also changes the autoload list start/end and compressed end in the start-up code.
- emulator-qa.md: the DS clock runs on the host's time, so every tour draws another clock, sky and character pose: the sheets' pixels all change and qa_gate.py drops every verdict. After a small fix re-run only the scenes it touches and keep the other shots.
- emulator-qa.md: 0xC0000142 (desktop full) made whole tour blocks fail at once with no shot. Rerun just those blocks, with fewer jobs in parallel, before building sheets.
- graphics.md: a model may draw the first columns of a texture again, mirrored, as its right edge (`tools/uv.py FILE`): one antialiased pixel of a label in them shows as a stray stroke on the other side.
- emulator-qa.md: Git Bash turns an argument that starts with `/`, such as `--only '/(game_)'`, into a Windows path: the filter matches nothing and "0 of 0 shots" exits 0. Start the regex with `^`, and read the count.
- graphics.md: a label box that runs past the texture's edge cuts the last letter without an error ("Kamo" read "Kamc"): keep x + width inside the texture.
- emulator-qa.md: a scene with walking characters can hide what it should show (a tap on a crop hits the character in front): look at such shots before sending the sheets to review.
