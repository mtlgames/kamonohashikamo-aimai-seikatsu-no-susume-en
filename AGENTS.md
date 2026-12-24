# Kamonohashikamo. Aimai Seikatsu no Susume (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 build.py`        -> build/kamonohashikamo_en.nds (checks the dump against `rom.sha1` first)
- Marker:   `python -X utf8 build.py --marker` -> build/marker.nds (every text as its id); `--qa FILE` (id, tab, text) -> build/qa.nds
- Widths:   `python -X utf8 tools/boxcheck.py` (gate: `docs/boxes.tsv`, English against its box); `boxcheck.py fit GROUP "text"` for one text
- Text:     `python -X utf8 tools/batches.py fix FILE [--dry]` (id, tab, English; writes twins and line breaks too), `fit "text" --id ID`, `check`
- Pictures: `python -X utf8 tools/gfx.py draw GROUP` after editing `gfx/GROUP.tsv`; `sheet GROUP --out FILE.png` (original beside English), `check`
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kamonohashikamo_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kamonohashikamo_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='shop_deco_item'" --frames 2000 --sheet` (scene names: `tools/debug/scenes.tsv`; many in one run: header of `warp.lua`); never ask the user to play to a scene
- States:   `python -X utf8 "$(python tools/skill.py)/scripts/scene_states.py" regen tools/debug/scenes.tsv --rom build/kamonohashikamo_en.nds --warp tools/debug/warp.lua --out work/states --jobs 6` (every scene from a cold boot, with state and shot)
- Strings:  `python -X utf8 tools/debug/strview.py build/kamonohashikamo_en.nds --out work/qa/strview [--ids REGEX]` (any string id in the game's own box, one shot each)
- Tour:     `python -X utf8 tools/debug/tour.py ROM --out DIR [--only REGEX] [--jobs 4]` (every scene, a few long runs; `--list` rewrites `scenes.tsv` after a change to `warp.lua`)
- Stress:   `python -X utf8 tools/debug/stress.py ROM --out work/qa/stress` (widest names, biggest numbers, empty saves)
- Coverage: `python -X utf8 tools/debug/gfxcover.py paint`, tour `build/painted.nds`, then `gfxcover.py map DIR..` (which redrawn texture shows in which scene)
- QA gate:  `python -X utf8 tools/qa_sheets.py` (sheets from the shots), then `qa_gate.py` and `vqa.py` as in `docs/status.md`
- Saves:    `python -X utf8 tools/debug/save.py IN.dsv [OUT.dsv --name .. --points .. --items ..]`; start from a save the game wrote
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` (every gate, patch, verify, zip in `release/`; `--force` replaces that version; never publish without the user)

## Paths
- Original ROM: `rom/Kamonohashikamo. - Aimai Seikatsu no Susume (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (qa-5, gitignored; version and URL in its `SOURCE.txt`; refetch: `fetch_emu.py desmume --version qa-5`). Savestates: `work/states/`.
- Text: `script/*.json` (jp + en per id; ids and fields: header of `tools/extract.py`; `extract.py check` compares it with the dump). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>`, never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`); reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- Emulator slots are shared with other repos on this machine: `emu.py` waits for a free one. Don't raise `EMU_SLOTS`; run long jobs in the background.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
