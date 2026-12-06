#!/usr/bin/env python3
"""Render the front page of Saturday 5 December 2026 as a single PNG.

This session draws the page from scratch: a newspaper front page with
a masthead and a checked date, one lead story, a world map marking
where the news happened, a 5 x 4 grid of story cards (region tag,
small drawn glyph, headline, "Why it matters" line) and an
"Also today" strip. Every fact was checked against live reporting of
4-5 December 2026 (the day's news as reported on 5 December);
see README.md for the source list.

Run:  python3 render.py [output-path]
Default output is entry.png next to this script. Needs Pillow and the
Liberation fonts shipped with most Linux desktops. The drawing is
fully deterministic: same code, same bytes, every run.
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PAGE_W, PAGE_H = 1024, 1024
MARGIN = 30

# -- palette -----------------------------------------------------------
PAPER = (248, 244, 233)
CARD = (255, 255, 255)
INK = (22, 22, 20)
SLATE = (60, 60, 64)
MUTED = (98, 94, 84)
RED = (176, 32, 22)
NAVY = (24, 36, 80)
GOLD = (210, 158, 36)
TEAL = (16, 108, 94)
ORANGE = (196, 108, 22)
GREEN = (44, 108, 60)
PLUM = (108, 60, 108)
EDGE = (188, 182, 168)
STRIP_BG = (236, 228, 212)
SEA = (224, 234, 238)
LAND = (194, 196, 166)
CREAM = (232, 230, 222)

# -- fonts -------------------------------------------------------------
SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SANS_I = "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf"


def F(path, size):
    return ImageFont.truetype(path, size)


def wrap_lines(draw, text, font, widths):
    """Greedy wrap; each line may have its own pixel width, the last
    width repeating for any further lines."""
    lines, cur, li = [], "", 0
    for word in text.split():
        trial = (cur + " " + word).strip()
        w = widths[min(li, len(widths) - 1)]
        if draw.textlength(trial, font=font) <= w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur, li = word, li + 1
    if cur:
        lines.append(cur)
    return lines


def wrap(draw, text, font, width):
    return wrap_lines(draw, text, font, [width])


def block(draw, x, y, text, font, width, fill=INK, leading=1.25):
    """Draw a wrapped paragraph; return the y below its last line."""
    for line in wrap(draw, text, font, width):
        draw.text((x, y), line, font=font, fill=fill)
        y += int(font.size * leading)
    return y


def why_block(draw, x, y, body, width, fnt, bold, leading=1.2):
    """Draw 'Why: <body>' with a red bold prefix and italic body. The
    first line is shorter (the prefix takes room); later lines use the
    full width."""
    prefix = "Why: "
    pw = draw.textlength(prefix, font=bold)
    lines = wrap_lines(draw, body, fnt, [width - pw, width])
    draw.text((x, y), prefix, font=bold, fill=RED)
    draw.text((x + pw, y), lines[0], font=fnt, fill=SLATE)
    y += int(fnt.size * leading)
    for line in lines[1:]:
        draw.text((x, y), line, font=fnt, fill=SLATE)
        y += int(fnt.size * leading)
    return y


# ---------------------------------------------------------------- icons
# Each glyph draws inside (x, y, s): top-left corner and side length.
# Simple flat shapes, sized for s = 26.

def glyph_jet(d, x, y, s):
    cx = x + s // 2
    d.polygon([(cx, y + 1), (cx + 5, y + 11), (cx + 4, y + 19),
               (cx, y + 23), (cx - 4, y + 19), (cx - 5, y + 11)],
              fill=SLATE)
    d.polygon([(cx - 4, y + 15), (cx - 12, y + 23), (cx - 4, y + 21)],
              fill=RED)
    d.polygon([(cx + 4, y + 15), (cx + 12, y + 23), (cx + 4, y + 21)],
              fill=RED)
    d.polygon([(cx - 2, y + 23), (cx + 2, y + 23), (cx, y + s)], fill=ORANGE)


def glyph_mine(d, x, y, s):
    d.polygon([(x + 2, y + s - 5), (x + s // 3, y + 5),
               (x + 2 * s // 3, y + s - 5)], fill=(118, 88, 58))
    d.polygon([(x + s // 3, y + s - 5), (x + 2 * s // 3, y + 11),
               (x + s - 2, y + s - 5)], fill=(148, 118, 88))
    d.ellipse([x + s // 2 - 4, y + 1, x + s // 2 + 4, y + 9], fill=GOLD)
    d.line([x + 2, y + s - 2, x + s - 2, y + s - 2], fill=INK, width=2)


def glyph_flame(d, x, y, s):
    cx = x + s // 2
    d.polygon([(cx, y), (cx - 9, y + 12), (cx - 4, y + 12), (cx - 10, y + 20),
               (cx + 10, y + 20), (cx + 4, y + 12), (cx + 9, y + 12)],
              fill=ORANGE)
    d.ellipse([cx - 5, y + 12, cx + 5, y + 23], fill=GOLD)
    d.rectangle([x + 4, y + s - 4, x + s - 4, y + s - 1], fill=INK)


def glyph_missile(d, x, y, s):
    d.line([x + 4, y + s - 4, x + s - 4, y + 4], fill=SLATE, width=4)
    d.polygon([(x + s - 4, y + 4), (x + s - 10, y + 2), (x + s - 2, y + 10)],
              fill=RED)
    d.polygon([(x + 4, y + s - 4), (x + 10, y + s - 2), (x + 2, y + s - 10)],
              fill=ORANGE)
    for kx, ky in ((x + 8, y + 12), (x + 14, y + 18), (x + 20, y + 8)):
        d.ellipse([kx - 2, ky - 2, kx + 2, ky + 2], fill=GOLD)


def glyph_shield(d, x, y, s):
    cx = x + s // 2
    d.polygon([(cx - 11, y + 3), (cx + 11, y + 3), (cx + 11, y + 14),
               (cx, y + s - 2), (cx - 11, y + 14)], fill=NAVY)
    d.polygon([(cx - 6, y + 8), (cx + 6, y + 8), (cx + 6, y + 15),
               (cx, y + 20), (cx - 6, y + 15)], fill=GOLD)
    d.line([cx - 3, y + 13, cx, y + 16], fill=NAVY, width=2)
    d.line([cx, y + 16, cx + 4, y + 10], fill=NAVY, width=2)


def glyph_podium(d, x, y, s):
    cx = x + s // 2
    d.ellipse([cx - 6, y + 1, cx + 6, y + 13], fill=NAVY)
    d.polygon([(cx - 12, y + 16), (cx + 12, y + 16), (cx + 8, y + s - 2),
               (cx - 8, y + s - 2)], fill=NAVY)
    d.rectangle([cx - 12, y + 16, cx + 12, y + 20], fill=GOLD)
    d.line([cx - 2, y + 23, cx + 2, y + 23], fill=PAPER, width=2)


def glyph_docs(d, x, y, s):
    d.rectangle([x + 4, y + 2, x + s - 8, y + s - 2], fill=PAPER,
                outline=NAVY, width=2)
    d.rectangle([x + 8, y + 6, x + s - 4, y + s - 6], fill=PAPER,
                outline=RED, width=2)
    for yy in (y + 10, y + 15, y + 20):
        d.line([x + 11, yy, x + s - 7, yy], fill=SLATE, width=2)


def glyph_megaphone(d, x, y, s):
    d.polygon([(x + 2, y + 10), (x + 14, y + 4), (x + 14, y + 24),
               (x + 2, y + 18)], fill=RED)
    d.rectangle([x + 14, y + 4, x + s - 2, y + 24], fill=ORANGE)
    d.rectangle([x + 2, y + 18, x + 8, y + s - 2], fill=SLATE)
    for i in range(3):
        d.arc([x + s - 6, y + 6 + i * 3, x + s + 2, y + 22 - i * 3],
              -60, 60, fill=RED, width=2)


def glyph_globe(d, x, y, s):
    cx, cy = x + s // 2, y + s // 2
    d.ellipse([x + 2, y + 2, x + s - 2, y + s - 2], outline=NAVY, width=2,
              fill=(200, 220, 235))
    d.ellipse([cx - 7, cy - 9, cx + 3, cy + 1], fill=GREEN)
    d.ellipse([cx - 1, cy + 3, cx + 8, cy + 10], fill=GREEN)
    d.arc([x + 2, y + 2, x + s - 2, y + s - 2], 200, 340, fill=NAVY, width=2)


def glyph_handshake(d, x, y, s):
    d.polygon([(x + 2, y + 10), (x + 12, y + 4), (x + s - 2, y + 12),
               (x + s - 8, y + 20), (x + 8, y + 20)], fill=TEAL)
    d.line([x + 4, y + 12, x + s - 6, y + 12], fill=PAPER, width=2)
    d.line([x + 10, y + 16, x + s - 10, y + 16], fill=PAPER, width=2)


def glyph_ballot(d, x, y, s):
    cx = x + s // 2
    d.rectangle([cx - 13, y + 12, cx + 13, y + s - 2], fill=ORANGE)
    d.rectangle([cx - 17, y + 6, cx + 17, y + 14], fill=ORANGE)
    d.rectangle([cx - 4, y + 9, cx + 4, y + 12], fill=PAPER)
    d.line([cx - 9, y + 20, cx - 3, y + 26], fill=(255, 255, 255), width=3)
    d.line([cx - 3, y + 26, cx + 10, y + 14], fill=(255, 255, 255), width=3)


def glyph_roadblock(d, x, y, s):
    for i in range(3):
        yy = y + 6 + i * 8
        d.rectangle([x + 2, yy, x + s - 2, yy + 5],
                    fill=RED if i % 2 == 0 else PAPER,
                    outline=INK, width=1)
    d.rectangle([x + 5, y + s - 6, x + 9, y + s - 1], fill=INK)
    d.rectangle([x + s - 9, y + s - 6, x + s - 5, y + s - 1], fill=INK)


def glyph_ship(d, x, y, s):
    d.polygon([(x + 1, y + 16), (x + s - 1, y + 16), (x + s - 6, y + 24),
               (x + 6, y + 24)], fill=NAVY)
    d.rectangle([x + 6, y + 8, x + 14, y + 16], fill=RED)
    d.rectangle([x + 16, y + 11, x + 24, y + 16], fill=GOLD)
    d.line([x + 20, y + 2, x + 20, y + 8], fill=INK, width=2)
    for wx in (x + 2, x + 12, x + 22):
        d.arc([wx, y + 26, wx + 8, y + 30], 180, 360, fill=TEAL, width=2)


def glyph_chip(d, x, y, s):
    g = GOLD
    for i in range(4):
        off = (i + 1) * s // 5
        d.rectangle([x + off - 3, y - 5, x + off + 3, y], fill=g)
        d.rectangle([x + off - 3, y + s, x + off + 3, y + s + 5], fill=g)
        d.rectangle([x - 5, y + off - 3, x, y + off + 3], fill=g)
        d.rectangle([x + s, y + off - 3, x + s + 5, y + off + 3], fill=g)
    d.rounded_rectangle([x, y, x + s, y + s], radius=s // 6, fill=g)
    i2 = s // 3
    d.rectangle([x + s // 2 - i2 // 2, y + s // 2 - i2 // 2,
                 x + s // 2 + i2 // 2, y + s // 2 + i2 // 2],
                outline=PAPER, width=3)


def glyph_board(d, x, y, s):
    cell = s // 4
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0:
                d.rectangle([x + c * cell, y + r * cell,
                             x + (c + 1) * cell, y + (r + 1) * cell],
                            fill=INK)
    d.rectangle([x, y, x + s, y + s], outline=INK, width=2)
    d.ellipse([x + cell + 2, y + cell + 2, x + 2 * cell - 2,
               y + 2 * cell - 2], fill=RED)


def glyph_flag(d, x, y, s):
    d.polygon([(x + 2, y + s - 4), (x + 10, y + 8), (x + 20, y + s - 4)],
              fill=GREEN)
    d.polygon([(x + 12, y + s - 4), (x + 20, y + 12), (x + s - 2, y + s - 4)],
              fill=TEAL)
    d.line([x + 14, y + 2, x + 14, y + 14], fill=INK, width=2)
    d.polygon([(x + 14, y + 2), (x + 24, y + 5), (x + 14, y + 9)], fill=RED)


def glyph_leaf(d, x, y, s):
    cx, cy = x + s // 2, y + s // 2 - 2
    d.polygon([(cx, cy - s // 2), (cx + 4, cy - 6), (cx + 12, cy - 12),
               (cx + 8, cy - 2), (cx + 14, cy - 2), (cx + 7, cy + 5),
               (cx + 10, cy + 12), (cx + 3, cy + 9), (cx, cy + 14),
               (cx - 3, cy + 9), (cx - 10, cy + 12), (cx - 7, cy + 5),
               (cx - 14, cy - 2), (cx - 8, cy - 2), (cx - 12, cy - 12),
               (cx - 4, cy - 6)], fill=RED)
    d.line([cx, cy + 12, cx, y + s], fill=RED, width=2)


def glyph_ball(d, x, y, s):
    cx, cy = x + s // 2, y + s // 2
    d.ellipse([x + 2, y + 2, x + s - 2, y + s - 2], fill=PAPER,
              outline=INK, width=2)
    d.polygon([(cx, cy - 6), (cx + 6, cy - 2), (cx + 4, cy + 6),
               (cx - 4, cy + 6), (cx - 6, cy - 2)], fill=INK)
    for ang in (90, 210, 330):
        rad = math.radians(ang)
        d.line([cx, cy, cx + int(11 * math.cos(rad)),
                cy + int(11 * math.sin(rad))], fill=INK, width=2)


def glyph_star(d, x, y, s):
    cx, cy = x + s // 2, y + s // 2
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        r = s // 2 if k % 2 == 0 else s // 5
        pts.append((cx + int(r * math.cos(ang)), cy + int(r * math.sin(ang))))
    d.polygon(pts, fill=GOLD)



def glyph_blast(d, x, y, s):
    cx, cy = x + s // 2, y + s // 2
    spikes = []
    for k in range(12):
        ang = -math.pi / 2 + k * math.pi / 6
        r = s // 2 - 1 if k % 2 == 0 else s // 4
        spikes.append((cx + int(r * math.cos(ang)),
                       cy + int(r * math.sin(ang))))
    d.polygon(spikes, fill=ORANGE)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=GOLD)


def glyph_chart(d, x, y, s):
    d.line([x + 2, y + s - 4, x + s - 2, y + s - 4], fill=INK, width=2)
    d.line([x + 2, y + s - 4, x + 2, y + 2], fill=INK, width=2)
    for i, h in enumerate((9, 15, 12, 20)):
        bx = x + 5 + i * 6
        d.rectangle([bx, y + s - 5 - h, bx + 4, y + s - 5], fill=TEAL)
    d.ellipse([x + s - 8, y + 1, x + s - 3, y + 6], fill=RED)


def glyph_cross(d, x, y, s):
    cx, cy = x + s // 2, y + s // 2
    d.ellipse([x + 1, y + 1, x + s - 1, y + s - 1], fill=(220, 240, 235),
              outline=TEAL, width=2)
    d.rectangle([cx - 3, cy - 10, cx + 3, cy + 10], fill=RED)
    d.rectangle([cx - 10, cy - 3, cx + 10, cy + 3], fill=RED)


def glyph_rocket(d, x, y, s):
    cx = x + s // 2
    cy = y + s // 2
    d.polygon([(cx, y + 1), (cx + 5, y + 11), (cx + 5, y + 19),
               (cx, y + 23), (cx - 5, y + 19), (cx - 5, y + 11)],
              fill=SLATE)
    d.polygon([(cx - 5, y + 13), (cx - 11, y + 23), (cx - 5, y + 19)],
              fill=RED)
    d.polygon([(cx + 5, y + 13), (cx + 11, y + 23), (cx + 5, y + 19)],
              fill=RED)
    d.ellipse([cx - 3, cy - 7, cx + 3, cy - 1], fill=GOLD)
    d.polygon([(cx - 2, y + 23), (cx + 2, y + 23), (cx, y + s)], fill=ORANGE)


GLYPHS = {
    "jet": glyph_jet, "mine": glyph_mine, "flame": glyph_flame,
    "missile": glyph_missile, "shield": glyph_shield, "podium": glyph_podium,
    "docs": glyph_docs, "megaphone": glyph_megaphone, "globe": glyph_globe,
    "handshake": glyph_handshake, "ballot": glyph_ballot,
    "roadblock": glyph_roadblock, "ship": glyph_ship, "chip": glyph_chip,
    "board": glyph_board, "flag": glyph_flag, "leaf": glyph_leaf,
    "ball": glyph_ball, "star": glyph_star,
    "blast": glyph_blast, "chart": glyph_chart,
    "cross": glyph_cross, "rocket": glyph_rocket,
}


# ---------------------------------------------------------------- the map
# Coarse equirectangular continent outlines (lon, lat). Deliberately
# rough: at ~90 px tall they read as a world map with labelled regions.

CONTINENTS = [
    # North America
    [(-168, 66), (-145, 70), (-125, 71), (-100, 72), (-85, 70),
     (-75, 62), (-65, 60), (-55, 52), (-60, 46), (-70, 42), (-76, 36),
     (-81, 26), (-86, 21), (-92, 18), (-97, 16), (-90, 13), (-83, 9),
     (-79, 8), (-86, 12), (-94, 17), (-104, 23), (-112, 28), (-120, 36),
     (-125, 42), (-130, 54), (-145, 60), (-160, 58), (-168, 66)],
    # Greenland
    [(-52, 60), (-40, 64), (-30, 68), (-22, 70), (-28, 76), (-45, 80),
     (-58, 76), (-54, 68), (-52, 60)],
    # South America
    [(-79, 9), (-70, 11), (-60, 8), (-52, 5), (-44, -3), (-35, -8),
     (-39, -16), (-41, -23), (-48, -28), (-57, -38), (-66, -47),
     (-70, -54), (-74, -48), (-73, -37), (-71, -22), (-76, -14),
     (-81, -6), (-79, 9)],
    # Europe
    [(-10, 36), (-9, 43), (-4, 48), (-1, 51), (4, 53), (8, 57), (12, 60),
     (18, 64), (25, 70), (32, 70), (35, 66), (28, 60), (21, 55),
     (14, 54), (8, 52), (0, 50), (-4, 48), (-2, 44), (-6, 38), (-10, 36)],
    # Africa
    [(-17, 15), (-16, 24), (-10, 30), (-5, 35), (5, 37), (11, 34),
     (20, 32), (30, 31), (34, 27), (38, 20), (43, 12), (51, 11), (46, 4),
     (41, -5), (37, -14), (33, -22), (28, -30), (20, -35), (15, -30),
     (13, -20), (11, -8), (9, 0), (5, 5), (-4, 5), (-10, 7), (-14, 11),
     (-17, 15)],
    # Asia
    [(30, 36), (36, 42), (42, 46), (48, 50), (52, 58), (56, 66),
     (65, 70), (75, 72), (90, 75), (105, 76), (120, 73), (135, 71),
     (150, 70), (162, 66), (170, 62), (160, 55), (150, 59), (142, 52),
     (138, 46), (130, 42), (126, 38), (121, 33), (119, 26), (112, 21),
     (108, 15), (104, 9), (100, 8), (96, 12), (92, 20), (88, 22),
     (83, 17), (79, 13), (76, 9), (73, 18), (68, 23), (63, 25), (58, 26),
     (53, 28), (49, 30), (44, 29), (40, 25), (38, 22), (35, 28),
     (33, 33), (30, 36)],
    # South-East Asian islands
    [(96, 5), (101, 0), (106, -3), (111, -5), (116, -7), (121, -9),
     (126, -9), (131, -7), (136, -5), (141, -8), (136, -10), (128, -10),
     (120, -9), (112, -7), (104, -2), (99, 3), (96, 5)],
    # Australia
    [(114, -22), (116, -31), (121, -34), (128, -32), (134, -33),
     (139, -36), (145, -38), (150, -37), (153, -31), (151, -24),
     (146, -19), (142, -11), (137, -14), (132, -12), (126, -15),
     (120, -18), (114, -22)],
    # New Zealand
    [(167, -45), (170, -42), (174, -39), (178, -38), (175, -41),
     (169, -46), (167, -45)],
]

# (lon, lat) of the day's places, drawn as red dots on the map.
MAP_DOTS = [
    (-97.8, 31.1), (56.5, 26.5), (62.0, 29.0), (119.3, 26.1),
    (30.5, 50.4), (43.3, 54.9), (-77.0, 38.9), (116.4, 39.9),
    (28.3, -15.4), (127.0, 37.5), (8.9, 9.9), (-16.6, 13.5),
    (42.1, 16.7), (72.8, 19.1), (10.2, 36.8), (-80.2, 25.8),
    (31.2, 30.0),
]

MAP_LABELS = [
    ("NORTH AMERICA", -100, 52), ("SOUTH AMERICA", -58, -18),
    ("EUROPE", -16, 60), ("AFRICA", 18, 8), ("ASIA", 95, 55),
    ("OCEANIA", 140, -32),
]


def draw_map(img, x0, y0, x1, y1):
    """Draw the map on its own layer first, so landmasses that poke
    past the top edge are clipped to the map box, then paste it in."""
    mw, mh = x1 - x0, y1 - y0
    layer = Image.new("RGB", (mw, mh), SEA)
    ld = ImageDraw.Draw(layer)

    def proj(lon, lat):
        px = (lon + 180.0) / 360.0 * mw
        py = (78.0 - lat) / 150.0 * mh
        return px, py

    for poly in CONTINENTS:
        ld.polygon([proj(lon, lat) for lon, lat in poly], fill=LAND,
                   outline=(120, 124, 96))
    for lon, lat in MAP_DOTS:
        px, py = proj(lon, lat)
        ld.ellipse([px - 4, py - 4, px + 4, py + 4], fill=RED,
                   outline=(255, 255, 255), width=1)
    fnt = F(SANS_B, 11)
    for text, lon, lat in MAP_LABELS:
        px, py = proj(lon, lat)
        ld.text((px - ld.textlength(text, font=fnt) / 2, py), text, font=fnt,
                fill=(90, 92, 88))
    img.paste(layer, (x0, y0))
    ImageDraw.Draw(img).rectangle([x0, y0, x1, y1], outline=EDGE, width=1)


# ---------------------------------------------------------------- stories
# Each grid story: region tag, band colour, headline, why-it-matters,
# sources, glyph name. Headlines fit two lines and why-lines three
# lines at the card's text width (136 px).

STORIES = [
    {"tag": "PAKISTAN", "colour": RED,
     "headline": "SIEGE AT REKO DIQ ENDS; 8 HOSTAGES DEAD",
     "why": "All 7 gunmen are killed; 1 soldier dead, 1,000 staff evacuated.",
     "sources": "Reuters · AP", "glyph": "mine"},
    {"tag": "UKRAINE", "colour": NAVY,
     "headline": "AT LEAST 12 KILLED AS RUSSIA HITS UKRAINE",
     "why": "123 drones and 25 missiles overnight; Kyiv hit, a Dnipro dam damaged.",
     "sources": "Reuters · Kyiv Independent", "glyph": "missile"},
    {"tag": "GULF", "colour": NAVY,
     "headline": "F-16 CRASHES NEAR HORMUZ; PILOT RESCUED",
     "why": "Jet down Friday; a drone boat pulled the pilot out. Iran blames a U.S. jet.",
     "sources": "WSJ · Reuters · CENTCOM", "glyph": "jet"},
    {"tag": "GULF", "colour": TEAL,
     "headline": "IRAN CLAIMS FIVE TANKERS HIT NEAR HORMUZ",
     "why": "Tehran's claim is unverified, and the U.S. has not confirmed it.",
     "sources": "Reuters", "glyph": "ship"},
    {"tag": "RUSSIA", "colour": RED,
     "headline": "FIVE KILLED IN BLAST AT SAROV NUCLEAR SITE",
     "why": "Blast in a weapons shop; officials say no radiation leaked.",
     "sources": "AP", "glyph": "blast"},
    {"tag": "CHINA", "colour": ORANGE,
     "headline": "26 KILLED IN TUNNEL TRUCK FIRE",
     "why": "A semi-trailer blaze traps vehicles in Fujian's Jikeng tunnel.",
     "sources": "CCTV · Xinhua", "glyph": "flame"},
    {"tag": "USA", "colour": NAVY,
     "headline": "BOLTON JAILED 6 MONTHS OVER CLASSIFIED INFO",
     "why": "The ex-Trump adviser sent defence secrets to relatives.",
     "sources": "AP", "glyph": "docs"},
    {"tag": "USA", "colour": PLUM,
     "headline": "WALTZ NAMED WHITE HOUSE PRESS SECRETARY",
     "why": "The UN envoy takes the podium on 1 January 2027.",
     "sources": "AP", "glyph": "megaphone"},
    {"tag": "USA", "colour": GOLD,
     "headline": "BILLIE HOLIDAY PARDONED BY TRUMP",
     "why": "The jazz singer is pardoned posthumously, 67 years after her death.",
     "sources": "White House", "glyph": "star"},
    {"tag": "USA", "colour": SLATE,
     "headline": "U.S. JOBS: PAYROLLS DOWN 6,000; RATE 4.0%",
     "why": "November hiring stalls; jobless rate eases from 4.5% a year ago.",
     "sources": "BLS", "glyph": "chart"},
    {"tag": "CHINA", "colour": NAVY,
     "headline": "TIANWEN-2 TAKES SAMPLES FROM ASTEROID",
     "why": "Smallest body ever sampled; Kamo'oalewa samples back in late 2027.",
     "sources": "CNSA", "glyph": "rocket"},
    {"tag": "HEALTH", "colour": TEAL,
     "headline": "$40 HIV SHOT REACHES ZAMBIA",
     "why": "Lenacapavir, given twice a year, is nearly 100% effective.",
     "sources": "Global Fund · Unitaid", "glyph": "cross"},
    {"tag": "S. KOREA", "colour": NAVY,
     "headline": "YOON JAIL TERM CUT TO 23 YEARS",
     "why": "An appeals court cuts 30 years over drone flights into North Korea.",
     "sources": "Reuters · Yonhap", "glyph": "shield"},
    {"tag": "NIGERIA", "colour": RED,
     "headline": "AT LEAST 50 KILLED IN PLATEAU ATTACKS",
     "why": "Gunmen strike villages in Plateau State.",
     "sources": "Reuters", "glyph": "roadblock"},
    {"tag": "AFRICA", "colour": TEAL,
     "headline": "EBOLA TOLL: 12,500 CASES, 6,166 DEAD",
     "why": "Africa CDC's toll climbs as the outbreak spreads.",
     "sources": "Africa CDC", "glyph": "cross"},
    {"tag": "GAMBIA", "colour": GREEN,
     "headline": "GAMBIA POLLS CLOSE; FIRST WOMAN CANDIDATE",
     "why": "Isatou Touray runs as the count goes on; results expected Sunday.",
     "sources": "Reuters", "glyph": "ballot"},
    {"tag": "SAUDI", "colour": ORANGE,
     "headline": "HOUTHI MISSILE STRIKES FARASAN PIER",
     "why": "Damage is limited, no injuries; Riyadh vows a military response.",
     "sources": "AP · Reuters", "glyph": "missile"},
    {"tag": "INDIA", "colour": ORANGE,
     "headline": "INDIA LIFTS RATES BY 50 BASIS POINTS",
     "why": "The central bank raises its key rate by half a point.",
     "sources": "Reuters", "glyph": "flag"},
    {"tag": "TECH", "colour": SLATE,
     "headline": "NVIDIA DELAYS FILING, FLAGS WEAK CONTROLS",
     "why": "The 10-Q delay deepens unease after Huang's chip testimony.",
     "sources": "CNBC", "glyph": "chip"},
    {"tag": "G20", "colour": TEAL,
     "headline": "PUTIN WILL SKIP TRUMP'S FLORIDA G20",
     "why": "Lavrov leads Russia's delegation at the 14-15 December summit.",
     "sources": "Reuters", "glyph": "globe"},
]

LEAD = {
    "kicker": "USA  •  FORT HOOD, TEXAS  •  THE LEAD STORY",
    "headline": "FORT HOOD KILLER EXECUTED BY FIRING SQUAD",
    "body": ("Nidal Hasan, 56, was put to death on Saturday at Fort Hood, "
             "17 years after killing 13 people there in 2009. It is the "
             "first U.S. military execution since 1961 — and the first by "
             "firing squad since World War II."),
    "sources": ("Sources: U.S. Army, Wall Street Journal, CNN, AP — "
                "executed 5 Dec, 1:17 p.m. CST"),
}

ALSO_TODAY = (
    "Tunisia: 23 migrants die as a boat sinks off its coast  •  "
    "Cairo ring-road crash kills 30  •  "
    "Leaflets dropped over Havana calling for elections  •  "
    "Estonia closes its road border with Russia  •  "
    "UAE quits the Sudan mediation Quad  •  "
    "WEF offers its chair to Christine Lagarde"
)


def draw_card(d, box, story):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=8, fill=CARD, outline=EDGE, width=1)
    d.rounded_rectangle([x0, y0, x1, y0 + 22], radius=8, fill=story["colour"])
    d.rectangle([x0, y0 + 11, x1, y0 + 22], fill=story["colour"])
    d.text((x0 + 9, y0 + 4), story["tag"], font=F(SANS_B, 11),
           fill=(255, 255, 255))
    GLYPHS[story["glyph"]](d, x0 + 8, y0 + 30, 26)
    tx = x0 + 42
    text_w = (x1 - x0) - 42 - 8
    y = y0 + 28
    y = block(d, tx, y, story["headline"], F(SERIF_B, 13), text_w,
              leading=1.08)
    y += 2
    why_block(d, tx, y, story["why"], text_w, F(SANS_I, 11), F(SANS_B, 11),
              leading=1.2)


def draw_scales(d, x, y, s):
    """Scales of justice in gold, drawn large for the lead panel."""
    cx = x + s // 2
    d.rectangle([cx - 3, y + 10, cx + 3, y + s - 30], fill=GOLD)
    d.rectangle([x + 8, y + s - 30, x + s - 8, y + s - 26], fill=GOLD)
    d.line([x + 10, y + 14, x + s - 10, y + 14], fill=GOLD, width=4)
    d.ellipse([cx - 6, y + 2, cx + 6, y + 14], fill=GOLD)
    for side in (-1, 1):
        px = cx + side * (s // 2 - 12)
        d.line([px, y + 14, px, y + 44], fill=GOLD, width=2)
        d.polygon([(px - 20, y + 44), (px + 20, y + 44), (px, y + 62)],
                  outline=GOLD, width=3)
        d.line([px - 20, y + 44, px + 20, y + 44], fill=GOLD, width=3)
    d.ellipse([cx - 4, y + s - 22, cx + 4, y + s - 14], fill=GOLD)


def check_fits(d):
    """Every headline must wrap to at most 3 lines and every why-line
    to at most 3 lines at card width, the lead headline to at most 2
    lines and the lead body to at most 4, and the 'Also today' strip
    to at most 2 lines — or text would overflow its box. The why wrap
    mirrors why_block: the first line is shorter (the 'Why: ' prefix),
    the rest use the full width."""
    text_w = 136
    problems = []
    for story in STORIES:
        hl = wrap(d, story["headline"], F(SERIF_B, 13), text_w)
        pw = d.textlength("Why: ", font=F(SANS_B, 11))
        lines = wrap_lines(d, story["why"], F(SANS_I, 11),
                           [text_w - pw, text_w])
        if len(hl) > 3:
            problems.append(f"{story['tag']} headline wraps to {len(hl)} lines")
        if len(lines) > 3:
            problems.append(f"{story['tag']} why wraps to {len(lines)} lines")
    lead_hl = wrap(d, LEAD["headline"], F(SERIF_B, 28), 640)
    if len(lead_hl) > 2:
        problems.append(f"lead headline wraps to {len(lead_hl)} lines")
    lead_body = wrap(d, LEAD["body"], F(SERIF, 15), 640)
    if len(lead_body) > 4:
        problems.append(f"lead body wraps to {len(lead_body)} lines")
    strip = wrap(d, ALSO_TODAY, F(SERIF, 13), PAGE_W - 68 - 28 - 116)
    if len(strip) > 2:
        problems.append(f"also-today strip wraps to {len(strip)} lines")
    if problems:
        raise SystemExit("text does not fit: " + "; ".join(problems))


def build_page():
    img = Image.new("RGB", (PAGE_W, PAGE_H), PAPER)
    d = ImageDraw.Draw(img)
    check_fits(d)

    # outer frame
    d.rectangle([8, 8, PAGE_W - 9, PAGE_H - 9], outline=INK, width=3)
    d.rectangle([14, 14, PAGE_W - 15, PAGE_H - 15], outline=INK, width=1)

    # top line
    d.text((32, 22), "THE WORLD IN ONE PAGE", font=F(SANS_B, 17), fill=RED)
    right = "WORLD NEWS  •  ONE DAY, ONE IMAGE"
    d.text((PAGE_W - 32 - d.textlength(right, font=F(SANS_B, 17)), 22),
           right, font=F(SANS_B, 17), fill=MUTED)
    d.line([32, 48, PAGE_W - 32, 48], fill=INK, width=2)

    # masthead
    mast = "SATURDAY, 5 DECEMBER 2026"
    mw = d.textlength(mast, font=F(SERIF_B, 56))
    d.text(((PAGE_W - mw) / 2, 56), mast, font=F(SERIF_B, 56), fill=INK)

    # sub-line + date-check box (hand-drawn check: the fonts lack U+2713)
    d.text((32, 122), "The day's world news in one image — 21 stories",
           font=F(SERIF, 19), fill=MUTED)
    bx0, bx1 = PAGE_W - 32 - 392, PAGE_W - 32
    d.rounded_rectangle([bx0, 116, bx1, 148], radius=6, outline=RED, width=2)
    d.line([bx0 + 14, 131, bx0 + 19, 136], fill=RED, width=3)
    d.line([bx0 + 19, 136, bx0 + 28, 125], fill=RED, width=3)
    d.text((bx0 + 34, 120), "DATE CHECKED — SATURDAY, 5 DECEMBER 2026",
           font=F(SANS_B, 12), fill=RED)
    d.text((bx0 + 34, 134), "Day 339 of 2026 · checked against the calendar",
           font=F(SERIF, 10), fill=MUTED)
    d.line([32, 158, PAGE_W - 32, 158], fill=INK, width=2)
    d.line([32, 163, PAGE_W - 32, 163], fill=INK, width=1)

    # ---- lead story: navy panel -------------------------------------
    lx0, ly0, lx1, ly1 = 32, 174, PAGE_W - 32, 330
    d.rounded_rectangle([lx0, ly0, lx1, ly1], radius=12, fill=NAVY)
    d.text((lx0 + 20, ly0 + 12), LEAD["kicker"], font=F(SANS_B, 16),
           fill=GOLD)
    y = ly0 + 36
    y = block(d, lx0 + 20, y, LEAD["headline"], F(SERIF_B, 28), 640,
              fill=(255, 255, 255), leading=1.08)
    y += 6
    block(d, lx0 + 20, y, LEAD["body"], F(SERIF, 15), 640, fill=CREAM,
          leading=1.25)
    d.text((lx0 + 20, ly1 - 20), LEAD["sources"], font=F(SERIF, 13),
           fill=(190, 196, 220))
    draw_scales(d, lx1 - 168, ly0 + 26, 120)

    # ---- map band ----------------------------------------------------
    d.text((32, 336), "THE DAY ON THE MAP — 21 STORIES, SIX CONTINENTS",
           font=F(SANS_B, 14), fill=INK)
    note = "●  where the news happened"
    d.text((PAGE_W - 32 - d.textlength(note, font=F(SERIF, 13)), 336),
           note, font=F(SERIF, 13), fill=RED)
    draw_map(img, 32, 354, PAGE_W - 32, 436)

    # ---- 20-card grid -------------------------------------------------
    gap = 10
    cw = (PAGE_W - 2 * MARGIN - 4 * gap) // 5
    ch = 116
    gy0 = 446
    for i, story in enumerate(STORIES):
        row, col = divmod(i, 5)
        x0 = MARGIN + col * (cw + gap)
        y0 = gy0 + row * (ch + gap)
        draw_card(d, (x0, y0, x0 + cw, y0 + ch), story)

    # ---- also today strip ---------------------------------------------
    ay0 = 948
    d.rounded_rectangle([32, ay0, PAGE_W - 32, ay0 + 42], radius=8,
                        fill=STRIP_BG)
    label = "ALSO TODAY   "
    label_fnt = F(SANS_B, 13)
    body_fnt = F(SERIF, 13)
    lw = d.textlength(label, font=label_fnt)
    lines = wrap(d, ALSO_TODAY, body_fnt, PAGE_W - 68 - 28 - lw)
    d.text((46, ay0 + 6), label, font=label_fnt, fill=RED)
    d.text((46 + lw, ay0 + 6), lines[0], font=body_fnt, fill=INK)
    if len(lines) > 1:
        d.text((46, ay0 + 23), lines[1], font=body_fnt, fill=INK)

    return img


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("entry.png")
    img = build_page()
    img.save(out, "PNG")
    # Read the file back and report what was actually written, so a
    # truncated or mis-sized save is caught here and not at the gate.
    saved = Image.open(out)
    saved.load()
    print(f"wrote {out} ({out.stat().st_size} bytes, "
          f"{saved.size[0]}x{saved.size[1]} {saved.format})")


if __name__ == "__main__":
    main()
