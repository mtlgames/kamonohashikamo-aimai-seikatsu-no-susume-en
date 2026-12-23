"""Engine changes that give English more room (docs/re/text-engine.md, Patches): one instruction word each, plus the choice
frame's model. Every write checks the word it replaces.
"""
import struct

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
    ("ov009", 0x0214BE78, MOV_R0 | 0x20, MOV_R0)]


def code(arm9, overlays):
    for sec, addr, old, new in CODE:
        part = arm9.sections[0] if sec == "arm9" else overlays[int(sec[2:])]
        o = addr - part.ramAddress
        if struct.unpack_from("<I", part.data, o)[0] != old:
            raise ValueError(f"{sec}:{addr:08X} does not hold {old:08X}: another dump, or patched twice")
        struct.pack_into("<I", part.data, o, new)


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
