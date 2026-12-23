# Synopsis

Read from the extracted script. The player ($001, a girl or a boy) helps a lost yellow platypus find the way home and
becomes the friend of the household that has just moved in: Kamo (the platypus who says "maybe" about everything),
Dasu (a platypus too, the cook), Kana (a shy hedgehog) and the twin ducklings Na~ and No~. They moved here to look for
the Legendary Melon, because Legendary Melon Bread is said to taste out of this world. There is no villain and no twist:
the days are talks, petting, cooking, gardening, shopping, dressing up and eight mini-games.

Threads that run through several characters' talks (each `scripts:` file is one character's talks, so the same event is
told once per character, on the same day):
- **Typed words** ($NNN, list in docs/style-reference.md): one character asks for a word, the others gossip about it and
  get it wrong. Kamo keeps a secret badly.
- **The baby sparrow** (day_suzeme1-6): Na~ found a chick that fell from its nest; the player names it ($403). Kamo said
  not to touch it, it must learn to fly by itself. The twins show it how to flap; it flies away on day 6. No "he/she".
- **Treasure hunt** (treasure_*): No~ hid a treasure with one of the family; guess who. It is No~'s Taiyaki Diary.
- **Postcards** (hagaki_*): Na~ writes midsummer greeting cards; the text on them is Na~'s voice (nano) though no speaker
  is set. The Taiyaki Diary (T_diary*) is in No~'s voice the same way.
- **Seasons**: New Year (newyear), Setsubun bean throwing (setubun: "Demons out, luck in!", Kamo says it backwards),
  Valentine's Day / White Day (barentain, white), Doll Festival (hina), April Fool's (april), cherry blossoms and Dasu's hay
  fever (sakura), Children's Day (kodomo), Mother's / Father's Day, Marine Day (umi), Tanabata (tanabata: wishes on
  paper strips), summer holidays and ghost stories (natu, kaidan), Respect for the Aged Day (keirou), Sports Day (taiku),
  Shichi-Go-San (sitigosan), Labor Thanksgiving Day (kinrou), Coming of Age Day (seijin), Christmas (xmas), New Year's
  Eve (oomisoka).

The title, かものはしかも。 あいまいせいかつのすすめ, is "Kamonohashikamo. A Guide to the Vague Life".

## Opening
Moving-in day: Kamo asks the way, everyone introduces themselves and explains their names. Kamo tells of the Legendary
Melon.
scripts: gava/GAVA_opening.json

## Kamo
Tutorial (first talk, points, rice ball), Kamo's doubts that the Legendary Melon exists; melon bread restores the hope;
the Legendary Seed. Kamo's dream: to bury the whole body in a giant pizza.
scripts: gava/GAVA_aitu_kamo.json gava/GAVA_aina_kamo.json gava/GAVA_sana_kamo.json gava/GAVA_aike_kamo.json gava/GAVA_sake_kamo.json

## Dasu
Petting and shopping tutorials, cooking hints; Dasu's scary smile and hay fever.
scripts: gava/GAVA_aitu_das.json gava/GAVA_aina_das.json gava/GAVA_sana_das.json

## Kana
Button controls read from an old scroll; apples.
scripts: gava/GAVA_aitu_kana.json gava/GAVA_aina_kana.json gava/GAVA_sana_kana.json

## Na
Deco Memos, the baby sparrow, postcards, janken.
scripts: gava/GAVA_aitu_na.json gava/GAVA_aina_na.json gava/GAVA_sana_na.json

## No
Saving, snacks, the treasure hunt, comedy, fortune slips.
scripts: gava/GAVA_aitu_no.json gava/GAVA_aina_no.json gava/GAVA_sana_no.json

## Field
Talks and notices in the garden.
scripts: gava/GAVA_saien.json gava/GAVA_satu_*.json

## Mini-game events and ending
A scene per snack opens its mini-game; Legendary Melon Bread brings the TV crew; the family packs up to look for the
Legendary Egg Sushi; the epilogue finds Kamo's melon bread phone strap, and they come back to stay.
scripts: gava/GAVA_mg_*.json gava/GAVA_ending.json gava/GAVA_af_end.json gava/GAVA_staff.json

## Items and system
scripts: items.json system.json

## Development leftovers
scripts: gava/GAVA_test*.json gava/GAVA_tokutest.json
