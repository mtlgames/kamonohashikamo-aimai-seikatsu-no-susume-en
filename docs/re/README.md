# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|

## Header and boot (verified: read from the dump; boot from `work/qa/boot1`)

- Title `KAMONOHASHI`, game code `BKHJ`, maker `2J`, revision 0; 64 MiB dump. Header CRC-16 (0x15E) is correct.
- Used size (header 0x80) 35,064,096 bytes; everything after it is 0xFF padding. The word at 0x1000 is 0.
- ndspy parses 1,985 files, ARM9 342,144 bytes, 25 ARM9 overlays.
- Banner title: かものはしかも。 / あいまいせいかつのすすめ / アスキー・メディアワークス.
- Boot shows the ASCII Media Works and Cattle Call logos (Cattle Call: developer, from the logo only); title screen by
  frame 400. A tap there leads to a second title page with タッチでスタート.
- Graphics text seen so far: title logo (かものはしかも。 あいまい生活のすすめ) on both screens, タッチでスタート.
