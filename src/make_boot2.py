"""Xombie OS boot animation, 60x36 glyph grid (12x20 px cells = 720x720 panel).

Writes to OUT:
  art.txt / art.col   the graveyard scene (typed out first, matrix-scramble style)
  hand.txt / hand.col hand frames: line 1 'FRAMES <n> RISE <r>', then n blocks of 36 lines.
                      Frames 0..r-1 = hand rising out of the dirt; frame r = finger twitch pose.
  font.bin            12x20 alpha glyph atlas
Colour codes: w white, d grey, r red, g green, k tree teal, t sky, f fog, s stone, z zombie, n dirt
"""
import math, random, sys
import cairocffi as cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
COLS, ROWS, CW, CH = 60, 36, 12, 20
W, H = COLS * CW, ROWS * CH
CLIP = 24                       # hand is hidden at and below this row (inside the dirt mound)
rnd = random.Random(1031)
txt = [[" "] * COLS for _ in range(ROWS)]
col = [[" "] * COLS for _ in range(ROWS)]


def put(r, q, ch, c):
    if 0 <= r < ROWS and 0 <= q < COLS:
        txt[r][q], col[r][q] = ch, c


def text(r, q, s, c):
    for i, ch in enumerate(s):
        if ch != " ":
            put(r, q + i, ch, c)


def coverage(draw, rows=ROWS, oy=0):
    """Render a cairo path function to an A8 mask, return per-cell coverage [rows][COLS]."""
    s = cairo.ImageSurface(cairo.FORMAT_A8, W, rows * CH)
    c = cairo.Context(s)
    c.translate(0, -oy)
    c.set_source_rgba(1, 1, 1, 1)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    draw(c)
    s.flush()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(rows * CH, s.get_stride())[:, :W].astype(float) / 255
    return a.reshape(rows, CH, COLS, CW).mean(axis=(1, 3))


# ---------------- sky: one long ragged cloud band ----------------
for r, (q0, q1) in {2: (6, 38), 3: (2, 44), 4: (10, 30)}.items():
    for q in range(q0, q1):
        if rnd.random() < 0.55:
            put(r, q, rnd.choice("~-=_~-"), "t")
for _ in range(10):                                          # faint far specks
    put(rnd.randint(0, 5), rnd.randint(0, 59), rnd.choice(".`'"), "t")

# ---------------- pine tree line ----------------
env = [99.0] * COLS                                          # top row of the forest per column
x = -2
while x < COLS + 2:
    h = rnd.uniform(4.0, 7.5)
    half = h * 0.55
    for q in range(int(x - half) - 1, int(x + half) + 2):
        if 0 <= q < COLS:
            top = 12 - h + abs(q - x) / 0.55
            env[q] = min(env[q], top)
    x += rnd.uniform(2.2, 4.2)
for q in range(COLS):
    top = max(5, int(round(env[q])))
    for r in range(top, 13):
        if r == top:
            left, right = env[q - 1] if q else 99, env[q + 1] if q < COLS - 1 else 99
            ch = "^" if left > env[q] < right else ("/" if left > env[q] else "\\")
        else:
            ch = rnd.choice("^A*M%#^")
        put(r, q, ch, "k")

# ---------------- iron fence ----------------
for q in range(COLS):
    if q % 2 == 0:
        put(12, q, "^", "d")
        for r in (13, 15):
            put(r, q, "|", "d")
    put(14, q, "=", "d")
    put(16, q, "-", "d")

# ---------------- obelisks + small headstones ----------------
def obelisk(q, top, base):
    put(top, q, "^", "s")
    for r in range(top + 1, base):
        put(r, q - 1, "[", "s"); put(r, q, "|", "s"); put(r, q + 1, "]", "s")

obelisk(5, 8, 17)
obelisk(29, 9, 18)


def small_stone(q0, w, top, base, label=None):
    for r in range(top, base + 1):
        for q in range(q0, q0 + w):
            edge = r == top or q in (q0, q0 + w - 1)
            if r == top and q in (q0, q0 + w - 1):
                ch = "/" if q == q0 else "\\"
            else:
                ch = ("_" if r == top else "|") if edge else rnd.choice(" .  :")
            put(r, q, ch, "s" if edge else "f")
    if label:
        text(top + 2, q0 + (w - len(label)) // 2, label, "d")

small_stone(0, 4, 16, 19)
small_stone(10, 5, 15, 19)
small_stone(21, 7, 15, 20, "RIP")

# ---------------- the big tombstone ----------------
def big_stone(c):
    x0, x1, top, base = 34 * CW + 6, 59 * CW, 6 * CH, 25 * CH
    rr = (x1 - x0) / 2
    c.move_to(x0, base); c.line_to(x0, top + rr * 0.55)
    c.curve_to(x0, top - 4, x1, top - 4, x1, top + rr * 0.55)
    c.line_to(x1, base); c.close_path(); c.fill()

sm = coverage(big_stone)
inside = sm > 0.5
for r in range(ROWS):
    for q in range(COLS):
        if not inside[r][q]:
            continue
        edge = not (inside[r - 1][q] and inside[r][q - 1] and (q + 1 >= COLS or inside[r][q + 1]))
        if edge:
            put(r, q, "#", "s")
        else:
            put(r, q, rnd.choice("  .   :  ` "), "f")
BIG = {"R": ["$$$$ ", "$   $", "$$$$ ", "$  $ ", "$   $"],
       "I": ["$$$", " $ ", " $ ", " $ ", "$$$"],
       "P": ["$$$$ ", "$   $", "$$$$ ", "$    ", "$    "]}
q = 38
for ch in "RIP":
    for rr, line in enumerate(BIG[ch]):
        text(10 + rr, q, line, "d")
    q += len(BIG[ch][0]) + 2
text(17, 42, "HERE LIES", "d")
text(19, 41, "YOUR OLD OS", "d")
text(21, 41, "1970 - 2026", "d")

# ---------------- ground, fog and the fresh grave mound ----------------
for q in range(COLS):
    surface = 21 + (1 if 6 < q < 30 else 0) + (1 if q < 3 else 0)
    if txt[surface][q] == " " or col[surface][q] in "kt":
        put(surface, q, rnd.choice("_-~_"), "f")
    for r in range(surface + 1, 30):
        if txt[r][q] == " ":
            v = rnd.random()
            if v < 0.25:
                put(r, q, rnd.choice("~-~."), "f")
            elif v < 0.32:
                put(r, q, rnd.choice(",vw'"), "k")
MOUND_C, MOUND_W = 17, 11.5
for r in range(23, 29):
    half = MOUND_W * math.sqrt(max(0.0, 1 - ((r - 22.2) / 6.3) ** 2 * 0.55)) if r > 23 else 6
    for q in range(int(MOUND_C - half), int(MOUND_C + half) + 1):
        put(r, q, rnd.choice("%&@*:;o8%"), "n")
for q in range(MOUND_C - 6, MOUND_C + 7):                    # broken top of the mound
    if rnd.random() < 0.6:
        put(23, q, rnd.choice(".,`'"), "n")

# ---------------- title ----------------
FONT5 = {"X": ["$   $", " $ $ ", "  $  ", " $ $ ", "$   $"], "O": [" $$$ ", "$   $", "$   $", "$   $", " $$$ "],
         "M": ["$   $", "$$ $$", "$ $ $", "$   $", "$   $"], "B": ["$$$$ ", "$   $", "$$$$ ", "$   $", "$$$$ "],
         "I": ["$$$$$", "  $  ", "  $  ", "  $  ", "$$$$$"], "E": ["$$$$$", "$    ", "$$$$ ", "$    ", "$$$$$"],
         "S": [" $$$$", "$    ", " $$$ ", "    $", "$$$$ "], " ": ["  ", "  ", "  ", "  ", "  "]}
title = "XOMBIE OS"
q0 = (COLS - (sum(len(FONT5[ch][0]) + 1 for ch in title) - 1)) // 2
for ch in title:
    for rr, line in enumerate(FONT5[ch]):
        text(30 + rr, q0, line, "g")
    q0 += len(FONT5[ch][0]) + 1
tag = "> rising from the grave..."
text(35, (COLS - len(tag)) // 2, tag, "w")

# ---------------- the hand ----------------
def limb(c, pts, w0, w1):
    n = len(pts) - 1
    for i in range(n):
        for k in range(8):
            t0, t1 = k / 8, (k + 1) / 8
            ax = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t0; ay = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t0
            bx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t1; by = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t1
            c.set_line_width(w0 + (w1 - w0) * (i + t0) / n)
            c.move_to(ax, ay); c.line_to(bx, by); c.stroke()


def hand_shape(curl):
    """Open clawed zombie hand in panel pixels at full rise: fingertips ~row 4, forearm far below.
    curl 0..1 hooks the fingertips down like a claw."""
    k = curl
    def draw(c):
        cx = MOUND_C * CW + 6 - 205
        c.save(); c.translate(cx, 0)
        limb(c, [(210, 300), (214, 520), (220, 900)], 100, 118)                      # forearm
        c.save(); c.translate(205, 258); c.rotate(-0.05); c.scale(70, 60)
        c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()                      # palm
        fingers = [  # base -> knuckle -> joint -> tip (tip hooks down/inward with curl)
            [(168, 220), (152, 155), (146, 110), (156 + 10 * k, 92 + 26 * k)],      # index
            [(200, 208), (198, 140), (198, 96), (210 + 6 * k, 82 + 30 * k)],        # middle
            [(232, 212), (246, 146), (254, 106), (266 - 6 * k, 96 + 28 * k)],       # ring
            [(260, 232), (284, 180), (298, 142), (308 - 10 * k, 136 + 22 * k)],     # pinky
            [(150, 272), (112, 244), (94, 208), (98 + 12 * k, 186 + 18 * k)],       # thumb
        ]
        for i, f in enumerate(fingers):
            limb(c, f, 28 if i < 4 else 32, 17)
        c.restore()
    return draw


EXTRA = 24                                                     # hand grid extends below the screen
def hand_grid(curl):
    cov = coverage(hand_shape(curl), rows=ROWS + EXTRA)
    g = [[(" ", " ")] * COLS for _ in range(ROWS + EXTRA)]
    hr = random.Random(77)                                     # same texture in every frame
    for r in range(ROWS + EXTRA):
        for q in range(COLS):
            v = cov[r][q]
            if v > 0.80:
                ch = "$" if hr.random() < 0.7 else hr.choice("#@%")
            elif v > 0.42:
                ch = hr.choice("i?7jLkdSb")
            elif v > 0.14:
                ch = hr.choice(".,:`'")
            else:
                continue
            c = "r" if (v > 0.80 and hr.random() < 0.07) else "z"   # rot
            g[r][q] = (ch, c)
    # thin black outline so the hand reads against the fence and headstones
    for r in range(ROWS + EXTRA):
        for q in range(COLS):
            if g[r][q][0] != " ":
                continue
            if any(0 <= r + dr < ROWS + EXTRA and 0 <= q + dq < COLS and g[r + dr][q + dq][1] in "zr"
                   for dr in (-1, 0, 1) for dq in (-1, 0, 1)):
                g[r][q] = ("_", "x")                           # 'x' = draw as an empty black cell
    return g


def frame_from(grid, drop, seed):
    """Hand shifted down by `drop` rows and cut off at the mound, plus flying dirt."""
    ft = [[" "] * COLS for _ in range(ROWS)]
    fc = [[" "] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        src = r - drop
        if r >= CLIP or src < 0:
            continue
        for q in range(COLS):
            ch, c = grid[src][q]
            if ch != " ":
                ft[r][q], fc[r][q] = ch, c
    if drop > 1:                                               # dirt kicked up while it claws out
        dr = random.Random(seed)
        for _ in range(9):
            r = CLIP - 1 - int(dr.random() ** 2 * 6)
            q = MOUND_C + dr.randint(-10, 10)
            if ft[r][q] in (" ", "_"):
                ft[r][q], fc[r][q] = dr.choice(".,`'*:o"), "n"
    return ft, fc


RISE_ROWS = 20
rise = []
open_hand = hand_grid(0.0)
steps = 22
for i in range(steps + 1):
    e = 1 - (1 - i / steps) ** 2.2                             # ease out: fast burst, slow last claw
    rise.append(frame_from(open_hand, round(RISE_ROWS * (1 - e)), 500 + i))
twitch = frame_from(hand_grid(0.55), 0, 999)
frames = rise + [twitch]

# ---------------- write files ----------------
open(f"{OUT}/art.txt", "w").write("\n".join("".join(r) for r in txt) + "\n")
open(f"{OUT}/art.col", "w").write("\n".join("".join(r) for r in col) + "\n")
hdr = f"FRAMES {len(frames)} RISE {len(rise)}\n"
open(f"{OUT}/hand.txt", "w").write(hdr + "".join("\n".join("".join(r) for r in f[0]) + "\n" for f in frames))
open(f"{OUT}/hand.col", "w").write(hdr + "".join("\n".join("".join(r) for r in f[1]) + "\n" for f in frames))

f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 18)
atlas = bytearray([CW, CH])
for code in range(32, 127):
    im = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(im).text((0, -1), chr(code), font=f, fill=255)
    atlas += im.tobytes()
open(f"{OUT}/font.bin", "wb").write(atlas)
print(f"scene cells: {sum(ch != ' ' for row in txt for ch in row)}  frames: {len(frames)} (rise {len(rise)})")
