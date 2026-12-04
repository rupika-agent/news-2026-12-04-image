#!/usr/bin/env python3
"""World news of Friday 4 December 2026, summed up in one image.

Draws a 1024x1024 newspaper front page with the Python standard
library only: an embedded 5x7 bitmap font, rectangles, lines and
circles drawn pixel by pixel, and a hand-written PNG encoder.
No network, no external files, no Pillow. Deterministic: every run
writes the exact same bytes to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png).

Stories (all reported on 4 December 2026):
  1. WMO: strongest El Nino since records began in 1950, lasting
     into 2027, near-100% chance it runs to March 2027.
  2. Nvidia CEO Jensen Huang admitted at a US Senate hearing that
     computers with Nvidia chips were smuggled to China; Sen. Warren
     accused him of lying; the Senate weighs subpoenaing the board.
  3. Russian air strike hit a Kyiv shopping mall: 4 killed, many hurt.
  4. The UAE quit the Sudan Quad, demanding an immediate
     unconditional ceasefire and shifting to a humanitarian role.
  5. Markets: gold +2.6% to $3,756/oz (highest since 18 Nov);
     Brent -$2.39 to $92.94; Dow -100.45 to 51,156.87; cyber stocks
     jumped as the NSA warned AI weakens encryption.
  6. Mexico's Operation Enjambre arrested 13 officials, including
     4 sitting mayors.
  Also: Bolton prosecutors seek 5 years; Nepal declares 3,915
  August-flood missing dead; Lavrov says the leaked Macron-Burnham
  call is real (Paris and London deny); Russia warns retaliation
  over the US detention of reporter Mikhail Akinchenko; Norway
  rejects re-electing Jorgen Watne Frydnes as Nobel Peace Prize
  committee chair.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)   # newsprint off-white
INK = (18, 18, 18)        # headline black
RED = (178, 34, 28)       # accent red
NAVY = (20, 49, 92)       # masthead blue
BLUE = (29, 78, 137)      # story blue
GREEN = (28, 120, 66)     # market up
GRAY = (96, 94, 86)       # secondary text
PANEL = (255, 255, 255)   # white panels
LINE = (18, 18, 18)       # rules
FAINT = (214, 208, 192)   # light divider

# Line pitches (pixels) per text size.
HEAD5_LH = 38   # scale-5 headline
HEAD_LH = 30    # scale-4 headline
BODY_LH = 22    # scale-3 body
FOOT_LH = 15    # scale-2 footer

# ------------------------------------------------------------------- font
# 5x7 bitmap font, all caps. Each glyph is 7 rows of 5 pixels,
# '#' = on, '.' = off. Hand-drawn for this program.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "....#", "....#", "....#", "....#", "#...#", ".###."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", "..#..", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '%': ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '+': (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    '=': (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
}

ADV = 6  # glyph advance in font pixels (5 + 1 spacing)


def text_width(text, scale):
    """Width in pixels of `text` rendered at `scale`."""
    return len(text) * ADV * scale - scale


def wrap(text, scale, max_width):
    """Greedy word wrap; returns a list of lines fitting max_width."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.px[o:o + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            o = self._off(x0, yy)
            self.px[o:o + len(row)] = row

    def hline(self, x, y, w, color, t=1):
        self.rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        """Bresenham line with square brush of size t."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        while True:
            self.rect(x - t // 2, y - t // 2, t, t, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, color):
        """Filled circle."""
        for dy in range(-r, r + 1):
            half = int(math.sqrt(r * r - dy * dy))
            self.rect(cx - half, cy + dy, 2 * half + 1, 1, color)

    def ring(self, cx, cy, r, color, t=3):
        """Circle outline of thickness t."""
        for dy in range(-r - t, r + t + 1):
            half_o = math.sqrt(max(0, (r + t) ** 2 - dy * dy))
            half_i = math.sqrt(max(0, r * r - dy * dy)) if abs(dy) <= r else 0
            x0, x1 = int(cx - half_o), int(cx + half_o)
            xi0, xi1 = int(cx - half_i), int(cx + half_i)
            if xi0 < xi1:
                self.rect(x0, cy + dy, xi0 - x0, 1, color)
                self.rect(xi1, cy + dy, x1 - xi1, 1, color)
            else:
                self.rect(x0, cy + dy, x1 - x0, 1, color)

    def text(self, x, y, s, scale, color):
        """Draw upper-case text; unknown chars become spaces."""
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[' '])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == '#':
                        self.rect(cx + gx * scale, y + gy * scale,
                                  scale, scale, color)
            cx += ADV * scale
        return cx

    def text_center(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def text_right(self, x, y, s, scale, color):
        self.text(x - text_width(s, scale), y, s, scale, color)

    def chip(self, x, y, s, scale, fg, bg):
        """Coloured kicker tag (height 28 at scale 2)."""
        pad = 4 * scale
        w = text_width(s, scale) + 2 * pad
        h = 7 * scale + 2 * pad - scale
        self.rect(x, y, w, h, bg)
        self.text(x + pad, y + pad, s, scale, fg)
        return x + w


# -------------------------------------------------------------- PNG writer
def png_bytes(img):
    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", img.w, img.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = img.w * 3
    for y in range(img.h):
        raw.append(0)  # filter: none
        raw += img.px[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


# ------------------------------------------------------------- decorations
def draw_globe(cv, cx, cy, r):
    """Simple wireframe globe for the masthead."""
    cv.ring(cx, cy, r, NAVY, 3)
    for dy in (-r // 2, 0, r // 2):
        half = int(math.sqrt(r * r - dy * dy))
        cv.hline(cx - half, cy + dy, 2 * half, NAVY, 2)
    cv.vline(cx, cy - r, 2 * r, NAVY, 2)
    for deg in range(0, 360, 3):
        t = math.radians(deg)
        x = int(cx + (r // 2 + 3) * math.cos(t))
        y = int(cy + r * math.sin(t))
        cv.rect(x, y, 3, 3, NAVY)


def draw_thermometer(cv, cx, top, bottom, frac):
    """Thermometer with red fill up to `frac` of the tube."""
    tube_w, bulb_r = 30, 24
    x0 = cx - tube_w // 2
    cv.rect(x0 - 3, top - 3, tube_w + 6, bottom - top + 6, INK)
    cv.rect(x0, top, tube_w, bottom - top, PANEL)
    fill_top = bottom - int((bottom - top) * frac)
    cv.rect(x0 + 4, fill_top, tube_w - 8, bottom - fill_top, RED)
    cv.disc(cx, bottom + bulb_r - 6, bulb_r + 3, INK)
    cv.disc(cx, bottom + bulb_r - 6, bulb_r, RED)
    for i in range(4):
        yy = top + 12 + i * 26
        cv.hline(x0 + tube_w, yy, 12, INK, 2)


def draw_market_bars(cv, x, y, w):
    """Three labelled bars: gold up, Brent and Dow down.

    Layout per row: label | value | bar from a common origin.
    All bars extend right from the origin so down-bars never cover
    the value column.
    """
    rows = [
        ("GOLD +2.6%", "$3,756", 2.6, GREEN),
        ("BRENT -2.5%", "$92.94", -2.5, RED),
        ("DOW -0.2%", "51,156.87", -0.2, RED),
    ]
    origin_x = x + 256
    bar_max = 120
    cv.vline(origin_x - 4, y - 4, 3 * 26 + 8, GRAY, 2)
    for i, (label, value, pct, color) in enumerate(rows):
        yy = y + i * 26
        cv.text(x, yy + 2, label, 2, INK)
        cv.text_right(origin_x - 16, yy + 2, value, 2, GRAY)
        length = max(10, int(bar_max * abs(pct) / 2.6))
        cv.rect(origin_x, yy, length, 14, color)
        cv.text(origin_x + 4 + length, yy + 2,
                "UP" if pct >= 0 else "DOWN", 2, color)
    return y + 3 * 26


# ------------------------------------------------------------------ layout
MX = 36            # side margin
CW = W - 2 * MX    # content width


def story(cv, x, y, w, chip_text, chip_bg, headline, body):
    """One story cell: chip, headline, wrapped body. Returns bottom y."""
    cv.chip(x, y, chip_text, 2, PANEL, chip_bg)
    hy = y + 36
    for part in headline.split("\n"):
        for line in wrap(part, 4, w):
            cv.text(x, hy, line, 4, INK)
            hy += HEAD_LH
    by = hy + 4
    for line in wrap(body, 3, w):
        cv.text(x, by, line, 3, INK)
        by += BODY_LH
    return by


def build():
    cv = Canvas(W, H, PAPER)

    # ---- masthead ------------------------------------------------------
    cv.hline(MX, 16, CW, RED, 6)
    cv.text(MX, 28, "WORLD NEWS", 7, NAVY)
    draw_globe(cv, 932, 56, 30)
    cv.text(MX, 84, "FRIDAY, 4 DECEMBER 2026", 3, INK)
    cv.text_right(W - MX, 88, "THE DAY IN SIX STORIES", 2, GRAY)
    cv.hline(MX, 112, CW, LINE, 4)

    # ---- lead story: record El Nino ------------------------------------
    y = 124
    cv.chip(MX, y, "CLIMATE", 2, PANEL, RED)
    hy = y + 36
    for line in ("STRONGEST EL NINO", "ON RECORD"):
        cv.text(MX, hy, line, 5, INK)
        hy += HEAD5_LH
    by = hy + 6
    lead_body = ("THE WMO SAYS THE STRONGEST EL NINO SINCE RECORDS BEGAN "
                 "IN 1950 WILL LAST INTO 2027, WITH A NEAR-100% CHANCE IT "
                 "RUNS TO MARCH 2027.")
    for line in wrap(lead_body, 3, 620):
        cv.text(MX, by, line, 3, INK)
        by += BODY_LH
    by += 6
    cv.text(MX, by, "HEAT, FLOODS, DROUGHT RISK RISE.", 3, RED)
    lead_bottom = by + 7 * 3

    # lead graphic: thermometer panel (same height as the lead text)
    px0, py0, px1, py1 = 700, y, W - MX, lead_bottom
    cv.rect(px0, py0, px1 - px0, py1 - py0, PANEL)
    cv.rect(px0, py0, px1 - px0, 3, INK)
    cv.rect(px0, py1 - 3, px1 - px0, 3, INK)
    cv.rect(px0, py0, 3, py1 - py0, INK)
    cv.rect(px1 - 3, py0, 3, py1 - py0, INK)
    cv.text_center((px0 + px1) // 2, py0 + 12, "EL NINO STRENGTH", 2, GRAY)
    draw_thermometer(cv, (px0 + px1) // 2, py0 + 48, py1 - 84, 0.82)
    cv.text_center((px0 + px1) // 2, py1 - 24, "LASTS INTO 2027", 2, RED)

    y = lead_bottom + 8
    cv.hline(MX, y, CW, FAINT, 2)
    y += 10

    # ---- row 2: Nvidia / Kyiv ------------------------------------------
    col_w = (CW - 16) // 2
    rx = MX + col_w + 16
    end_l = story(cv, MX, y, col_w, "TECH", NAVY,
                  "HUANG ADMITS CHIPS SMUGGLED TO CHINA",
                  "AT A SENATE HEARING, HUANG ADMITTED NVIDIA-CHIP "
                  "COMPUTERS WERE SMUGGLED TO CHINA. WARREN ACCUSED "
                  "HIM OF LYING.")
    end_r = story(cv, rx, y, col_w, "UKRAINE", RED,
                  "RUSSIAN STRIKE HITS KYIV SHOPPING MALL",
                  "A RUSSIAN AIR STRIKE HIT A SHOPPING MALL IN KYIV, "
                  "KILLING 4 PEOPLE AND INJURING MANY MORE.")
    y = max(end_l, end_r) + 8
    cv.hline(MX, y, CW, FAINT, 2)
    y += 10

    # ---- row 3: Sudan / Markets ----------------------------------------
    end_l = story(cv, MX, y, col_w, "SUDAN", BLUE,
                  "UAE EXITS QUAD\nDEMANDS CEASEFIRE",
                  "THE UAE QUIT THE SUDAN QUAD, DEMANDING AN IMMEDIATE "
                  "UNCONDITIONAL CEASEFIRE AND A PURELY HUMANITARIAN "
                  "ROLE.")
    # markets cell: headline + bars + caption
    cv.chip(rx, y, "MARKETS", 2, PANEL, GREEN)
    hy = y + 36
    for line in wrap("GOLD SOARS AS OIL AND STOCKS SLIDE", 4, col_w):
        cv.text(rx, hy, line, 4, INK)
        hy += HEAD_LH
    end_y = draw_market_bars(cv, rx, hy + 6, col_w)
    cy = end_y + 10
    for line in wrap("CYBER STOCKS JUMPED AS THE NSA WARNED AI WEAKENS "
                     "ENCRYPTION.", 2, col_w):
        cv.text(rx, cy, line, 2, GRAY)
        cy += FOOT_LH
    end_r = cy
    y = max(end_l, end_r) + 8
    cv.hline(MX, y, CW, FAINT, 2)
    y += 10

    # ---- Mexico strip ----------------------------------------------------
    cv.text(MX, y, "MEXICO ARRESTS 13 OFFICIALS IN 'ENJAMBRE' SWEEP",
            3, INK)
    y += 7 * 3 + 6
    for line in wrap("OPERATION ENJAMBRE NETTED 13 CURRENT AND FORMER "
                     "OFFICIALS, INCLUDING 4 SITTING MAYORS.", 3, CW):
        cv.text(MX, y, line, 3, GRAY)
        y += BODY_LH
    y += 8
    cv.hline(MX, y, CW, FAINT, 2)
    y += 10

    # ---- footer: also today ----------------------------------------------
    footer = ("ALSO TODAY: BOLTON PROSECUTORS SEEK 5 YEARS. NEPAL DECLARES "
              "3,915 AUGUST FLOOD MISSING DEAD. LAVROV SAYS THE LEAKED "
              "MACRON-BURNHAM CALL IS REAL; PARIS AND LONDON DENY. RUSSIA "
              "WARNS RETALIATION OVER US DETENTION OF REPORTER AKINCHENKO. "
              "NORWAY REJECTS RE-ELECTING JORGEN WATNE FRYDNES AS NOBEL "
              "PEACE PRIZE CHAIR.")
    for line in wrap(footer, 2, CW):
        cv.text(MX, y, line, 2, GRAY)
        y += FOOT_LH
    print("footer bottom y:", y)

    return png_bytes(cv)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(build())
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
