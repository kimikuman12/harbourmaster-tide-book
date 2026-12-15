#!/usr/bin/env python3
"""Render the three dossier screenshots for The Harbourmaster's Tide Book.

Pure Python standard library: a tiny RGB rasterizer (gradients, polygons,
ellipses, thick strokes, a stroke font) plus a PNG writer built on
zlib/struct. The harbour painter mirrors the game's scene model: the same
corner at low tide and high tide, differing only in the logged changes.
"""
import math
import os
import random
import struct
import zlib

W, H = 1280, 800
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "screenshots")

# ---------------------------------------------------------------- rasterizer
class Canvas:
    def __init__(self, w=W, h=H, bg=(240, 230, 205)):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, col, a=1.0):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if a >= 1.0:
                self.px[i:i + 3] = bytes(col)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + col[k] * a)

    def rect(self, x, y, w, h, col, a=1.0):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x + w)), min(self.h, int(y + h))
        if a >= 1.0:
            row = bytes(col) * max(0, x1 - x0)
            for yy in range(y0, y1):
                i = (yy * self.w + x0) * 3
                self.px[i:i + len(row)] = row
        else:
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    self.set(xx, yy, col, a)

    def grad(self, x, y, w, h, top, bot):
        for yy in range(int(y), int(y + h)):
            t = (yy - y) / max(1, h)
            col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self.rect(x, yy, w, 1, col)

    def ellipse(self, cx, cy, rx, ry, col, a=1.0):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / max(1.0, ry)
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            if a >= 1.0:
                self.rect(cx - dx, yy, dx * 2, 1, col)
            else:
                for xx in range(int(cx - dx), int(cx + dx) + 1):
                    self.set(xx, yy, col, a)

    def circle(self, cx, cy, r, col, a=1.0):
        self.ellipse(cx, cy, r, r, col, a)

    def ring(self, cx, cy, r, col, width=5, a=1.0):
        steps = max(24, int(r * 6))
        for i in range(steps + 1):
            t = i / steps * 2 * math.pi
            self.circle(cx + r * math.cos(t), cy + r * math.sin(t), width / 2, col, a)

    def poly(self, pts, col, a=1.0):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if a >= 1.0:
                    self.rect(xs[i], yy, xs[i + 1] - xs[i], 1, col)
                else:
                    for xx in range(int(xs[i]), int(xs[i + 1]) + 1):
                        self.set(xx, yy, col, a)

    def line(self, x0, y0, x1, y1, col, width=3, a=1.0):
        dist = max(1.0, math.hypot(x1 - x0, y1 - y0))
        steps = int(dist / max(1.0, width * 0.45)) + 1
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, col, a)

    def path(self, pts, col, width=3, a=1.0, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for i in range(len(seq) - 1):
            self.line(seq[i][0], seq[i][1], seq[i + 1][0], seq[i + 1][1], col, width, a)

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
                       for y in range(self.h))
        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(raw, 9)) +
               chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)
        return len(png)

# ---------------------------------------------------------------- stroke font
# Glyphs as polylines on a 4x6 grid (y down). Uppercase only.
FONT = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(1, 4), (3, 4)]],
    "B": [[(0, 0), (0, 6)], [(0, 0), (3, 0), (4, 1.5), (3, 3), (0, 3)],
          [(3, 3), (4, 4.5), (3, 6), (0, 6)]],
    "C": [[(4, 1), (2, 0), (0, 2), (0, 4), (2, 6), (4, 5)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.5, 0), (4, 2), (4, 4), (2.5, 6), (0, 6)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 1), (2, 0), (0, 2), (0, 4), (2, 6), (4, 6), (4, 3.5), (2.5, 3.5)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(1, 0), (3, 0)], [(2, 0), (2, 6)], [(1, 6), (3, 6)]],
    "J": [[(4, 0), (4, 5), (2, 6), (0, 5)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0, 3)], [(1.6, 2.2), (4, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(2, 0), (4, 1), (4, 5), (2, 6), (0, 5), (0, 1), (2, 0)]],
    "P": [[(0, 6), (0, 0), (3, 0), (4, 1.5), (3, 3), (0, 3)]],
    "Q": [[(2, 0), (4, 1), (4, 5), (2, 6), (0, 5), (0, 1), (2, 0)], [(2.5, 4), (4, 6)]],
    "R": [[(0, 6), (0, 0), (3, 0), (4, 1.5), (3, 3), (0, 3)], [(2, 3), (4, 6)]],
    "S": [[(4, 1), (2, 0), (0, 1), (0, 2.5), (4, 3.5), (4, 5), (2, 6), (0, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 5), (2, 6), (4, 5), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (1, 6), (2, 2), (3, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    "0": [[(2, 0), (4, 1), (4, 5), (2, 6), (0, 5), (0, 1), (2, 0)], [(1, 5), (3, 1)]],
    "1": [[(1, 1.2), (2.5, 0), (2.5, 6)], [(1, 6), (4, 6)]],
    "2": [[(0, 1), (2, 0), (4, 1), (4, 2.5), (0, 6), (4, 6)]],
    "3": [[(0, 1), (2, 0), (4, 1), (3, 3), (0, 3)], [(3, 3), (4, 5), (2, 6), (0, 5)]],
    "4": [[(3, 6), (3, 0), (0, 4), (4, 4)]],
    "5": [[(4, 0), (0, 0), (0, 3), (3, 3), (4, 4.5), (2, 6), (0, 5)]],
    "6": [[(4, 1), (2, 0), (0, 3), (0, 5), (2, 6), (4, 5), (4, 3.5), (2, 3), (0, 4)]],
    "7": [[(0, 0), (4, 0), (2, 6)]],
    "8": [[(2, 0), (4, 1), (4, 2.5), (2, 3), (0, 2.5), (0, 1), (2, 0)],
          [(2, 3), (4, 3.8), (4, 5), (2, 6), (0, 5), (0, 3.8), (2, 3)]],
    "9": [[(0, 5), (2, 6), (4, 3), (4, 1), (2, 0), (0, 1), (0, 2.5), (2, 3), (4, 2)]],
    ":": [[(2, 1.2), (2, 1.6)], [(2, 4.6), (2, 5)]],
    "'": [[(2.4, 0), (1.8, 1.6)]],
    "-": [[(0.6, 3), (3.4, 3)]],
    ".": [[(2, 5.6), (2, 6)]],
    "/": [[(3.4, 0), (0.6, 6)]],
    "(": [[(3, 0), (1.4, 2), (1.4, 4), (3, 6)]],
    ")": [[(1, 0), (2.6, 2), (2.6, 4), (1, 6)]],
    "!": [[(2, 0), (2, 4.2)], [(2, 5.6), (2, 6)]],
    "+": [[(2, 1), (2, 5)], [(0.5, 3), (3.5, 3)]],
    ",": [[(2.2, 5), (1.6, 6.2)]],
}

def text_w(s, size):
    return len(s) * size * 0.62

def text(c, x, y, s, size, col, width=None, align="left"):
    s = s.upper()
    if align == "center":
        x -= text_w(s, size) / 2
    if align == "right":
        x -= text_w(s, size)
    width = width or max(2.0, size / 7.5)
    u = size / 6.0
    for ch in s:
        for stroke in FONT.get(ch, []):
            pts = [(x + gx * u, y + gy * u) for gx, gy in stroke]
            c.path(pts, col, width)
        x += size * 0.62
    return x

# ---------------------------------------------------------------- palettes
INK = (43, 33, 24)
PAPER = (243, 231, 207)
RED = (179, 49, 42)
TEAL = (23, 94, 99)
GOLD = (201, 154, 52)
QUAYS = [
    ("Customs Quay",        (246, 201, 139), (61, 125, 132),  (138, 74, 58),  (232, 211, 168)),
    ("Fishmarket Steps",    (168, 200, 221), (47, 111, 126),  (93, 110, 122), (240, 226, 196)),
    ("Lighthouse Causeway", (242, 177, 131), (53, 107, 125),  (122, 59, 52),  (238, 217, 174)),
    ("Coal Wharf",          (185, 179, 164), (70, 102, 107),  (76, 76, 82),   (217, 201, 163)),
    ("Ferry Landing",       (159, 208, 216), (46, 125, 134),  (150, 96, 60),  (244, 230, 192)),
    ("Net Lofts",           (217, 184, 201), (58, 109, 128),  (110, 74, 94),  (236, 216, 180)),
    ("The Outer Mole",      (143, 180, 204), (38, 88, 110),   (84, 72, 110),  (226, 210, 172)),
]
# change zones, relative coords, low/high — same model as the game
ZONES = {
    "boat":    ((.35, .72, .13), (.35, .60, .13)),
    "causeway": ((.65, .77, .12), (.65, .73, .12)),
    "cat":     ((.74, .80, .07), (.535, .715, .07)),
    "gulls":   ((.60, .53, .10), (.58, .23, .12)),
    "crates":  ((.74, .90, .10), (.79, .74, .10)),
    "flag":    ((.11, .20, .07), (.11, .20, .07)),
    "lamp":    ((.845, .16, .07), (.845, .16, .07)),
    "sail":    ((.35, .42, .10), (.35, .38, .10)),
    "buoy":    ((.56, .84, .06), (.615, .70, .06)),
}

# ---------------------------------------------------------------- the harbour
def harbour(c, x, y, w, h, side, quay=2, changed=(), found=(), seed=1911, figure=True):
    """Paint one panel. `changed` = change ids active on the high panel."""
    sky, sea, roof, wall = QUAYS[quay][1], QUAYS[quay][2], QUAYS[quay][3], QUAYS[quay][4]
    r = random.Random(seed)
    X = lambda v: x + v * w
    Y = lambda v: y + v * h
    S = w / 616.0  # scale unit vs the hero panel
    ch = lambda cid: side == "high" and cid in changed

    # sky + sun + clouds
    top = sky if side == "low" else (143, 195, 221)
    bot = (249, 231, 195) if side == "low" else (234, 242, 218)
    c.grad(x, y, w, h * .56, top, bot)
    sx, sy = (X(.47), Y(.25)) if side == "low" else (X(.47), Y(.12))
    for rad, a in ((64, .18), (46, .25), (32, .9)):
        c.circle(sx, sy, rad * S, (255, 223, 158), a)
    for _ in range(6):
        cx, cy, s = X(r.random()), Y(.05 + r.random() * .22), (24 + r.random() * 38) * S
        for k in range(4):
            c.ellipse(cx + k * s * .55 - s, cy + (6 if k % 2 else -3) * S,
                      s * .62, s * .30, (255, 252, 244), .8)
    # headland layers
    for base, col, amp in ((.54, (125, 144, 112), .10), (.57, (96, 118, 92), .06)):
        pts = [(x, Y(base))]
        for i in range(9):
            pts.append((X(i / 8), Y(base - amp * abs(math.sin(i * 1.3 + quay)) - .02 * r.random())))
        pts += [(x + w, Y(.58)), (x, Y(.58))]
        c.poly(pts, col)
    # water or mud
    wy = .66 if side == "low" else .54
    if side == "low":
        c.grad(x, Y(wy), w, h * (1 - wy), (148, 120, 88), (107, 86, 60))
        for _ in range(9):  # leftover pools
            c.ellipse(X(r.random()), Y(wy + .04 + r.random() * .24),
                      (20 + r.random() * 36) * S, (5 + r.random() * 6) * S, (150, 190, 200), .55)
        for _ in range(60):  # mud cracks
            mx, my = X(r.random()), Y(wy + .03 + r.random() * .27)
            c.line(mx, my, mx + (14 - r.random() * 28) * S, my + (5 + r.random() * 9) * S,
                   (60, 44, 28), 2 * S, .45)
    else:
        c.grad(x, Y(wy), w, h * (1 - wy), sea, (29, 78, 94))
        for _ in range(90):  # wave sparkle
            mx, my, s = X(r.random()), Y(wy + .02 + r.random() * .30), (8 + r.random() * 22) * S
            c.path([(mx, my), (mx + s / 2, my - 3 * S), (mx + s, my)], (255, 255, 255), 2 * S, .4)
    # raised stone terrace the harbour buildings stand on
    c.poly([(x, Y(.56)), (X(.43), Y(.56)), (X(.46), Y(.64)), (x, Y(.64))], (133, 116, 92))
    c.line(x, Y(.56), X(.43), Y(.56), (90, 74, 54), 4 * S)
    for i in range(6):
        c.line(X(i * .075), Y(.575), X(i * .075 + .02), Y(.635), (90, 74, 54), 2 * S, .5)
    # buildings, left
    for i, (bx, bw) in enumerate(((.015, .13), (.155, .11), (.275, .12))):
        top_b = .32 + ((seed >> i) % 3) * .025
        c.rect(X(bx), Y(top_b), w * bw, h * (.56 - top_b), wall)
        c.rect(X(bx), Y(top_b), w * bw, 5 * S, tuple(int(v * .8) for v in wall))
        c.poly([(X(bx - .012), Y(top_b)), (X(bx + bw / 2), Y(top_b - .085)),
                (X(bx + bw + .012), Y(top_b))], roof)
        for wyy in range(3):
            for wxx in range(2):
                lit = r.random() > .45
                if i == 0 and wxx == 0 and wyy == 1:
                    lit = not ch("window")
                col = (255, 216, 115) if lit else (51, 66, 78)
                c.rect(X(bx + .018 + wxx * .055), Y(top_b + .045 + wyy * .068),
                       w * .032, h * .045, col)
                c.rect(X(bx + .018 + wxx * .055), Y(top_b + .045 + wyy * .068),
                       w * .032, 3 * S, (90, 70, 50))
        c.rect(X(bx + bw / 2 - .016), Y(.49), w * .032, h * .07, (74, 56, 38))  # door
    # chimney smoke
    c.rect(X(.225), Y(.20), w * .028, h * .09, (110, 85, 64))
    if not ch("smoke"):
        for i in range(6):
            c.circle(X(.24 + i * .017), Y(.18 - i * .027), (8 + i * 3.6) * S,
                     (226, 222, 214), .92)
            c.circle(X(.235 + i * .017), Y(.175 - i * .027), (5 + i * 2.4) * S,
                     (250, 248, 242), .9)
    # harbour flag
    c.line(X(.085), Y(.30), X(.085), Y(.13), (74, 56, 38), 4 * S)
    flag_col = (36, 86, 168) if ch("flag") else RED
    c.poly([(X(.085), Y(.135)), (X(.14), Y(.125)), (X(.168), Y(.155)),
            (X(.13), Y(.188)), (X(.085), Y(.20))], flag_col)
    c.circle(X(.116), Y(.163), 6 * S, (247, 236, 210))
    # lighthouse on rocks
    c.poly([(X(.735), Y(.665)), (X(.80), Y(.555)), (X(.905), Y(.555)), (X(.975), Y(.665))],
           (92, 85, 76))
    c.poly([(X(.78), Y(.60)), (X(.83), Y(.555)), (X(.88), Y(.60))], (112, 104, 94))
    for i in range(5):
        y0, w0 = .56 - i * .082, .052 - i * .004
        c.poly([(X(.845 - w0), Y(y0)), (X(.845 + w0), Y(y0)),
                (X(.845 + w0 - .004), Y(y0 - .082)), (X(.845 - w0 + .004), Y(y0 - .082))],
               RED if i % 2 else (244, 234, 210))
    lamp_on = not ch("lamp")
    if lamp_on:
        for rad, a in ((66, .16), (44, .22), (26, .3)):
            c.circle(X(.845), Y(.128), rad * S, (255, 224, 130), a)
    c.rect(X(.812), Y(.105), w * .066, h * .045, (46, 42, 38))
    c.rect(X(.828), Y(.112), w * .034, h * .032, (255, 224, 130) if lamp_on else (60, 70, 80))
    c.poly([(X(.805), Y(.108)), (X(.845), Y(.060)), (X(.885), Y(.108))], (46, 42, 38))
    # causeway: stone path, or drowned to posts + foam
    if ch("causeway"):
        # the drowned stone path, ghosting under the water, posts above it
        c.poly([(X(.56), Y(.88)), (X(.79), Y(.635)), (X(.845), Y(.665)), (X(.65), Y(.92))],
               (120, 175, 180), .45)
        for i in range(6):
            t = i / 5
            px, py = X(.585 + t * .20), Y(.845 - t * .20)
            c.ellipse(px + 5 * S, py + h * .07, 16 * S, 5 * S, (255, 255, 255), .55)
            c.rect(px, py, 10 * S, h * .07, (58, 44, 30))
            c.ellipse(px + 5 * S, py, 8 * S, 4 * S, (92, 72, 50))
        c.path([(X(.57), Y(.865)), (X(.80), Y(.65))], (255, 255, 255), 3 * S, .55)
    else:
        c.poly([(X(.56), Y(.88)), (X(.79), Y(.635)), (X(.845), Y(.665)), (X(.65), Y(.92))],
               (186, 168, 134))
        c.path([(X(.56), Y(.88)), (X(.79), Y(.635)), (X(.845), Y(.665)), (X(.65), Y(.92))],
               (90, 74, 54), 3.5 * S, close=True)
        for i in range(7):
            t = i / 6
            c.line(X(.575 + t * .225), Y(.885 - t * .235), X(.66 + t * .19), Y(.915 - t * .24),
                   (90, 74, 54), 2.5 * S, .65)
        for i in range(6):
            t = i / 5
            px, py = X(.585 + t * .20), Y(.80 - t * .20)
            c.rect(px, py, 10 * S, h * .075, (58, 44, 30))
            c.ellipse(px + 5 * S, py, 8 * S, 4 * S, (92, 72, 50))
    # main fishing boat
    floats = ch("boat")
    bx, by = X(.35), Y(.60 if floats else .735)
    tilt = 0.0 if floats else -0.16
    def rot(px, py):
        return (bx + px * math.cos(tilt) - py * math.sin(tilt),
                by + px * math.sin(tilt) + py * math.cos(tilt))
    sail_col = (192, 69, 58) if ch("sail") else (242, 230, 200)
    c.poly([rot(4 * S, -h * .295), rot(w * .115, -h * .17), rot(4 * S, -h * .045)], sail_col)
    c.poly([rot(-4 * S, -h * .27), rot(-w * .085, -h * .16), rot(-4 * S, -h * .045)],
           (242, 230, 200) if ch("sail") else (226, 210, 172))
    c.line(*rot(0, 0), *rot(0, -h * .305), (74, 56, 38), 5 * S)
    c.line(*rot(0, -h * .30), *rot(w * .12, 0), (74, 56, 38), 2 * S, .7)
    c.line(*rot(0, -h * .30), *rot(-w * .11, 0), (74, 56, 38), 2 * S, .7)
    hull = (163, 59, 46) if quay % 2 == 0 else (46, 95, 122)
    c.poly([rot(-w * .115, 0), rot(w * .125, 0), rot(w * .085, h * .055),
            rot(-w * .07, h * .055)], hull)
    c.path([rot(-w * .115, -3 * S), rot(w * .125, -3 * S)], (244, 234, 210), 6 * S)
    if floats:
        c.ellipse(bx, Y(.668), w * .13, 9 * S, (255, 255, 255), .35)
        c.ellipse(bx, Y(.685), w * .10, 6 * S, (255, 255, 255), .22)
    # small boat
    sbx, sby = X(.63), Y(.70 if side == "low" else .615)
    c.poly([(sbx - w * .055, sby), (sbx + w * .06, sby), (sbx + w * .04, sby + h * .035),
            (sbx - w * .035, sby + h * .035)], (46, 95, 122))
    c.line(sbx, sby, sbx, sby - h * .13, (74, 56, 38), 3 * S)
    c.poly([(sbx + 3 * S, sby - h * .125), (sbx + w * .045, sby - h * .06),
            (sbx + 3 * S, sby - h * .02)], (242, 230, 200))
    # buoy
    buoy = (.615, .70) if ch("buoy") else (.56, .84)
    c.poly([(X(buoy[0] - .02), Y(buoy[1])), (X(buoy[0] + .02), Y(buoy[1])),
            (X(buoy[0]), Y(buoy[1] - .055))], (192, 69, 58))
    c.rect(X(buoy[0] - .014), Y(buoy[1] - .028), w * .028, 5 * S, (244, 234, 210))
    # gulls: wheeling overhead, or perched on their posts
    if ch("gulls"):
        for gx, gy, gs in ((.52, .19, 1.0), (.58, .155, 1.25), (.64, .20, 1.0),
                           (.55, .26, .85), (.62, .27, .8)):
            cx, cy = X(gx), Y(gy)
            for sgn in (-1, 1):  # swept wings
                c.poly([(cx, cy), (cx + sgn * 26 * S * gs, cy - 13 * S * gs),
                        (cx + sgn * 30 * S * gs, cy - 6 * S * gs),
                        (cx + sgn * 6 * S * gs, cy + 4 * S * gs)], (250, 248, 240))
                c.path([(cx, cy - 2 * S), (cx + sgn * 27 * S * gs, cy - 12 * S * gs)],
                       (90, 100, 110), 2.5 * S)
            c.ellipse(cx, cy, 11 * S * gs, 6 * S * gs, (250, 248, 240))
            c.circle(cx + 11 * S * gs, cy - 3 * S * gs, 5 * S * gs, (250, 248, 240))
            c.poly([(cx + 15 * S * gs, cy - 3 * S * gs), (cx + 24 * S * gs, cy - 1 * S * gs),
                    (cx + 15 * S * gs, cy + 1 * S * gs)], (224, 138, 46))
    else:
        for gx, gy in ((.55, .52), (.63, .50), (.70, .53)):
            c.rect(X(gx) - 4 * S, Y(gy) + 6 * S, 8 * S, h * .07, (58, 44, 30))  # post
            c.ellipse(X(gx), Y(gy), 15 * S, 9 * S, (250, 248, 240))
            c.path([(X(gx - .018), Y(gy - .006)), (X(gx + .008), Y(gy + .004))],
                   (150, 160, 168), 3 * S)  # folded wing
            c.circle(X(gx + .020), Y(gy - .018), 7 * S, (250, 248, 240))
            c.poly([(X(gx + .029), Y(gy - .018)), (X(gx + .046), Y(gy - .012)),
                    (X(gx + .029), Y(gy - .007))], (224, 138, 46))
            c.circle(X(gx + .022), Y(gy - .020), 1.8 * S, INK)
    # quay foreground + stone joints + bollards + rope coil
    c.grad(x, Y(.86), w, h * .14, (160, 138, 104), (119, 100, 74))
    for i in range(9):
        c.line(X(i / 8), Y(.86), X(i / 8 - .03), y + h, (60, 48, 34), 2 * S, .45)
    c.line(x, Y(.925), x + w, Y(.925), (60, 48, 34), 2 * S, .45)
    for bx2 in (.06, .90):
        c.rect(X(bx2), Y(.885), 14 * S, h * .05, (46, 42, 38))
        c.ellipse(X(bx2) + 7 * S, Y(.885), 10 * S, 5 * S, (70, 64, 58))
    for rad in (20, 14, 8):
        c.ring(X(.16), Y(.945), rad * S, (150, 124, 84), 4 * S)
    # crates
    def crate(cx, cy, s, rot_a):
        pts = []
        for px, py in ((-s, -s), (s, -s), (s, s), (-s, s)):
            pts.append((X(cx) + px * math.cos(rot_a) - py * math.sin(rot_a),
                        Y(cy) + px * math.sin(rot_a) + py * math.cos(rot_a)))
        c.poly(pts, (176, 138, 84))
        c.path(pts, (110, 82, 48), 3 * S, close=True)
        c.line(pts[0][0], pts[0][1], pts[2][0], pts[2][1], (110, 82, 48), 2.5 * S)
        c.line(pts[1][0], pts[1][1], pts[3][0], pts[3][1], (110, 82, 48), 2.5 * S)
    if ch("crates"):
        crate(.76, .72, 24 * S, .18); crate(.835, .76, 19 * S, -.22); crate(.80, .815, 15 * S, .1)
    else:
        crate(.71, .905, 27 * S, 0); crate(.775, .905, 27 * S, 0); crate(.742, .825, 25 * S, 0)
    # barrel
    bat = (.33, .80, .9) if ch("barrel") else (.27, .90, 0)
    c.ellipse(X(bat[0]), Y(bat[1]), (23 if bat[2] else 17) * S,
              (17 if bat[2] else 23) * S, (138, 98, 56))
    for d in (-12, 0, 12):
        if bat[2]:
            c.line(X(bat[0]) + d * S, Y(bat[1]) - 15 * S, X(bat[0]) + d * S, Y(bat[1]) + 15 * S,
                   (74, 56, 38), 3 * S)
        else:
            c.line(X(bat[0]) - 15 * S, Y(bat[1]) + d * S, X(bat[0]) + 15 * S, Y(bat[1]) + d * S,
                   (74, 56, 38), 3 * S)
    # the harbourmaster, big in the foreground, tide book under his arm
    if figure:
        fx, fy, fh = .475, .99, .36
        c.ellipse(X(fx), Y(.992), w * .058, 8 * S, (0, 0, 0), .25)
        c.poly([(X(fx - .040), Y(fy)), (X(fx - .031), Y(fy - fh * .72)),
                (X(fx + .031), Y(fy - fh * .72)), (X(fx + .044), Y(fy))], (38, 56, 74))
        c.rect(X(fx - .011), Y(fy - fh * .72), w * .022, h * fh * .30, (242, 230, 200))
        c.rect(X(fx - .005), Y(fy - fh * .72), w * .010, h * fh * .20, RED)
        for i in range(3):  # brass buttons
            c.circle(X(fx + .017), Y(fy - fh * (.62 - i * .13)), 3.5 * S, GOLD)
        c.line(X(fx - .028), Y(fy - fh * .68), X(fx - .064), Y(fy - fh * .38), (38, 56, 74), 14 * S)
        c.line(X(fx + .028), Y(fy - fh * .68), X(fx + .058), Y(fy - fh * .44), (38, 56, 74), 14 * S)
        c.circle(X(fx - .066), Y(fy - fh * .365), 7 * S, (232, 180, 140))
        # ledger
        lx, ly = X(fx + .068), Y(fy - fh * .40)
        c.poly([(lx - 9 * S, ly - 22 * S), (lx + 20 * S, ly - 14 * S),
                (lx + 14 * S, ly + 22 * S), (lx - 15 * S, ly + 14 * S)], (122, 59, 52))
        c.path([(lx - 9 * S, ly - 22 * S), (lx + 20 * S, ly - 14 * S),
                (lx + 14 * S, ly + 22 * S), (lx - 15 * S, ly + 14 * S)],
               (90, 42, 36), 3 * S, close=True)
        c.circle(X(fx), Y(fy - fh * .83), w * .031, (238, 190, 150))  # head
        c.poly([(X(fx - .026), Y(fy - fh * .795)), (X(fx - .014), Y(fy - fh * .63)),
                (X(fx), Y(fy - fh * .60)), (X(fx + .014), Y(fy - fh * .63)),
                (X(fx + .026), Y(fy - fh * .795)), (X(fx), Y(fy - fh * .76))],
               (238, 232, 218))  # beard, below the face
        c.circle(X(fx - .011), Y(fy - fh * .855), 2.8 * S, INK)  # eyes
        c.circle(X(fx + .011), Y(fy - fh * .855), 2.8 * S, INK)
        c.path([(X(fx - .018), Y(fy - fh * .885)), (X(fx - .004), Y(fy - fh * .89))],
               (238, 232, 218), 4 * S)  # brows
        c.path([(X(fx + .004), Y(fy - fh * .89)), (X(fx + .018), Y(fy - fh * .885))],
               (238, 232, 218), 4 * S)
        c.ellipse(X(fx), Y(fy - fh * .815), 4 * S, 6 * S, (222, 168, 128))  # nose
        c.rect(X(fx - .040), Y(fy - fh * .925), w * .080, 7 * S, (29, 42, 56))  # cap brim
        c.ellipse(X(fx), Y(fy - fh * .925), w * .028, h * .024, (29, 42, 56))
        c.circle(X(fx), Y(fy - fh * .945), 5 * S, GOLD)
        c.line(X(fx - .030), Y(fy - fh * .06), X(fx + .032), Y(fy - fh * .06),
               (20, 30, 42), 5 * S)  # coat hem
        c.rect(X(fx - .034), Y(fy - .012), w * .026, h * .014, (29, 24, 20))  # boots
        c.rect(X(fx + .010), Y(fy - .012), w * .026, h * .014, (29, 24, 20))
    # the cat: on the crates, or on his shoulder
    cat = (.535, .715) if ch("cat") else (.742, .772)
    cx, cy = X(cat[0]), Y(cat[1])
    c.path([(cx - 15 * S, cy), (cx - 30 * S, cy - 26 * S), (cx - 22 * S, cy - 44 * S)],
           (43, 33, 24), 5 * S)  # tail
    c.ellipse(cx, cy, 17 * S, 11 * S, (43, 33, 24))
    c.circle(cx + 14 * S, cy - 11 * S, 9 * S, (43, 33, 24))
    for d in (-4, 5):
        c.poly([(cx + (12 + d) * S, cy - 17 * S), (cx + (15 + d) * S, cy - 29 * S),
                (cx + (20 + d) * S, cy - 16 * S)], (43, 33, 24))
    c.circle(cx + 17 * S, cy - 12 * S, 2 * S, (217, 168, 60))  # eye
    # painterly speckle
    for _ in range(500):
        c.set(X(r.random()), Y(r.random()), (255, 250, 235), .05)
    # found rings, both panels
    for cid in found:
        z = ZONES[cid][0 if side == "low" else 1]
        c.ring(X(z[0]), Y(z[1]), z[2] * w * .55, (255, 255, 255), 9 * S, .9)
        c.ring(X(z[0]), Y(z[1]), z[2] * w * .55, (212, 42, 34), 5.5 * S)
    # frame
    c.path([(x + 2, y + 2), (x + w - 2, y + 2), (x + w - 2, y + h - 2), (x + 2, y + h - 2)],
           (93, 70, 48), 5, close=True)

def header(c, title, right=None):
    c.grad(0, 0, W, 84, (247, 236, 210), (236, 217, 174))
    c.line(0, 84, W, 84, (138, 109, 59), 4)
    c.line(0, 92, W, 92, (138, 109, 59), 2)
    text(c, 28, 16, title, 34, INK)
    if right:
        tw = text_w(right, 26)
        c.rect(W - tw - 56, 14, tw + 34, 48, RED)
        text(c, W - 39, 25, right, 26, (247, 236, 210), align="right")

def tide_label(c, x, y, s):
    tw = text_w(s, 23)
    c.rect(x, y, tw + 26, 40, INK, .85)
    text(c, x + 13, y + 9, s, 23, (247, 236, 210))

# ---------------------------------------------------------------- screenshots
CHANGED = ("boat", "causeway", "cat", "gulls", "crates", "flag", "lamp", "sail", "buoy")
FOUND = ("boat", "cat", "gulls", "causeway")

def shot_play():
    c = Canvas()
    header(c, "The Harbourmaster's Tide Book", "4 / 9 tide-changes logged")
    text(c, 28, 56, "St. Cwyll's 1911 - same harbour, six hours apart", 17, (107, 84, 51))
    harbour(c, 16, 108, 616, 668, "low", quay=2, changed=CHANGED, found=FOUND)
    harbour(c, 648, 108, 616, 668, "high", quay=2, changed=CHANGED, found=FOUND)
    tide_label(c, 32, 124, "LOW TIDE 06:10")
    tide_label(c, 664, 124, "HIGH TIDE 12:10")
    return c.save(os.path.join(OUT, "1-play.png"))

def shot_map():
    c = Canvas()
    header(c, "The Log Book - 7 quays, 100 scenes", "Scene 42 / 100")
    text(c, 28, 56, "Every scene: the same corner at low tide and high tide", 17, (107, 84, 51))
    # seven quay cards with mini harbour paintings
    for i, q in enumerate(QUAYS):
        cx = 16 + i * 180
        harbour(c, cx, 112, 168, 158, "low" if i % 2 else "high", quay=i,
                changed=CHANGED, seed=400 + i * 37, figure=False)
        c.rect(cx, 274, 168, 58, PAPER)
        c.path([(cx, 274), (cx + 168, 274), (cx + 168, 332), (cx, 332)], (138, 109, 59), 3, close=True)
        words = q[0].split()
        line1 = " ".join(words[:-1]) if len(words) > 1 else words[0]
        line2 = words[-1] if len(words) > 1 else ""
        if text_w(line1, 15) > 156:
            line1, line2 = words[0], " ".join(words[1:])
        text(c, cx + 84, 283, line1, 15, INK, align="center")
        if line2:
            text(c, cx + 84, 306, line2, 15, INK, align="center")
    # 100-scene grid
    done = {n for n in range(1, 42)}
    for n in range(1, 101):
        col, row = (n - 1) % 10, (n - 1) // 10
        gx, gy = 176 + col * 94, 348 + row * 42
        quay = min(6, (n - 1) // 15)
        c.rect(gx, gy, 86, 36, (157, 185, 138) if n in done else (250, 244, 226))
        c.rect(gx, gy, 86, 7, QUAYS[quay][2])
        c.path([(gx, gy), (gx + 86, gy), (gx + 86, gy + 36), (gx, gy + 36)],
               RED if n == 42 else (138, 109, 59), 4 if n == 42 else 2, close=True)
        text(c, gx + 43, gy + 11, str(n), 19, INK, align="center")
    text(c, 28, 356, "Logged", 18, TEAL)
    c.rect(28, 384, 86, 36, (157, 185, 138))
    text(c, 28, 436, "To log", 18, INK)
    c.rect(28, 464, 86, 36, (250, 244, 226))
    c.path([(28, 464), (114, 464), (114, 500), (28, 500)], (138, 109, 59), 2, close=True)
    text(c, 28, 516, "5-12 changes", 17, INK)
    text(c, 28, 540, "per scene", 17, INK)
    text(c, 28, 580, "6 modes", 17, TEAL)
    text(c, 28, 604, "12 ranks", 17, TEAL)
    return c.save(os.path.join(OUT, "2-map.png"))

RANKS = ["Mudlark", "Rope Boy", "Tide Watcher", "Quay Clerk", "Ferry Hand",
         "Signalman", "Customs Officer", "Deputy Harbourmaster", "Tide Master",
         "Keeper of the Causeway", "Harbourmaster's Right Hand",
         "Harbourmaster of St. Cwyll's"]
RANK_AT = [0, 15, 35, 60, 90, 130, 180, 240, 310, 390, 480, 580]

def shot_rank():
    c = Canvas()
    header(c, "Harbour Ranks", "212 changes logged")
    text(c, 28, 56, "From Mudlark to Harbourmaster of St. Cwyll's", 17, (107, 84, 51))
    # rank ladder, left
    c.rect(16, 112, 520, 664, PAPER)
    c.path([(16, 112), (536, 112), (536, 776), (16, 776)], (138, 109, 59), 4, close=True)
    current = 6  # 212 logged: Customs Officer, next rank at 240
    for i, (name, at) in enumerate(zip(RANKS, RANK_AT)):
        ry = 128 + i * 47
        if i == current:
            c.rect(28, ry - 5, 496, 42, RED)
            col = (247, 236, 210)
        elif i < current:
            col = TEAL
        else:
            col = (120, 105, 82)
        text(c, 44, ry, str(i + 1), 20, col)
        text(c, 92, ry, name, 19, col)
        text(c, 512, ry, str(at), 20, col, align="right")
    # progress to next rank
    c.rect(44, 706, 464, 26, (220, 205, 170))
    frac = (212 - RANK_AT[current]) / (RANK_AT[current + 1] - RANK_AT[current])
    c.rect(44, 706, 464 * frac, 26, TEAL)
    text(c, 44, 740, "28 more to Deputy Harbourmaster", 19, INK)
    # a different quay at high tide, right
    harbour(c, 552, 112, 712, 596, "high", quay=6, changed=CHANGED,
            found=("boat", "lamp", "flag"), seed=777)
    tide_label(c, 568, 128, "THE OUTER MOLE - HIGH TIDE")
    c.rect(552, 716, 712, 60, PAPER)
    c.path([(552, 716), (1264, 716), (1264, 776), (552, 776)], (138, 109, 59), 3, close=True)
    text(c, 908, 730, "Bell Timer - No Hints - Lantern Night", 21, INK, align="center")
    return c.save(os.path.join(OUT, "3-rank.png"))

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (shot_play, shot_map, shot_rank):
        size = fn()
        print(fn.__name__, size, "bytes")
