# Polish list

Minor findings of the reviews. Applied ones go straight into `script/` and `gfx/`; a ticked line says what was done, or why it was
left as it is. Text goes in with `tools/batches.py fix`; measure a line first with `tools/batches.py fit "text" --id ID`, then review
the changed chapters again. The checks of phases 7 and 9 want every line ticked.

- [x] GAVA_aitu_kamo:28CD, 2926, 29F2, 2A32 - "Miss A" / "Boy B" for A-ko-san / B-kun - waived: honorifics stay (D1)
- [x] GAVA_aitu_no:159C - "so good" for "such a good kid" - waived: two reviewers wanted opposite wordings
- [x] GAVA_ending:021E - "Na~!?" could be a plain cry - waived: the Japanese is the same as the name, and Na~ speaks two lines earlier
- [x] GAVA_testEvent0:0049, GAVA_tokutest:0049 - "Berry Cake" for strawberry cake - waived: unused test scenes, the choice box holds 112 px
- [x] item:0275.name - "Side Kappa Kamo Sticker" for Sideways - waived: 4 px too wide even in condensed letters

## Pictures (review of phase 6, done in phase 7)
- [x] menu/idi100, idi104, idi106 (`gfx/shop.tsv`) - cut edges in the art - only the Japanese letters and their halo are cleared now, the lines behind them are drawn again
- [x] menu/pai003, pai006 (`gfx/password.tsv`) - cut edges on the crown and the apple - each rebuilt from the other (the same drawing, pai006 at 0.88 size)
- [x] mini/pzi001__pzi001_01 (`gfx/mini-pzi.tsv`) - "Feed it pizza" - "let go to launch! Feed Kamonohashikamo until you pass the target points!"
- [x] mini/hoi005, omi004, pzi015 - "Tries Left ... times" - "times" dropped, the oval drawn whole; hoi006 keeps "Target ... times"

## Text (review of phase 6, done in phase 7)
- [x] GAVA_aitu_no:138C - always autumn, the season of appetite - "For Kamo, it's always autumn, the season for eating, nano."
- [x] GAVA_aitu_no:1ED9 - reads as a headache - "No~'s head is so heavy, nano~!" (opens its talk, so "it's heavy on" pointed at nothing)
- [x] GAVA_aitu_na:192E - "again another time" - "Na~ will show you another time, nano~!"
- [x] GAVA_aitu_no:053D - whether $402 is good at running - "find out if they're good at running" (a name code the Japanese lacks is not allowed)
- [x] GAVA_aitu_das:2C1F - the sound between - "For the "a" in "apple," mix "ah" with "eh." Just a dash, dasu."
- [x] GAVA_aitu_kana:16E0 - "full of sweet nectar"
- [x] GAVA_aitu_kana:181F - "While dreaming, Kamo often munches on Kamo's own fingers, I wonder."
- [x] GAVA_aitu_das:06E2 - "That's a word that carries the weight of life, dasu."
- [x] GAVA_mg_om:0031 and its twin GAVA_mg_ap:0091 - "Sure, dasu."
- [x] item:0177.desc - "Exercise gear. Get fit in gorgeous style!" (as item 0176)
- [x] item:0470.desc - "An experimental snack of chili pepper and wasabi"
- [x] item:0052.desc - "Great for the MC at a party or wedding"
- [x] GAVA_aitu_no:05BE - "Scared of $303? No way... ............"
- [x] GAVA_aitu_no:1A8E - "Melon Bread Dance"
