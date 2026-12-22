# Kamonohashikamo. Aimai Seikatsu no Susume English translation

Unofficial English fan translation of **Kamonohashikamo. Aimai Seikatsu no Susume** (かものはしかも。 あいまい生活のすすめ;
Nintendo DS, ASCII Media Works, 2009): the source text and tools that build the patch.

**In progress: no patch has been released yet.** This repository holds no game data you can play; you need your own dump
of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, items, system messages | Not started |
| Title screen, logos, graphics with text | Not started |

Current progress: `docs/status.md`.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English (added with the text extraction). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/kamonohashikamo-aimai-seikatsu-no-susume-en
cd kamonohashikamo-aimai-seikatsu-no-susume-en
# copy your dump to: rom/Kamonohashikamo. - Aimai Seikatsu no Susume (Japan).nds
#   (67,108,864 bytes, SHA-1 c52679f9ae1e2d40c5fc11679625db49907691c1; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/kamonohashikamo_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to its original rights holders and is
included only so the translation can be checked against it. Kamonohashikamo is (c) San-X; the game is (c) San-X and ASCII
Media Works. This project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
