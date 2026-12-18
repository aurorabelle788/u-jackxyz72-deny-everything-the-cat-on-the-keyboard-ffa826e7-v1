#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One-frame picture, drawn with the standard library only.
Writes a 1024x1024 PNG to /output/entry.png.
Scene: a huge orange cat caught sitting on a keyboard, one paw raised
in a "stop, not me" denial, the other paw still planted on a glowing
key, while the monitor behind it glows with the gibberish it typed --
already emailed to the boss.
"""
import math
import os
import struct
import zlib

S = 2                 # supersampling factor (render 2048, downsample)
W = 1024 * S
H = 1024 * S
buf = bytearray(W * H * 3)


def C(hexs):
    return bytes((int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16)))


INK = C("20242e")
BG_TOP = (24, 32, 54)
BG_BOT = (10, 14, 26)


def span(y, x0, x1, col):
    y = int(y)
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, cx - dx, cx + dx, col)


def poly(pts, col):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(p)
        for i in range(n):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, col)


def line(x1, y1, x2, y2, wdt, col):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * wdt / 2, dx / ln * wdt / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    ellipse(x1, y1, wdt / 2, wdt / 2, col)
    ellipse(x2, y2, wdt / 2, wdt / 2, col)


def arc(cx, cy, rx, ry, a0, a1, wdt, col):
    steps = 28
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], wdt, col)
        prev = pt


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
    'Y': "10001 01010 00100 00100 00100 00100 00100",
    'Z': "11111 00001 00010 00100 01000 10000 11111",
    ':': "00000 00110 00110 00000 00110 00110 00000",
    ';': "00000 00110 00110 00000 00110 00110 01000",
    ',': "00000 00000 00000 00000 00110 00100 01000",
    '.': "00000 00000 00000 00000 00000 00110 00110",
    '!': "00100 00100 00100 00100 00100 00000 00100",
    '?': "01110 10001 00001 00010 00100 00000 00100",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}


def text(x, y, s, scale, col):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + gx * scale, y + gy * scale, scale, scale, col)
        cx += 6 * scale
    return cx


def text_w(s, scale):
    return len(s) * 6 * scale - scale


# ---------- background: dark room, screen glow ----------
for yy in range(H):
    t = yy / H
    col = bytes((int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                 for i in range(3)))
    span(yy, 0, W - 1, col)
ellipse(760, 300, 430, 340, C("1d3a4a"))       # glow halo
ellipse(760, 300, 350, 270, C("26505e"))
rect(0, 900, 1024, 124, C("141a28"))           # desk shadow band

# ---------- monitor with the gibberish ----------
rrect(512, 58, 478, 470, 26, INK)
rrect(524, 70, 454, 446, 18, C("b9f2d8"))
rect(524, 70, 454, 52, C("2e7d6b"))            # window bar
for i, cc in enumerate(("e05252", "f2c14e", "57c785")):
    ellipse(552 + i * 34, 96, 11, 11, C(cc))
text(690, 82, "MAIL", 4, C("eafff3"))
dark = C("17352e")
text(628, 140, "TO: BOSS", 4, C("b03a3a"))
text(628, 196, "ASDFGHJKL;", 5, dark)
text(628, 252, "QWERTYUIOP", 5, dark)
text(628, 308, "ZXCVBNM,,,", 5, dark)
text(628, 364, "ASDFASDF", 5, dark)
rect(628 + text_w("ASDFASDF", 5) + 8, 364, 18, 35, C("2e7d6b"))  # cursor
# the twist: it already sent
rrect(622, 428, 344, 66, 12, C("c0392b"))
rrect(630, 436, 328, 50, 9, C("e05252"))
tw = text_w("EMAIL SENT!", 5)
text(794 - tw / 2, 443, "EMAIL SENT!", 5, C("fff3e0"))
rect(716, 528, 88, 40, INK)                    # monitor stand
rrect(656, 562, 208, 20, 9, INK)

# ---------- the cat: body ----------
ORANGE = C("f59b3c")
ORANGE_D = C("d97c22")
CREAM = C("ffe8c8")
PINK = C("f28ba8")

# tail curling up on the left, striped tip
arc(150, 700, 105, 190, 60, 300, 56, INK)
arc(150, 700, 105, 190, 60, 300, 42, ORANGE)
ellipse(118, 528, 30, 44, ORANGE_D)

# ears (behind head)
poly([(238, 300), (196, 108), (372, 196)], INK)
poly([(252, 286), (220, 140), (350, 202)], ORANGE)
poly([(262, 262), (240, 168), (326, 208)], PINK)
poly([(560, 300), (612, 108), (436, 196)], INK)
poly([(546, 286), (588, 140), (458, 202)], ORANGE)
poly([(536, 262), (568, 168), (482, 208)], PINK)

# body: big seated blob overlapping the monitor
ellipse(398, 660, 272, 282, INK)
ellipse(398, 652, 258, 268, ORANGE)
ellipse(398, 716, 150, 178, CREAM)             # belly
for bx, by in ((196, 560), (186, 640), (600, 560), (610, 640)):
    line(bx, by, bx + (26 if bx < 398 else -26), by + 34, 15, ORANGE_D)

# head
ellipse(398, 382, 226, 208, INK)
ellipse(398, 374, 214, 196, ORANGE)
# forehead stripes
for sx in (330, 398, 466):
    line(sx, 196, sx, 252, 17, ORANGE_D)
line(238, 330, 292, 344, 14, ORANGE_D)
line(558, 330, 504, 344, 14, ORANGE_D)
# cream muzzle
ellipse(398, 472, 128, 84, CREAM)

# innocent denying face: huge eyes glancing at the screen
for ex in (312, 484):
    ellipse(ex, 368, 62, 74, C("ffffff"))
    ellipse(ex + 26, 356, 27, 36, INK)         # pupils slid toward screen
    ellipse(ex + 35, 342, 9, 12, C("ffffff"))
# raised brows, high and guilty-innocent
arc(312, 292, 58, 30, 195, 345, 13, INK)
arc(484, 292, 58, 30, 195, 345, 13, INK)
# nose + tiny flat "not me" mouth
poly([(378, 448), (418, 448), (398, 472)], C("e56b8c"))
line(398, 472, 398, 492, 8, INK)
arc(374, 486, 24, 16, 20, 160, 8, INK)
arc(422, 486, 24, 16, 20, 160, 8, INK)
# blush + whiskers
ellipse(262, 452, 34, 18, C("f7b267"))
ellipse(534, 452, 34, 18, C("f7b267"))
for wy, dy in ((446, -16), (472, 2), (498, 20)):
    line(282, wy, 168, wy + dy, 7, C("fff6e6"))
    line(514, wy, 628, wy + dy, 7, C("fff6e6"))

poly([(168, 196), (196, 252), (140, 252)], C("7fd4f2"))
ellipse(168, 258, 28, 30, C("7fd4f2"))
ellipse(158, 250, 9, 13, C("dff6ff"))
poly([(104, 262), (122, 300), (86, 300)], C("7fd4f2"))
ellipse(104, 304, 18, 20, C("7fd4f2"))

# raised denial paw (left): palm out, toe beans showing = "STOP, not me"
line(232, 620, 128, 452, 92, INK)
line(232, 620, 128, 452, 74, ORANGE)
ellipse(118, 408, 72, 86, INK)
ellipse(118, 402, 62, 76, CREAM)
ellipse(118, 428, 30, 26, PINK)                # main pad
for tx, ty in ((76, 362), (106, 344), (140, 344), (166, 364)):
    ellipse(tx, ty, 14, 18, PINK)              # toe beans

# ---------- keyboard in the foreground ----------
poly([(70, 792), (954, 792), (1006, 992), (18, 992)], INK)
poly([(84, 804), (940, 804), (988, 980), (36, 980)], C("39415a"))
KEY = C("e8ecf5")
KEY_D = C("c3cad9")
rows = [(822, 852), (862, 894), (902, 936)]
for ri, (y0, y1) in enumerate(rows):
    n = 12
    for ki in range(n):
        t0, t1 = ki / n, (ki + 1) / n
        # trapezoid widens toward the viewer
        def edge(t, y):
            widen = (y - 804) / 176 * 44
            return 96 - widen + t * (832 + 2 * widen)
        quad = [(edge(t0, y0) + 4, y0), (edge(t1, y0) - 4, y0),
                (edge(t1, y1) - 4, y1), (edge(t0, y1) + 4, y1)]
        poly(quad, KEY if (ki + ri) % 2 == 0 else KEY_D)
# spacebar
poly([(330, 944), (694, 944), (706, 974), (318, 974)], KEY)

# haunches sitting ON the keyboard
ellipse(238, 842, 118, 74, INK)
ellipse(238, 834, 106, 64, ORANGE)
ellipse(566, 842, 118, 74, INK)
ellipse(566, 834, 106, 64, ORANGE)
for fx in (196, 238, 280, 524, 566, 608):      # toe lines
    line(fx, 862, fx, 886, 8, ORANGE_D)

# planted paw: arm reaching right, paw flat on a glowing red key
line(560, 640, 756, 806, 96, INK)
line(560, 640, 756, 806, 78, ORANGE)
poly([(712, 830), (846, 830), (860, 892), (700, 892)], C("e05252"))  # key
ellipse(778, 834, 86, 58, INK)
ellipse(778, 826, 76, 50, CREAM)
for fx in (736, 778, 820):
    line(fx, 842, fx, 868, 9, C("d9b98f"))
# little impact stars where the paw smacked the key
for sx, sy in ((688, 786), (872, 786), (778, 742)):
    line(sx - 20, sy, sx + 20, sy, 9, C("ffd94e"))
    line(sx, sy - 20, sx, sy + 20, 9, C("ffd94e"))

# ---------- speech bubble: the denial ----------
rrect(26, 26, 318, 104, 30, INK)
rrect(36, 36, 298, 84, 22, C("ffffff"))
poly([(238, 118), (292, 118), (300, 176)], C("ffffff"))
tw = text_w("WHO, ME?", 6)
text(185 - tw / 2, 58, "WHO, ME?", 6, INK)


def write_png(path):
    out = bytearray()
    for y in range(1024):
        out.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            out.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            out.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(out), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png")
    except OSError:
        os.makedirs("output", exist_ok=True)
        write_png(os.path.join("output", "entry.png"))


if __name__ == "__main__":
    main()
