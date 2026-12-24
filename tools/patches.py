"""Engine changes that give English more room (docs/re/text-engine.md, Patches): one instruction word each, plus the choice
frame's model. Every write checks the word it replaces.
"""
import struct
import zlib

TEXT_X, TEXT_Y, TEXT_W = 23, 211, 210  # the talk window: 30, 215, 196 in the dump; four lines fit now
GROW = 24                              # the choice frame gets this much wider, in pixels: from 102 to 126

MOV_R0, MOV_R1, MOV_R2, MOV_R3 = 0xE3A00000, 0xE3A01000, 0xE3A02000, 0xE3A03000
CODE = [  # section, address, word in the dump, new word
    # script opcode 49 opens the talk window: x, y, w; the second y is the bubble at the bottom of the screen
    ("arm9", 0x02029D24, MOV_R1 | 30, MOV_R1 | TEXT_X),
    ("arm9", 0x02029D48, MOV_R2 | 215, MOV_R2 | TEXT_Y),
    ("arm9", 0x02029D4C, MOV_R3 | 196, MOV_R3 | TEXT_W),
    ("arm9", 0x02029D60, 0xE26C2F4E, 0xE26C2F4D),  # rsb r2, ip, #0x138 -> #0x134 (ip = 1)
    ("arm9", 0x02029D68, MOV_R3 | 196, MOV_R3 | TEXT_W),
    # the choice menu: middle of the frame and of its two scroll arrows, 71 -> 59 pixels right (or left) of the centre
    ("arm9", 0x0205FFD4, 0xE3A01A47, 0xE3A01A3B),
    ("arm9", 0x02060110, 0xE3A01A47, 0xE3A01A3B),
    ("arm9", 0x020601C0, 0xE3A01A47, 0xE3A01A3B),
    ("arm9", 0x02060070, 0x03A01A16, 0x03A01000),                # the cursor: 22 -> 0
    ("arm9", 0x02060220, 0x03A00000 | 157, 0x03A00000 | 157 - GROW),  # text x
    ("arm9", 0x0206023C, 0xE3A0B000 | 98, 0xE3A0B000 | 98 + GROW),    # text w
    ("arm9", 0x0205F868, 0x03A06000 | 157, 0x03A06000 | 157 - GROW),  # stylus area: the same
    ("arm9", 0x0205F874, 0xE2860000 | 98, 0xE2860000 | 98 + GROW),
] + [  # the same talk window, set up when events, the room and the field load
    (sec, at + k * 8, old, new)
    for sec, starts in (("ov010", (0x021494C8, 0x02149640)), ("ov013", (0x0214B45C, 0x0214B5D4)),
                        ("ov023", (0x0214A7A0, 0x0214A918)))
    for at in starts
    for k, (old, new) in enumerate(((MOV_R3 | 30, MOV_R3 | TEXT_X), (MOV_R2 | 215, MOV_R2 | TEXT_Y),
                                    (MOV_R1 | 196, MOV_R1 | TEXT_W)))
] + [  # cmp r0, #3 -> #2: events take the tall choice frame only above three options (room and field: from three)
    ("ov010", 0x021493E4, 0xE3500003, 0xE3500002),
    # selling list: the count is drawn left-aligned (0x20 = right) and its English starts with a new line like the price's
    # (every part of a row starts at the row's top), so it stands left of the price and the name has the whole first line
    ("ov009", 0x0214BE78, MOV_R0 | 0x20, MOV_R0),
    # the keyboard opens on its ABC page (2), not on hiragana (0): its first drawing calls the page switch (0205DEB0: r0 the
    # keyboard, r1 the page), which waits for the blank and draws by itself; r1 takes the place of the wait before it
    ("arm9", 0x0205CD74, 0xEBFEAFD0, MOV_R1 | 2),
    ("arm9", 0x0205CD7C, 0xEB000620, 0xEB00044B),
    # Deco Memo text runs left to right (the keyboard object's own mode for names) instead of top to bottom: 02148960 sets it up
    # for the editor and for every view of a memo. The text layer shows x 16-248: 16 characters of at most 14 pixels a line,
    # 12 lines of 14; 165 characters in all as before
    ("ov001", 0x02148980, 0xE3811020, 0xE3C11020),  # orr r1, #0x20 (vertical) -> bic
    ("ov001", 0x02148988, 0xE1D0C0F2, 0xE3A0C012),  # x: ldrsh ip, [r0, #2] (234, the right edge) -> mov ip, #18
    ("ov001", 0x0214897C, MOV_R3 | 10, MOV_R3 | 16),
    ("ov001", 0x0214898C, MOV_R2 | 15, MOV_R2 | 12),
    ("arm9", 0x0205CA14, 0x03A00014, 0x03A00015),   # heading: "Letters appear above" for this mode too, not "Vertical"
    # its arrow keys (40 left, 41 right, 42 up, 43 down) moved in columns; only text of several lines, so only memos, comes here
    ("arm9", 0x0205EA78, 0xE3510040, 0xE3510043),   # next line: left -> down
    ("arm9", 0x0205EB1C, 0xE3510041, 0xE3510042),   # previous line: right -> up
    ("arm9", 0x0205EBC0, 0xE3510042, 0xE3510040),   # previous character: up -> left
    ("arm9", 0x0205EC24, 0xE3510043, 0xE3510041)]   # next character: down -> right


# The keyboard draws each key's character at the key's left edge and leaves the centring to the left bearing in the font's
# width table; insert.latin() takes that away. This is the same loop (canvas and arguments as before), with the width asked
# from the font (its method at +0x10) and half of what the advance lacks to 14 added to x: nothing for kana. The original has
# 51 words here, so it fits in place.
KEYS_AT = 0x0205E62C
KEYS = [
    0xE59D0008,  # ldr r0, [sp, #8]      the keyboard
    0xE0866005,  # add r6, r6, r5        canvas
    0xE1D010B4,  # ldrh r1, [r0, #4]
    0xE59020E0,  # ldr r2, [r0, #0xe0]   page
    0xE59F70C0,  # ldr r7, =020688DE     5 rows of 12 characters per page
    0xE3110020,  # tst r1, #0x20         upright signs
    0x12877E1E,  # addne r7, r7, #0x1e0
    0xE3A01078,  # mov r1, #0x78
    0xE0277192,  # mla r7, r2, r1, r7
    0xE59F40B0,  # ldr r4, =02093908
    0xE5944000,  # ldr r4, [r4]          font
    0xE3A09035,  # mov sb, #0x35         y
    0xE3A0800B,  # row: mov r8, #0xb     x
    0xE0D7A0B2,  # key: ldrh sl, [r7], #2
    0xE35A0000,  # cmp sl, #0
    0x0A000013,  # beq next
    0xE1A00004,  # mov r0, r4
    0xE28D100C,  # add r1, sp, #0xc
    0xE1A0200A,  # mov r2, sl
    0xE594C000,  # ldr ip, [r4]
    0xE59CC010,  # ldr ip, [ip, #0x10]
    0xE12FFF3C,  # blx ip                [sp, #0xc] = the glyph's widths: left, ink, advance
    0xE59D000C,  # ldr r0, [sp, #0xc]
    0xE1D000D2,  # ldrsb r0, [r0, #2]
    0xE260000E,  # rsb r0, r0, #0xe
    0xE08800C0,  # add r0, r8, r0, asr #1
    0xE1CD01B8,  # strh r0, [sp, #0x18]
    0xE1CD91BA,  # strh sb, [sp, #0x1a]
    0xE3A00000,  # mov r0, #0
    0xE28D1018,  # add r1, sp, #0x18
    0xE88D0003,  # stm sp, {r0, r1}
    0xE1A00006,  # mov r0, r6
    0xE1A0100A,  # mov r1, sl
    0xE1A02004,  # mov r2, r4
    0xE3A03001,  # mov r3, #1
    0xEBFF5D6E,  # bl 02035C78           draw
    0xE2888014,  # next: add r8, r8, #0x14
    0xE35800FB,  # cmp r8, #0xfb
    0xBAFFFFE5,  # blt key
    0xE2899012,  # add sb, sb, #0x12
    0xE359008F,  # cmp sb, #0x8f
    0xBAFFFFE1,  # blt row
    0xEA000007,  # b 0205E6F8
]
KEYS_OLD = 0xC7AC1AFD  # crc32 of the words replaced


def code(arm9, overlays):
    for sec, addr, old, new in CODE:
        part = arm9.sections[0] if sec == "arm9" else overlays[int(sec[2:])]
        o = addr - part.ramAddress
        if struct.unpack_from("<I", part.data, o)[0] != old:
            raise ValueError(f"{sec}:{addr:08X} does not hold {old:08X}: another dump, or patched twice")
        struct.pack_into("<I", part.data, o, new)
    main = arm9.sections[0]
    o, new = KEYS_AT - main.ramAddress, struct.pack(f"<{len(KEYS)}I", *KEYS)
    if zlib.crc32(main.data[o:o + len(new)]) != KEYS_OLD:
        raise ValueError(f"arm9:{KEYS_AT:08X} does not hold the key loop: another dump, or patched twice")
    main.data[o:o + len(new)] = new


def choice_frame(data):
    """chara/hai011.bin with every outer and inner x of its nine-slice frames moved out by GROW / 2 pixels."""
    data = bytearray(data)
    model = data.index(b"MDL0")
    unit = 8 * 4096  # 1.0 in a vertex = 8 pixels (the model's position scale)
    out = GROW // 2 * 4096 // 8
    counts = {0x22: 1, 0x24: 1, 0x26: 1, 0x27: 1, 0x40: 1}  # GX commands in these lists: parameter words
    edited = 0
    for at in (0x21C, 0x390):  # display lists: frame for two options, frame for three
        o, end = model + at, model + at + 0x174
        while o < end:
            commands, o = data[o:o + 4], o + 4
            for c in commands:
                if c in (0x24, 0x26):  # x in the low bits: 10 bits, 1/64 (24) or 16 bits, 1/4096 (26)
                    bits, step = (10, 64) if c == 0x24 else (16, 1)
                    word, = struct.unpack_from("<I", data, o)
                    x = word & (1 << bits) - 1
                    x = (x - (1 << bits) if x >> bits - 1 else x) * step
                    if abs(x) * 8 not in (36 * 4096, 51 * 4096):
                        raise ValueError(f"unexpected vertex x {x / unit * 8} at {o:#x}")
                    x = (x + (out if x > 0 else -out)) // step & (1 << bits) - 1
                    struct.pack_into("<I", data, o, word >> bits << bits | x)
                    edited += 1
                o += 4 * counts.get(c, 0)
    if edited != 44:
        raise ValueError(f"{edited} vertices with an x, expected 44")
    box = model + 0x5C  # bounding box: x, width in 1/4096 of 16 pixels
    if struct.unpack_from("<h", data, box)[0] != -51 * 256 or struct.unpack_from("<h", data, box + 6)[0] != 102 * 256:
        raise ValueError("bounding box not found")
    struct.pack_into("<h", data, box, -(51 + GROW // 2) * 256)
    struct.pack_into("<h", data, box + 6, (102 + GROW) * 256)
    return bytes(data)
