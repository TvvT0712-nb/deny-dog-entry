#!/usr/bin/env python3
"""Deny Everything: a golden retriever, one exploded sofa cushion.

Draws one 1024x1024 editorial cartoon with a small pure-stdlib vector
rasterizer (supersampled 2x, box-downsampled) and writes it as a PNG to
/output/entry.png. No third-party packages, no network, no randomness:
the same bytes come out on every run.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor for anti-aliased edges

# Limited, punchy palette: cream wall, teal sofa, coral cushion skin,
# golden dog, white fluff, one ink for every outline.
INK = (35, 46, 45)
WALL = (250, 231, 196)
WALL_SHADE = (242, 214, 170)
FLOOR = (196, 132, 84)
FLOOR_LINE = (172, 108, 66)
RUG = (176, 62, 58)
RUG_RING = (222, 158, 96)
SOFA = (20, 122, 130)
SOFA_DARK = (13, 92, 102)
SOFA_LIGHT = (42, 148, 152)
CUSHION = (224, 92, 66)
CUSHION_DARK = (188, 66, 48)
FLUFF = (255, 253, 247)
FLUFF_SHADE = (222, 230, 232)
GOLD = (233, 168, 74)
GOLD_DARK = (196, 124, 44)
GOLD_DEEP = (164, 96, 32)
CREAM = (252, 230, 190)
NOSE = (40, 32, 30)
TONGUE = (232, 122, 138)
PAD = (150, 84, 70)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, size=SIZE, ss=SS):
        self.size = size
        self.ss = ss
        self.w = size * ss
        self.px = bytearray(self.w * self.w * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.w:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        start = (y * self.w + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def fill_all(self, color):
        self.px[:] = bytes(color) * (self.w * self.w)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * self.ss), int(y1 * self.ss) + 1):
            self._span(y, x0 * self.ss, x1 * self.ss, color)

    def ellipse(self, cx, cy, rx, ry, color):
        ss = self.ss
        y_lo = int((cy - ry) * ss)
        y_hi = int((cy + ry) * ss)
        for y in range(y_lo, y_hi + 1):
            dy = ((y / ss) - cy) / ry
            if abs(dy) > 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._span(y, (cx - dx) * ss, (cx + dx) * ss, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        ss = self.ss
        ys = [p[1] for p in points]
        y_lo = int(min(ys) * ss)
        y_hi = int(max(ys) * ss)
        n = len(points)
        for y in range(y_lo, y_hi + 1):
            fy = y / ss
            hits = []
            for i in range(n):
                x_a, y_a = points[i]
                x_b, y_b = points[(i + 1) % n]
                if (y_a <= fy < y_b) or (y_b <= fy < y_a):
                    t = (fy - y_a) / (y_b - y_a)
                    hits.append(x_a + t * (x_b - x_a))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self._span(y, hits[i] * ss, hits[i + 1] * ss, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for k in range(9):
                a = math.radians(a0 + k * 11.25)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, color)

    def segment(self, a, b, width, color):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny),
                      (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], color)
        self.circle(a[0], a[1], width / 2, color)
        self.circle(b[0], b[1], width / 2, color)

    def polyline(self, points, width, color):
        for a, b in zip(points, points[1:]):
            self.segment(a, b, width, color)

    def curve(self, p0, p1, p2, p3, width, color, steps=36):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            pts.append((
                u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
            ))
        self.polyline(pts, width, color)
        return pts

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, steps=40):
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, outline=INK, ow=7):
        self.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, outline)
        self.ellipse(cx, cy, rx - ow / 2, ry - ow / 2, fill)

    def outlined_rounded_rect(self, x0, y0, x1, y1, r, fill, ow=8):
        self.rounded_rect(x0 - ow / 2, y0 - ow / 2, x1 + ow / 2, y1 + ow / 2,
                          r + ow / 2, INK)
        self.rounded_rect(x0 + ow / 2, y0 + ow / 2, x1 - ow / 2, y1 - ow / 2,
                          max(4, r - ow / 2), fill)

    def cloud(self, puffs, fill=FLUFF, ow=7):
        """A scalloped fluff mass: ink silhouette first, then the fill,
        so no interior seams show."""
        for cx, cy, r in puffs:
            self.circle(cx, cy, r + ow / 2, INK)
        for cx, cy, r in puffs:
            self.circle(cx, cy, r - ow / 2, fill)

    def downsample(self):
        ss, size, w = self.ss, self.size, self.w
        out = bytearray(size * size * 3)
        area = ss * ss
        for y in range(size):
            for x in range(size):
                r = g = b = 0
                base = ((y * ss) * w + x * ss) * 3
                for dy in range(ss):
                    row = base + dy * w * 3
                    for dx in range(ss):
                        i = row + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                o = (y * size + x) * 3
                out[o] = r // area
                out[o + 1] = g // area
                out[o + 2] = b // area
        return bytes(out)


# --- hand-lettered stroke glyphs on a 4x6 grid (only what the gag says) ---
GLYPHS = {
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(1, 0), (3, 0)], [(2, 0), (2, 6)], [(1, 6), (3, 6)]],
    "S": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 2.4), (1, 3.2), (3, 3.4),
           (4, 4.2), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "C": [[(4, 1), (3, 0), (1, 0), (0, 1.2), (0, 4.8), (1, 6), (3, 6),
           (4, 5)]],
    "U": [[(0, 0), (0, 4.8), (1, 6), (3, 6), (4, 4.8), (4, 0)]],
    "O": [[(2 + 2 * math.cos(math.radians(a)),
            3 + 3 * math.sin(math.radians(a))) for a in range(-90, 271, 15)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (4, 1), (4, 2.2), (2.8, 3.2), (0, 3.2)],
          [(2, 3.2), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 2.8), (4, 0), (4, 6)]],
    "?": [[(0.6, 1), (1.4, 0), (3, 0), (3.8, 1), (3.4, 2.2), (2, 3),
           (2, 4)]],
    ".": [],
    " ": [],
}


def text_width(text, unit):
    return len(text) * 5.4 * unit - 1.4 * unit


def draw_text(cv, text, cx, y, unit, color=INK, weight=None):
    weight = weight or unit * 1.05
    x = cx - text_width(text, unit) / 2
    for ch in text:
        if ch == ".":
            cv.circle(x + 2 * unit, y + 5.7 * unit, weight * 0.62, color)
        elif ch == "?":
            for stroke in GLYPHS[ch]:
                cv.polyline([(x + gx * unit, y + gy * unit)
                             for gx, gy in stroke], weight, color)
            cv.circle(x + 2 * unit, y + 5.7 * unit, weight * 0.62, color)
        else:
            for stroke in GLYPHS[ch]:
                cv.polyline([(x + gx * unit, y + gy * unit)
                             for gx, gy in stroke], weight, color)
        x += 5.4 * unit


def puff(cv, cx, cy, r):
    cv.cloud([(cx - r * 0.72, cy + r * 0.28, r * 0.42),
              (cx - r * 0.38, cy - r * 0.18, r * 0.52),
              (cx + r * 0.05, cy - r * 0.42, r * 0.55),
              (cx + r * 0.48, cy - r * 0.1, r * 0.5),
              (cx + r * 0.78, cy + r * 0.3, r * 0.4),
              (cx - r * 0.15, cy + r * 0.38, r * 0.5),
              (cx + r * 0.35, cy + r * 0.4, r * 0.46)], ow=6)


def smooth(points, rounds=2):
    """Chaikin corner-cutting for organic closed silhouettes."""
    pts = points
    for _ in range(rounds):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            out.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            out.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        pts = out
    return pts


def draw_scene(cv):
    # Room: wall, floor, rug.
    cv.fill_all(WALL)
    cv.rect(0, 742, 1024, 1024, FLOOR)
    for y in (792, 852, 918, 986):
        cv.rect(0, y, 1024, y + 5, FLOOR_LINE)
    cv.ellipse(512, 918, 470, 96, RUG)
    cv.ellipse(512, 918, 408, 76, RUG_RING)
    cv.ellipse(512, 918, 356, 60, RUG)
    # A plain picture frame on the wall, knocked crooked by the blast.
    cv.polygon([(96, 96), (252, 78), (262, 196), (106, 214)], INK)
    cv.polygon([(110, 108), (240, 93), (248, 184), (118, 200)], WALL_SHADE)
    cv.circle(178, 138, 26, CUSHION)
    cv.polygon([(124, 196), (178, 140), (214, 178), (238, 152), (244, 190)],
               SOFA)

    # Sofa back and arms.
    cv.outlined_rounded_rect(104, 292, 920, 676, 64, SOFA, ow=10)
    # Intact back cushions either side of the crime scene.
    cv.outlined_rounded_rect(138, 326, 356, 612, 44, SOFA_LIGHT, ow=8)
    cv.outlined_rounded_rect(668, 326, 886, 612, 44, SOFA_LIGHT, ow=8)
    for x in (247, 777):
        cv.circle(x, 470, 13, SOFA_DARK)
    # Seat base.
    cv.outlined_rounded_rect(96, 626, 928, 838, 42, SOFA_DARK, ow=10)
    # Intact seat cushions left and right (coral, like the victim).
    cv.outlined_rounded_rect(196, 600, 362, 706, 34, CUSHION, ow=8)
    cv.outlined_rounded_rect(662, 600, 828, 706, 34, CUSHION, ow=8)
    cv.polyline([(214, 626), (344, 626)], 5, CUSHION_DARK)
    cv.polyline([(680, 626), (810, 626)], 5, CUSHION_DARK)
    # Arms over the seat ends.
    cv.outlined_rounded_rect(50, 470, 208, 820, 58, SOFA, ow=10)
    cv.outlined_rounded_rect(816, 470, 974, 820, 58, SOFA, ow=10)
    cv.ellipse(129, 528, 54, 34, SOFA_LIGHT)
    cv.ellipse(895, 528, 54, 34, SOFA_LIGHT)
    # Stubby legs.
    for x in (150, 838):
        cv.polygon([(x, 830), (x + 38, 830), (x + 30, 884), (x + 8, 884)],
                   INK)

    # The exploded centre cushion: coral skin flaps peeled outward,
    # white stuffing erupting between them.
    cv.polygon([(356, 668), (222, 548), (286, 512), (322, 592), (398, 520),
                (424, 648), (378, 724), (330, 712)], INK)
    cv.polygon([(352, 656), (246, 556), (292, 532), (326, 598), (392, 542),
                (410, 644), (374, 706), (338, 698)], CUSHION)
    cv.polygon([(668, 668), (802, 548), (738, 512), (702, 592), (626, 520),
                (600, 648), (646, 724), (694, 712)], INK)
    cv.polygon([(672, 656), (778, 556), (732, 532), (698, 598), (632, 542),
                (614, 644), (650, 706), (686, 698)], CUSHION)
    # Stitch dashes on the flaps.
    for i in range(5):
        cv.segment((292 + i * 22, 600 - i * 4), (304 + i * 22, 596 - i * 4),
                   5, CUSHION_DARK)
        cv.segment((732 - i * 22, 600 - i * 4), (720 - i * 22, 596 - i * 4),
                   5, CUSHION_DARK)

    # The fluff throne the dog has claimed.
    throne = [(286, 682, 96), (392, 620, 104), (512, 606, 116),
              (632, 620, 104), (738, 682, 96), (330, 762, 100),
              (512, 776, 120), (694, 762, 100), (438, 706, 104),
              (586, 706, 104), (248, 748, 72), (776, 748, 72)]
    cv.cloud(throne, ow=8)
    # Soft shading scoops inside the mound.
    for cx, cy, r in ((330, 700, 40), (694, 700, 40), (392, 716, 44),
                      (636, 720, 46), (512, 790, 54)):
        cv.arc(cx, cy, r, r * 0.55, 15, 165, 7, FLUFF_SHADE)

    # Torn cushion skin draped over the fluff: coral fabric, burst seam,
    # stitching and a zipper, so the explosion reads as a cushion.
    for side in (-1, 1):
        base = 512 + side * 196
        flap = [(base + side * 6, 548), (base + side * 132, 630),
                (base + side * 104, 706), (base + side * 138, 790),
                (base + side * 44, 818), (base + side * 58, 736),
                (base - side * 8, 778), (base + side * 22, 690),
                (base - side * 22, 626)]
        cv.polygon([(x + side * 7, y) for x, y in flap], INK)
        cv.polygon(smooth(flap, 1), CUSHION)
        # Burst seam: jagged dark line with stitch dashes beside it.
        seam = [(base + side * 8, 586), (base + side * 44, 652),
                (base + side * 18, 716), (base + side * 48, 782)]
        cv.polyline(seam, 7, CUSHION_DARK)
        for i in range(6):
            t = i / 5
            x = base + side * (30 + 26 * t)
            y = 600 + 168 * t
            cv.segment((x, y), (x + side * 18, y + 8), 5, CREAM)
        # Zipper teeth along the lower edge.
        for i in range(5):
            cv.circle(base + side * (44 + i * 16), 792 - i * 7, 5, INK)

    draw_dog(cv)
    # Foreground fluff spilling over the seat front: the dog sits IN it.
    cv.cloud([(300, 812, 66), (410, 838, 76), (528, 846, 82),
              (646, 838, 76), (742, 812, 62), (470, 800, 70),
              (590, 800, 70)], ow=8)
    for cx, cy, r in ((404, 846, 40), (648, 850, 42), (300, 820, 34),
                      (528, 862, 46), (742, 824, 34)):
        cv.arc(cx, cy, r, r * 0.5, 15, 165, 7, FLUFF_SHADE)
    # One last scrap of cushion fabric, worn like a medal.
    cv.polygon([(448, 796), (518, 780), (532, 826), (462, 844)], INK)
    cv.polygon([(456, 798), (512, 786), (522, 820), (466, 834)], CUSHION)
    cv.polyline([(468, 806), (510, 796)], 5, CREAM)
    cv.polyline([(472, 822), (514, 812)], 5, CREAM)

    # Fluff everywhere else: arms, floor drifts, mid-air.
    puff(cv, 128, 452, 44)
    puff(cv, 900, 446, 48)
    puff(cv, 196, 884, 58)
    puff(cv, 838, 892, 64)
    puff(cv, 512, 936, 52)
    puff(cv, 250, 300, 34)
    puff(cv, 792, 262, 30)
    puff(cv, 700, 150, 26)
    puff(cv, 318, 168, 24)
    for cx, cy, r in ((430, 210, 13), (612, 238, 11), (176, 640, 14),
                      (862, 664, 12), (300, 850, 12), (730, 856, 13)):
        puff(cv, cx, cy, r)

    # The denial, in a speech bubble.
    cv.polygon([(640, 178), (676, 262), (706, 172)], INK)
    cv.polygon([(650, 176), (676, 240), (696, 172)], WHITE)
    cv.outlined_ellipse(782, 110, 212, 86, WHITE, ow=8)
    draw_text(cv, "THIS CUSHION?", 784, 68, 5.3)
    draw_text(cv, "NEVER MET IT.", 784, 114, 5.3)


def draw_dog(cv):
    cx = 512
    # Tail curling out of the fluff, wagging with innocence.
    cv.curve((640, 720), (742, 716), (778, 640), (742, 574), 46, INK)
    cv.curve((640, 720), (742, 716), (778, 640), (742, 574), 34, GOLD)
    cv.curve((742, 574), (728, 548), (706, 540), (690, 552), 30, CREAM)
    # Hind paws planted wide in the fluff.
    for side in (-1, 1):
        cv.outlined_ellipse(cx + side * 168, 756, 74, 42, GOLD, ow=8)
        for toe in (-1, 0, 1):
            cv.segment((cx + side * 168 + toe * 34, 730),
                       (cx + side * 168 + toe * 34, 756), 6, GOLD_DEEP)
    # Body: chest out, sitting bolt upright like a statue of innocence.
    body = [(cx - 128, 760), (cx - 142, 560), (cx - 104, 452),
            (cx + 104, 452), (cx + 142, 560), (cx + 128, 760),
            (cx + 60, 792), (cx - 60, 792)]
    cv.polygon(smooth([(x + (10 if x > cx else -10), y)
                       for x, y in body]), INK)
    cv.polygon(smooth(body), GOLD)
    # Cream chest bib.
    cv.ellipse(cx, 606, 82, 132, CREAM)
    cv.ellipse(cx, 520, 64, 84, CREAM)
    for i, y in enumerate((560, 606, 652)):
        w = 58 - i * 8
        cv.polyline([(cx - w, y), (cx - w // 2, y + 22), (cx, y),
                     (cx + w // 2, y + 22), (cx + w, y)], 7, (238, 205, 150))
    # Planted front leg (viewer left), paw flat and firm.
    cv.curve((cx - 96, 540), (cx - 128, 640), (cx - 122, 712),
             (cx - 104, 756), 62, INK)
    cv.curve((cx - 96, 540), (cx - 128, 640), (cx - 122, 712),
             (cx - 104, 756), 48, GOLD)
    cv.outlined_ellipse(cx - 100, 772, 52, 34, GOLD, ow=8)
    for toe in (-1, 0, 1):
        cv.segment((cx - 100 + toe * 30, 750), (cx - 100 + toe * 30, 776),
                   6, GOLD_DEEP)
    # Ears: long golden curtains framing the face.
    for side in (-1, 1):
        ear = [(cx + side * 96, 252), (cx + side * 178, 286),
               (cx + side * 196, 420), (cx + side * 160, 528),
               (cx + side * 104, 540), (cx + side * 82, 420),
               (cx + side * 84, 320)]
        cv.polygon(smooth([(x + side * 8, y) for x, y in ear]), INK)
        cv.polygon(smooth(ear), GOLD_DARK)
        cv.curve((cx + side * 120, 320), (cx + side * 152, 400),
                 (cx + side * 146, 470), (cx + side * 122, 516),
                 10, GOLD_DEEP)
    # Head, chin high.
    cv.outlined_ellipse(cx, 372, 152, 140, GOLD, ow=9)
    # Forehead blaze.
    cv.ellipse(cx, 302, 54, 62, (246, 198, 122))
    # Muzzle.
    cv.outlined_ellipse(cx, 448, 104, 68, CREAM, ow=7)
    # Nose, slightly upturned.
    cv.outlined_ellipse(cx, 414, 42, 30, NOSE, ow=5)
    cv.ellipse(cx - 14, 404, 13, 8, (110, 96, 92))
    # Mouth: a smug, lopsided, closed smile. The dog is not talking.
    cv.curve((cx, 444), (cx, 466), (cx - 4, 476), (cx - 30, 482),
             8, INK)
    cv.curve((cx - 30, 482), (cx - 62, 488), (cx - 84, 474), (cx - 88, 456),
             8, INK)
    cv.curve((cx, 476), (cx + 34, 490), (cx + 70, 484), (cx + 88, 458),
             8, INK)
    # Eyes: half-lidded, looking hard away from the cushion (up-left),
    # while the paw and the bubble do the denying.
    for side in (-1, 1):
        ex = cx + side * 66
        cv.outlined_ellipse(ex, 356, 35, 32, WHITE, ow=6)
        cv.circle(ex - 16, 350, 16, NOSE)
        cv.circle(ex - 21, 344, 5, WHITE)
        # Heavy lid of supreme unbotheredness, pupils peeking under it.
        cv.polygon([(ex - 38, 322), (ex + 38, 322), (ex + 36, 342),
                    (ex - 36, 342)], GOLD)
        cv.polyline([(ex - 37, 342), (ex + 37, 342)], 8, INK)
    # Brows: one arched in outrage, one flat with boredom.
    cv.arc(cx - 66, 322, 42, 26, 190, 335, 11, GOLD_DEEP)
    cv.polyline([(cx + 28, 314), (cx + 104, 322)], 11, GOLD_DEEP)
    # Cheek blush of a dog who has never blushed.
    cv.ellipse(cx - 116, 430, 26, 15, (244, 178, 128))
    cv.ellipse(cx + 116, 430, 26, 15, (244, 178, 128))
    # Raised front paw (viewer right), drawn over the ear so it reads:
    # "stop. talk to the paw."
    cv.curve((cx + 92, 556), (cx + 196, 596), (cx + 238, 528),
             (cx + 232, 462), 62, INK)
    cv.curve((cx + 92, 556), (cx + 196, 596), (cx + 238, 528),
             (cx + 232, 462), 48, GOLD)
    cv.outlined_ellipse(cx + 232, 428, 56, 64, GOLD, ow=8)
    cv.ellipse(cx + 232, 446, 30, 26, PAD)
    for dx, dy in ((-36, -34), (-12, -48), (12, -48), (36, -34)):
        cv.ellipse(cx + 232 + dx, 428 + dy, 13, 17, PAD)
    # A tuft of evidence worn as a wig, and a puff stuck to one ear.
    puff(cv, cx - 30, 228, 52)
    puff(cv, cx + 168, 330, 34)
    puff(cv, cx - 150, 486, 30)


def encode_png(rgb, size=SIZE):
    stride = size * 3
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw_scene(cv)
    png = encode_png(cv.downsample())
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    directory = os.path.dirname(out)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    main()
