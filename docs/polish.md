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

## Review of phase 7 and second review of phase 6 (done in phase 7)
- [x] mini/mgi003 to mgi010 (`gfx/mini-menu.tsv`) - pieces of the Japanese under the icons - labels cleared by outline colour (`letters`), the art under them drawn again
- [x] mini/mgi013 to mgi018, api001, hoi001, mei001, pzi001 - torn art behind the game titles - copied from the same drawing in the sister banner (`clear ... from X,Y ID`), the rest drawn again
- [x] mini/mgi019 to mgi023, menu/pai004, syi001, syi002, tyi014 to tyi023, idi108, idi138 to idi153, cook/coi001, coi002, saien/ami018, sai033, sai035 - holes, flat cuts and smears - only the letters cleared, the art drawn again
- [x] mini/odi005, mei003, toi003, api005, hoi006, osi004, mhi029, mhi031, mhi035 - counter shapes cut flat on the right - drawn whole
- [x] menu/idi003, idi004, idi006 to idi008 (`gfx/move.tsv`) - grey smears of the `mix` clear - letters cleared, border and art drawn again
- [x] mini/hoi013 - "times" after a count that may be 1 - "done", right for every number
- [x] mini/hoi016 and 12 others with a wide outline - see-through dot in "o" and "e" - `tools/gfx.py` fills the whole outline
- [x] GAVA_aitu_kamo:0650, 065B - "Momomo!?" where the Japanese has only a question mark - "Mo......... Momomo?", "...Momo?"
- [x] ov002:02150420 - empty English - waived: a date format of numbers only ("%02d/%02d/%02d"), the game keeps its own
- [x] menu/idi154 to idi159 - sticker tabs cut in a straight line above the label - body, feet and white border drawn down to the label
- [x] mini/api001__api001_00 - flat patch on the pie - lattice drawn on
- [x] mini/hoi006 - "times" lies over the right end of the number oval - waived: the target is a two-digit number; look at it in play in phase 8
- [x] menu/idi003, idi004, idi008, idi100, idi104, idi139, idi140, idi152, tyi021, syi001, syi002, pai004, mini/hoi001, mgi003, mgi009, mgi013, mgi015, mgi021, mgi023, mhi014_02, mhi029, mhi031, mhi035, osi004, pzi001_00, saien/sai030, sai032, sai035, sai036 - single rough pixels in the redrawn art or 1 to 4 px of spacing - waived: the review agent saw them only enlarged
- [x] mini/hoi005, api005, mei003, odi005, toi003, pzi015 - white dot between the star and the label - waived: it is the panel's own white frame
- [x] `tests/test_english_build.py` skipped the script files - it compares every script's instructions, labels and strings now
