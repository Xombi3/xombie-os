#!/usr/bin/env python3
"""Boot scenes for the built-in themes (and for the Frostbite and New Year mods).

    python3 src/make_boot_themes.py

Each theme starts from Xombie's own graveyard (overlay/usr/share/xombie/boot) and gets its own sky, trees,
inscription and props in overlay/usr/share/xombie/themes/<theme>/boot/: art.txt + art.col, and the moving layer
sky.txt + sky.col: line 1 "FRAMES <n> EVERY <k>", then n grids of 36 lines, looped behind the hand, one frame
every k ticks. A space in it shows the scene; color x is an empty black cell. Teal keeps the original scene.
"""
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = f"{ROOT}/overlay/usr/share/xombie/boot"
W, H = 60, 36


def grid(path):
    ls = open(path).read().split("\n")
    return [list((l + " " * W)[:W]) for l in (ls + [""] * H)[:H]]


class Scene:
    def __init__(self, name, frames, every, seed=1, a=None, c=None):
        self.name, self.n, self.every = name, frames, every
        self.rnd = random.Random(seed)
        self.a, self.c = a or grid(f"{BASE}/art.txt"), c or grid(f"{BASE}/art.col")
        self.fa = [[[" "] * W for _ in range(H)] for _ in range(frames)]
        self.fc = [[[" "] * W for _ in range(H)] for _ in range(frames)]

    def put(self, r, q, s, col):
        """Text into the scene; col is one color letter or one per character. '`' leaves a cell alone."""
        for i, ch in enumerate(s):
            if ch != "`" and 0 <= r < H and 0 <= q + i < W:
                self.a[r][q + i], self.c[r][q + i] = ch, (col[i] if len(col) > 1 else col) if ch != " " else " "

    def move(self, f, r, q, s, col, over=False):
        """Text into frame f of the moving layer. Unless over, it passes behind whatever is in the scene."""
        for i, ch in enumerate(s):
            x = q + i
            if ch != "`" and 0 <= r < H and 0 <= x < W and (over or self.a[r][x] == " "):
                k = col[i] if len(col) > 1 else col
                self.fa[f % self.n][r][x], self.fc[f % self.n][r][x] = (ch, k) if ch != " " else ("#", "x")

    def recolor(self, table, rows=range(H)):
        for r in rows:
            for q in range(W):
                self.c[r][q] = table.get(self.c[r][q], self.c[r][q])

    def clear_sky(self):
        for r in range(7):
            for q in range(W):
                if self.c[r][q] == "t":
                    self.a[r][q] = self.c[r][q] = " "

    def stone(self, *lines):
        for r, s in zip((17, 19, 21), lines):
            self.put(r, 37, s.center(19), "d")
            self.put(r - 1, 37, " " * 19, "d")

    def title(self, colors, tag):
        for r in range(30, 35):
            for q in range(W):
                if self.a[r][q] == "$":
                    self.c[r][q] = colors(r, q)
        self.put(35, 0, " " * W, "w")
        self.put(35, (W - len(tag)) // 2, tag, "w")

    def stars(self, count, col, rows=(0, 6)):
        for _ in range(count):
            r, q, ph = self.rnd.randint(*rows), self.rnd.randrange(W), self.rnd.randrange(self.n)
            if self.a[r][q] == " ":
                self.put(r, q, self.rnd.choice(".'*"), col)
                for f in range(max(2, self.n // 6)):             # goes out for a moment, then comes back
                    self.move(ph + f, r, q, " " if f else ".", "i", True)

    def disc(self, r0, q0, rad, colors):
        """A moon or a sun, behind everything that is already there (and above the gravestone)."""
        for r in range(7):
            for q in range(W):
                if ((q - q0) * 0.6) ** 2 + (r - r0) ** 2 <= rad * rad and self.a[r][q] == " ":
                    crater = (r * 7 + q * 5) % 11 == 0
                    self.put(r, q, "o" if crater else "@%#8"[(r * 3 + q * 7) % 4], colors(r))

    def snow(self, flakes=70, rows=26):
        for _ in range(flakes):
            q, start, ch = self.rnd.randrange(W), self.rnd.randrange(self.n), self.rnd.choice("**.,'")
            for f in range(self.n):
                y = (start + f) % self.n
                if y < rows:
                    self.move(f, y, q + (1 if (y // 3 + start) % 2 else 0), ch, "w")

    def save(self, out):
        os.makedirs(out, exist_ok=True)

        def w(name, text):
            with open(f"{out}/{name}", "w") as f:
                f.write(text)

        def dump(g):
            return "".join("".join(r) + "\n" for r in g)
        w("art.txt", dump(self.a))
        w("art.col", dump(self.c))
        head = f"FRAMES {self.n} EVERY {self.every}\n"
        w("sky.txt", head + "".join(dump(g) for g in self.fa))
        w("sky.col", head + "".join(dump(g) for g in self.fc))


def snowed(s, tree):
    """Snow on the treetops, the stones and the grave."""
    for r in range(28, -1, -1):
        for q in range(W):
            k = s.c[r][q]
            if k == "k":
                s.c[r][q] = "w" if r and s.c[r - 1][q] in " " else tree
            elif k == "n":
                s.c[r][q] = "w" if (q * 7 + r * 3) % 3 else "f"
            elif k == "f" and r > 21:
                s.c[r][q] = "w"
            elif k == "s" and r and s.a[r - 1][q] == " " and (r + q) % 4:
                s.a[r - 1][q], s.c[r - 1][q] = "_", "w"


def christmas():
    s = Scene("christmas", 36, 4, 5)
    s.clear_sky()
    snowed(s, "e")
    bulbs = "rgybm"
    lit = []
    for q in range(W):                                           # two swags of lights across the sky
        d = (q % 20 - 9.5) / 10
        r = round(1.6 * (1 - d * d))
        s.put(r, q, "-" if abs(d) < 0.5 else "'", "d")
        if q % 4 == 1:
            lit.append((r + 1, q, "O"))
    lit += [(8, q, "o") for q in range(36, 57, 3)] + [(14, q, "o") for q in range(1, 28, 4)]
    trees = [(r, q) for r in range(7, 13) for q in range(35) if s.c[r][q] == "e"]
    lit += [(r, q, "o") for r, q in s.rnd.sample(trees, 26)]
    for i, (r, q, ch) in enumerate(lit):
        s.put(r, q, ch, bulbs[i % 5])
        for f in range(s.n):
            s.move(f, r, q, ch, bulbs[(i + f // 6) % 5], True)
    for r, t, k in ((3, "``__````", "``rr````"), (4, "`/  \\```", "`rrrr```"), (5, "/    \\_w", "rrrrrrrw"),
                    (6, "(@@@@@@)", "w")):                       # someone left a hat on the stone
        s.put(r, 45, t.replace("w", "O"), k)
    for r, t, k in ((23, "```_\\/_`````````````", "g"), (24, "``|_||_|``_\\/_``````", "``rryyrr``gggg``````"),
                    (25, "``|_||_|`|_||_|`````", "``rryyrr`bbwwbb`````"),
                    (26, "``|_||_|`|_||_|`````", "``rryyrr`bbwwbb`````")):
        s.put(r, 38, t, k)
    s.stone("HERE LIES", "THE NICE LIST", "1970 - 2026")
    s.title(lambda r, q: "rwg"[((q - 5) // 6 if q < 44 else (q - 8) // 6) % 3], "> rising from the grave, ho ho ho")
    s.snow(60)
    return s


def witching():
    s = Scene("witching", 60, 3, 8)
    s.clear_sky()
    s.recolor({"k": "v", "f": "v"})
    s.recolor({"v": "p"}, range(23, 29))
    s.disc(2.6, 47, 3.7, lambda r: "y")
    s.stars(26, "p")
    wings = ("/^v^\\", "\\_v_/")
    for r, start, way, wave in ((1, 0, 1, 0), (4, 34, -1, 1), (5, 20, 1, 1), (2, 48, -1, 0)):
        for f in range(s.n):                                     # over the moon and the stars, behind the trees
            q = (start + way * f) % W
            y = r + (wave if (f // 10) % 2 else 0)
            for i, ch in enumerate(wings[f // 3 % 2]):
                x = (q + i) % W
                if s.a[y][x] == " " or s.c[y][x] in "yp" and y < 7:
                    s.move(f, y, x, ch, "m", True)
    for r, t in ((23, "    `````````    "), (24, "  (~~~~~~~~~~~)  "), (25, "   \\         /   "), (26, "  |           |  "),
                 (27, "   \\_________/   "), (28, "    ^ ^^ ^^ ^    ")):
        s.put(r, 38, t, "g" if r == 24 else "o" if r == 28 else "s")
    s.put(23, 38, " " * 17, " ")
    for f in range(s.n):                                         # the brew bubbles, the fire flickers
        k = f // 4
        for i in range(4):
            q = 42 + (i * 5 + k * 3) % 10
            s.move(f, 23, q, "oO."[(k + i) % 3], "g", True)
        s.move(f, 24, 41, "".join("~=~-"[(j + k) % 4] for j in range(11)), "g", True)
        s.move(f, 28, 42, "".join("^'^*"[(j * 3 + k) % 4] for j in range(9)), "".join("oyor"[(j + k) % 4] for j in range(9)), True)
    for r, t, k in ((3, "```/|``", "p"), (4, "``/ |``", "p"), (5, "`/__|``", "`yyyy``"), (6, "/_____\\", "p")):
        s.put(r, 36, t, k)
    s.stone("HERE LIES", "SPELL CHECK", "1970 - 2026")
    s.title(lambda r, q: "m" if (r + q) % 7 == 0 else "p", "> rising at the witching hour...")
    return s


def candles():
    s = Scene("candles", 24, 4, 3)
    s.clear_sky()
    s.recolor({"k": "c", "f": "c"})
    s.stars(16, "c")

    def candle(base, q, tall, i):
        for r in range(base - tall + 1, base + 1):
            s.put(r, q, "|_|" if r == base else "|~|" if r == base - tall + 1 else "| |", "w")
        top = base - tall
        for f in range(-1, s.n):
            k = (f // 2 + i * 5) % 5 if f >= 0 else 0
            tip, body = (" ' ", " , ", ".  ", " ' ", "  .")[k], ("(#)", "(#)", "(# ", "(#)", " #)")[k]
            where = (lambda r, t, c: s.put(r, q, t, c)) if f < 0 else (lambda r, t, c, f=f: s.move(f, r, q, t, c, True))
            where(top - 1, tip, "o")
            where(top, body, "oyo")
            for dr, dq in ((-2, 1), (-1, -1), (-1, 3), (0, -2), (0, 4)):     # its glow comes and goes
                if f >= 0 and (f // 3 + i + dq) % 3:
                    s.move(f, top + dr, q + dq, "." if dr else ":", "c")
    for q in range(36, 58):
        for r in range(23, 29):
            s.put(r, q, " ", " ")
    for i, (base, q, tall) in enumerate(((6, 37, 2), (6, 42, 1), (6, 47, 3), (6, 52, 2), (9, 4, 1), (9, 28, 1),
                                         (28, 1, 2), (28, 37, 2), (27, 41, 1), (28, 45, 3), (28, 50, 1), (28, 54, 2))):
        candle(base, q, tall, i)
    s.stone("IN LOVING MEMORY", "OF 512 MB OF RAM", "1970 - 2026")
    s.title(lambda r, q: "yyooo"[r - 30], "> someone lit a candle for you...")
    return s


def moonlight():
    s = Scene("moonlight", 60, 5, 4)
    s.clear_sky()
    s.recolor({"k": "i", "f": "i", "n": "t"})
    s.recolor({"i": "b"}, range(7, 9))
    s.disc(2.6, 47, 3.7, lambda r: "w")
    s.stars(34, "b")
    for r, start, t in ((1, 5, ".-~~-._.-~-."), (3, 38, "-~=~--~~~=-~-"), (5, 18, ".-~-~~-."), (0, 40, "~-=~~-")):
        for f in range(s.n):                                     # clouds drift over the moon
            for i, ch in enumerate(t):
                x = (start + f + i) % W
                if s.a[r][x] == " " or r < 7 and s.c[r][x] in "wb":
                    s.move(f, r, x, ch, "t" if s.c[r][x] != "w" else "d", True)
    for r, t, k in ((4, "`,_,`", "c"), (5, "(o,o)", "cyoyc"), (6, "(\")_)", "c")):
        s.put(r, 37, t, k)
    for f in range(s.n):                                         # the owl keeps watch, and blinks
        if f % 30 in (4, 5, 9):
            s.move(f, 5, 38, "-,-", "c", True)
        elif f % 30 > 20:
            s.move(f, 5, 38, "O,O", "yoy", True)
    for i in range(9):                                           # fireflies over the grass
        r, q = s.rnd.randint(22, 28), s.rnd.choice((s.rnd.randint(0, 5), s.rnd.randint(33, 58)))
        ph = s.rnd.randrange(s.n)
        for f in range(22):
            s.move(ph + f, r - f // 9, q + f // 5, "*" if f % 8 < 5 else ".", "g")
    s.stone("HERE LIES", "SOUND SLEEP", "1970 - 2026")
    s.title(lambda r, q: "wbbbb"[r - 30], "> rising by moonlight...")
    return s


def dusk():
    s = Scene("dusk", 60, 4, 6)
    s.clear_sky()
    s.recolor({"k": "c", "f": "c"})
    s.disc(6.6, 46, 5.4, lambda r: "yyyyoorr"[max(0, min(7, r))])
    for r, col, part in ((0, "v", 0.35), (1, "v", 0.5), (2, "p", 0.4), (3, "m", 0.5), (4, "m", 0.35), (5, "o", 0.5), (6, "r", 0.6)):
        q = 0
        while q < W:                                             # bands of sunset cloud
            n = s.rnd.randint(4, 11)
            if s.rnd.random() < part:
                for x in range(q, min(W, q + n)):
                    if s.a[r][x] == " ":
                        s.put(r, x, s.rnd.choice("--~~="), col)
            q += n + s.rnd.randint(1, 3)
    birds = [(1, 0), (2, 5), (2, -5), (3, 10), (0, 40), (1, 45), (1, 35)]
    for f in range(s.n):                                         # crows going home
        for i, (r, off) in enumerate(birds):
            for j, ch in enumerate(("\\v/", "-v-", "/v\\", "-v-")[(f // 2 + i) % 4]):
                s.move(f, r + (1 if i > 3 else 0), (off - f + j) % W, ch, "w", True)
    s.stone("HERE LIES", "THE WEEKEND", "1970 - 2026")
    s.title(lambda r, q: "yoorr"[r - 30], "> rising at dusk...")
    return s


def new_year():
    """New Year: fireworks over the graveyard, and the old year in the ground."""
    s = Scene("new-year", 80, 3, 12)
    s.clear_sky()
    s.recolor({"k": "i", "f": "i"})
    s.stars(18, "i")
    shows = ((0, 41, 3, 6), (5, 54, 2, 5), (11, 4, 4, 5), (17, 35, 3, 5), (22, 49, 3, 6), (28, 18, 3, 6), (33, 57, 4, 5),
             (38, 42, 2, 5), (44, 3, 3, 5), (49, 52, 3, 6), (54, 36, 4, 6), (60, 26, 2, 5), (65, 46, 3, 6), (71, 57, 3, 5),
             (76, 10, 3, 5))
    for i, (start, q0, r0, rad) in enumerate(shows):
        col, second = "yrbmgop"[i % 7], "wyoybmw"[i % 7]
        for f in range(7):                                       # the rocket climbs
            r = 21 - round(f * (21 - r0) / 7)
            s.move(start + f, r, q0, "'", "w")
            s.move(start + f, r + 1, q0, ":", "o")
        s.move(start + 7, r0, q0 - 1, "\\|/", "w", r0 < 7)
        for f in range(1, 12):                                   # opens fast, hangs, then falls and fades
            size = rad * (1 - 0.62 ** f)
            for k in range(20):
                t = k * 2 * math.pi / 20
                for part, ch in ((1.0, "*" if f < 6 else "+" if f < 9 else "."), (0.7, "*" if f < 4 else "+" if f < 7 else " "),
                                 (0.4, "." if f < 8 else " ")):
                    r = round(r0 + math.sin(t) * size * part * 0.72 + (f / 7) ** 2)
                    q = round(q0 + math.cos(t) * size * part * 1.5)
                    if ch == " " or f > 8 and (k + f) % 2:
                        continue
                    sky = 0 <= r < 13 and 0 <= q < W and (s.a[r][q] == " " or s.c[r][q] in "iw" and r < 13)
                    if sky:
                        s.move(start + 7 + f, r, q, ch, (col if part != 0.7 else second) if f < 9 else "c", True)
    s.stone("HERE LIES", "2026", "JAN 1 - DEC 31")
    s.title(lambda r, q: "wyyoo"[r - 30], "> rising into 2027...")
    return s


if __name__ == "__main__":
    for make in (christmas, witching, candles, moonlight, dusk):
        sc = make()
        sc.save(f"{ROOT}/overlay/usr/share/xombie/themes/{sc.name}/boot")
    f = Scene("frostbite", 36, 4, 9)
    f.clear_sky()
    snowed(f, "t")
    f.stone("HERE LIES", "SUMMER", "1970 - 2026")
    f.title(lambda r, q: "wbbbb"[r - 30], "> rising from the ice...")
    f.snow(90)
    f.save(f"{ROOT}/mods/frostbite/boot")
    for out in ("mods/new-year/boot", "overlay/usr/share/xombie/themes/newyear/boot"):
        new_year().save(f"{ROOT}/{out}")
