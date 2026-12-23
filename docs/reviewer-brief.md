# Translation reviewer brief - Kamonohashikamo. Aimai Seikatsu no Susume

You review one or more batches of a JP->English fan translation. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, width, glossary spellings and the speech tics: judge
translation quality. Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes
  (Read with offset and limit 150), until you reach its last line, `## END - N entries`; state N in your report.
  `[n]` = line break. The text is almost all hiragana: watch for misread homophones.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voices, what each `$NNN` stands for), `docs/synopsis.md`.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; Grep `glossary.md` for a name before calling it unlisted.
- Jokes and wordplay that lost their punch; abbreviated names or terms; phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row. The tics are a ruling: don't flag "maybe", "dasu", "I wonder",
  "nano" for being there; do flag one that makes the sentence unreadable or says the opposite of the Japanese.
- Pronouns: he/she for one of the five characters, the player, the sparrow, $402 or $502.
- Typed words `$NNN`: does the line still read when the word is "pizza", "my homework" or "Mr. Smith"?
- Naturalness: a child should understand it at once.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened, joke dead)
#### Minor (style - these are deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN` (the full new line, about 95 letters at most in a message, no line breaks).
### Assessment
Approved | Needs fixes - one sentence why.
