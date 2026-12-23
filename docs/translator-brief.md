# Translator brief - Kamonohashikamo. Aimai Seikatsu no Susume (NDS, 2009)

You translate part of the Japanese script of a San-X character life sim into English for a fan patch: a cosy, silly game
about living with a platypus who says "maybe" about everything, a platypus cook, a hedgehog and twin ducklings.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset 1 and limit 150); a whole read without a limit comes back cut.

## Read first
1. `docs/style-reference.md` - the voices, the speech tics, what each `$NNN` stands for, approved example pairs.
2. `glossary.md` - rulings and style rules at the top, binding terms below; `build/terms_<batch>.txt` lists the rows your batch uses.
3. `docs/synopsis.md` - who is who and the threads that run through several batches (dialogue batches only).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. `[n]` is a line break of the Japanese box: read across it, it often cuts a
sentence. Box: message = dialogue, choice = an answer the player taps, item_name, item_desc, dialog/balloon/memo_* = system
notices. Limit = letters per line x lines: 25x4 means about 95 letters in all, name tags count as 11. Lines are in story
order and consecutive boxes often form one sentence. The text is almost all hiragana: read it aloud, watch for homophones.
A line that occurs several times with the same speaker is listed once, where it occurs first.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `~`; plus the symbols of the source
(★ ♪ ∧ △ □ ◇ 〇 ×). **Write no line breaks:** the tool wraps the lines evenly. Put `[n]` only where a break must fall (a
list, a poem, a paragraph under a heading). If the Japanese starts with `[n]`, the English starts with `[n]` too (it is
added below the message still on screen, so keep the message before it to one line and this one to three).

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id ID`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes). Natural spoken English, short words: children play this.
- Every speaker keeps the tic (style-reference). The check requires it wherever the Japanese has it.
- Keep the rest of the voice too: drawn-out words ("Sooo good"), cries, stammers ("W-Wait"), Kamo's pompous moments.
- Use names and terms exactly as in the glossary. Never abbreviate to fit. If a line can't fit without losing meaning,
  keep the meaning, cut padding, and report it as `LONG: id`.
- Honorifics kept (-san), Western name order.
- `$NNN`, `@cNN`, `%s`: copy every one, as often as the Japanese has it. No a/an before `$NNN`, no plural or tense on it.
- Pronouns: never he/she for the five characters, the player, the sparrow or $402 / $502: use the name, "they", or rephrase.
- System notices: "Don't turn off the power or remove the Game Card." Same Japanese wording = same English wording.
- `ですか/ダスか` with a rising verb is often an offer ("Want to eat some, dasu?"), not "Do you eat?".

## Consistency
Items, stickers and foods named in dialogue use the item's own English name: `grep` the Japanese in `work/tl/b018.tsv` to
`b024.tsv`, then the same id in the `.out.tsv` beside it (sticker names: b021). Look them up right before you write the line.
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
