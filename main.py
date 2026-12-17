#!/usr/bin/env python3
"""Procedural picture: a tabby caught sitting on a keyboard.

Pure standard library. Draws into an RGB framebuffer with its own
shapes, fur strokes, grain and a tiny bitmap font, then encodes a
1024x1024 PNG by hand (zlib + struct, no imaging library).
"""
import math
import os
import random
import struct
import sys
import zlib

W = H = 1024
rng = random.Random(20261218)
buf = bytearray(W * H * 3)


def blend(x, y, col, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        else:
            buf[i] = int(buf[i] * (1 - a) + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def shade(col, f):
    return tuple(max(0, min(255, int(c * f))) for c in col)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rect(x0, y0, x1, y1, col, a=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, col, a)


def rrect(x0, y0, x1, y1, r, col, a=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            dx = max(x0 + r - x, 0, x - (x1 - r - 1))
            dy = max(y0 + r - y, 0, y - (y1 - r - 1))
            if dx * dx + dy * dy <= r * r:
                blend(x, y, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        for x in range(max(0, int(cx - half)), min(W, int(cx + half) + 1)):
            blend(x, y, col, a)


def ring(cx, cy, rx, ry, thick, col, a=1.0, a0=0.0, a1=6.2832):
    steps = max(24, int(max(rx, ry) * 3))
    for s in range(steps + 1):
        ang = a0 + (a1 - a0) * s / steps
        ellipse(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
                thick, thick, col, a)


def poly(points, col, a=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, col, a)


def line(x0, y0, x1, y1, thick, col, a=1.0):
    dist = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    for s in range(dist + 1):
        t = s / dist
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick, thick, col, a)


# 5x7 bitmap font, only the glyphs the picture needs.
FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001",
    'B': "11110 10001 10001 11110 10001 10001 11110",
    'C': "01110 10001 10000 10000 10000 10001 01110",
    'D': "11100 10010 10001 10001 10001 10010 11100",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111",
    'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110",
    'J': "00111 00010 00010 00010 00010 10010 01100",
    'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111",
    'M': "10001 11011 10101 10101 10001 10001 10001",
    'N': "10001 11001 10101 10011 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110",
    'P': "11110 10001 10001 11110 10000 10000 10000",
    'Q': "01110 10001 10001 10001 10101 10010 01101",
    'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110",
    'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110",
    'V': "10001 10001 10001 10001 10001 01010 00100",
    'W': "10001 10001 10001 10101 10101 11011 10001",
    'X': "10001 01010 00100 00100 00100 01010 10001",
    'Y': "10001 10001 01010 00100 00100 00100 00100",
    'Z': "11111 00001 00010 00100 01000 10000 11111",
    '0': "01110 10001 10011 10101 11001 10001 01110",
    '1': "00100 01100 00100 00100 00100 00100 01110",
    '2': "01110 10001 00001 00110 01000 10000 11111",
    '3': "11111 00010 00100 00010 00001 10001 01110",
    '4': "00010 00110 01010 10010 11111 00010 00010",
    '5': "11111 10000 11110 00001 00001 10001 01110",
    '6': "00110 01000 10000 11110 10001 10001 01110",
    '7': "11111 00001 00010 00100 01000 01000 01000",
    '8': "01110 10001 10001 01110 10001 10001 01110",
    '9': "01110 10001 10001 01111 00001 00010 01100",
    ';': "00000 00100 00100 00000 00100 00100 01000",
    ',': "00000 00000 00000 00000 00100 00100 01000",
    '.': "00000 00000 00000 00000 00000 00110 00110",
    '[': "00111 00100 00100 00100 00100 00100 00111",
    ']': "11100 00100 00100 00100 00100 00100 11100",
    '?': "01110 10001 00001 00110 00100 00000 00100",
    '%': "11001 11010 00010 00100 01000 01011 10011",
    '!': "00100 00100 00100 00100 00100 00000 00100",
    '/': "00001 00010 00010 00100 01000 01000 10000",
    '-': "00000 00000 00000 01110 00000 00000 00000",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}


def text(x, y, s, scale, col, a=1.0, tracking=2):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + gx * scale, y + gy * scale,
                         cx + (gx + 1) * scale, y + (gy + 1) * scale, col, a)
        cx += (5 + tracking) * scale
    return cx


def text_w(s, scale, tracking=2):
    return len(s) * (5 + tracking) * scale - tracking * scale


# palette
WALL_T, WALL_B = (38, 44, 66), (16, 18, 30)
DESK = (74, 52, 40)
SCREEN_T, SCREEN_B = (214, 246, 244), (140, 205, 214)
INK = (24, 52, 66)
ORANGE = (238, 145, 52)
ORANGE_D = (196, 102, 30)
CREAM = (255, 236, 205)
PINK = (244, 150, 160)
RED = (214, 48, 49)


def background():
    for y in range(H):
        col = lerp(WALL_T, WALL_B, y / H)
        # soft monitor glow, brighter toward the middle of the screen
        glow = max(0.0, 1.0 - abs(y - 260) / 430.0)
        col = lerp(col, (86, 118, 128), glow * 0.45)
        rect(0, y, W, y + 1, col)
    # desk slab the keyboard rests on
    poly([(0, 900), (W, 900), (W, H), (0, H)], DESK)
    for i in range(26):  # wood grain streaks
        y = 908 + i * 5 + rng.randint(-2, 2)
        line(0, y, W, y + rng.randint(-6, 6), 1,
             shade(DESK, rng.uniform(0.75, 1.25)), 0.5)


def monitor():
    # stand, hidden partly behind the cat
    poly([(452, 470), (572, 470), (606, 560), (418, 560)], (28, 30, 38))
    rrect(58, 46, 966, 500, 26, (24, 26, 34))
    rrect(66, 54, 958, 492, 20, (52, 60, 72))
    for y in range(78, 468):  # screen glass gradient
        rect(86, y, 938, y + 1, lerp(SCREEN_T, SCREEN_B, (y - 78) / 390))
    rect(86, 78, 938, 122, (36, 84, 98))          # title bar
    for i, c in enumerate([(240, 90, 90), (250, 200, 90), (110, 220, 140)]):
        ellipse(112 + i * 34, 100, 10, 10, c)
    text(230, 88, "WORK - FINAL FINAL V9", 3, (220, 245, 245))
    ellipse(852, 100, 11, 11, RED)                # caught on camera
    text(872, 88, "REC", 3, (255, 120, 120))
    # the gibberish the cat has typed, big enough to read small
    lines = ["ASDFGHJKL;;;", "QWERTYUIOP[[", "ZXCVBNM,,,..",
             "PPPPPPPPPPPP"]
    for i, s in enumerate(lines):
        text(118, 140 + i * 58, s, 6, INK, 0.92)
    text(118, 372, "HJKL;ASDF", 6, INK, 0.55)
    text(716, 292, ";;;;;;", 6, INK, 0.8)   # gibberish fills the right side
    text(716, 350, "[[[[[[", 6, INK, 0.65)
    text(716, 408, ",,,,,,", 6, INK, 0.5)
    # consequence dialog: the delete is already nearly done
    rrect(606, 140, 922, 268, 14, (252, 252, 250))
    rrect(606, 140, 922, 176, 14, RED)
    text(622, 150, "DELETE 9999", 3, (255, 255, 255))
    rrect(622, 196, 906, 224, 8, (222, 226, 230))
    rrect(622, 196, 890, 224, 8, RED)
    text(622, 234, "FILES? 99% DONE", 3, (150, 40, 40))
    # glass sheen
    poly([(150, 78), (420, 78), (240, 468), (86, 468)], (255, 255, 255), 0.10)


def key_cap(x, y, w, h, label, scale=4, face=(228, 232, 238),
            ink=(64, 70, 84), pressed=False):
    """One chunky key cap: dark well, pale face, centred legend."""
    if pressed:                    # sat on: sunk and shadowed
        y += 5
        face = shade(face, 0.78)
    rrect(x, y + 5, x + w, y + h + 5, 9, (24, 26, 34))
    rrect(x, y, x + w, y + h, 9, face)
    rrect(x + 5, y + 4, x + w - 5, y + 13, 5, shade(face, 1.07))
    if label:
        text(x + (w - text_w(label, scale)) // 2,
             y + (h - 7 * scale) // 2 + 2, label, scale, ink)


def keyboard():
    # Back row only, drawn before the cat: the board runs behind the
    # body, so these caps peek out at both flanks. The rows the cat is
    # actually sitting on are drawn later, in front of the belly.
    poly([(16, 780), (1008, 780), (1020, 862), (4, 862)], (40, 42, 52))
    poly([(30, 792), (994, 792), (1004, 852), (20, 852)], (58, 62, 76))
    for i, ch in enumerate("QWERTYUIOP"):
        x = 44 + i * 94
        if 200 < x < 680:          # hidden behind the loaf
            continue
        key_cap(x, 798, 82, 46, ch, scale=3)


def foreground_keyboard():
    """The near half of the board, in front of the belly.

    Two full labelled rows plus a space-bar row span the whole width,
    so the cat reads as planted ON the keyboard at thumbnail size
    instead of standing in front of the screen. The big red DELETE
    cap is part of this deck, two rows tall at the right end.
    """
    # board slab with a lit top rim the belly rests against
    poly([(8, 840), (1016, 840), (1024, 1024), (0, 1024)], (34, 36, 46))
    poly([(20, 850), (1004, 850), (1012, 1024), (12, 1024)], (62, 66, 80))
    line(22, 852, 1002, 852, 3, (150, 158, 176), 0.8)
    # weight shadow where the loaf presses the deck down
    ellipse(452, 858, 252, 17, (18, 18, 24), 0.45)

    rows = ["ASDFGHJ", "ZXCVBNM"]
    for r, row in enumerate(rows):
        y = 866 + r * 62
        for i, ch in enumerate(row):
            # centre caps are squashed flat under the cat's weight
            sunk = (r == 0 and i in (3, 4)) or (r == 1 and i == 3)
            key_cap(28 + i * 98, y, 88, 52, ch, pressed=sunk)

    # bottom row: modifiers, a long space bar, ENTER under DELETE
    key_cap(28, 990, 118, 28, "CTRL", scale=3)
    key_cap(156, 990, 452, 28, "")
    key_cap(618, 990, 86, 28, "ALT", scale=3)
    key_cap(726, 990, 268, 28, "ENTER", scale=3)

    # the big red DELETE cap, integrated into the deck, pressed down
    for rad, al in [(128, 0.15), (98, 0.20), (70, 0.28)]:
        ring(860, 912, rad, rad * 0.52, 5, (255, 90, 90), al)
    rrect(726, 872, 994, 984, 14, (110, 22, 24))
    rrect(726, 866, 994, 978, 14, RED)
    rrect(734, 872, 986, 902, 12, (240, 100, 94))
    text(860 - text_w("DELETE", 6) // 2, 932, "DELETE", 6,
         (255, 240, 235))

    # Belly and haunches spilling over the deck's top edge: the loaf
    # sits on the back rows while the front rows stay in front of it.
    # Wide overlapping masses in the body's own colours, no outline,
    # so it merges with the belly above instead of reading as a disc.
    ellipse(238, 838, 118, 36, ORANGE)       # left haunch
    ellipse(666, 838, 104, 34, ORANGE)       # right haunch
    ellipse(452, 836, 238, 42, ORANGE)       # belly proper
    # cream bib spilling down the middle, merging with the bib above
    ellipse(452, 838, 158, 44, CREAM)
    fur(290, 840, 110, 28, ORANGE, 450, 12)
    fur(624, 840, 104, 26, ORANGE, 400, 12)
    fur(452, 844, 146, 32, CREAM, 220, 13)
    # tie blade redrawn over the spill, tip nearly touching the G cap
    poly([(452, 740), (429, 802), (452, 876), (476, 802)], RED)
    line(440, 782, 465, 758, 7, (255, 210, 120), 0.8)
    line(443, 828, 468, 802, 7, (255, 210, 120), 0.8)


def fur(cx, cy, rx, ry, base, count, length=16):
    for _ in range(count):
        ang = rng.uniform(0, 6.283)
        rad = math.sqrt(rng.uniform(0, 1))
        x, y = cx + rx * rad * math.cos(ang), cy + ry * rad * math.sin(ang)
        d = ang + rng.uniform(-0.5, 0.5) + 1.57
        ln = rng.uniform(length * 0.5, length * 1.4)
        col = shade(base, rng.uniform(0.82, 1.18))
        line(x, y, x + ln * math.cos(d), y + ln * math.sin(d), 1, col, 0.35)


def cat():
    # tail curling in from the left, striped, tip up like a question mark
    pts = [(210, 900), (120, 880), (86, 790), (110, 700), (170, 648)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 34, ORANGE)
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 34,
             shade(ORANGE, 1.06), 0.4)
    for (x, y) in [(104, 824), (96, 748), (128, 682)]:
        line(x - 26, y, x + 26, y - 8, 9, ORANGE_D, 0.8)
    ellipse(178, 640, 40, 46, CREAM)              # pale tail tip

    # body: a loaf sitting squarely on the keys
    ellipse(452, 828, 262, 205, shade(ORANGE, 0.92))
    ellipse(452, 814, 254, 198, ORANGE)
    ellipse(452, 856, 190, 140, CREAM)            # chest bib
    for i in range(5):                            # flank stripes
        ring(452, 820, 254 - i * 6, 196 - i * 6, 7, ORANGE_D, 0.35,
             2.5 + i * 0.22, 3.6 + i * 0.22)
        ring(452, 820, 254 - i * 6, 196 - i * 6, 7, ORANGE_D, 0.35,
             -0.5 - i * 0.22, 0.6 - i * 0.22)
    fur(452, 814, 246, 190, ORANGE, 2600)

    # raised left paw clear of the face: the universal "not me" surrender
    line(272, 772, 158, 584, 50, ORANGE)
    line(272, 772, 158, 584, 50, shade(ORANGE, 1.07), 0.35)
    ellipse(142, 540, 66, 78, ORANGE)
    ellipse(142, 540, 58, 70, shade(ORANGE, 1.08))
    ellipse(142, 564, 32, 28, PINK)               # main pad
    for dx, dy in [(-40, -36), (-14, -52), (14, -52), (40, -36)]:
        ellipse(142 + dx, 540 + dy, 14, 18, PINK)  # toe beans
    fur(142, 540, 56, 68, ORANGE, 260, 10)

    # ears, flattened back in alarm
    poly([(268, 420), (300, 252), (430, 356)], ORANGE)
    poly([(636, 420), (604, 252), (474, 356)], ORANGE)
    poly([(300, 396), (322, 300), (398, 362)], PINK)
    poly([(604, 396), (582, 300), (506, 362)], PINK)

    # huge head filling the middle of the frame
    ellipse(452, 540, 248, 222, shade(ORANGE, 0.94))
    ellipse(452, 532, 242, 216, ORANGE)
    ellipse(452, 616, 158, 112, CREAM)            # muzzle / chin
    for i, dx in enumerate([-84, -42, 0, 42, 84]):  # forehead tabby M
        line(452 + dx, 338, 452 + dx * 0.8, 404 - abs(dx) * 0.25, 10,
             ORANGE_D, 0.75)
    for side in (-1, 1):                          # cheek stripes
        for i in range(3):
            y = 540 + i * 44
            line(452 + side * 238, y, 452 + side * 168, y + 16, 9,
                 ORANGE_D, 0.6)
    fur(452, 532, 236, 210, ORANGE, 3400)

    # wide eyes, pupils slid sideways toward the viewer: caught
    for side in (-1, 1):
        ex = 452 + side * 104
        ellipse(ex, 512, 58, 66, (255, 255, 255))
        ellipse(ex + 16, 524, 34, 42, (64, 140, 84))
        ellipse(ex + 18, 526, 17, 30, (18, 20, 22))
        ellipse(ex + 6, 500, 11, 11, (255, 255, 255))
        ellipse(ex + 28, 544, 6, 6, (255, 255, 255))
        # raised worried brows, high and slanted
        line(ex - 52, 424 - (10 if side < 0 else 0),
             ex + 48, 404 + (8 if side < 0 else 0), 9, ORANGE_D, 0.9)
    # crooked office glasses, knocked sideways by the crime
    ring(348, 508, 74, 80, 6, (40, 40, 48), 0.95)
    ring(566, 486, 74, 80, 6, (40, 40, 48), 0.95)
    line(422, 492, 492, 478, 6, (40, 40, 48))
    line(274, 496, 226, 462, 6, (40, 40, 48))
    line(640, 472, 684, 430, 6, (40, 40, 48))

    # nose and a small round "o" of denial
    poly([(424, 600), (480, 600), (452, 632)], (226, 110, 128))
    ring(452, 668, 26, 30, 7, (140, 70, 60))
    ellipse(452, 668, 19, 23, (120, 52, 56))
    ellipse(452, 680, 12, 10, (226, 130, 140))
    for side in (-1, 1):                          # whiskers, splayed
        for i, dy in enumerate([-26, 0, 26]):
            line(452 + side * 92, 622 + dy // 2,
                 452 + side * 300, 600 + dy * 2, 3, (255, 250, 240), 0.85)
    ellipse(316, 612, 44, 26, PINK, 0.45)         # embarrassed blush
    ellipse(588, 612, 44, 26, PINK, 0.45)

    # tiny necktie: dressed for the job it is busy sabotaging
    poly([(452, 742), (424, 712), (480, 712)], (150, 34, 44))
    poly([(452, 738), (428, 800), (452, 884), (478, 800)], RED)
    line(440, 780, 466, 756, 7, (255, 210, 120), 0.8)
    line(444, 828, 470, 802, 7, (255, 210, 120), 0.8)

    # (the planted paws are drawn after the foreground deck, below,
    # so they land on top of the keys instead of behind them)


def planted_paws():
    """Paws on the foreground deck: fore paw squashing DELETE, one
    hind foot sprawled along the space bar. Drawn last so the deck
    never swallows them."""
    # right foreleg reaching down across the deck's top rim
    line(632, 752, 824, 874, 52, ORANGE)
    line(632, 752, 824, 874, 52, shade(ORANGE, 1.07), 0.35)
    fur(730, 814, 90, 56, ORANGE, 500, 12)
    ellipse(860, 894, 86, 46, shade(ORANGE, 0.95))   # paw squashing key
    ellipse(860, 888, 82, 42, ORANGE)
    for dx in (-56, -19, 19, 56):                     # toe separations
        line(860 + dx, 862, 860 + dx, 896, 5, ORANGE_D, 0.8)
    fur(860, 888, 76, 38, ORANGE, 420, 10)
    # both hind feet sprawled along the space bar, also guilty: two
    # feet planted on the bottom row is what sells the sitting pose
    for fx in (330, 566):
        ellipse(fx, 1002, 92, 30, shade(ORANGE, 0.95))
        ellipse(fx, 998, 88, 27, ORANGE)
        for dx in (-50, -17, 17, 50):        # toe separations
            line(fx + dx, 978, fx + dx, 1008, 6, ORANGE_D, 0.95)
        fur(fx, 996, 80, 20, ORANGE, 300, 9)


def finish():
    # film grain + vignette: texture everywhere, no flat poster look
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            g = rng.randint(-2, 2)
            d = math.hypot(x - 512, y - 512) / 724.0
            v = 1.0 - 0.30 * max(0.0, d - 0.55) ** 2 * 2.2
            for c in range(3):
                buf[i + c] = max(0, min(255, int((buf[i + c] + g) * v)))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(1)  # Sub filter: each byte minus the pixel to its left
        row = buf[y * W * 3:(y + 1) * W * 3]
        raw += row[:3]
        raw += bytes((row[i] - row[i - 3]) & 0xFF
                     for i in range(3, len(row)))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    monitor()
    keyboard()              # back row, behind the cat
    cat()
    foreground_keyboard()   # front rows, in front of the belly
    planted_paws()          # paws land on top of those keys
    finish()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out)
    except OSError:
        here = os.path.dirname(os.path.abspath(__file__))
        out = os.path.join(here, "output", "entry.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        size = write_png(out)
    print(f"wrote {out} ({size} bytes, {W}x{H})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
