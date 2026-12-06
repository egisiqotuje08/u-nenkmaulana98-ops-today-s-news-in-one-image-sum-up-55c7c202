#!/usr/bin/env python3
"""Render Monday 7 December 2026 one-image news front page (1024x1024 PNG).

Deterministic: fixed layout, fixed palette, no randomness, no clock, no network.
Usage: python3 render.py [variant] [outpath]   variant: a (final) | b | c
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024

NAVY = (16, 35, 63)
GOLD = (201, 151, 0)
GOLDL = (240, 200, 90)
CREAM = (247, 243, 232)
WHITE = (255, 255, 255)
INK = (24, 24, 28)
GREY = (90, 92, 98)
RED = (180, 35, 24)
GREEN = (22, 122, 62)
ORANGE = (214, 110, 20)
PURPLE = (109, 64, 160)
BLUE = (37, 99, 180)
TEAL = (14, 130, 140)
SKY = (210, 232, 244)
LAND = (232, 220, 180)
BORDER = (200, 194, 178)

FD = "/usr/share/fonts/truetype/dejavu"
SERIF_B = os.path.join(FD, "DejaVuSerif-Bold.ttf")
SANS = os.path.join(FD, "DejaVuSans.ttf")
SANS_B = os.path.join(FD, "DejaVuSans-Bold.ttf")


def F(path, size):
    return ImageFont.truetype(path, size)


def tw(d, text, font):
    b = d.textbbox((0, 0), text, font=font)
    return b[2] - b[0]


def wrap(d, text, font, maxw, maxlines):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tw(d, t, font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= maxlines:
                break
    if cur and len(lines) < maxlines:
        lines.append(cur)
    return lines[:maxlines]


def text(d, xy, s, font, fill=INK, anchor="la"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor)


def badge(d, x, y, label):
    f = F(SANS_B, 9)
    w = tw(d, label, f) + 12
    col = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": ORANGE, "CLAIM": PURPLE}[label]
    d.rounded_rectangle([x, y, x + w, y + 15], 3, fill=col)
    d.text((x + w / 2, y + 7.5), label, font=f, fill=WHITE, anchor="mm")
    return w


def num_circle(d, cx, cy, r, n, lead=False):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED if lead else NAVY, outline=WHITE, width=2)
    d.text((cx, cy), str(n), font=F(SANS_B, 13 if lead else 11), fill=WHITE, anchor="mm")


def scene_label(d, box, s):
    x0, y0, x1, y1 = box
    f = F(SANS_B, 9)
    w = tw(d, s, f) + 12
    d.rounded_rectangle([x1 - w - 3, y0 + 3, x1 - 3, y0 + 19], 3, fill=RED)
    d.text((x1 - w / 2 - 3, y0 + 11), s, font=f, fill=WHITE, anchor="mm")


def draw_scene(d, n, box):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if n == 1:  # Gaza: apartment tower, pre-dawn strike flash
        d.rectangle(box, fill=(24, 30, 58))
        for i, (sx, sh, swd) in enumerate([(0.06, 52, 30), (0.24, 66, 26), (0.40, 44, 34), (0.60, 58, 26), (0.76, 40, 30)]):
            bx = x0 + w * sx
            d.rectangle([bx, y1 - sh, bx + swd, y1], fill=(52, 60, 88))
            for wy in range(int(y1 - sh + 6), int(y1 - 8), 10):
                for wx in range(int(bx + 4), int(bx + swd - 5), 9):
                    d.rectangle([wx, wy, wx + 4, wy + 4], fill=GOLDL)
        # struck tower: broken top + flash
        tx = x0 + w * 0.24
        d.polygon([(tx, y1 - 66), (tx + 12, y1 - 54), (tx + 26, y1 - 66), (tx + 26, y1 - 40), (tx, y1 - 40)], fill=(30, 34, 52))
        d.ellipse([tx - 6, y1 - 78, tx + 32, y1 - 48], fill=(240, 140, 40))
        d.ellipse([tx + 4, y1 - 70, tx + 22, y1 - 54], fill=GOLDL)
        d.line([x0 + w * 0.7, y0 + 6, tx + 14, y1 - 62], fill=GOLDL, width=3)
        d.text((x0 + 10, y1 - 12), "GAZA CITY", font=F(SANS_B, 10), fill=WHITE, anchor="la")
        scene_label(d, box, "5TH CHIEF KILLED")
    elif n == 2:  # Zaporizhzhia: apartment block, glide bomb, dam
        d.rectangle(box, fill=(34, 44, 76))
        bx = x0 + 14
        d.rectangle([bx, y1 - 56, bx + 74, y1], fill=(70, 80, 108))
        for wy in range(int(y1 - 50), int(y1 - 8), 11):
            for wx in range(int(bx + 6), int(bx + 68), 12):
                d.rectangle([wx, wy, wx + 5, wy + 5], fill=GOLDL)
        d.polygon([(bx + 30, y1 - 56), (bx + 44, y1 - 44), (bx + 58, y1 - 56)], fill=(40, 46, 68))
        # glide bomb with wings
        gx, gy = x0 + w * 0.58, y0 + 18
        d.line([gx - 26, gy - 6, gx, gy + 10], fill=GOLDL, width=3)
        d.polygon([(gx, gy + 10), (gx + 8, gy + 2), (gx + 3, gy + 16)], fill=(200, 205, 215))
        d.line([gx - 8, gy + 2, gx + 2, gy + 12], fill=(200, 205, 215), width=3)
        # Dnipro dam strip
        d.rectangle([x0 + w * 0.55, y1 - 16, x1 - 8, y1 - 6], fill=(120, 170, 210))
        d.polygon([(x0 + w * 0.62, y1 - 6), (x0 + w * 0.72, y1 - 26), (x0 + w * 0.82, y1 - 6)], fill=(170, 180, 190))
        d.text((x0 + w * 0.72, y1 - 32), "DNIPRO HPP", font=F(SANS_B, 8), fill=WHITE, anchor="ma")
        scene_label(d, box, "29 INJURED")
    elif n == 3:  # Reko Diq: mine headframe + hills + blast
        d.rectangle(box, fill=(238, 214, 160))
        d.polygon([(x0, y1), (x0 + w * 0.3, y0 + 14), (x0 + w * 0.55, y1)], fill=(196, 150, 96))
        d.polygon([(x0 + w * 0.45, y1), (x0 + w * 0.75, y0 + 20), (x1, y1)], fill=(172, 128, 80))
        cx = x0 + w * 0.5
        d.line([cx - 16, y1 - 4, cx, y0 + 10], fill=INK, width=3)
        d.line([cx + 16, y1 - 4, cx, y0 + 10], fill=INK, width=3)
        d.line([cx - 10, y0 + h * 0.45, cx + 10, y0 + h * 0.45], fill=INK, width=3)
        d.ellipse([x0 + 12, y1 - 26, x0 + 40, y1 - 6], fill=(240, 120, 30))
        d.ellipse([x0 + 19, y1 - 20, x0 + 33, y1 - 10], fill=GOLDL)
        d.rectangle([x1 - 58, y1 - 18, x1 - 10, y1 - 4], fill=WHITE, outline=INK)
        d.text((x1 - 34, y1 - 11), "BARRICK", font=F(SANS_B, 8), fill=INK, anchor="mm")
        scene_label(d, box, "2,000 KG BOMB")
    elif n == 4:  # Rome: Circus Maximus columns + two flags
        d.rectangle(box, fill=(244, 230, 200))
        d.rectangle([x0, y1 - 12, x1, y1], fill=(196, 168, 120))
        for i in range(5):
            cx = x0 + 16 + i * (w - 32) // 5
            d.rectangle([cx, y0 + 18, cx + 10, y1 - 12], fill=(220, 205, 170), outline=(150, 130, 95))
            d.rectangle([cx - 2, y0 + 14, cx + 12, y0 + 19], fill=(190, 168, 125))
        d.rectangle([x0 + 8, y0 + 10, x1 - 8, y0 + 15], fill=(190, 168, 125))
        # French flag left, Italian flag right
        d.rectangle([x0 + 14, y0 + 26, x0 + 20, y0 + 40], fill=BLUE)
        d.rectangle([x0 + 20, y0 + 26, x0 + 26, y0 + 40], fill=WHITE)
        d.rectangle([x0 + 26, y0 + 26, x0 + 32, y0 + 40], fill=RED)
        d.rectangle([x1 - 32, y0 + 26, x1 - 26, y0 + 40], fill=GREEN)
        d.rectangle([x1 - 26, y0 + 26, x1 - 20, y0 + 40], fill=WHITE)
        d.rectangle([x1 - 20, y0 + 26, x1 - 14, y0 + 40], fill=RED)
        d.text(((x0 + x1) / 2, y1 - 22), "CIRCUS MAXIMUS", font=F(SANS_B, 9), fill=INK, anchor="mm")
        scene_label(d, box, "FIRST IN A DECADE")
    elif n == 5:  # Colombo: scam-centre building + seized phones
        d.rectangle(box, fill=(226, 236, 242))
        d.rectangle([x0 + 12, y1 - 38, x0 + w * 0.52, y1 - 6], fill=(96, 110, 130))
        for wy in range(int(y1 - 33), int(y1 - 10), 8):
            for wx in range(int(x0 + 17), int(x0 + w * 0.52 - 6), 10):
                d.rectangle([wx, wy, wx + 4, wy + 4], fill=GOLDL)
        for i in range(3):
            px = x0 + w * 0.58 + i * 18
            d.rounded_rectangle([px, y1 - 30, px + 12, y1 - 8], 2, fill=INK)
            d.rectangle([px + 2, y1 - 27, px + 10, y1 - 13], fill=(150, 200, 230))
        d.rectangle([x0 + 14, y1 - 37, x0 + 80, y1 - 25], fill=(60, 70, 90))
        d.text((x0 + 17, y1 - 35), "1,047 PHONES", font=F(SANS_B, 8), fill=WHITE, anchor="la")
        scene_label(d, box, "120 ARRESTED")
    elif n == 6:  # F1 Abu Dhabi finale
        d.rectangle(box, fill=(30, 60, 110))
        d.polygon([(x0 + 10, y1 - 14), (x0 + w * 0.4, y1 - 26), (x0 + w * 0.7, y1 - 22), (x1 - 10, y1 - 14)], fill=RED)
        d.ellipse([x0 + 20, y1 - 16, x0 + 36, y1 - 4], fill=INK)
        d.ellipse([x1 - 36, y1 - 16, x1 - 20, y1 - 4], fill=INK)
        d.text((x0 + w * 0.58, y0 + 27), "P1", font=F(SANS_B, 20), fill=GOLDL, anchor="ma")
        d.text((x0 + 12, y0 + 24), "LAP 57", font=F(SANS_B, 11), fill=WHITE, anchor="la")
        scene_label(d, box, "PENULTIMATE LAP")
    elif n == 7:  # Hormuz tanker
        d.rectangle(box, fill=(170, 205, 230))
        d.rectangle([x0, y1 - 14, x1, y1], fill=(60, 120, 180))
        for i in range(4):
            d.line([x0 + 6 + i * w // 4, y1 - 7, x0 + 20 + i * w // 4, y1 - 7], fill=WHITE, width=2)
        d.polygon([(x0 + 8, y1 - 14), (x0 + 16, y1 - 24), (x1 - 18, y1 - 24), (x1 - 8, y1 - 14)], fill=(46, 48, 58))
        d.rectangle([x1 - 38, y1 - 38, x1 - 22, y1 - 24], fill=(70, 72, 84))
        d.rectangle([x1 - 35, y1 - 35, x1 - 25, y1 - 31], fill=(210, 230, 245))
        d.line([x0 + 18, y1 - 27, x1 - 40, y1 - 27], fill=(46, 48, 58), width=2)
        for fxp in (0.34, 0.52):
            cx_ = x0 + w * fxp
            d.polygon([(cx_ - 5, y1 - 26), (cx_, y1 - 40), (cx_ + 5, y1 - 26)], fill=(240, 120, 30))
            d.polygon([(cx_ - 2, y1 - 26), (cx_, y1 - 34), (cx_ + 2, y1 - 26)], fill=GOLDL)
            d.ellipse([cx_ - 3, y1 - 48, cx_ + 3, y1 - 42], fill=(120, 120, 126))
        scene_label(d, box, "IRAN CLAIMS 5")
    elif n == 8:  # Riyadh drone intercept
        d.rectangle(box, fill=(20, 30, 58))
        d.arc([x0 + 6, y0 + 4, x1 - 6, y1 + 20], 200, 340, fill=GOLDL, width=3)
        d.ellipse([x0 + w * 0.58, y0 + 8, x0 + w * 0.72, y0 + 22], fill=(240, 140, 40))
        # drone silhouette left
        cx, cy = x0 + w * 0.24, y0 + 14
        d.line([cx - 16, cy, cx + 16, cy], fill=WHITE, width=2)
        d.ellipse([cx - 20, cy - 3, cx - 13, cy + 3], outline=WHITE, width=2)
        d.ellipse([cx + 13, cy - 3, cx + 20, cy + 3], outline=WHITE, width=2)
        d.line([cx, cy + 2, cx, cy + 10], fill=RED, width=2)
        d.polygon([(x0 + 14, y1 - 4), (x0 + 30, y1 - 22), (x0 + 46, y1 - 4)], fill=(90, 110, 140))
        scene_label(d, box, "3RD DRONE DOWN")
    elif n == 9:  # MH370: search ship + sonar arcs + plane
        d.rectangle(box, fill=(150, 195, 225))
        d.rectangle([x0, y1 - 16, x1, y1], fill=(50, 110, 170))
        for i in range(4):
            d.line([x0 + 6 + i * w // 4, y1 - 8, x0 + 20 + i * w // 4, y1 - 8], fill=WHITE, width=2)
        # ship
        d.polygon([(x0 + 14, y1 - 16), (x0 + 22, y1 - 24), (x0 + 58, y1 - 24), (x0 + 66, y1 - 16)], fill=(46, 48, 58))
        d.rectangle([x0 + 44, y1 - 34, x0 + 56, y1 - 24], fill=(70, 72, 84))
        # sonar arcs down to seabed plane silhouette
        cx = x0 + w * 0.62
        for r in (10, 18, 26):
            d.arc([cx - r, y1 - 30 - r // 2, cx + r, y1 - 30 + r // 2], 20, 160, fill=WHITE, width=2)
        d.polygon([(cx - 14, y1 - 6), (cx, y1 - 10), (cx + 14, y1 - 6), (cx + 4, y1 - 4), (cx - 4, y1 - 4)], fill=(20, 40, 70))
        scene_label(d, box, "SEARCH RESUMES")
    elif n == 10:  # Wellington: parliament silhouette
        d.rectangle(box, fill=(210, 228, 240))
        d.rectangle([x0, y1 - 10, x1, y1], fill=(120, 160, 110))
        bx = x0 + w * 0.2
        d.rectangle([bx, y1 - 34, bx + w * 0.5, y1 - 10], fill=(120, 120, 128))
        d.polygon([(bx - 4, y1 - 34), (bx + w * 0.25, y1 - 46), (bx + w * 0.5 + 4, y1 - 34)], fill=(84, 84, 92))
        for wx in range(int(bx + 6), int(bx + w * 0.5 - 6), 11):
            d.rectangle([wx, y1 - 28, wx + 5, y1 - 16], fill=(240, 230, 200))
        # beehive cone right
        hx = x0 + w * 0.74
        d.polygon([(hx, y1 - 10), (hx + 10, y1 - 40), (hx + 20, y1 - 10)], fill=(150, 140, 120))
        d.text((x0 + 30, y0 + 8), "FINANCE → LUXON", font=F(SANS_B, 9), fill=INK, anchor="la")
        scene_label(d, box, "CARETAKER")
    elif n == 11:  # MI6 background: Doha skyline + casualty bar
        d.rectangle(box, fill=(30, 44, 80))
        for i, (sx, sh, swd) in enumerate([(0.04, 30, 12), (0.14, 42, 10), (0.24, 26, 14), (0.34, 36, 10)]):
            bx = x0 + w * sx
            d.rectangle([bx, y1 - sh, bx + swd, y1], fill=(52, 66, 96))
            d.rectangle([bx + 3, y1 - sh + 5, bx + 7, y1 - sh + 9], fill=GOLDL)
        # bar: 600k dead vs 1.6m casualties
        d.rectangle([x0 + w * 0.5, y1 - 30, x1 - 10, y1 - 22], fill=(90, 110, 140))
        d.rectangle([x0 + w * 0.5, y1 - 30, x0 + w * 0.5 + (w * 0.5 - 10) * 0.375, y1 - 22], fill=RED)
        d.text((x0 + w * 0.5, y1 - 40), "600k DEAD OF 1.6m", font=F(SANS_B, 8), fill=WHITE, anchor="la")
        d.text((x0 + 10, y1 - 12), "SAT 5 DEC", font=F(SANS_B, 8), fill=GOLDL, anchor="la")
        scene_label(d, box, "600,000 KILLED")
    elif n == 12:  # Channel dinghy
        d.rectangle(box, fill=(170, 205, 230))
        d.rectangle([x0, y1 - 16, x1, y1], fill=(60, 120, 180))
        for i in range(4):
            d.line([x0 + 6 + i * w // 4, y1 - 9, x0 + 20 + i * w // 4, y1 - 9], fill=WHITE, width=2)
        # white cliffs right
        d.polygon([(x1 - 44, y1 - 16), (x1 - 30, y0 + 16), (x1 - 6, y0 + 16), (x1 - 6, y1 - 16)], fill=WHITE, outline=GREY)
        # dinghy with figures
        d.polygon([(x0 + 12, y1 - 16), (x0 + 20, y1 - 22), (x0 + 64, y1 - 22), (x0 + 72, y1 - 16)], fill=(240, 150, 40))
        for i in range(5):
            fx = x0 + 24 + i * 9
            d.ellipse([fx, y1 - 28, fx + 5, y1 - 23], fill=INK)
        scene_label(d, box, "823 IN 13 BOATS")
    elif n == 13:  # Cricket
        d.rectangle(box, fill=(46, 140, 80))
        d.rectangle([x0 + w * 0.36, y0 + 8, x0 + w * 0.64, y1 - 8], fill=(226, 205, 160))
        for i in range(3):
            sx = x0 + w * 0.44 + i * 8
            d.rectangle([sx, y1 - 26, sx + 3, y1 - 12], fill=GOLDL)
        d.ellipse([x0 + w * 0.6, y0 + 16, x0 + w * 0.6 + 9, y0 + 25], fill=RED)
        d.text(((x0 + x1) / 2, y1 - 14), "5–0", font=F(SANS_B, 20), fill=WHITE, anchor="mm")
        scene_label(d, box, "5–0 SWEEP")
    elif n == 14:  # Sevens rugby
        d.rectangle(box, fill=(40, 140, 70))
        d.rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], outline=WHITE, width=2)
        d.line([(x0 + x1) / 2, y0 + 8, (x0 + x1) / 2, y1 - 8], fill=WHITE, width=2)
        d.ellipse([(x0 + x1) / 2 - 12, (y0 + y1) / 2 - 12, (x0 + x1) / 2 + 12, (y0 + y1) / 2 + 12], outline=WHITE, width=2)
        d.text(((x0 + x1) / 2, y1 - 14), "41–10", font=F(SANS_B, 17), fill=WHITE, anchor="mm")
        scene_label(d, box, "50TH TITLE")
    elif n == 15:  # BoJ rate chart
        d.rectangle(box, fill=(244, 240, 230))
        d.line([x0 + 14, y1 - 10, x1 - 12, y1 - 10], fill=GREY, width=2)
        d.line([x0 + 14, y1 - 10, x0 + 14, y0 + 12], fill=GREY, width=2)
        pts = [(x0 + 20, y1 - 18), (x0 + w * 0.4, y1 - 22), (x0 + w * 0.62, y1 - 30), (x1 - 24, y0 + 14)]
        d.line(pts, fill=RED, width=3)
        for px, py in pts:
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=RED)
        d.text((x0 + 20, y1 - 30), "1.25%", font=F(SANS_B, 9), fill=INK, anchor="la")
        d.text((x0 + w * 0.45, y0 + 20), "1.5%?", font=F(SANS_B, 11), fill=RED, anchor="ma")
        scene_label(d, box, "17–18 DEC")


CONTINENTS = [
    [(0.03, 0.30), (0.10, 0.18), (0.22, 0.14), (0.30, 0.22), (0.28, 0.34), (0.22, 0.42), (0.16, 0.46), (0.10, 0.40), (0.04, 0.38)],
    [(0.24, 0.52), (0.32, 0.50), (0.36, 0.62), (0.32, 0.82), (0.27, 0.88), (0.24, 0.70), (0.22, 0.58)],
    [(0.44, 0.44), (0.52, 0.40), (0.60, 0.46), (0.62, 0.60), (0.57, 0.80), (0.50, 0.84), (0.45, 0.66), (0.43, 0.52)],
    [(0.44, 0.30), (0.50, 0.20), (0.58, 0.20), (0.60, 0.30), (0.55, 0.36), (0.47, 0.36)],
    [(0.58, 0.18), (0.78, 0.14), (0.88, 0.24), (0.84, 0.40), (0.74, 0.48), (0.66, 0.42), (0.60, 0.34)],
    [(0.72, 0.52), (0.80, 0.52), (0.82, 0.60), (0.74, 0.60)],
    [(0.80, 0.66), (0.90, 0.66), (0.92, 0.78), (0.84, 0.82), (0.79, 0.74)],
]


def draw_map(d, box, cards):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 6, fill=SKY, outline=BORDER, width=1)
    text(d, (x0 + 10, y0 + 6), "WHERE IT HAPPENED · PINS 1–15 · RED = LEAD", F(SANS_B, 10), NAVY)
    mx0, my0, mx1, my1 = x0 + 8, y0 + 26, x1 - 8, y1 - 18
    for poly in CONTINENTS:
        pts = [(mx0 + px * (mx1 - mx0), my0 + py * (my1 - my0)) for px, py in poly]
        d.polygon(pts, fill=LAND, outline=(180, 165, 120))
    # leader offsets spread the Europe/Middle-East/Asia pin cluster so every number
    # reads without overlap (min centre separation > 16px diameter, measured);
    # a dot + leader line keeps each pin tied to its true geographic point.
    PIN_DISPLAY = {2: (0.560, 0.170), 12: (0.435, 0.200), 4: (0.490, 0.330),
                   1: (0.540, 0.420), 11: (0.595, 0.455), 8: (0.660, 0.470),
                   7: (0.700, 0.385), 6: (0.640, 0.350), 3: (0.735, 0.450),
                   13: (0.685, 0.520), 5: (0.745, 0.545), 15: (0.855, 0.310),
                   9: (0.760, 0.660), 14: (0.500, 0.800), 10: (0.935, 0.860)}
    for c in cards:
        if c["pin"] is None:
            continue
        gx = mx0 + c["pin"][0] * (mx1 - mx0)
        gy = my0 + c["pin"][1] * (my1 - my0)
        disp = PIN_DISPLAY.get(c["n"], tuple(c["pin"]))
        px = mx0 + disp[0] * (mx1 - mx0)
        py = my0 + disp[1] * (my1 - my0)
        if abs(px - gx) + abs(py - gy) > 4:
            d.line([gx, gy, px, py], fill=(120, 105, 70), width=1)
            d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(120, 105, 70))
        num_circle(d, px, py, 8, c["n"], lead=c["n"] <= 3)
    text(d, (x0 + 10, y1 - 15), "9 = Indian Ocean search area · drawn map, not to scale", F(SANS, 9), GREY)


def lead_card(d, box, c):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 6, fill=WHITE, outline=BORDER, width=1)
    draw_scene(d, c["n"], [x0 + 4, y0 + 4, x1 - 4, y0 + 88])
    num_circle(d, x0 + 20, y0 + 20, 13, c["n"], lead=True)
    badge(d, x1 - tw(d, c["badge"], F(SANS_B, 9)) - 16, y0 + 96, c["badge"])
    text(d, (x0 + 10, y0 + 94), f"{c['place']} · {c['field']}", F(SANS_B, 11), RED)
    y = y0 + 112
    for ln in wrap(d, c["headline"], F(SERIF_B, 20), x1 - x0 - 20, 2):
        text(d, (x0 + 10, y), ln, F(SERIF_B, 20), INK)
        y += 23
    for ln in wrap(d, c["body"], F(SANS, 11), x1 - x0 - 20, 3):
        text(d, (x0 + 10, y), ln, F(SANS, 11), (50, 50, 56))
        y += 14
    why_lines = wrap(d, "Why it matters: " + c.get("why", ""), F(SANS_B, 10), x1 - x0 - 29, 2)
    d.rectangle([x0 + 10, y + 2, x0 + 14, y + 2 + len(why_lines) * 13], fill=RED)
    for ln in why_lines:
        text(d, (x0 + 19, y + 2), ln, F(SANS_B, 10), INK)
        y += 13
    text(d, (x0 + 10, y1 - 14), c["sources"], F(SANS, 9), GREY)
    text(d, (x1 - 10, y1 - 14), c["date_label"], F(SANS, 8), GREY, anchor="ra")


def small_card(d, box, c):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 5, fill=WHITE, outline=BORDER, width=1)
    draw_scene(d, c["n"], [x0 + 3, y0 + 3, x1 - 3, y0 + 52])
    num_circle(d, x0 + 13, y0 + 13, 9, c["n"], lead=False)
    text(d, (x0 + 7, y0 + 56), f"{c['place']} · {c['field']}", F(SANS_B, 8), RED)
    y = y0 + 68
    for ln in wrap(d, c["headline"], F(SERIF_B, 13), x1 - x0 - 14, 3):
        text(d, (x0 + 7, y), ln, F(SERIF_B, 13), INK)
        y += 16
    for ln in wrap(d, c["body"], F(SANS, 9.5), x1 - x0 - 14, 3):
        text(d, (x0 + 7, y), ln, F(SANS, 9.5), (50, 50, 56))
        y += 13
    badge(d, x0 + 7, y1 - 20, c["badge"])
    text(d, (x1 - 6, y1 - 18), c["sources"].split("·")[0].strip(), F(SANS, 7), GREY, anchor="ra")


def render(variant="a"):
    data = json.load(open(os.path.join(HERE, "stories.json"), encoding="utf-8"))
    cards = {c["n"]: c for c in data["cards"]}
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)

    # Header
    d.rectangle([0, 0, W, 96], fill=NAVY)
    text(d, (16, 8), "THE WORLD IN ONE DAY · EVERY STORY HAPPENED OR WAS FIRST REPORTED MON 7 DEC 2026 · TIMES UTC", F(SANS_B, 10), GOLDL)
    text(d, (14, 24), "Monday 7 December 2026", F(SERIF_B, 42), WHITE)
    text(d, (16, 72), "Hamas chief killed in Gaza · 29 injured in Zaporizhzhia · Barrick halts Reko Diq · Le Pen meets Meloni", F(SANS, 12), (220, 228, 240))
    d.rounded_rectangle([W - 232, 10, W - 14, 86], 6, outline=GOLD, width=2)
    text(d, (W - 123, 16), "37 STORIES", F(SANS_B, 20), GOLDL, anchor="ma")
    text(d, (W - 123, 44), "15 DRAWN SCENES", F(SANS_B, 12), WHITE, anchor="ma")
    text(d, (W - 123, 62), "4 CONTINENTS · 9 FIELDS · 1 BACKGROUND", F(SANS_B, 10), (220, 228, 240), anchor="ma")

    # Numbers strip
    y = 96
    d.rectangle([0, y, W, y + 50], fill=WHITE)
    d.line([0, y + 50, W, y + 50], fill=BORDER, width=1)
    text(d, (10, y + 8), "MONDAY\nIN NUMBERS", F(SANS_B, 10), RED)
    nums = data["numbers_strip"]
    cx = 108
    cw = (W - cx - 10) // len(nums)
    for i, it in enumerate(nums):
        x = cx + i * cw
        if i:
            d.line([x, y + 6, x, y + 44], fill=BORDER, width=1)
        text(d, (x + 8, y + 4), it["value"], F(SERIF_B, 22), RED if i % 2 == 0 else NAVY)
        for j, ln in enumerate(wrap(d, it["label"], F(SANS, 8), cw - 14, 2)):
            text(d, (x + 8, y + 30 + j * 10), ln, F(SANS, 8), GREY)

    # Timeline
    ty = 150
    th = 52 if variant == "c" else 42
    d.rectangle([0, ty, W, ty + th], fill=(240, 236, 224))
    text(d, (10, ty + 6), "THE NIGHT\nINTO MONDAY", F(SANS_B, 10), RED)
    x_start, x_end = 108, W - 18
    mid = ty + th // 2
    d.line([x_start, mid, x_end, mid], fill=NAVY, width=2)
    tl = data["timeline_utc"]
    for i, ev in enumerate(tl):
        x = x_start + (i + 0.5) * (x_end - x_start) / len(tl)
        d.ellipse([x - 5, mid - 5, x + 5, mid + 5], fill=RED if i in (0, 7) else TEAL, outline=WHITE, width=1)
        lab = ev["time"] + " " + ev["label"]
        f = F(SANS_B, 8)
        lines = wrap(d, lab, f, 104, 2)
        if i % 2 == 0:
            yy = mid - 7 - len(lines) * 9
        else:
            yy = mid + 7
        for ln in lines:
            text(d, (x, yy), ln, f, NAVY, anchor="ma")
            yy += 9

    # Cards
    top = ty + th + 6
    if variant == "b":
        leads = [1, 4, 3]
        row2 = [2, 5, 6, 7, 8, 9]
        row3 = [10, 11, 12, 13, 14, 15]
    else:
        leads = [1, 2, 3]
        row2 = [4, 5, 6, 7, 8, 9]
        row3 = [10, 11, 12, 13, 14, 15]
    lead_h = 232
    lw = (W - 24 - 12) // 3
    for i, n in enumerate(leads):
        x0 = 12 + i * (lw + 6)
        lead_card(d, [x0, top, x0 + lw, top + lead_h], cards[n])
    y2 = top + lead_h + 6
    small_h = 182
    sw = (W - 24 - 30) // 6
    for i, n in enumerate(row2):
        x0 = 12 + i * (sw + 6)
        small_card(d, [x0, y2, x0 + sw, y2 + small_h], cards[n])
    y3 = y2 + small_h + 6
    for i, n in enumerate(row3):
        x0 = 12 + i * (sw + 6)
        small_card(d, [x0, y3, x0 + sw, y3 + small_h], cards[n])

    # Bottom: map + also
    yb = y3 + small_h + 6
    bh = 968 - yb
    draw_map(d, [12, yb, 412, yb + bh], data["cards"])
    d.rounded_rectangle([418, yb, W - 12, yb + bh], 6, fill=NAVY)
    text(d, (430, yb + 6), "ALSO ON MONDAY 7 DECEMBER — 22 MORE, EACH SOURCED", F(SANS_B, 11), GOLDL)
    also = data["also"]
    colw = (W - 12 - 418 - 24) // 2
    for i, it in enumerate(also):
        col, row = divmod(i, 11)
        x = 430 + col * colw
        yy = yb + 22 + row * 12
        text(d, (x, yy), f"{it['n']} {it['place']}", F(SANS_B, 9), GOLDL)
        text(d, (x + 80, yy), it["text"], F(SANS, 9), WHITE)

    # Date check + footer
    d.rectangle([0, 970, W, 994], fill=(252, 238, 230))
    text(d, (10, 976), "DATE CHECK — LEFT OUT, NOT 7 DEC:  " + "  ·  ".join(data["date_check_excluded"]), F(SANS_B, 9), RED)
    d.rectangle([0, 994, W, H], fill=CREAM)
    text(d, (10, 1000), "CONFIRMED 2+ outlets   OFFICIAL govt / agency   REPORTED one outlet   CLAIM unverified", F(SANS_B, 9), NAVY)
    text(d, (W - 10, 1000), "A record, not a forecast · drawn illustrations, not photos", F(SANS, 9), GREY, anchor="ra")
    return img


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else "a"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "entry.png")
    img = render(variant)
    img.save(out, "PNG", optimize=True)
    print(f"variant={variant} -> {out} {os.path.getsize(out)} bytes {img.size}")


if __name__ == "__main__":
    main()
