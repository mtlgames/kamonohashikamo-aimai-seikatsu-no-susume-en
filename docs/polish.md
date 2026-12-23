# Polish list

Minor findings of the reviews. Applied ones went straight into `script/` and `gfx/`; ticked lines here were left as they are, open
ones wait for phase 7 (its check wants every line ticked). Text goes in with `tools/batches.py fix`; measure a line first with
`tools/batches.py fit "text" --id ID` (the suggested lines are not measured), then review the changed chapters again.

- [x] GAVA_aitu_kamo:28CD, 2926, 29F2, 2A32 - "Miss A" / "Boy B" for A-ko-san / B-kun - waived: honorifics stay (D1)
- [x] GAVA_aitu_no:159C - "so good" for "such a good kid" - waived: two reviewers wanted opposite wordings
- [x] GAVA_ending:021E - "Na~!?" could be a plain cry - waived: the Japanese is the same as the name, and Na~ speaks two lines earlier
- [x] GAVA_testEvent0:0049, GAVA_tokutest:0049 - "Berry Cake" for strawberry cake - waived: unused test scenes, the choice box holds 112 px
- [x] item:0275.name - "Side Kappa Kamo Sticker" for Sideways - waived: 4 px too wide even in condensed letters

## Pictures (review of phase 6)
- [ ] menu/idi100, idi104, idi106 (`gfx/shop.tsv`) - the clear rectangles are wider than the English and cut straight edges into the art (table legs, tulips, Kana and the gift bag) - smaller rectangles, `clear .. from`, or `fill`/`pen` as in `gfx/shop-notice.tsv`
- [ ] menu/pai003, pai006 (`gfx/password.tsv`) - cut edges on the crown and the apple beside the text - same fix
- [ ] mini/pzi001__pzi001_01 (`gfx/mini-pzi.tsv`) - "Feed it pizza": "it" reads as the pizza - "...let go to launch! Feed Kamonohashikamo pizza until you pass the target points!", if it fits
- [ ] mini/hoi005, omi004, pzi015 - "Tries Left ... times" repeats the unit and gives "1 times" - drop "times" where the label says "Tries Left"

## Text (review of phase 6)
- [ ] GAVA_aitu_no:138C - the joke is that for Kamo it is always autumn, the season of appetite - "For Kamo, it's always the hungry season, nano."
- [ ] GAVA_aitu_no:1ED9 - No~ carries a weight on the head, "head feels heavy" reads as a headache - "It's heavy on No~'s head, nano~!"
- [ ] GAVA_aitu_na:192E - "again another time" says it was already shown - "Na~ will show you some other time, nano~!"
- [ ] GAVA_aitu_no:053D - asks whether $402 is good at running (see 0524), not who is - "If we play tag, we'll find out if $402 is good at running, nano~!"
- [ ] GAVA_aitu_das:2C1F - "Just a dash, dasu." drops "you make a sound between" - "For the "a" in "apple," make a sound between "ah" and "eh," dasu.", keeping the setup for the next joke
- [ ] GAVA_aitu_kana:16E0 - mitsu is the apple's sweet core - "full of sweet nectar"
- [ ] GAVA_aitu_kana:181F - "while dreaming", not two habits - "While dreaming, Kamo often goes munch-munch on Kamo's own fingers, I wonder."
- [ ] GAVA_aitu_das:06E2 - "Those words" for one typed word - "That's a word that carries the weight of life, dasu."
- [ ] GAVA_mg_om:0031 - grants Kamo's request to eat one - "Sure, dasu."
- [ ] item:0177.desc - "a gorgeous kind of fit" is garbled - "Training gear. Get fit in gorgeous style!"
- [ ] item:0470.desc - "trial snack" reads as a free sample - "An experimental snack of chili pepper and wasabi"
- [ ] item:0052.desc - hosting, not announcing - "Great for hosting a party or wedding"
- [ ] GAVA_aitu_no:05BE - "is" clashes with a plural typed word ("Ghosts is nothing...") - "Scared of $303? No way... ............"
- [ ] GAVA_aitu_no:1A8E - "melon bread dance" - "Melon Bread Dance" (glossary)
