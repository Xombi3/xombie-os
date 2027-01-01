"""Xombie OS artwork in flat silhouette style, in seven haunt themes.

For each theme (teal, moonlight, dusk, christmas, witching, candles, newyear) writes OUT/<theme>/:
  graveyard, graveyard-eyes, graveyard-lightning, rising  (.png preview + .rgb565 720x720)
and shared launcher assets in OUT/: lockscreen.png, logo_lcd.png,
launcher_brand_logo.png, xombie_*.png icons, wallpaper.png (teal theme).
"""
import math
import os
import random
import sys
from collections import namedtuple

import cairocffi as cairo
import numpy as np

_TE = namedtuple("TE", "x_bearing y_bearing width height x_advance y_advance")
_orig_te = cairo.Context.text_extents
cairo.Context.text_extents = lambda self, t: _TE(*_orig_te(self, t))

W = H = 720
WIN = (40, 186, 640, 340)  # app window (x, y, w, h) - must match compositor.c
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
HORROR = "Creepster"
GOTHIC = "Metamorphous"

THEMES = {
    "teal": dict(top=(0.02, 0.14, 0.15), mid=(0.05, 0.42, 0.42), low=(0.03, 0.27, 0.28),
                 moon=(0.94, 0.96, 0.94), maria=(0.70, 0.78, 0.77), glow=(0.75, 1.0, 0.95),
                 ink=(0.01, 0.02, 0.025), far=(0.03, 0.22, 0.23), brick=(0.06, 0.13, 0.14),
                 accent=(0.62, 1.0, 0.35), eye=(1.0, 0.2, 0.1)),
    "moonlight": dict(top=(0.03, 0.03, 0.035), mid=(0.40, 0.40, 0.42), low=(0.18, 0.18, 0.19),
                      moon=(0.96, 0.96, 0.96), maria=(0.72, 0.72, 0.74), glow=(1.0, 1.0, 1.0),
                      ink=(0.0, 0.0, 0.0), far=(0.2, 0.2, 0.21), brick=(0.1, 0.1, 0.11),
                      accent=(0.92, 0.92, 0.92), eye=(1.0, 0.1, 0.05)),
    "dusk": dict(top=(0.17, 0.28, 0.33), mid=(0.36, 0.52, 0.56), low=(0.14, 0.25, 0.28),
                 moon=(0.72, 0.84, 0.86), maria=(0.56, 0.68, 0.71), glow=(0.8, 0.95, 1.0),
                 ink=(0.08, 0.17, 0.2), far=(0.23, 0.37, 0.41), brick=(0.13, 0.24, 0.27),
                 accent=(0.8, 0.96, 1.0), eye=(1.0, 0.85, 0.3)),
    # Christmas: a pine-green night with a warm moon, gold lettering and red eyes
    "christmas": dict(top=(0.02, 0.10, 0.06), mid=(0.09, 0.36, 0.20), low=(0.05, 0.22, 0.12),
                      moon=(1.0, 0.96, 0.86), maria=(0.84, 0.76, 0.60), glow=(1.0, 0.90, 0.60),
                      ink=(0.01, 0.03, 0.02), far=(0.04, 0.20, 0.11), brick=(0.24, 0.06, 0.06),
                      accent=(1.0, 0.82, 0.29), eye=(1.0, 0.15, 0.1)),
    # Witching Hour: a violet midnight with a pale moon and orchid lettering
    "witching": dict(top=(0.07, 0.03, 0.15), mid=(0.34, 0.18, 0.56), low=(0.17, 0.08, 0.31),
                     moon=(0.98, 0.93, 0.80), maria=(0.80, 0.72, 0.62), glow=(0.90, 0.75, 1.0),
                     ink=(0.03, 0.01, 0.06), far=(0.20, 0.10, 0.36), brick=(0.13, 0.07, 0.22),
                     accent=(0.84, 0.62, 1.0), eye=(0.65, 1.0, 0.25)),
    # Candlelight Vigil: a wine-dark chapel night lit by candle flames
    "candles": dict(top=(0.08, 0.02, 0.03), mid=(0.42, 0.16, 0.09), low=(0.22, 0.07, 0.05),
                    moon=(1.0, 0.87, 0.62), maria=(0.86, 0.66, 0.42), glow=(1.0, 0.68, 0.32),
                    ink=(0.04, 0.01, 0.01), far=(0.24, 0.08, 0.06), brick=(0.17, 0.06, 0.05),
                    accent=(1.0, 0.76, 0.46), eye=(1.0, 0.45, 0.1)),
    # New Year: a midnight-blue sky with gold lettering
    "newyear": dict(top=(0.03, 0.04, 0.14), mid=(0.16, 0.21, 0.52), low=(0.08, 0.10, 0.30),
                    moon=(0.97, 0.95, 0.88), maria=(0.76, 0.75, 0.74), glow=(1.0, 0.90, 0.62),
                    ink=(0.01, 0.015, 0.05), far=(0.09, 0.12, 0.34), brick=(0.07, 0.08, 0.20),
                    accent=(1.0, 0.83, 0.35), eye=(1.0, 0.35, 0.25)),
}
P = THEMES["teal"]


def rgb(cr, key, a=None):
    c = P[key]
    cr.set_source_rgba(*c, 1.0 if a is None else a)


def font(cr, face, size):
    cr.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)


def blob(cr, x, y, rx, ry, color, a):
    cr.save(); cr.translate(x, y); cr.scale(rx, ry)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, *color, a); g.add_color_stop_rgba(1, *color, 0)
    cr.set_source(g); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.fill(); cr.restore()


# ------------------------------------------------------------------ sky ---
def sky(cr, flash=0.0):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0.0, *P["top"]); g.add_color_stop_rgb(0.5, *P["mid"]); g.add_color_stop_rgb(1.0, *P["low"])
    cr.set_source(g); cr.paint()
    rnd = random.Random(7)
    for _ in range(80):
        x, y = rnd.uniform(0, W), rnd.uniform(0, 260)
        cr.set_source_rgba(1, 1, 1, rnd.uniform(0.15, 0.6) * (1 - y / 300))
        cr.arc(x, y, rnd.choice([0.6, 0.8, 1.1]), 0, 2 * math.pi); cr.fill()
    # long flat cloud streaks
    rnd = random.Random(21)
    for _ in range(9):
        cx, cy = rnd.uniform(0, W), rnd.uniform(20, 170)
        blob(cr, cx, cy, rnd.uniform(90, 170), rnd.uniform(5, 10), P["glow"], 0.12)
    if flash:
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.5 * flash); g.add_color_stop_rgba(1, 1, 1, 1, 0.1 * flash)
        cr.set_source(g); cr.paint()
        rnd = random.Random(99)
        x, y = 610, 0
        pts = [(x, y)]
        while y < 330:
            x += rnd.uniform(-22, 22); y += rnd.uniform(18, 34); pts.append((x, y))
        for wdt, a in [(14, 0.15), (6, 0.35), (2.4, 1.0)]:
            cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(wdt)
            cr.move_to(*pts[0])
            for p in pts[1:]:
                cr.line_to(*p)
            cr.stroke()


def skull_moon(cr, cx, cy, r):
    blob(cr, cx, cy, r * 1.9, r * 1.9, P["glow"], 0.4)
    g = cairo.RadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r)
    g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, *P["moon"])
    cr.set_source(g); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.fill()
    cr.save(); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.clip()
    # a skull face hidden in the lunar seas
    def sea(x, y, rx, ry, a=0.75, rot=0.0):
        cr.save(); cr.translate(cx + x * r, cy + y * r); cr.rotate(rot); cr.scale(rx * r, ry * r)
        rgb(cr, "maria", a); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.fill(); cr.restore()
    sea(-0.36, -0.12, 0.26, 0.2, rot=0.3)      # left eye socket
    sea(0.36, -0.12, 0.26, 0.2, rot=-0.3)      # right eye socket
    rgb(cr, "maria", 0.75)
    cr.move_to(cx, cy + 0.06 * r); cr.line_to(cx - 0.1 * r, cy + 0.28 * r); cr.line_to(cx + 0.1 * r, cy + 0.28 * r)
    cr.close_path(); cr.fill()                 # nose
    for i in range(-3, 4):                     # teeth
        sea(i * 0.11, 0.5, 0.045, 0.08, a=0.55)
    sea(-0.05, -0.62, 0.3, 0.12, a=0.35)       # forehead crater
    sea(0.62, 0.42, 0.14, 0.1, a=0.4)
    cr.restore()


def bats(cr, pts):
    rgb(cr, "ink")
    for bx, by, s in pts:
        cr.save(); cr.translate(bx, by); cr.scale(s, s)
        cr.move_to(0, 0)
        cr.curve_to(-6, -8, -14, -6, -22, -12); cr.curve_to(-18, -3, -15, 2, -13, 5)
        cr.curve_to(-9, 1, -4, 3, 0, 5); cr.curve_to(4, 3, 9, 1, 13, 5)
        cr.curve_to(15, 2, 18, -3, 22, -12); cr.curve_to(14, -6, 6, -8, 0, 0)
        cr.fill(); cr.restore()


# ---------------------------------------------------------- silhouettes ---
def tree(cr, x, base, height, seed, lean=0.0, width=18, color="ink"):
    rnd = random.Random(seed)
    rgb(cr, color)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)

    def branch(px, py, ang, ln, wid, depth):
        bend = rnd.uniform(-0.4, 0.4)
        nx, ny = px + math.cos(ang) * ln, py + math.sin(ang) * ln
        mx, my = px + math.cos(ang + bend) * ln * 0.55, py + math.sin(ang + bend) * ln * 0.55
        steps = 6
        for i in range(steps):
            t0, t1 = i / steps, (i + 1) / steps
            def bez(t):
                return ((1 - t) ** 2 * px + 2 * (1 - t) * t * mx + t * t * nx,
                        (1 - t) ** 2 * py + 2 * (1 - t) * t * my + t * t * ny)
            cr.set_line_width(max(0.7, wid * (1 - 0.45 * t0)))
            cr.move_to(*bez(t0)); cr.line_to(*bez(t1)); cr.stroke()
        if depth <= 0 or wid < 0.9:
            return
        for _ in range(rnd.choice([2, 2, 3])):
            branch(nx, ny, ang + rnd.uniform(-0.8, 0.8), ln * rnd.uniform(0.55, 0.78), wid * 0.58, depth - 1)
        if rnd.random() < 0.5:
            branch(mx, my, ang + rnd.choice([-1, 1]) * rnd.uniform(0.7, 1.1), ln * 0.4, wid * 0.4, depth - 2)

    cr.move_to(x - width * 1.5, base)
    cr.curve_to(x - width * 0.5, base - 10, x - width * 0.5, base - 30, x - width * 0.45, base - 40)
    cr.line_to(x + width * 0.45, base - 40)
    cr.curve_to(x + width * 0.5, base - 30, x + width * 0.5, base - 10, x + width * 1.5, base)
    cr.close_path(); cr.fill()
    branch(x, base - 30, -math.pi / 2 + lean, height * 0.42, width, 6)


def cross(cr, x, base, h, color="ink", tilt=0.0):
    w, t = h * 0.62, max(3, h * 0.16)
    cr.save(); cr.translate(x, base); cr.rotate(tilt)
    rgb(cr, color)
    cr.rectangle(-t / 2, -h, t, h); cr.rectangle(-w / 2, -h * 0.74, w, t); cr.fill()
    cr.restore()


def stone(cr, x, base, w, h, color="ink", label=None, tilt=0.0):
    cr.save(); cr.translate(x, base); cr.rotate(tilt)
    rgb(cr, color)
    cr.move_to(-w / 2, 0); cr.line_to(-w / 2, -h + w / 2)
    cr.arc(0, -h + w / 2, w / 2, math.pi, 0); cr.line_to(w / 2, 0); cr.close_path(); cr.fill()
    if label:
        font(cr, GOTHIC, w * 0.2)
        e = cr.text_extents(label)
        rgb(cr, "far", 0.9)
        cr.move_to(-e.width / 2 - e.x_bearing, -h * 0.45); cr.show_text(label)
    cr.restore()


def grass(cr, y0, seed, color="ink", x0=0, x1=W):
    rnd = random.Random(seed)
    rgb(cr, color)
    cr.rectangle(x0, y0, x1 - x0, H - y0); cr.fill()
    x = x0
    while x < x1:
        hgt = rnd.uniform(5, 20)
        cr.move_to(x, y0 + 1); cr.line_to(x + rnd.uniform(-3, 3), y0 - hgt); cr.line_to(x + rnd.uniform(2, 4), y0 + 1)
        cr.fill()
        x += rnd.uniform(1.5, 4)


def zombie_hand(cr, x, base, s=1.0):
    cr.save(); cr.translate(x, base); cr.scale(s, s)
    rgb(cr, "ink")
    cr.move_to(-7, 0); cr.line_to(-9, -30); cr.line_to(-16, -38)
    for fx, fy in [(-15, -58), (-8, -64), (-1, -62), (6, -55)]:
        cr.line_to(fx, fy); cr.line_to(fx + 3, fy + 14)
    cr.line_to(12, -40); cr.line_to(8, -26); cr.line_to(8, 0); cr.close_path(); cr.fill()
    cr.restore()


def crow(cr, x, y, s=1.0, flip=False):
    cr.save(); cr.translate(x, y); cr.scale(-s if flip else s, s)
    rgb(cr, "ink")
    cr.save(); cr.scale(1, 0.72); cr.arc(0, 0, 7, 0, 6.3); cr.restore(); cr.fill()
    cr.arc(6, -6, 4, 0, 6.3); cr.fill()
    cr.move_to(9, -7.5); cr.line_to(14, -5.5); cr.line_to(9, -4.5); cr.fill()
    cr.move_to(-6, 1); cr.line_to(-15, 6); cr.line_to(-6, -3); cr.fill()
    cr.restore()


def fence(cr, x0, x1, base, h, color="ink"):
    rgb(cr, color)
    cr.set_line_width(2)
    for yy in (base - h * 0.85, base - h * 0.2):
        cr.move_to(x0, yy); cr.line_to(x1, yy); cr.stroke()
    x = x0
    while x <= x1:
        cr.rectangle(x - 1.2, base - h, 2.4, h); cr.fill()
        cr.move_to(x - 3.5, base - h + 2); cr.line_to(x, base - h - 8); cr.line_to(x + 3.5, base - h + 2); cr.fill()
        x += 11
    # scrollwork curls between bars
    cr.set_line_width(1.2)
    x = x0 + 5
    while x < x1:
        cr.arc(x, base - h * 0.72, 3, 0, 1.5 * math.pi); cr.stroke()
        x += 22


def pillar(cr, x, top, base, w):
    """Brick gate pillar with a stone orb on top."""
    rgb(cr, "brick")
    cr.rectangle(x - w / 2, top, w, base - top); cr.fill()
    rgb(cr, "ink", 0.55); cr.set_line_width(1)
    row, y = 0, top + 12
    while y < base:
        cr.move_to(x - w / 2, y); cr.line_to(x + w / 2, y); cr.stroke()
        off = (w / 4) if row % 2 else 0
        bx = x - w / 2 + off
        while bx < x + w / 2:
            cr.move_to(bx, y - 12); cr.line_to(bx, y); cr.stroke()
            bx += w / 2
        y += 12; row += 1
    rgb(cr, "ink")
    cr.rectangle(x - w / 2 - 4, top - 8, w + 8, 10); cr.fill()      # cap
    cr.rectangle(x - w / 2 + 3, top - 14, w - 6, 7); cr.fill()
    cr.arc(x, top - 26, w * 0.42, 0, 2 * math.pi); cr.fill()        # orb
    rgb(cr, "glow", 0.18); cr.arc(x - w * 0.12, top - 30, w * 0.16, 0, 2 * math.pi); cr.fill()


def eyes(cr):
    for ex, ey in [(120, 600), (548, 640), (300, 676), (650, 590)]:
        for dx in (-5, 5):
            blob(cr, ex + dx, ey, 9, 7, P["eye"], 0.95)
            cr.set_source_rgb(1, 1, 0.85); cr.arc(ex + dx, ey, 1.7, 0, 6.3); cr.fill()


def fog(cr, y0, n, a0):
    for i in range(n):
        fy = y0 + i * 10
        g = cairo.LinearGradient(0, fy - 18, 0, fy + 18)
        g.add_color_stop_rgba(0, *P["glow"], 0)
        g.add_color_stop_rgba(0.5, *P["glow"], a0 + 0.01 * i)
        g.add_color_stop_rgba(1, *P["glow"], 0)
        cr.set_source(g); cr.rectangle(0, fy - 18, W, 36); cr.fill()


# --------------------------------------------------------------- scenes ---
def title(cr, y=150, size=70):
    text = "XOMBIE OS"
    font(cr, HORROR, size)
    e = cr.text_extents(text)
    x = (W - e.width) / 2 - e.x_bearing
    rgb(cr, "accent", 0.35); cr.set_line_width(6); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(x, y); cr.text_path(text); cr.stroke()
    rgb(cr, "ink"); cr.move_to(x, y); cr.text_path(text); cr.fill()


def main_scene(cr, with_eyes=False, flash=0.0, boot=False):
    x, y, w, h = WIN
    sky(cr, flash)
    skull_moon(cr, 360, 96, 88)
    bats(cr, [(170, 50, 0.8), (214, 92, 0.55), (522, 56, 0.7), (566, 110, 0.5), (470, 30, 0.45)])
    # distant layer: hill with faded graves, then fog
    rgb(cr, "far")
    cr.move_to(0, 600); cr.curve_to(200, 570, 480, 590, 720, 572); cr.line_to(720, 720); cr.line_to(0, 720); cr.fill()
    for gx, gh, kind in [(70, 26, "s"), (150, 30, "c"), (230, 22, "s"), (300, 34, "c"), (420, 24, "s"),
                         (500, 30, "c"), (590, 26, "s"), (660, 32, "c")]:
        b = 596 - (gx - 360) ** 2 / 25000
        if kind == "c":
            cross(cr, gx, b, gh, color="far")
        else:
            stone(cr, gx, b, gh * 0.8, gh, color="far")
    rgb(cr, "mid", 0.5)
    for gx, gh in [(70, 26), (150, 30), (230, 22), (300, 34), (420, 24), (500, 30), (590, 26), (660, 32)]:
        pass
    fog(cr, 560, 5, 0.06)
    # big trees framing the sides
    tree(cr, 18, 700, 600, seed=4, lean=0.1, width=22)
    tree(cr, 700, 700, 560, seed=17, lean=-0.12, width=20)
    # iron fence along the ground with the gate pillars
    fence(cr, 0, W, 664, 52)
    # near ground, graves, hand
    grass(cr, 676, seed=2)
    for gx, b, gw, gh, kind, lab, tilt in [(96, 678, 34, 50, "c", None, -0.08), (200, 680, 40, 54, "s", "BB10", 0.04),
                                           (300, 680, 30, 44, "c", None, 0.1), (430, 680, 44, 60, "s", "SYMBIAN", -0.05),
                                           (530, 680, 34, 70, "c", None, 0.0), (620, 680, 42, 56, "s", "WEBOS", 0.07)]:
        if kind == "c":
            cross(cr, gx, b, gh, tilt=tilt)
        else:
            stone(cr, gx, b, gw, gh, label=lab, tilt=tilt)
    zombie_hand(cr, 362, 684)
    crow(cr, 470, 606, 1.0); crow(cr, 506, 604, 0.8, flip=True)
    if with_eyes:
        eyes(cr)
    fog(cr, 660, 6, 0.05)
    # cemetery gate: two brick pillars flanking the screen, iron arch above
    pillar(cr, 20, 196, 700, 34)
    pillar(cr, 700, 196, 700, 34)
    rgb(cr, "ink"); cr.set_line_width(5)
    cr.move_to(20, 196); cr.curve_to(160, 168, 560, 168, 700, 196); cr.stroke()
    cr.set_line_width(2)
    cr.move_to(20, 186); cr.curve_to(160, 156, 560, 156, 700, 186); cr.stroke()
    title(cr, y=152, size=64)
    # screen bezel
    rgb(cr, "ink")
    cr.rectangle(x - 4, y - 4, w + 8, h + 8); cr.fill()
    cr.set_source_rgb(0, 0, 0); cr.rectangle(x, y, w, h); cr.fill()
    if boot:
        cr.save(); cr.rectangle(x, y, w, h); cr.clip(); cr.translate(x, y)
        rising(cr, w, h)
        cr.restore()


def rising(cr, w, h):
    mini_scene(cr, w, h, moon_r=120)
    font(cr, HORROR, 46)
    t = "RISING FROM THE GRAVE..."
    e = cr.text_extents(t)
    rgb(cr, "ink"); cr.move_to((w - e.width) / 2 + 3, 72); cr.show_text(t)
    rgb(cr, "accent"); cr.move_to((w - e.width) / 2, 69); cr.show_text(t)
    font(cr, GOTHIC, 14)
    t2 = "the first awakening takes a few minutes. do not disturb the dead."
    e2 = cr.text_extents(t2)
    cr.set_source_rgba(1, 1, 1, 0.85); cr.move_to((w - e2.width) / 2, 102); cr.show_text(t2)


def mini_scene(cr, w, h, moon_r=None, title_text=None, title_size=30):
    """Compact version of the scene, for small screens (lockscreen, boot logo, window)."""
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgb(0, *P["top"]); g.add_color_stop_rgb(0.7, *P["mid"]); g.add_color_stop_rgb(1, *P["low"])
    cr.set_source(g); cr.rectangle(0, 0, w, h); cr.fill()
    r = moon_r or h * 0.55
    skull_moon(cr, w / 2, h * 0.88, r)
    s = h / 170
    cr.save(); cr.scale(s, s)
    ww = w / s
    tree(cr, 14, 180, 260, seed=4, lean=0.2, width=9)
    tree(cr, ww - 14, 180, 240, seed=17, lean=-0.2, width=8)
    grass(cr, 158, seed=3, x0=0, x1=ww)
    for gx, gh, k in [(0.2, 22, "c"), (0.32, 18, "s"), (0.45, 26, "c"), (0.62, 20, "s"), (0.74, 24, "c"), (0.86, 16, "s")]:
        if k == "c":
            cross(cr, ww * gx, 160, gh)
        else:
            stone(cr, ww * gx, 160, gh * 0.8, gh)
    zombie_hand(cr, ww * 0.54, 162, 0.45)
    bats(cr, [(ww * 0.25, 40, 0.5), (ww * 0.7, 30, 0.45), (ww * 0.78, 60, 0.35)])
    cr.restore()
    if title_text:
        font(cr, HORROR, title_size)
        e = cr.text_extents(title_text)
        rgb(cr, "ink"); cr.move_to((w - e.width) / 2 + 2, title_size + 8); cr.show_text(title_text)
        rgb(cr, "accent"); cr.move_to((w - e.width) / 2, title_size + 6); cr.show_text(title_text)


def to_rgb565(surf, path):
    a = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(surf.get_height(), surf.get_stride() // 4, 4)[:, :surf.get_width()]
    b, g, r = a[..., 0].astype(np.uint16), a[..., 1].astype(np.uint16), a[..., 2].astype(np.uint16)
    (((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)).astype("<u2").tofile(path)


def png(path, w, h, draw, fmt=cairo.FORMAT_ARGB32):
    s = cairo.ImageSurface(fmt, w, h)
    draw(cairo.Context(s), w, h)
    s.flush()
    s.write_to_png(path)
    return s


for theme in THEMES:
    P = THEMES[theme]
    d = os.path.join(OUT, theme)
    os.makedirs(d, exist_ok=True)
    for name, kw in [("graveyard", {}), ("graveyard-eyes", {"with_eyes": True}),
                     ("graveyard-lightning", {"flash": 1.0}), ("rising", {"boot": True})]:
        s = png(f"{d}/{name}.png", W, H, lambda c, w, h: main_scene(c, **kw), cairo.FORMAT_RGB24)
        to_rgb565(s, f"{d}/{name}.rgb565")
    png(f"{d}/wallpaper.png", 720, 720,
        lambda c, w, h: (mini_scene(c, w, h, moon_r=260, title_text="XOMBIE OS", title_size=84)), cairo.FORMAT_RGB24)

# ------------------------------------------------- launcher assets (teal) ---
P = THEMES["teal"]
png(f"{OUT}/lockscreen.png", 320, 150, lambda c, w, h: mini_scene(c, w, h, title_text="XOMBIE", title_size=26),
    cairo.FORMAT_RGB24)
png(f"{OUT}/logo_lcd.png", 320, 170, lambda c, w, h: mini_scene(c, w, h, title_text="XOMBIE OS", title_size=36),
    cairo.FORMAT_RGB24)


def brand(c, w, h):
    font(c, HORROR, 13)
    e = c.text_extents("XOMBIE")
    rgb(c, "accent"); c.move_to((w - e.width) / 2 - e.x_bearing, 11); c.show_text("XOMBIE")


png(f"{OUT}/launcher_brand_logo.png", 49, 12, brand)


def icon_base(c, w, h, moon=True):
    r = 18
    c.new_sub_path()
    c.arc(w - r - 4, r + 4, r, -math.pi / 2, 0); c.arc(w - r - 4, h - r - 4, r, 0, math.pi / 2)
    c.arc(r + 4, h - r - 4, r, math.pi / 2, math.pi); c.arc(r + 4, r + 4, r, math.pi, 1.5 * math.pi)
    c.close_path()
    g = cairo.LinearGradient(0, 0, 0, h); g.add_color_stop_rgb(0, *P["top"]); g.add_color_stop_rgb(1, *P["mid"])
    c.set_source(g); c.fill_preserve()
    c.save(); c.clip()
    if moon:
        rgb(c, "moon"); c.arc(50, 62, 32, 0, 6.3); c.fill()
    rgb(c, "ink"); c.rectangle(0, 86, w, 20); c.fill()
    c.restore()


def icon_browser(c, w, h):
    icon_base(c, w, h)
    rgb(c, "ink"); c.set_line_width(4)
    cx, cy, r = 50, 54, 25
    c.arc(cx, cy, r, 0, 6.3); c.stroke()
    c.set_line_width(3)
    c.save(); c.translate(cx, cy); c.scale(0.45, 1); c.arc(0, 0, r, 0, 6.3); c.restore(); c.stroke()
    for dy in (-12, 0, 12):
        hw = math.sqrt(r * r - dy * dy)
        c.move_to(cx - hw, cy + dy); c.line_to(cx + hw, cy + dy); c.stroke()


def icon_desktop(c, w, h):
    icon_base(c, w, h, moon=False)
    rgb(c, "ink"); c.rectangle(16, 20, 68, 48); c.fill()
    c.save(); c.rectangle(20, 24, 60, 40); c.clip(); c.translate(20, 24)
    mini_scene(c, 60, 40, moon_r=18)
    c.restore()
    rgb(c, "ink"); c.rectangle(44, 68, 12, 8); c.fill(); c.rectangle(30, 76, 40, 6); c.fill()


def icon_ghostweb(c, w, h):
    icon_base(c, w, h)
    rgb(c, "ink")
    c.move_to(28, 86); c.line_to(28, 46); c.arc(50, 46, 22, math.pi, 0); c.line_to(72, 86)
    for i, x in enumerate([66, 61, 55, 50, 44, 39, 33]):
        c.line_to(x, 86 - (7 if i % 2 == 0 else 0))
    c.close_path(); c.fill()
    rgb(c, "accent")
    for ex in (42, 58):
        c.save(); c.translate(ex, 47); c.scale(1, 1.4); c.arc(0, 0, 4, 0, 6.3); c.restore(); c.fill()


def icon_theme(c, w, h):
    icon_base(c, w, h, moon=False)
    for i, t in enumerate(["teal", "moonlight", "dusk"]):
        c.set_source_rgb(*THEMES[t]["mid"]); c.arc(30 + i * 20, 46, 14, 0, 6.3); c.fill()
        c.set_source_rgb(*THEMES[t]["moon"]); c.arc(30 + i * 20, 46, 6, 0, 6.3); c.fill()
    rgb(c, "ink"); cross(c, 50, 88, 22)


png(f"{OUT}/xombie_browser.png", 100, 100, icon_browser)
png(f"{OUT}/xombie_desktop.png", 100, 100, icon_desktop)
png(f"{OUT}/xombie_ghostweb.png", 100, 100, icon_ghostweb)
png(f"{OUT}/xombie_theme.png", 100, 100, icon_theme)
