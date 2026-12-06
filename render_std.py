#!/usr/bin/env python3
"""Monday 7 December 2026 front page renderer, pure stdlib (no PIL).

Same layout as the PIL original: navy masthead, numbers strip, timeline,
three lead cards, two rows of six small cards, map + also-list, date-check
strip, footer. Text is blitted from a pre-rendered DejaVu glyph atlas
(glyphs.bin + glyphs.json); the PNG is encoded with zlib. Runs on a stock
python3 with no third-party packages and no system fonts.
"""
import json
import math
import os
import struct
import sys
import zlib

BASE = os.path.dirname(os.path.abspath(__file__))
PAGE = 1024

# palette
C = {
    "navy": (16, 35, 63), "gold": (201, 151, 0), "gold_l": (240, 200, 90),
    "cream": (247, 243, 232), "white": (255, 255, 255), "ink": (24, 24, 28),
    "src": (42, 42, 48), "grey": (90, 92, 98), "red": (180, 35, 24),
    "green": (22, 122, 62), "orange": (214, 110, 20), "purple": (109, 64, 160),
    "blue": (37, 99, 180), "teal": (14, 130, 140), "sky": (210, 232, 244),
    "land": (232, 220, 180), "edge": (200, 194, 178), "body": (50, 50, 56),
}
BADGE_FILL = {"CONFIRMED": C["green"], "OFFICIAL": C["blue"],
              "REPORTED": C["orange"], "CLAIM": C["purple"]}

SERIF_B = "serif_b"
SANS = "sans"
SANS_B = "sans_b"


def F(name, size):
    return (name, float(size))


# ------------------------------------------------------------------ atlas
class Atlas:
    def __init__(self):
        with open(os.path.join(BASE, "glyphs.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        self.w = data["atlas_w"]
        self.h = data["atlas_h"]
        self.metrics = data["metrics"]
        self.glyphs = data["glyphs"]
        with open(os.path.join(BASE, "glyphs.bin"), "rb") as fh:
            self.pix = fh.read()

    def glyph(self, font, ch):
        return self.glyphs.get(f"{font[0]}|{font[1]}|{ord(ch)}")

    def met(self, font):
        return self.metrics[f"{font[0]}|{font[1]}"]

    def advance(self, font, s):
        tot = 0.0
        for ch in s:
            g = self.glyph(font, ch)
            tot += g["adv"] if g else font[1] * 0.5
        return tot

    def ink_box(self, font, s):
        """Ink bbox (x0, y0, x1, y1) relative to the 'la' anchor origin."""
        if not s:
            return (0, 0, 0, 0)
        x0 = y0 = None
        x1 = y1 = None
        cx = 0.0
        for ch in s:
            g = self.glyph(font, ch)
            if g and g["w"] > 0:
                gx0 = cx + g["dx"]
                gy0 = g["dy"]
                gx1 = gx0 + g["w"]
                gy1 = gy0 + g["h"]
                x0 = gx0 if x0 is None else min(x0, gx0)
                y0 = gy0 if y0 is None else min(y0, gy0)
                x1 = gx1 if x1 is None else max(x1, gx1)
                y1 = gy1 if y1 is None else max(y1, gy1)
            cx += g["adv"] if g else font[1] * 0.5
        if x0 is None:
            return (0, 0, 0, 0)
        return (x0, y0, x1, y1)


ATLAS = Atlas()


# ----------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pix = bytearray(bytes(bg) * (w * h))

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pix[i:i + 3] = bytes(color)

    def _blend(self, x, y, color, a):
        if a <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 3
        if a >= 255:
            self.pix[i:i + 3] = bytes(color)
            return
        inv = 255 - a
        self.pix[i] = (color[0] * a + self.pix[i] * inv) // 255
        self.pix[i + 1] = (color[1] * a + self.pix[i + 1] * inv) // 255
        self.pix[i + 2] = (color[2] * a + self.pix[i + 2] * inv) // 255

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w - 1, int(round(x1)))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.pix[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    # shapes ------------------------------------------------------------
    def rectangle(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        if fill is not None:
            for y in range(y0, y1 + 1):
                self._span(y, x0, x1, fill)
        if outline is not None:
            for k in range(width):
                self._span(y0 + k, x0, x1, outline)
                self._span(y1 - k, x0, x1, outline)
                for y in range(y0, y1 + 1):
                    self._set(x0 + k, y, outline)
                    self._set(x1 - k, y, outline)

    def _rrect_span(self, x0, y0, x1, y1, r, y):
        """Horizontal span of a rounded rect on row y, or None."""
        if y < y0 or y > y1:
            return None
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        if y < y0 + r:
            dy = (y0 + r) - y - 0.5
            dx = r - math.sqrt(max(0.0, r * r - dy * dy))
            return (x0 + dx, x1 - dx)
        if y > y1 - r:
            dy = y - (y1 - r) + 0.5
            dx = r - math.sqrt(max(0.0, r * r - dy * dy))
            return (x0 + dx, x1 - dx)
        return (x0, x1)

    def rounded_rectangle(self, box, radius, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        if fill is not None:
            for y in range(y0, y1 + 1):
                sp = self._rrect_span(x0, y0, x1, y1, radius, y)
                if sp:
                    self._span(y, sp[0], sp[1], fill)
        if outline is not None:
            ri = max(0, radius - width)
            for y in range(y0, y1 + 1):
                outer = self._rrect_span(x0, y0, x1, y1, radius, y)
                if not outer:
                    continue
                inner = self._rrect_span(x0 + width, y0 + width,
                                         x1 - width, y1 - width, ri, y)
                if inner is None:
                    self._span(y, outer[0], outer[1], outline)
                else:
                    self._span(y, outer[0], inner[0] - 1, outline)
                    self._span(y, inner[1] + 1, outer[1], outline)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = [float(v) for v in box]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            t = ((y + 0.5 - cy) / ry) ** 2
            if t > 1:
                continue
            dx = rx * math.sqrt(1 - t)
            if fill is not None:
                self._span(y, cx - dx, cx + dx, fill)
            if outline is not None:
                irx, iry = rx - width, ry - width
                if irx > 0 and iry > 0:
                    ti = ((y + 0.5 - cy) / iry) ** 2
                    if ti <= 1:
                        dxi = irx * math.sqrt(1 - ti)
                        self._span(y, cx - dx, cx - dxi - 1, outline)
                        self._span(y, cx + dxi + 1, cx + dx, outline)
                    else:
                        self._span(y, cx - dx, cx + dx, outline)
                else:
                    self._span(y, cx - dx, cx + dx, outline)

    def polygon(self, pts, fill=None, outline=None):
        pts = [(float(px), float(py)) for px, py in pts]
        if fill is not None:
            ys = [p[1] for p in pts]
            for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
                yc = y + 0.5
                nodes = []
                n = len(pts)
                for i in range(n):
                    xa, ya = pts[i]
                    xb, yb = pts[(i + 1) % n]
                    if (ya <= yc < yb) or (yb <= yc < ya):
                        nodes.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
                nodes.sort()
                for k in range(0, len(nodes) - 1, 2):
                    self._span(y, nodes[k], nodes[k + 1] - 1, fill)
        if outline is not None:
            n = len(pts)
            for i in range(n):
                self.line([pts[i], pts[(i + 1) % n]], fill=outline, width=1)

    def line(self, xy, fill, width=1):
        if xy and isinstance(xy[0], (int, float)):
            pts = [(xy[i], xy[i + 1]) for i in range(0, len(xy) - 1, 2)]
        else:
            pts = [(float(p[0]), float(p[1])) for p in xy]
        half = max(width / 2, 0.5)
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            x_lo = int(math.floor(min(ax, bx) - half - 1))
            x_hi = int(math.ceil(max(ax, bx) + half + 1))
            y_lo = int(math.floor(min(ay, by) - half - 1))
            y_hi = int(math.ceil(max(ay, by) + half + 1))
            vx, vy = bx - ax, by - ay
            seg2 = vx * vx + vy * vy
            for y in range(y_lo, y_hi + 1):
                for x in range(x_lo, x_hi + 1):
                    px, py = x + 0.5 - ax, y + 0.5 - ay
                    t = 0.0 if seg2 == 0 else max(0.0, min(1.0, (px * vx + py * vy) / seg2))
                    ddx = px - t * vx
                    ddy = py - t * vy
                    if ddx * ddx + ddy * ddy <= half * half:
                        self._set(x, y, fill)

    def arc(self, box, start, end, fill, width=1):
        x0, y0, x1, y1 = [float(v) for v in box]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        span = (end - start) % 360
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            for x in range(int(math.floor(x0)), int(math.ceil(x1)) + 1):
                nx = (x + 0.5 - cx) / rx
                ny = (y + 0.5 - cy) / ry
                v = math.sqrt(nx * nx + ny * ny)
                ring = width / max(rx, ry)
                if abs(v - 1) > ring / 2 + 0.02:
                    continue
                ang = math.degrees(math.atan2(ny, nx)) % 360
                if (ang - start) % 360 <= span:
                    self._set(x, y, fill)

    # text --------------------------------------------------------------
    def textbbox(self, xy, s, font):
        x0, y0, x1, y1 = ATLAS.ink_box(font, s)
        return (xy[0] + x0, xy[1] + y0, xy[0] + x1, xy[1] + y1)

    def _draw_line(self, x, y_top, s, font, fill):
        cx = x
        for ch in s:
            g = ATLAS.glyph(font, ch)
            if g is None:
                cx += font[1] * 0.5
                continue
            if g["w"] > 0:
                gx = int(round(cx)) + g["dx"]
                gy = int(round(y_top)) + g["dy"]
                gw, gh, ax, ay = g["w"], g["h"], g["x"], g["y"]
                for row in range(gh):
                    base = (ay + row) * ATLAS.w + ax
                    for col in range(gw):
                        a = ATLAS.pix[base + col]
                        if a:
                            self._blend(gx + col, gy + row, fill, a)
            cx += g["adv"]

    def text(self, xy, s, font, fill, anchor="la"):
        x, y = float(xy[0]), float(xy[1])
        met = ATLAS.met(font)
        asc, desc = met["ascent"], met["descent"]
        lines = s.split("\n")
        step = asc + desc
        for li, ln in enumerate(lines):
            adv = ATLAS.advance(font, ln)
            ha = anchor[0]
            if ha == "m":
                x0 = x - adv / 2
            elif ha == "r":
                x0 = x - adv
            else:
                x0 = x
            va = anchor[1] if len(anchor) > 1 else "a"
            if va == "m":
                y_top = y - (asc + desc) / 2 + li * step
            elif va == "s":
                y_top = y - asc + li * step
            elif va == "d":
                y_top = y - (asc + desc) + li * step
            else:
                y_top = y + li * step
            self._draw_line(x0, y_top, ln, font, fill)

    # png ---------------------------------------------------------------
    def save_png(self, path):
        w, h = self.w, self.h
        raw = bytearray()
        stride = w * 3
        prev = bytes(stride)
        for y in range(h):
            row = bytes(self.pix[y * stride:(y + 1) * stride])
            out = bytearray(stride)
            for i in range(stride):
                a = row[i - 3] if i >= 3 else 0
                b = prev[i]
                c = prev[i - 3] if i >= 3 else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                out[i] = (row[i] - pred) & 0xFF
            raw.append(4)
            raw += out
            prev = row
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
               chunk(b"IDAT", comp) + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)
        try:
            os.chmod(path, 0o644)
        except OSError:
            pass
        return len(png)


def tw(d, s, font):
    b = d.textbbox((0, 0), s, font)
    return b[2] - b[0]


def wrap(d, s, font, max_w, max_lines):
    """Greedy word wrap; never returns more than max_lines lines."""
    lines, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if tw(d, trial, font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines[:max_lines]


def put(d, xy, s, font, fill=None, anchor="la"):
    d.text(xy, s, font, C["ink"] if fill is None else fill, anchor=anchor)


def chip(d, x, y, label):
    """Confidence badge pill; returns its width."""
    f = F(SANS_B, 9)
    w = tw(d, label, f) + 12
    d.rounded_rectangle([x, y, x + w, y + 15], 3, fill=BADGE_FILL[label])
    d.text((x + w / 2, y + 7.5), label, f, C["white"], anchor="mm")
    return w


def disc(d, cx, cy, r, n, lead=False):
    d.ellipse([cx - r, cy - r, cx + r, cy + r],
              fill=C["red"] if lead else C["navy"], outline=C["white"], width=2)
    d.text((cx, cy), str(n), F(SANS_B, 13 if lead else 11),
           C["white"], anchor="mm")


def tag(d, box, s):
    """Red scene tag pinned to the top-right corner of a scene box."""
    x0, y0, x1, y1 = box
    f = F(SANS_B, 9)
    w = tw(d, s, f) + 12
    d.rounded_rectangle([x1 - w - 3, y0 + 3, x1 - 3, y0 + 19], 3, fill=C["red"])
    d.text((x1 - w / 2 - 3, y0 + 11), s, f, C["white"], anchor="mm")


# ---------------------------------------------------------------- scenes
def s01_gaza(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(24, 30, 58))
    for sx, sh, swd in [(0.06, 52, 30), (0.24, 66, 26), (0.40, 44, 34),
                        (0.60, 58, 26), (0.76, 40, 30)]:
        bx = x0 + w * sx
        d.rectangle([bx, y1 - sh, bx + swd, y1], fill=(52, 60, 88))
        for wy in range(int(y1 - sh + 6), int(y1 - 8), 10):
            for wx in range(int(bx + 4), int(bx + swd - 5), 9):
                d.rectangle([wx, wy, wx + 4, wy + 4], fill=C["gold_l"])
    tx = x0 + w * 0.24
    d.polygon([(tx, y1 - 66), (tx + 12, y1 - 54), (tx + 26, y1 - 66),
               (tx + 26, y1 - 40), (tx, y1 - 40)], fill=(30, 34, 52))
    d.ellipse([tx - 6, y1 - 78, tx + 32, y1 - 48], fill=(240, 140, 40))
    d.ellipse([tx + 4, y1 - 70, tx + 22, y1 - 54], fill=C["gold_l"])
    d.line([x0 + w * 0.7, y0 + 6, tx + 14, y1 - 62], fill=C["gold_l"], width=3)
    put(d, (x0 + 10, y1 - 12), "GAZA CITY", F(SANS_B, 10), C["white"])
    tag(d, box, "5TH CHIEF KILLED")


def s02_zaporizhzhia(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(34, 44, 76))
    bx = x0 + 14
    d.rectangle([bx, y1 - 56, bx + 74, y1], fill=(70, 80, 108))
    for wy in range(int(y1 - 50), int(y1 - 8), 11):
        for wx in range(int(bx + 6), int(bx + 68), 12):
            d.rectangle([wx, wy, wx + 5, wy + 5], fill=C["gold_l"])
    d.polygon([(bx + 30, y1 - 56), (bx + 44, y1 - 44), (bx + 58, y1 - 56)],
              fill=(40, 46, 68))
    gx, gy = x0 + w * 0.58, y0 + 18
    d.line([gx - 26, gy - 6, gx, gy + 10], fill=C["gold_l"], width=3)
    d.polygon([(gx, gy + 10), (gx + 8, gy + 2), (gx + 3, gy + 16)],
              fill=(200, 205, 215))
    d.line([gx - 8, gy + 2, gx + 2, gy + 12], fill=(200, 205, 215), width=3)
    d.rectangle([x0 + w * 0.55, y1 - 16, x1 - 8, y1 - 6], fill=(120, 170, 210))
    d.polygon([(x0 + w * 0.62, y1 - 6), (x0 + w * 0.72, y1 - 26),
               (x0 + w * 0.82, y1 - 6)], fill=(170, 180, 190))
    put(d, (x0 + w * 0.72, y1 - 32), "DNIPRO HPP", F(SANS_B, 8), C["white"],
        anchor="ma")
    tag(d, box, "5 DEAD · 40 HURT")


def s03_reko_diq(d, box):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(238, 214, 160))
    d.polygon([(x0, y1), (x0 + w * 0.3, y0 + 14), (x0 + w * 0.55, y1)],
              fill=(196, 150, 96))
    d.polygon([(x0 + w * 0.45, y1), (x0 + w * 0.75, y0 + 20), (x1, y1)],
              fill=(172, 128, 80))
    cx = x0 + w * 0.5
    d.line([cx - 16, y1 - 4, cx, y0 + 10], fill=C["ink"], width=3)
    d.line([cx + 16, y1 - 4, cx, y0 + 10], fill=C["ink"], width=3)
    d.line([cx - 10, y0 + h * 0.45, cx + 10, y0 + h * 0.45], fill=C["ink"], width=3)
    d.ellipse([x0 + 12, y1 - 26, x0 + 40, y1 - 6], fill=(240, 120, 30))
    d.ellipse([x0 + 19, y1 - 20, x0 + 33, y1 - 10], fill=C["gold_l"])
    d.rectangle([x1 - 58, y1 - 18, x1 - 10, y1 - 4], fill=C["white"],
                outline=C["ink"])
    put(d, (x1 - 34, y1 - 11), "BARRICK", F(SANS_B, 8), C["ink"], anchor="mm")
    tag(d, box, "2,000 KG BOMB")


def s04_rome(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(244, 230, 200))
    d.rectangle([x0, y1 - 12, x1, y1], fill=(196, 168, 120))
    for i in range(5):
        cx = x0 + 16 + i * (w - 32) // 5
        d.rectangle([cx, y0 + 16, cx + 10, y1 - 12], fill=(220, 205, 170),
                    outline=(150, 130, 95))
        d.rectangle([cx - 2, y0 + 12, cx + 12, y0 + 17], fill=(190, 168, 125))
    d.rectangle([x0 + 8, y0 + 8, x1 - 8, y0 + 13], fill=(190, 168, 125))
    # French flag left, Italian flag right, clear of the caption below
    d.rectangle([x0 + 14, y0 + 22, x0 + 20, y0 + 34], fill=C["blue"])
    d.rectangle([x0 + 20, y0 + 22, x0 + 26, y0 + 34], fill=C["white"])
    d.rectangle([x0 + 26, y0 + 22, x0 + 32, y0 + 34], fill=C["red"])
    d.rectangle([x1 - 32, y0 + 22, x1 - 26, y0 + 34], fill=C["green"])
    d.rectangle([x1 - 26, y0 + 22, x1 - 20, y0 + 34], fill=C["white"])
    d.rectangle([x1 - 20, y0 + 22, x1 - 14, y0 + 34], fill=C["red"])
    # caption sits on the ground band, under the flags, clear of the tag
    put(d, ((x0 + x1) / 2, y1 - 5), "CIRCUS MAXIMUS", F(SANS_B, 9), C["ink"],
        anchor="mm")
    tag(d, box, "FIRST IN A DECADE")


def s05_colombo(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(226, 236, 242))
    d.rectangle([x0 + 12, y1 - 38, x0 + w * 0.52, y1 - 6], fill=(96, 110, 130))
    for wy in range(int(y1 - 33), int(y1 - 10), 8):
        for wx in range(int(x0 + 17), int(x0 + w * 0.52 - 6), 10):
            d.rectangle([wx, wy, wx + 4, wy + 4], fill=C["gold_l"])
    for i in range(3):
        px = x0 + w * 0.60 + i * 17
        d.rounded_rectangle([px, y1 - 30, px + 12, y1 - 8], 2, fill=C["ink"])
        d.rectangle([px + 2, y1 - 27, px + 10, y1 - 13], fill=(150, 200, 230))
    # phones tag lowered so the number disc and the red tag cannot cover it
    d.rectangle([x0 + 24, y1 - 23, x0 + 90, y1 - 12], fill=(60, 70, 90))
    put(d, (x0 + 57, y1 - 17.5), "1,047 PHONES", F(SANS_B, 8), C["white"],
        anchor="mm")
    tag(d, box, "120 ARRESTED")


def s06_f1(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(30, 60, 110))
    d.polygon([(x0 + 10, y1 - 14), (x0 + w * 0.4, y1 - 26),
               (x0 + w * 0.7, y1 - 22), (x1 - 10, y1 - 14)], fill=C["red"])
    d.ellipse([x0 + 20, y1 - 16, x0 + 36, y1 - 4], fill=C["ink"])
    d.ellipse([x1 - 36, y1 - 16, x1 - 20, y1 - 4], fill=C["ink"])
    put(d, (x0 + w * 0.58, y0 + 18), "P1", F(SANS_B, 16), C["gold_l"], anchor="ma")
    put(d, (x0 + 12, y0 + 16), "LAP 57", F(SANS_B, 10), C["white"])
    tag(d, box, "PENULTIMATE LAP")


def s07_hormuz(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(170, 205, 230))
    d.rectangle([x0, y1 - 14, x1, y1], fill=(60, 120, 180))
    for i in range(4):
        d.line([x0 + 6 + i * w // 4, y1 - 7, x0 + 20 + i * w // 4, y1 - 7],
               fill=C["white"], width=2)
    d.polygon([(x0 + 8, y1 - 14), (x0 + 16, y1 - 24), (x1 - 18, y1 - 24),
               (x1 - 8, y1 - 14)], fill=(46, 48, 58))
    d.rectangle([x1 - 38, y1 - 38, x1 - 22, y1 - 24], fill=(70, 72, 84))
    d.rectangle([x1 - 35, y1 - 35, x1 - 25, y1 - 31], fill=(210, 230, 245))
    d.line([x0 + 18, y1 - 27, x1 - 40, y1 - 27], fill=(46, 48, 58), width=2)
    for fxp in (0.34, 0.52):
        cx = x0 + w * fxp
        d.polygon([(cx - 5, y1 - 26), (cx, y1 - 40), (cx + 5, y1 - 26)],
                  fill=(240, 120, 30))
        d.polygon([(cx - 2, y1 - 26), (cx, y1 - 34), (cx + 2, y1 - 26)],
                  fill=C["gold_l"])
        d.ellipse([cx - 3, y1 - 44, cx + 3, y1 - 38], fill=(120, 120, 126))
    tag(d, box, "IRAN CLAIMS 5")


def s08_riyadh(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(20, 30, 58))
    d.arc([x0 + 6, y0 + 4, x1 - 6, y1 + 20], 200, 340, fill=C["gold_l"], width=3)
    d.ellipse([x0 + w * 0.58, y0 + 8, x0 + w * 0.72, y0 + 22], fill=(240, 140, 40))
    cx, cy = x0 + w * 0.24, y0 + 14
    d.line([cx - 16, cy, cx + 16, cy], fill=C["white"], width=2)
    d.ellipse([cx - 20, cy - 3, cx - 13, cy + 3], outline=C["white"], width=2)
    d.ellipse([cx + 13, cy - 3, cx + 20, cy + 3], outline=C["white"], width=2)
    d.line([cx, cy + 2, cx, cy + 10], fill=C["red"], width=2)
    d.polygon([(x0 + 14, y1 - 4), (x0 + 30, y1 - 22), (x0 + 46, y1 - 4)],
              fill=(90, 110, 140))
    tag(d, box, "3RD DRONE DOWN")


def s09_mh370(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(150, 195, 225))
    d.rectangle([x0, y1 - 16, x1, y1], fill=(50, 110, 170))
    for i in range(4):
        d.line([x0 + 6 + i * w // 4, y1 - 8, x0 + 20 + i * w // 4, y1 - 8],
               fill=C["white"], width=2)
    d.polygon([(x0 + 14, y1 - 16), (x0 + 22, y1 - 24), (x0 + 58, y1 - 24),
               (x0 + 66, y1 - 16)], fill=(46, 48, 58))
    d.rectangle([x0 + 44, y1 - 34, x0 + 56, y1 - 24], fill=(70, 72, 84))
    cx = x0 + w * 0.62
    for r in (10, 18, 26):
        d.arc([cx - r, y1 - 30 - r // 2, cx + r, y1 - 30 + r // 2], 20, 160,
              fill=C["white"], width=2)
    d.polygon([(cx - 14, y1 - 6), (cx, y1 - 10), (cx + 14, y1 - 6),
               (cx + 4, y1 - 4), (cx - 4, y1 - 4)], fill=(20, 40, 70))
    tag(d, box, "SEARCH RESUMES")


def s10_wellington(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(210, 228, 240))
    d.rectangle([x0, y1 - 10, x1, y1], fill=(120, 160, 110))
    bx = x0 + w * 0.2
    d.rectangle([bx, y1 - 34, bx + w * 0.5, y1 - 10], fill=(120, 120, 128))
    d.polygon([(bx - 4, y1 - 34), (bx + w * 0.25, y1 - 42),
               (bx + w * 0.5 + 4, y1 - 34)], fill=(84, 84, 92))
    for wx in range(int(bx + 6), int(bx + w * 0.5 - 6), 11):
        d.rectangle([wx, y1 - 28, wx + 5, y1 - 16], fill=(240, 230, 200))
    hx = x0 + w * 0.74
    d.polygon([(hx, y1 - 10), (hx + 10, y1 - 40), (hx + 20, y1 - 10)],
              fill=(150, 140, 120))
    # finance tag on its own navy strip along the bottom, clear of disc + tag
    d.rectangle([x0 + 6, y1 - 12, x0 + 98, y1 - 2], fill=C["navy"])
    put(d, (x0 + 11, y1 - 7), "FINANCE → LUXON", F(SANS_B, 8), C["white"],
        anchor="lm")
    tag(d, box, "CARETAKER")


def s11_doha(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(30, 44, 80))
    for sx, sh, swd in [(0.04, 30, 12), (0.14, 42, 10), (0.24, 26, 14),
                        (0.34, 36, 10)]:
        bx = x0 + w * sx
        d.rectangle([bx, y1 - sh, bx + swd, y1], fill=(52, 66, 96))
        d.rectangle([bx + 3, y1 - sh + 5, bx + 7, y1 - sh + 9], fill=C["gold_l"])
    d.rectangle([x0 + w * 0.5, y1 - 30, x1 - 10, y1 - 22], fill=(90, 110, 140))
    d.rectangle([x0 + w * 0.5, y1 - 30, x0 + w * 0.5 + (w * 0.5 - 10) * 0.375,
                 y1 - 22], fill=C["red"])
    put(d, (x0 + w * 0.5, y1 - 40), "600k DEAD OF 1.6m", F(SANS_B, 8), C["white"])
    put(d, (x0 + 10, y1 - 12), "SAT 5 DEC", F(SANS_B, 8), C["gold_l"])
    tag(d, box, "600,000 KILLED")


def s12_channel(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(170, 205, 230))
    d.rectangle([x0, y1 - 16, x1, y1], fill=(60, 120, 180))
    for i in range(4):
        d.line([x0 + 6 + i * w // 4, y1 - 9, x0 + 20 + i * w // 4, y1 - 9],
               fill=C["white"], width=2)
    d.polygon([(x1 - 44, y1 - 16), (x1 - 30, y0 + 16), (x1 - 6, y0 + 16),
               (x1 - 6, y1 - 16)], fill=C["white"], outline=C["grey"])
    d.polygon([(x0 + 12, y1 - 16), (x0 + 20, y1 - 22), (x0 + 64, y1 - 22),
               (x0 + 72, y1 - 16)], fill=(240, 150, 40))
    for i in range(5):
        fx = x0 + 24 + i * 9
        d.ellipse([fx, y1 - 28, fx + 5, y1 - 23], fill=C["ink"])
    tag(d, box, "823 IN 13 BOATS")


def s13_cricket(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(46, 140, 80))
    d.rectangle([x0 + w * 0.36, y0 + 8, x0 + w * 0.64, y1 - 8],
                fill=(226, 205, 160))
    for i in range(3):
        sx = x0 + w * 0.44 + i * 8
        d.rectangle([sx, y1 - 26, sx + 3, y1 - 12], fill=C["gold_l"])
    d.ellipse([x0 + w * 0.6, y0 + 16, x0 + w * 0.6 + 9, y0 + 25], fill=C["red"])
    put(d, ((x0 + x1) / 2, y1 - 14), "5–0", F(SANS_B, 20), C["white"], anchor="mm")
    tag(d, box, "5–0 SWEEP")


def s14_sevens(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(40, 140, 70))
    d.rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], outline=C["white"], width=2)
    d.line([(x0 + x1) / 2, y0 + 8, (x0 + x1) / 2, y1 - 8], fill=C["white"], width=2)
    d.ellipse([(x0 + x1) / 2 - 12, (y0 + y1) / 2 - 12,
               (x0 + x1) / 2 + 12, (y0 + y1) / 2 + 12], outline=C["white"], width=2)
    put(d, ((x0 + x1) / 2, y1 - 14), "41–10", F(SANS_B, 17), C["white"],
        anchor="mm")
    tag(d, box, "50TH TITLE")


def s15_boj(d, box):
    x0, y0, x1, y1 = box
    w = x1 - x0
    d.rectangle(box, fill=(244, 240, 230))
    d.line([x0 + 14, y1 - 8, x1 - 12, y1 - 8], fill=C["grey"], width=2)
    d.line([x0 + 14, y1 - 8, x0 + 14, y0 + 12], fill=C["grey"], width=2)
    pts = [(x0 + 20, y1 - 16), (x0 + w * 0.40, y1 - 20),
           (x0 + w * 0.60, y1 - 26), (x1 - 28, y0 + 24)]
    d.line(pts, fill=C["red"], width=3)
    for px, py in pts:
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=C["red"])
    # labels placed clear of the number disc (left) and the red tag (top-right)
    put(d, (x0 + 26, y1 - 29), "1.25%", F(SANS_B, 9), C["ink"])
    put(d, (x1 - 34, y0 + 24), "1.5%?", F(SANS_B, 11), C["red"], anchor="ra")
    tag(d, box, "17–18 DEC")


SCENES = {1: s01_gaza, 2: s02_zaporizhzhia, 3: s03_reko_diq, 4: s04_rome,
          5: s05_colombo, 6: s06_f1, 7: s07_hormuz, 8: s08_riyadh,
          9: s09_mh370, 10: s10_wellington, 11: s11_doha, 12: s12_channel,
          13: s13_cricket, 14: s14_sevens, 15: s15_boj}


# ---------------------------------------------------------------- map
CONTINENTS = [
    [(0.03, 0.30), (0.10, 0.18), (0.22, 0.14), (0.30, 0.22), (0.28, 0.34),
     (0.22, 0.42), (0.16, 0.46), (0.10, 0.40), (0.04, 0.38)],
    [(0.24, 0.52), (0.32, 0.50), (0.36, 0.62), (0.32, 0.82), (0.27, 0.88),
     (0.24, 0.70), (0.22, 0.58)],
    [(0.44, 0.44), (0.52, 0.40), (0.60, 0.46), (0.62, 0.60), (0.57, 0.80),
     (0.50, 0.84), (0.45, 0.66), (0.43, 0.52)],
    [(0.44, 0.30), (0.50, 0.20), (0.58, 0.20), (0.60, 0.30), (0.55, 0.36),
     (0.47, 0.36)],
    [(0.58, 0.18), (0.78, 0.14), (0.88, 0.24), (0.84, 0.40), (0.74, 0.48),
     (0.66, 0.42), (0.60, 0.34)],
    [(0.72, 0.52), (0.80, 0.52), (0.82, 0.60), (0.74, 0.60)],
    [(0.80, 0.66), (0.90, 0.66), (0.92, 0.78), (0.84, 0.82), (0.79, 0.74)],
]

# display positions spread the Europe / Middle-East / Asia cluster so every
# pin number stays readable; a dot + leader line ties each pin to its place.
PIN_SHOW = {2: (0.560, 0.170), 12: (0.435, 0.200), 4: (0.490, 0.330),
            1: (0.540, 0.420), 11: (0.595, 0.455), 8: (0.660, 0.470),
            7: (0.700, 0.385), 6: (0.640, 0.350), 3: (0.735, 0.450),
            13: (0.685, 0.520), 5: (0.745, 0.545), 15: (0.855, 0.310),
            9: (0.760, 0.660), 14: (0.500, 0.800), 10: (0.935, 0.860)}


def draw_map(d, box, cards):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 6, fill=C["sky"], outline=C["edge"], width=1)
    put(d, (x0 + 10, y0 + 6), "WHERE IT HAPPENED · PINS 1–15 · RED = LEAD",
        F(SANS_B, 10), C["navy"])
    mx0, my0, mx1, my1 = x0 + 8, y0 + 26, x1 - 8, y1 - 18
    for poly in CONTINENTS:
        pts = [(mx0 + px * (mx1 - mx0), my0 + py * (my1 - my0)) for px, py in poly]
        d.polygon(pts, fill=C["land"], outline=(180, 165, 120))
    for c in cards:
        if c["pin"] is None:
            continue
        gx = mx0 + c["pin"][0] * (mx1 - mx0)
        gy = my0 + c["pin"][1] * (my1 - my0)
        sx, sy = PIN_SHOW.get(c["n"], tuple(c["pin"]))
        px, py = mx0 + sx * (mx1 - mx0), my0 + sy * (my1 - my0)
        if abs(px - gx) + abs(py - gy) > 4:
            d.line([gx, gy, px, py], fill=(120, 105, 70), width=1)
            d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(120, 105, 70))
        disc(d, px, py, 8, c["n"], lead=c["n"] <= 3)
    put(d, (x0 + 10, y1 - 15), "9 = Indian Ocean search area · drawn map, not to scale",
        F(SANS, 9), (70, 72, 78))


# ---------------------------------------------------------------- cards
def lead_card(d, box, c):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 6, fill=C["white"], outline=C["edge"], width=1)
    SCENES[c["n"]](d, [x0 + 4, y0 + 4, x1 - 4, y0 + 92])
    disc(d, x0 + 20, y0 + 20, 13, c["n"], lead=True)
    chip(d, x1 - tw(d, c["badge"], F(SANS_B, 9)) - 16, y0 + 96, c["badge"])
    put(d, (x0 + 10, y0 + 96), f"{c['place']} · {c['field']}", F(SANS_B, 11),
        C["red"])
    y = y0 + 112
    for ln in wrap(d, c["headline"], F(SERIF_B, 20), x1 - x0 - 20, 2):
        put(d, (x0 + 10, y), ln, F(SERIF_B, 20), C["ink"])
        y += 23
    for ln in wrap(d, c["body"], F(SANS, 11.5), x1 - x0 - 20, 2):
        put(d, (x0 + 10, y), ln, F(SANS, 11.5), C["body"])
        y += 15
    why = wrap(d, "Why it matters: " + c.get("why", ""), F(SANS_B, 10.5),
               x1 - x0 - 29, 1)
    d.rectangle([x0 + 10, y + 2, x0 + 14, y + 2 + len(why) * 13], fill=C["red"])
    for ln in why:
        put(d, (x0 + 19, y + 2), ln, F(SANS_B, 10.5), C["ink"])
        y += 13
    put(d, (x0 + 10, y1 - 14), c["sources"], F(SANS, 9.5), C["src"])
    put(d, (x1 - 10, y1 - 14), c["date_label"], F(SANS, 9), C["src"], anchor="ra")


def small_card(d, box, c):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 5, fill=C["white"], outline=C["edge"], width=1)
    SCENES[c["n"]](d, [x0 + 3, y0 + 3, x1 - 3, y0 + 47])
    disc(d, x0 + 13, y0 + 13, 9, c["n"], lead=False)
    put(d, (x0 + 7, y0 + 50), f"{c['place']} · {c['field']}", F(SANS_B, 9),
        C["red"])
    y = y0 + 62
    for ln in wrap(d, c["headline"], F(SERIF_B, 15), x1 - x0 - 14, 3):
        put(d, (x0 + 7, y), ln, F(SERIF_B, 15), C["ink"])
        y += 17
    # body gets every line that fits above the source row, at 10.5pt
    room = max(2, min(4, (y1 - 38 - y) // 14))
    for ln in wrap(d, c["body"], F(SANS, 10.5), x1 - x0 - 14, room):
        put(d, (x0 + 7, y), ln, F(SANS, 10.5), C["body"])
        y += 14
    put(d, (x0 + 7, y1 - 34), c["sources"].split("·")[0].strip(), F(SANS, 8.5),
        C["src"])
    chip(d, x0 + 7, y1 - 20, c["badge"])
    short_date = "Sat 5 Dec" if c["date_label"].startswith("BACKGROUND") else "Mon 7 Dec"
    put(d, (x1 - 6, y1 - 18), short_date, F(SANS, 8.5), C["src"], anchor="ra")


# ---------------------------------------------------------------- page
def render():
    with open(os.path.join(BASE, "stories.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    cards = {c["n"]: c for c in data["cards"]}
    d = Canvas(PAGE, PAGE, C["cream"])
    W = PAGE

    # masthead
    d.rectangle([0, 0, W, 96], fill=C["navy"])
    put(d, (16, 8), "THE WORLD IN ONE DAY · EVERY STORY HAPPENED OR WAS FIRST "
        "REPORTED MON 7 DEC 2026 · TIMES UTC", F(SANS_B, 10), C["gold_l"])
    put(d, (14, 24), "Monday 7 December 2026", F(SERIF_B, 42), C["white"])
    put(d, (16, 72), "Hamas chief killed in Gaza · Zaporizhzhia toll: 5 dead, 40 hurt · "
        "Barrick halts Reko Diq · Le Pen meets Meloni", F(SANS, 12),
        (220, 228, 240))
    d.rounded_rectangle([W - 232, 10, W - 14, 86], 6, outline=C["gold"], width=2)
    put(d, (W - 123, 16), "29 STORIES", F(SANS_B, 20), C["gold_l"], anchor="ma")
    put(d, (W - 123, 44), "15 DRAWN SCENES", F(SANS_B, 12), C["white"], anchor="ma")
    put(d, (W - 123, 62), "4 CONTINENTS · 9 FIELDS · 1 BACKGROUND",
        F(SANS_B, 10), (220, 228, 240), anchor="ma")

    # numbers strip
    y = 96
    d.rectangle([0, y, W, y + 50], fill=C["white"])
    d.line([0, y + 50, W, y + 50], fill=C["edge"], width=1)
    put(d, (10, y + 8), "MONDAY\nIN NUMBERS", F(SANS_B, 10), C["red"])
    nums = data["numbers_strip"]
    cx = 108
    cw = (W - cx - 10) // len(nums)
    for i, it in enumerate(nums):
        x = cx + i * cw
        if i:
            d.line([x, y + 6, x, y + 44], fill=C["edge"], width=1)
        put(d, (x + 8, y + 4), it["value"], F(SERIF_B, 22),
            C["red"] if i % 2 == 0 else C["navy"])
        for j, ln in enumerate(wrap(d, it["label"], F(SANS, 8.5), cw - 14, 2)):
            put(d, (x + 8, y + 28 + j * 10), ln, F(SANS, 8.5), C["src"])

    # timeline, labels clamped inside the page so none is cut off
    ty, th = 150, 42
    d.rectangle([0, ty, W, ty + th], fill=(240, 236, 224))
    put(d, (10, ty + 6), "THE NIGHT\nINTO MONDAY", F(SANS_B, 10), C["red"])
    x_start, x_end = 108, W - 18
    mid = ty + th // 2
    d.line([x_start, mid, x_end, mid], fill=C["navy"], width=2)
    tl = data["timeline_utc"]
    for i, ev in enumerate(tl):
        x = x_start + (i + 0.5) * (x_end - x_start) / len(tl)
        d.ellipse([x - 5, mid - 5, x + 5, mid + 5],
                  fill=C["red"] if i in (0, 7) else C["teal"],
                  outline=C["white"], width=1)
        f = F(SANS_B, 8.5)
        lines = wrap(d, ev["time"] + " " + ev["label"], f, 100, 2)
        half = max(tw(d, ln, f) for ln in lines) / 2
        lx = min(max(x, x_start + half + 2), W - 12 - half)
        yy = mid - 7 - len(lines) * 10 if i % 2 == 0 else mid + 7
        for ln in lines:
            put(d, (lx, yy), ln, f, C["navy"], anchor="ma")
            yy += 10

    # cards
    top = ty + th + 6
    lead_h, small_h = 224, 196
    lw = (W - 24 - 12) // 3
    for i, n in enumerate([1, 2, 3]):
        x0 = 12 + i * (lw + 6)
        lead_card(d, [x0, top, x0 + lw, top + lead_h], cards[n])
    y2 = top + lead_h + 6
    sw = (W - 24 - 30) // 6
    for i, n in enumerate([4, 5, 6, 7, 8, 9]):
        x0 = 12 + i * (sw + 6)
        small_card(d, [x0, y2, x0 + sw, y2 + small_h], cards[n])
    y3 = y2 + small_h + 6
    for i, n in enumerate([10, 11, 12, 13, 14, 15]):
        x0 = 12 + i * (sw + 6)
        small_card(d, [x0, y3, x0 + sw, y3 + small_h], cards[n])

    # map + also-list
    yb = y3 + small_h + 6
    bh = 968 - yb
    draw_map(d, [12, yb, 412, yb + bh], data["cards"])
    d.rounded_rectangle([418, yb, W - 12, yb + bh], 6, fill=C["navy"])
    put(d, (430, yb + 6), "ALSO ON MONDAY 7 DECEMBER — 14 MORE, EACH SOURCED",
        F(SANS_B, 11), C["gold_l"])
    colw = (W - 12 - 418 - 24) // 2
    for i, it in enumerate(data["also"]):
        col, row = divmod(i, 7)
        x = 430 + col * colw
        yy = yb + 24 + row * 15
        put(d, (x, yy), f"{it['n']} {it['place']}", F(SANS_B, 9.5), C["gold_l"])
        put(d, (x + 88, yy), it["text"], F(SANS, 9.5), C["white"])

    # date check + footer
    d.rectangle([0, 970, W, 994], fill=(252, 238, 230))
    put(d, (10, 976), "DATE CHECK — LEFT OUT, NOT 7 DEC:  " +
        "  ·  ".join(data["date_check_excluded"]), F(SANS_B, 9), C["red"])
    d.rectangle([0, 994, W, PAGE], fill=C["cream"])
    put(d, (10, 1000), "CONFIRMED 2+ outlets   OFFICIAL govt / agency   "
        "REPORTED one outlet   CLAIM unverified", F(SANS_B, 9), C["navy"])
    put(d, (W - 10, 1000), "A record, not a forecast · drawn illustrations, "
        "not photos", F(SANS, 9), C["src"], anchor="ra")
    return d


def main():
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "entry.png")
    img = render()
    n = img.save_png(out)
    print(f"-> {out} {n} bytes {img.w}x{img.h}")


if __name__ == "__main__":
    main()
