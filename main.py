#!/usr/bin/env python3
"""Draw the Cutest Puppy.

A pure-stdlib program (no third-party packages, no network) that draws one
cute puppy with code -- circles, ellipses, polygons and thick lines -- and
writes the single image to /output/entry.png (896x896 PNG, well under 1 MiB).

Run:  python3 main.py
"""

import math
import os
import struct
import zlib

W = H = 896
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
CREAM_BG_TOP = (255, 244, 224)
CREAM_BG_BOT = (255, 232, 203)
GLOW = (255, 255, 255)
FUR = (246, 205, 138)          # golden head / body
FUR_DARK = (222, 164, 88)       # ears, back shading
FUR_DEEP = (188, 128, 58)       # ear inner
TUFT = (238, 186, 110)          # forehead tuft, a touch deeper than FUR
BELLY = (252, 238, 210)         # chest / muzzle
WHITE = (255, 255, 255)
INK = (58, 42, 30)              # eyes, nose, outlines
NOSE = (74, 46, 34)
TONGUE = (244, 154, 168)
TONGUE_DARK = (232, 120, 138)
BLUSH = (244, 150, 150)
BOW = (242, 125, 157)
BOW_DARK = (226, 92, 128)
COLLAR = (228, 87, 74)
GOLD = (240, 190, 90)
SHADOW = (190, 140, 90)
PAW = (252, 238, 210)
BEAN = (222, 130, 140)
HEART = (244, 140, 160)
DOT = (250, 214, 170)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


class Canvas:
    """A small RGB framebuffer with scanline shape fills."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def _set(self, x, y, color, alpha):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 0.999:
                self.px[i] = color[0]
                self.px[i + 1] = color[1]
                self.px[i + 2] = color[2]
            else:
                a = alpha
                self.px[i] = int(color[0] * a + self.px[i] * (1 - a))
                self.px[i + 1] = int(color[1] * a + self.px[i + 1] * (1 - a))
                self.px[i + 2] = int(color[2] * a + self.px[i + 2] * (1 - a))

    def hline(self, x0, x1, y, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 0.999:
            row = bytes(color) * n
            self.px[i:i + n * 3] = row
        else:
            for x in range(x0, x1 + 1):
                self._set(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        rx = float(rx)
        ry = float(ry)
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.hline(cx - dx, cx + dx, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, ya = pts[i]
                x1, yb = pts[(i + 1) % n]
                if ya == yb:
                    continue
                if (ya <= y < yb) or (yb <= y < ya):
                    xs.append(x0 + (y - ya) * (x1 - x0) / (yb - ya))
            if len(xs) >= 2:
                xs.sort()
                for k in range(0, len(xs) - 1, 2):
                    self.hline(xs[k], xs[k + 1], y, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                   (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, alpha)
        self.circle(x0, y0, width / 2, color, alpha)
        self.circle(x1, y1, width / 2, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        """A thick arc, angles in radians, drawn as short segments."""
        steps = max(4, int(abs(a1 - a0) * r / 6))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def heart(self, cx, cy, s, color, alpha=1.0):
        self.circle(cx - s * 0.38, cy - s * 0.18, s * 0.42, color, alpha)
        self.circle(cx + s * 0.38, cy - s * 0.18, s * 0.42, color, alpha)
        self.poly([(cx - s * 0.78, cy - s * 0.05), (cx + s * 0.78, cy - s * 0.05),
                   (cx, cy + s * 0.85)], color, alpha)

    def png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter: none
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# ------------------------------------------------------------------- scene
def draw(c):
    # Warm vertical gradient background.
    for y in range(H):
        t = y / (H - 1)
        col = tuple(int(lerp(CREAM_BG_TOP[i], CREAM_BG_BOT[i], t))
                    for i in range(3))
        c.hline(0, W - 1, y, col)
    # Soft sun glow behind the puppy.
    c.ellipse(448, 400, 330, 330, GLOW, 0.35)
    c.ellipse(448, 400, 250, 250, GLOW, 0.30)

    # Floating pastel dots and little hearts.
    for (x, y, r) in [(120, 150, 14), (790, 120, 11), (840, 300, 13),
                      (80, 420, 10), (700, 90, 8), (180, 760, 12),
                      (760, 700, 14), (90, 640, 9)]:
        c.circle(x, y, r, DOT, 0.55)
    c.heart(150, 250, 26, HEART, 0.55)
    c.heart(780, 470, 20, HEART, 0.5)
    c.heart(700, 190, 15, HEART, 0.45)
    c.heart(660, 770, 16, HEART, 0.45)
    c.heart(230, 120, 14, HEART, 0.4)

    # Ground shadow.
    c.ellipse(448, 800, 250, 42, SHADOW, 0.30)

    # Wagging tail curling up on the right, behind the body.
    c.arc(640, 660, 95, -0.4, 1.35, 46, FUR_DARK)
    c.circle(640 + 95 * math.cos(1.35), 660 + 95 * math.sin(1.35),
             26, BELLY)

    # Body: sitting, slightly pear shaped.
    c.ellipse(448, 660, 185, 165, FUR)
    c.ellipse(448, 690, 130, 130, BELLY)          # cream chest

    # Back paws peeking out at the sides.
    c.ellipse(300, 790, 62, 30, FUR)
    c.ellipse(596, 790, 62, 30, FUR)

    # Front legs and paws.
    c.ellipse(385, 730, 52, 95, FUR)
    c.ellipse(511, 730, 52, 95, FUR)
    c.ellipse(385, 795, 58, 34, PAW)
    c.ellipse(511, 795, 58, 34, PAW)
    for px in (368, 385, 402):
        c.ellipse(px, 812, 7, 10, BEAN)
    for px in (494, 511, 528):
        c.ellipse(px, 812, 7, 10, BEAN)

    # Red collar; the gold heart tag hangs on the chest below it.
    c.ellipse(448, 545, 150, 42, COLLAR)
    c.ellipse(448, 538, 150, 30, (238, 105, 92))
    c.circle(448, 592, 10, GOLD)
    c.heart(448, 622, 30, GOLD)
    c.heart(448, 620, 19, (250, 205, 110))

    # ---- head ----
    # Floppy ears (drawn first so the head overlaps their roots).
    c.ellipse(245, 330, 78, 150, FUR_DARK)
    c.ellipse(651, 330, 78, 150, FUR_DARK)
    c.ellipse(258, 345, 48, 105, FUR_DEEP)
    c.ellipse(638, 345, 48, 105, FUR_DEEP)

    # Head and muzzle.
    c.ellipse(448, 330, 205, 185, FUR)
    c.ellipse(448, 415, 130, 88, BELLY)           # cream muzzle patch
    c.ellipse(448, 250, 120, 55, (250, 216, 160))  # forehead shade

    # Forehead tuft: three little spikes in a deeper gold.
    c.poly([(400, 165), (425, 205), (448, 158)], TUFT)
    c.poly([(430, 158), (455, 200), (478, 160)], TUFT)
    c.poly([(462, 162), (488, 202), (510, 168)], TUFT)

    # Raised happy eyebrows.
    c.arc(355, 268, 34, math.pi * 1.15, math.pi * 1.85, 8, FUR_DARK)
    c.arc(541, 268, 34, math.pi * 1.15, math.pi * 1.85, 8, FUR_DARK)

    # Big round eyes with sparkles.
    for ex in (355, 541):
        c.circle(ex, 320, 46, WHITE)
        c.circle(ex, 322, 38, INK)
        c.circle(ex - 12, 308, 13, WHITE)
        c.circle(ex + 14, 336, 6, WHITE)

    # Blush cheeks.
    c.ellipse(300, 420, 42, 24, BLUSH, 0.55)
    c.ellipse(596, 420, 42, 24, BLUSH, 0.55)

    # Nose.
    c.poly([(420, 392), (476, 392), (448, 424)], NOSE)
    c.ellipse(448, 396, 30, 12, NOSE)
    c.ellipse(436, 392, 10, 5, (120, 80, 66), 0.8)

    # Tongue peeking out first, then the little "w" mouth over it.
    c.ellipse(448, 470, 30, 24, TONGUE)
    c.ellipse(448, 464, 30, 14, TONGUE_DARK, 0.30)
    c.thick_line(448, 424, 448, 442, 7, INK)
    c.arc(434, 442, 15, 0.15, math.pi - 0.15, 7, INK)
    c.arc(462, 442, 15, 0.15, math.pi - 0.15, 7, INK)

    # Pink bow on the left ear.
    bx, by = 225, 205
    c.poly([(bx, by), (bx - 62, by - 34), (bx - 62, by + 34)], BOW)
    c.poly([(bx, by), (bx + 62, by - 34), (bx + 62, by + 34)], BOW)
    c.circle(bx, by, 20, BOW_DARK)
    c.circle(bx, by, 12, BOW)


def main():
    c = Canvas(W, H)
    draw(c)
    data = c.png_bytes()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(data)
    print(f"wrote {OUT}: {W}x{H}, {len(data)} bytes")


if __name__ == "__main__":
    main()
