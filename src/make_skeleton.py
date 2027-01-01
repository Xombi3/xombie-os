#!/usr/bin/env python3
"""The skeleton in Xombie's boot screen (and in Rise).

    python3 src/make_skeleton.py

Writes overlay/usr/share/xombie/boot/hand.txt + hand.col: bony hands come out of the grave, then the skull, then
the whole skeleton climbs out, stands there, waves, and sinks back into the hole. (The files are still called
"hand" because that is what the boot, Rise and boot mods look for.)

Line 1 is "FRAMES <n> RISE <r> LOOP": the first r frames are the way up (Rise shows those along with its
progress), and the boot plays all n round and round. Color x is an empty black cell around the bones.
"""
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/overlay/usr/share/xombie/boot"
W, H = 60, 36
C = 17                # the grave's middle column
GROUND = 24           # below this row the skeleton is under the earth
SKULL = ["   #######   ",
         " ########### ",
         "#############",
         "##...###...##",
         "##.E.###.E.##",
         " ####...#### ",
         "  ##T#T#T##  "]
JAW = {False: ["   TTTTTTT   "], True: ["   .......   ", "   TTTTTTT   "]}
BODY = {8: "      #      ",
        9: "====== ======",
        10: " /=== # ===\\ ",
        11: " (=== # ===) ",
        12: " \\=== # ===/ ",
        13: "   \\= # =/   ",
        14: "      #      ",
        15: "   /##^##\\   ",
        16: "   \\#/ \\#/   "}


class Frame:
    def __init__(self, seed):
        self.t = [[" "] * W for _ in range(H)]
        self.c = [[" "] * W for _ in range(H)]
        self.rnd = random.Random(seed)
        self.bone = set()

    def put(self, r, q, ch, col, clip=GROUND):
        if 0 <= r < clip and 0 <= q < W:
            self.t[r][q], self.c[r][q] = ch, col
            if clip == GROUND:
                self.bone.add((r, q))

    def limb(self, a, b):
        """Two-column bone from a to b, each (row, column)."""
        (r0, q0), (r1, q1) = a, b
        dr, dq = r1 - r0, q1 - q0
        if abs(dq) * 0.6 > abs(dr):                              # nearly flat: a level bone
            step = 1 if dq > 0 else -1
            for q in range(round(q0), round(q1) + step, step):
                self.put(round(r0 + dr * (q - q0) / (dq or 1)), q, "=", "w")
        else:
            step = 1 if dr > 0 else -1
            lean = dq / (dr or 1)
            ch = "|" if abs(lean) < 0.35 else "\\" if lean > 0 else "/"
            for r in range(round(r0), round(r1) + step, step):
                q = round(q0 + dq * (r - r0) / (dr or 1))
                self.put(r, q, ch, "w")
                self.put(r, q + 1, ch, "w")
        self.put(round(r0), round(q0), "(", "w")
        self.put(round(r0), round(q0) + 1, ")", "w")

    def hand(self, r, q, way, spread=0):
        """way -1: fingers up, 1: hanging down, 0: gripping the ground."""
        r, q = round(r), round(q)
        for i, ch in enumerate("(##)"):
            self.put(r, q - 1 + i, ch, "w")
        if way == 0:
            for i, ch in enumerate("/|||\\"):
                self.put(r + 1, q - 2 + i + (1 if i > 2 else 0), ch, "w")
            return
        rows = (("\\|||/" if spread else "|||||"), ("| | |" if spread else " ||| "))
        if way > 0:
            rows = ("/|||\\" if spread else " ||| ",)
        for k, s in enumerate(rows):
            for i, ch in enumerate(s):
                if ch != " ":
                    self.put(r + way * (k + 1), q - 1 + i, ch, "w")

    def halo(self):
        for r, q in self.bone:
            for dr, dq in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                y, x = r + dr, q + dq
                if 0 <= y < GROUND and 0 <= x < W and (y, x) not in self.bone and self.t[y][x] == " ":
                    self.t[y][x], self.c[y][x] = "#", "x"

    def hole(self, size):
        """The open grave: a dark mouth in the mound, size 0 (closed) to 1."""
        if size <= 0:
            return
        half = 2 + round(7.5 * size)
        for r, w in ((23, half - 2), (24, half), (25, half - 2)):
            for q in range(C - w, C + w + 1):
                if r >= GROUND or (r, q) not in self.bone:
                    edge = abs(q - C) == w or r == 25 and abs(q - C) > w - 3
                    self.t[r][q] = self.rnd.choice("%&@8") if edge else "#"
                    self.c[r][q] = "n" if edge else "x"

    def dirt(self, amount, half=10):
        for _ in range(amount):
            q = C + self.rnd.randint(-half, half)
            r = 23 - int(abs(self.rnd.gauss(0, 1.7)))
            if 0 <= r < GROUND and (r, q) not in self.bone:
                self.t[r][q], self.c[r][q] = self.rnd.choice(".:,'*o"), "n"


def skeleton(f, sink, arms="down", look=0, jaw=False, wave=0):
    """Draw it sunk by so many rows (0 = standing on the grave)."""
    rnd = random.Random(7)                                       # the same bone texture in every frame

    def rows(top, lines):
        for i, line in enumerate(lines):
            for j, ch in enumerate(line):
                if ch == " ":
                    continue
                q = C - 6 + j
                if ch == ".":
                    f.put(top + i + sink, q, "#", "x")
                elif ch == "E":
                    f.put(top + i + sink, q + look, "@", "r")
                elif ch == "T":
                    f.put(top + i + sink, q, "H" if j % 2 else "|", "w")
                elif ch == "#":
                    edge = j == 0 or line[j - 1] == " " or j == len(line) - 1 or line[j + 1] == " " or i == 0
                    f.put(top + i + sink, q, rnd.choice("%#@&$"), "w" if edge else "s")
                else:
                    f.put(top + i + sink, q, ch, "w")
    rows(8, BODY.values())
    for side in (-1, 1):                                         # legs
        hip, knee, foot = C + side * 3, C + side * 4, C + side * 4
        f.limb((17 + sink, hip - (side < 0)), (19 + sink, knee - (side < 0)))
        f.limb((20 + sink, knee - (side < 0)), (22 + sink, foot - (side < 0)))
        for i, ch in enumerate("(###" if side > 0 else "###)"):
            f.put(23 + sink, foot - (0 if side > 0 else 3) + i, ch, "w")
    for side in (-1, 1):                                         # arms
        sh = (9 + sink, C + side * 7 - (side < 0))
        pose = arms
        if arms == "wave":
            pose = "waving" if side > 0 else "down"
        if pose == "down":
            el, ha, way = (13 + sink, C + side * 9), (16 + sink, C + side * 9), 1
        elif pose == "up":
            el, ha, way = (4 + sink, C + side * 10), (0 + sink, C + side * 9), -1
        elif pose == "waving":
            el, ha, way = (10 + sink, C + 12), (5 + sink, C + 12 + wave), -1
        else:                                                    # climbing: hands stay on the ground
            reach = 21 - sh[0]
            el = (sh[0] + reach * 0.45, C + side * (13 if reach < 9 else 11))
            ha, way = (21, C + side * 11), 0
        f.limb(sh, el)
        f.limb(el, ha)
        f.hand(ha[0], ha[1], way, 1 if pose in ("up", "waving") else 0)
    rows(0, SKULL + JAW[jaw])


def build():
    frames = []

    def add(sink=None, hole=1.0, dirt=0, **pose):
        f = Frame(len(frames) + 3)
        if sink is not None:
            skeleton(f, sink, **pose)
        f.hole(hole)
        f.dirt(dirt)
        f.halo()
        frames.append(f)

    for i in range(4):
        add(hole=(i + 1) / 4, dirt=8 + i * 3)
    for s in (25, 24, 24, 23, 22, 21, 21, 20, 19, 18, 17, 17):   # fingers, hands, the top of the skull
        add(s, dirt=7, arms="up")
    for look in (-1, -1, 1, 1, 0):                               # it looks around
        add(16, look=look, arms="climb")
    for s in (15, 14, 14, 13, 12, 11, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1):
        add(s, dirt=5, arms="climb" if s > 3 else "down", jaw=s in (11, 7))
    for h in (0.6, 0.3, 0):
        add(0, hole=h, dirt=4)
    add(0, hole=0)
    rise = len(frames)
    for i in range(14):                                          # hello
        add(0, hole=0, arms="wave", wave=(-2, 0, 2, 0)[i % 4], jaw=i % 4 in (1, 2))
    for look in (-1, 1, 0):
        add(0, hole=0, look=look)
    for h in (0.3, 0.7, 1):
        add(0, hole=h, dirt=6, jaw=True)
    for s in (1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20):            # and back in the hole
        add(s, dirt=5, arms="up", jaw=s > 4)
    for i, s in enumerate((21, 21, 21, 21, 23, 25)):             # the hands go last
        add(s, dirt=3, arms="up")
    for h in (0.9, 0.6, 0.3):
        add(hole=h, dirt=9)
    for _ in range(12):
        add(hole=0)
    return frames, rise


if __name__ == "__main__":
    fr, r = build()
    for name, pick in (("hand.txt", "t"), ("hand.col", "c")):
        with open(f"{OUT}/{name}", "w") as out:
            out.write(f"FRAMES {len(fr)} RISE {r} LOOP\n")
            for one in fr:
                out.write("".join("".join(row) + "\n" for row in getattr(one, pick)))
    print(f"{len(fr)} frames, {r} on the way up")
    # The Mr. Bones mod: the same skeleton in the moving layer, which Xombie OS 3.5 to 3.7 can play too
    # (their "hand" can't loop and stops at 40 frames). Its own hand is one empty frame.
    from make_boot_themes import Scene
    sc = Scene("mr-bones", 90, 3)
    sc.stone("HERE LIES", "MR. BONES", "BACK IN 5 MINUTES")
    sc.title(lambda r, q: "wwsss"[r - 30], "> be right back...")
    for i, one in enumerate(fr[:90]):                            # the last ones are just the quiet grave
        sc.fa[i], sc.fc[i] = one.t, one.c
    out = f"{ROOT}/mods/mr-bones/boot"
    sc.save(out)
    for name in ("hand.txt", "hand.col"):
        with open(f"{out}/{name}", "w") as f:
            f.write("FRAMES 1 RISE 1\n" + (" " * W + "\n") * H)
