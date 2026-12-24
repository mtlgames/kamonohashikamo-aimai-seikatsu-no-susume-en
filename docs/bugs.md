# Playtest report lines and rulings

Release-candidate playtest, 2026-12-24: five agent playtesters on build `3af4fcd4`, reports in `work/play/p*/report.md`
(gitignored). No blocker, no Japanese left, no text out of its box. Chapter 10 of the synopsis (development leftovers) can't be
reached in the game. The testers' saves had story flags set by hand (`work/saves/play_full.dsv` alone stays in the tutorial: it
already holds 99 rice balls), so the order of the talks may differ from a normal game; the clock said December 24, so many talks
were Christmas ones. Lines nobody met in play were seen in the string viewer and read in the story pass.

| Chapters | Played |
|---|---|
| Opening, first talks and tutorials | cold boot, name entry, whole opening, all tutorials to the first snack, save and reload |
| Kamo, Dasu | tutorials, both birthday answers, typed words (one came back in the next talk), dream question, petting Dasu |
| Kana, Na, No | about 85 talks, all three petted, every kind of typed word they ask for |
| Field, items and system | every shop, planting to harvest, cooking, furniture, dress-up, Deco Memo, password, save |
| Mini-game events and ending | all eight events, the "dear friend" branch, ending, credits, after the ending; all eight games |

## Fixed

| Report | Fix |
|---|---|
| Deco Memo: English letters stacked top to bottom, unreadable as a line | Memos are written left to right, 16 letters a line, and the arrow keys follow (`tools/patches.py`). |
| Name, word, memo and password entry open on the hiragana keys | They open on the ABC page. |
| Keyboard tabs read "Hirogana", "Katokana" | Redrawn wider and thinner. |
| Na~: tap "Menu", then "Deco Memo"; the icon says "Memo" | The talk says "Memo". |
| First save: "Save your progress over the "New Game" slot?" | "... in the "New Game" slot?" |
| Dasu, second time: "To pet someone..." / "Touch someone, ..." | "...touch them, then slide ..." |
| Snacks "open" games | "unlock" |
| Ending: Kana gasps "Na~!?", a duckling's name | "Whaaat!?" |
| Ending: "And 2 or 3 days later..." | "And a few days later..." |
| Cooking: "You can't carry more of what that mix makes: Rice Ball, dasu." | "That mix makes Rice Ball, dasu. You can't carry any more." |
| Cooking and harvest: "Rice Ball is ready, dasu.", "Strawberry harvested, maybe." | "It's ready, dasu!" / "All harvested, maybe!" and the name |
| Seeds: "A seed for harvesting a strawberry" gives three | "A seed for growing strawberries"; the other seeds alike |
| Store: "No points left to buy more." with points left | "Not enough points for more." |
| Deco Memo: "Your memos show up above!" for the one being made | "Your memo shows up above!" |
| Kana asks the player "What is Alex's hobby?", "Is there anything / Alex is / scared of" | Kana says "you" and adds the name (ten lines). |
| Kamo: "I'll look up how well / Alex and / I get along" | "I'll look up how well we match, Alex, so..." |
| Kamo's dream question, answer "...And Kamo?" | "Do you, Kamo?" |
| Kamo asks for a favorite "saying", the box holds seven letters | "word", and the replies too ("That's a good word, maybe...") |
| Dasu: "In English, minced fish paste is called "fish cake"" | "What they call a "fish cake" is really minced fish paste, dasu." |
| No~: "The path of the contest is a hard one"; necktie "around the head" | "The road to victory is a hard one"; "as a headband" |
| Kana: apples "full of sweet nectar"; "Kamo often munches on Kamo's own fingers" | "have a sweet, honeyed core"; "on a finger or two while dreaming" |
| Na~: Christmas is a fun "festival" | "holiday" |

## Ruled, left as is

| Report | Ruling |
|---|---|
| Save card: the name touches the card's top edge, a row is free below | Same in the original (compared with the same save). |
| Dates as 26/12/24 | The game's own format, year first (`docs/polish.md`). |
| Pancake Making: "1 done" after a catch | The number is any number, so the word can't be a plural ("1 flips"). |
| Comma inside the quotes in one talk, outside in another | The rule in `glossary.md`: outside for menu labels, inside for other quotes. |
| Names of about the same length in normal and in condensed letters in one list | D10. |
| Na~ and No~ ask "What does Alex like?" and say the player's name instead of "you" | Their voice: the ducklings speak of everyone, themselves too, by name, as in the Japanese. |
| "You got a Confused Kamo Sticker", then "you couldn't take it" | The Japanese says the same when 99 are owned. |
| Rice Ball Match goes on after the target is passed | The original's rules. |
