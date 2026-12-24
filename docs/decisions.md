# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D7 come from the owner's harness prompt (pre-set answers for every one-shot run); D4 is the skill's default.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Default: engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved; go through every checkpoint without asking. |
| D8 | 2026-12-23 | Speech tics かも / ダス / かな / なの | all romaji, all translated, mixed | Mixed, chosen by the agent under D6: Kamo "maybe" and Kana "I wonder" carry the "vague life" joke, so they are translated; ダス and なの have no meaning, so they stay "dasu" and "nano". The names stay romaji and the opening explains them once. Easy to veto before release: say so. |
| D9 | 2026-12-23 | English title | romaji only, translated subtitle | "Kamonohashikamo. A Guide to the Vague Life" (no official English title found). Agent's choice under D5/D6. |
| D10 | 2026-12-23 | Item and snack names wider than their list | abbreviate, drop "Sticker", condensed letters, patch the list | Agent's choice under D4: names over the box are drawn in a condensed copy of the game's own letters (`tools/insert.py`, NARROW), and the selling list puts the count left of the price. Only "Side Kappa Kamo Sticker" is still shortened. |
| D11 | 2026-12-23 | Graphics words that don't fit in full | smaller letters, shorter word | Shorter word, agent's choice: "Store" for Convenience Store (Travel menu, shop banner), "Berry" and "Azuki" on the 32-pixel field signs, "/" for month and day, "Furn." on a 26-pixel tab (whole word: 2.5 pixels a letter; broken in two lines: unreadable), "Received" under the memo menu's icon, "GO!" / "End" / "Too BAD!" for animated letters. |
| D12 | 2026-12-23 | はんたい (characters dressed as each other) | Opposite, Swapped | "Swapped" (agent). |
| D13 | 2026-12-24 | Deco Memo text (vertical in the original) and the keyboard's first page | keep, change | Agent's choice under D4/D6: memos are written left to right, the keyboard opens on ABC (it kept its kana pages, the passwords need them). |
| D7 | 2026-12-23 | Existing saves / review agent | user saves; review agent | No saves provided: build the debug tool. Review agent `claude:claude-opus-5-6:high` (harness setting; wins over other entries here). |
