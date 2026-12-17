#!/usr/bin/env python3
"""
ASCII Zombie: Grave-Rot Shambler, terminal edition.

A stippled 3D zombie rendered with 24-bit ANSI colour. It claws out of a grave,
shambles around a moonlit graveyard with a dragging limp, and lunges to bite.
Works on macOS, Linux and Windows Terminal. Python 3 standard library only.

Keys:
  [Space] / [J]  provoke a lunge and bite
  [R]            sink back into the earth and rise somewhere else
  [A]            toggle automatic hunting
  [Q] / Ctrl+C   quit

Flags:
  --fps 30            target frame rate (5 to 60)
  --mode hunt|wander  hunt lunges on its own, wander only shambles until provoked
"""

import argparse
import math
import os
import random
import shutil
import sys
import time

WINDOWS = os.name == "nt"
if WINDOWS:
    import ctypes
    import msvcrt
else:
    import select
    import termios
    import tty

TAU = math.tau
TILT = 0.42                      # ground foreshortening: screen_y = depth * TILT - height
CAM_D, CAM_H = 0.922, 0.387      # unit vector pointing at the camera
LIGHT = (-0.565, 0.462, 0.682)   # cold key light from the upper left
RIM = (0.62, -0.58, 0.53)        # moon rim light from behind right

RESET = "\x1b[0m"
COLORS = [
    "\x1b[38;2;238;255;216m",  # 0  hot glint: teeth, eye core
    "\x1b[38;2;196;232;150m",  # 1  moonlit dead skin
    "\x1b[38;2;128;178;98m",   # 2  mid rot green
    "\x1b[38;2;72;116;74m",    # 3  shadowed flesh
    "\x1b[38;2;40;70;60m",     # 4  deep shadow
    "\x1b[38;2;255;44;56m",    # 5  fresh blood
    "\x1b[38;2;156;24;38m",    # 6  dried gore
    "\x1b[38;2;228;216;182m",  # 7  exposed bone
    "\x1b[38;2;132;122;178m",  # 8  torn shirt, lit
    "\x1b[38;2;72;68;116m",    # 9  torn shirt, shadow
    "\x1b[38;2;168;128;84m",   # 10 trousers / grave dirt
    "\x1b[38;2;96;72;54m",     # 11 dirt, hair, shoe leather
    "\x1b[38;2;170;255;72m",   # 12 toxic eye glow
    "\x1b[38;2;70;92;100m",    # 13 fog
    "\x1b[38;2;104;138;126m",  # 14 stone, bats, far detail
    "\x1b[38;2;212;232;204m",  # 15 moon
    "\x1b[38;2;52;78;62m",     # 16 soil and dead grass
    "\x1b[38;2;118;134;124m",  # 17 HUD text
]
# Glyph ramps by light tier: lit, mid, shade, deep shadow.
RAMP = [("@", "#", "%", "&"), ("+", "*", "=", "o"), (":", "~", "-", ";"), (".", ",", "'", "`")]
SKIN, SHIRT, PANTS, BONE = (1, 2, 3, 4), (8, 8, 9, 9), (10, 10, 11, 11), (0, 7, 7, 10)


# ----------------------------------------------------------------------------
# terminal plumbing
# ----------------------------------------------------------------------------
def term_enter():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if WINDOWS:
        try:
            k32 = ctypes.windll.kernel32
            k32.SetConsoleOutputCP(65001)
            handle = k32.GetStdHandle(-11)
            mode = ctypes.c_uint32()
            if k32.GetConsoleMode(handle, ctypes.byref(mode)):
                k32.SetConsoleMode(handle, mode.value | 0x0004)  # ANSI escape processing
        except Exception:
            pass
        return None
    if not sys.stdin.isatty():
        return None
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    return saved


def term_leave(saved):
    if not WINDOWS and saved is not None:
        try:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, saved)
        except Exception:
            pass


def read_key():
    if WINDOWS:
        return msvcrt.getwch() if msvcrt.kbhit() else None
    if not sys.stdin.isatty():
        return None
    ready, _, _ = select.select([sys.stdin], [], [], 0)
    return sys.stdin.read(1) if ready else None


# ----------------------------------------------------------------------------
# small maths helpers
# ----------------------------------------------------------------------------
def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_io(t):
    return 2 * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 2) / 2


def wrap(a):
    return (a + math.pi) % TAU - math.pi


def ik(A, C, l1, l2, bend):
    """Two-bone IK. Returns (middle joint, clamped end)."""
    dx, dy, dz = C[0] - A[0], C[1] - A[1], C[2] - A[2]
    raw = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    dx, dy, dz = dx / raw, dy / raw, dz / raw
    dist = clamp(raw, abs(l1 - l2) + 0.01, (l1 + l2) * 0.995)
    a1 = (l1 * l1 + dist * dist - l2 * l2) / (2 * dist)
    hgt = math.sqrt(max(0.0, l1 * l1 - a1 * a1))
    dot = bend[0] * dx + bend[1] * dy + bend[2] * dz
    bx, by, bz = bend[0] - dx * dot, bend[1] - dy * dot, bend[2] - dz * dot
    bl = math.sqrt(bx * bx + by * by + bz * bz) or 1.0
    bx, by, bz = bx / bl, by / bl, bz / bl
    mid = (A[0] + dx * a1 + bx * hgt, A[1] + dy * a1 + by * hgt, A[2] + dz * a1 + bz * hgt)
    end = (A[0] + dx * dist, A[1] + dy * dist, A[2] + dz * dist)
    return mid, end


# Fixed stipple patterns per body part, so the surface does not shimmer between frames.
_samples = {}


def samples(seed, sphere):
    key = (seed, sphere)
    if key not in _samples:
        rng = random.Random(seed)
        out = []
        for _ in range(700):
            if sphere:
                zz = rng.random() * 2 - 1
                ph = rng.random() * TAU
                q = math.sqrt(1 - zz * zz)
                out.append((q * math.cos(ph), q * math.sin(ph), zz, rng.random()))
            else:
                ph = rng.random() * TAU
                out.append((rng.random(), math.cos(ph), math.sin(ph), ph, rng.random()))
        _samples[key] = out
    return _samples[key]


# ----------------------------------------------------------------------------
# the zombie
# ----------------------------------------------------------------------------
class Graveyard:
    def __init__(self, cols, rows):
        self.auto = True
        self.t = 0.0
        self.jaw = 0.6
        self.rage = False
        self.parts, self.rings, self.fog, self.bats, self.mounds = [], [], [], [], []
        self.feet = [dict(x=0.0, d=0.0, lift=0.0, step=False, st=1.0, sx=0.0, sd=0.0, gx=0.0, gd=0.0, ang=0.0)
                     for _ in range(2)]
        self.layout(cols, rows)
        self.bury_at(self.w * 0.5, lerp(self.gy0, self.gy1, 0.7) / TILT)
        self.hunger = 0.25
        self.auto_t = 4.0
        self.walk_t = 2.0
        self.tx, self.td = self.x, self.d
        self.pause = 0.0
        self.shake = 0.0

    # ---- layout and static scenery ----
    def layout(self, cols, rows):
        self.cols = max(40, cols)
        self.rows = max(14, rows - 1)            # last terminal line is the HUD
        self.w = float(self.cols)
        self.h = float(self.rows) * 2.0          # square virtual units: a cell is 1 wide, 2 tall
        self.hz = self.h * 0.42
        self.gy0, self.gy1 = self.h * 0.78, self.h * 0.97
        self.unit = min(self.h * 0.70 / 215.0, self.w / 420.0)
        self.build_scenery()
        self.fog = [[random.uniform(0, self.w), random.uniform(self.hz + 2, self.h), random.uniform(1.5, 5.0),
                     random.randint(3, 8), random.uniform(0, 6)] for _ in range(max(6, self.cols // 9))]
        self.bats = [[random.uniform(0, self.w), self.h * random.uniform(0.06, 0.28),
                      random.choice((-1, 1)) * random.uniform(9, 16), random.uniform(0, 6)] for _ in range(2)]

    def scale_at(self, d):
        return self.unit * (0.80 + 0.20 * clamp((d * TILT - self.gy0) / (self.gy1 - self.gy0), 0, 1))

    def build_scenery(self):
        rows, cols = self.rows, self.cols
        self.base_ch = [[" "] * cols for _ in range(rows)]
        self.base_ci = [[-1] * cols for _ in range(rows)]
        rng = random.Random(4242)

        def put(c, r, ch, ci):
            c, r = int(round(c)), int(round(r))
            if 0 <= c < cols and 0 <= r < rows and ch != " ":
                self.base_ch[r][c] = ch
                self.base_ci[r][c] = ci

        hz_row = self.hz / 2
        for _ in range(cols * rows // 55):                                   # stars
            put(rng.uniform(0, cols), rng.uniform(0, hz_row * 0.9), rng.choice(".·'+"), 14 if rng.random() < 0.3 else 16)
        mr = max(3.0, rows * 0.13)                                           # moon with craters
        mx, my = cols * 0.80, max(mr + 1, rows * 0.17)
        for r in range(int(my - mr) - 1, int(my + mr) + 2):
            for c in range(int(mx - mr * 2) - 1, int(mx + mr * 2) + 2):
                x, y = (c - mx) / (mr * 2), (r - my) / mr
                if x * x + y * y > 1:
                    continue
                v = 0.55 + 0.4 * (-0.5 * x - 0.6 * y)
                for cx, cy, cr in ((-0.3, -0.2, 0.28), (0.35, 0.25, 0.22), (0.1, -0.55, 0.16)):
                    if math.hypot(x - cx, y - cy) < cr:
                        v -= 0.3
                put(c, r, "@" if v > 0.7 else ("#" if v > 0.5 else ("*" if v > 0.3 else ":")), 15)
        for c in range(cols):                                                # far hills and fence
            top = hz_row - 1.2 - 1.2 * math.sin(c * 0.045 + 1) - 0.7 * math.sin(c * 0.13)
            put(c, top, rng.choice("._.-"), 16)
        f0, f1 = int(cols * 0.24), int(cols * 0.68)
        for c in range(f0, f1):
            put(c, hz_row, "+" if (c - f0) % 4 == 0 else "-", 14)
            if (c - f0) % 4 == 0:
                put(c, hz_row - 1, "|", 14)
                put(c, hz_row - 2, "^", 14)
                put(c, hz_row + 1, "|", 14)
        round_stone = ["  ___  ", " /   \\ ", "| RIP |", "|     |", "|_____|"]
        cross = ["  _|_  ", " |_ _| ", "   |   ", "   |   ", "  _|_  "]
        obelisk = ["   ^   ", "  / \\  ", "  | |  ", "  | |  ", " _|_|_ "]
        tree = ["\\  | /  /", " \\ |/ _/ ", "  \\| /   ", "   |/    ", "   ||    ", "   ||    ", "  /||\\   "]
        for art, fx in ((round_stone, 0.03), (round_stone, 0.30), (cross, 0.45), (round_stone, 0.585), (obelisk, 0.71), (cross, 0.92)):
            top = hz_row + 3 - len(art)
            for i, line in enumerate(art):
                for j, ch in enumerate(line):
                    put(cols * fx + j, top + i, ch, 14)
        if cols >= 70:
            for i, line in enumerate(tree):
                for j, ch in enumerate(line):
                    put(cols * 0.12 + j, hz_row + 3 - len(tree) + i, ch, 14)
        for _ in range(cols * rows // 16):                                   # soil and dead grass
            r = hz_row + 2 + rng.random() ** 0.8 * (rows - hz_row - 2)
            put(rng.uniform(0, cols), r, rng.choice(".,'`.\"v"), 16)

    # ---- spawning ----
    def plant_feet(self):
        rx, rd = -math.sin(self.angle), math.cos(self.angle)
        for i, ft in enumerate(self.feet):
            side = 1 if i else -1
            ft.update(x=self.x + rx * side * 11 * self.s, d=self.d + rd * side * 11 * self.s, lift=0.0, step=False,
                      st=1.0, ang=self.angle + (-0.1 if i else 0.55))

    def bury_at(self, x, d):
        self.x, self.d = x, d
        self.s = self.scale_at(d)
        self.angle = math.pi / 2 + random.uniform(-0.35, 0.35)
        self.speed = 0.0
        self.sink = 215.0
        self.phase, self.pt = "RISE", 0.0
        self.lean, self.roll, self.sway, self.twist, self.crouch = -0.2, 0.0, 0.0, 0.0, 0.0
        self.head_yaw = self.head_pitch = self.kick = 0.0
        self.head_roll = self.roll_t = 0.28
        self.twitch_t = 1.6
        self.hl, self.hr = [-13.0, 6.0, 222.0], [13.0, 6.0, 222.0]
        self.dirt_t = 0.0
        self.bites = 0
        self.lunge_dur = 0.5
        self.plant_feet()
        self.mounds.append([x, d, self.s, 30.0, random.randrange(10 ** 6)])
        del self.mounds[:-3]
        self.rings.append([x, d, 1.0, 90 * self.s, 10])
        self.spawn_dirt(18, 1.3)

    def spawn_dirt(self, n, power):
        for _ in range(n):
            a, sp = random.uniform(0, TAU), random.uniform(20, 90) * self.s * power
            self.parts.append([self.x + math.cos(a) * 14 * self.s, self.d + math.sin(a) * 14 * self.s, 0.3,
                               math.cos(a) * sp, math.sin(a) * sp, random.uniform(60, 210) * self.s * power,
                               random.uniform(1.0, 2.4), random.choice("o*.,"), random.choice((10, 11))])

    def spawn_blood(self, p, n, power):
        for _ in range(n):
            a, sp = random.uniform(0, TAU), random.uniform(30, 180) * self.s * power
            self.parts.append([p[0], p[1], p[2], math.cos(a) * sp, math.sin(a) * sp * 0.8 + 30 * self.s,
                               random.uniform(-30, 160) * self.s * power, random.uniform(0.9, 2.5),
                               random.choice("*+·:"), 5 if random.random() < 0.75 else 6])
        del self.parts[:-500]

    def provoke(self, tx=None, td=None):
        if self.phase in ("RISE", "SINK"):
            return
        if tx is None:
            a = self.angle + random.uniform(-1.2, 1.2)
            dist = self.w * random.uniform(0.25, 0.45)
            tx, td = self.x + math.cos(a) * dist, self.d + math.sin(a) * dist
            if abs(tx - self.x) < self.w * 0.15:
                tx = self.x + (self.w * 0.3 if self.x < self.w * 0.5 else -self.w * 0.3)
        self.tx = clamp(tx, 8.0, self.w - 8.0)
        self.td = clamp(td, self.gy0 / TILT, self.gy1 / TILT)
        self.phase, self.pt, self.bites = "WINDUP", 0.0, 0

    def rise_again(self):
        if self.phase not in ("RISE", "SINK"):
            self.phase, self.pt = "SINK", 0.0
            self.spawn_dirt(14, 1.0)

    # ---- behaviour ----
    def update(self, dt):
        self.t += dt
        self.pt += dt
        self.kick = max(0.0, self.kick - dt * 5)
        self.shake = max(0.0, self.shake - dt * 6)
        self.hunger = min(1.0, self.hunger + dt * 0.03)
        self.s = s = self.scale_at(self.d)
        t = self.t

        lean_t, crouch_t, twist_t = 0.32 + math.sin(t * 0.9) * 0.05, 0.0, 0.0
        jaw_t = 0.22 + 0.22 * max(0.0, math.sin(t * 1.7))
        turn, speed_t, heading, arms, fast, walk = 1.9, 0.0, None, "shamble", False, True
        yaw_t, pitch_t = math.sin(t * 0.5) * 0.45, 0.0

        if self.phase == "RISE":
            u = min(1.0, self.pt / 3.0)
            self.sink = lerp(215, 162, u / 0.25) if u < 0.25 else 162 * (1 - ease_io((u - 0.25) / 0.75))
            arms = "rise" if u < 0.82 else "shamble"
            lean_t, twist_t = lerp(-0.22, 0.3, u), math.sin(self.pt * 6.5) * 0.24 * (1 - u)
            jaw_t, walk, yaw_t, pitch_t = 0.95, False, 0.0, 0.12
            self.dirt_t -= dt
            if self.dirt_t <= 0 and u < 0.85:
                self.dirt_t = 0.09
                self.spawn_dirt(2, 0.8)
            if u >= 1:
                self.phase, self.pt, self.pause, self.sink = "IDLE", 0.0, 0.8, 0.0
        elif self.phase == "SINK":
            u = min(1.0, self.pt / 1.0)
            self.sink = 215 * u * u
            arms, lean_t, jaw_t, walk = "rise", -0.15, 0.8, False
            twist_t = math.sin(self.pt * 9) * 0.2
            if u >= 1:
                self.bury_at(random.uniform(0.16, 0.84) * self.w, lerp(self.gy0, self.gy1, random.uniform(0.3, 0.95)) / TILT)
                return
        elif self.phase == "WINDUP":
            heading, turn = math.atan2(self.td - self.d, self.tx - self.x), 7.0
            lean_t, crouch_t, jaw_t, arms, yaw_t, pitch_t = -0.30, 0.25, 1.0, "windup", 0.0, 0.42
            if self.pt >= 0.55:
                self.phase, self.pt = "LUNGE", 0.0
                dist = math.hypot(self.tx - self.x, self.td - self.d)
                self.lunge_dur = clamp(dist / (380 * s), 0.28, 1.1)
                self.rings.append([self.x, self.d, 1.0, 70 * s, 10])
        elif self.phase == "LUNGE":
            heading, turn = math.atan2(self.td - self.d, self.tx - self.x), 9.0
            speed_t, fast, lean_t, jaw_t, arms, yaw_t, pitch_t = 380 * s, True, 0.78, 0.9, "lunge", 0.0, 0.2
            if math.hypot(self.tx - self.x, self.td - self.d) < 40 * s or self.pt >= self.lunge_dur + 0.25:
                self.phase, self.pt, self.bites = "BITE", 0.0, 0
                self.speed *= 0.2
        elif self.phase == "BITE":
            lean_t, arms, walk, yaw_t, pitch_t = 0.52, "bite", False, 0.0, 0.2
            jaw_t = 0.5 + 0.5 * math.sin(self.pt * 26)
            due = (0.0, 0.26, 0.52, 99.0)[min(3, self.bites)]
            if self.pt >= due:
                self.bites += 1
                self.kick, self.shake = 1.0, 1.0
                m = self.J["mouth"]
                fh = self.J["fH"]
                self.spawn_blood((m[0] + fh[0] * 8 * s, m[1] + fh[1] * 8 * s, m[2]), 44 - self.bites * 8, 1.2)
                self.rings.append([self.x + math.cos(self.angle) * 26 * s, self.d + math.sin(self.angle) * 26 * s,
                                   1.0, (300 - self.bites * 60) * s, 5])
            if self.pt >= 0.9:
                self.phase, self.pt, self.hunger = "STAGGER", 0.0, 0.0
        elif self.phase == "STAGGER":
            u = min(1.0, self.pt / 0.65)
            self.x -= math.cos(self.angle) * 70 * s * (1 - u) * dt
            self.d -= math.sin(self.angle) * 70 * s * (1 - u) * dt
            lean_t, arms, jaw_t = lerp(-0.25, 0.3, u), "stagger", 0.6
            twist_t = math.sin(self.pt * 14) * 0.2 * (1 - u)
            if u >= 1:
                self.phase, self.pt, self.pause = "IDLE", 0.0, 0.7
        else:
            self.walk_t -= dt
            if self.walk_t <= 0:
                self.tx = random.uniform(0.12, 0.88) * self.w
                self.td = lerp(self.gy0, self.gy1, random.random()) / TILT
                self.walk_t = random.uniform(3, 7)
                if random.random() < 0.35:
                    self.pause = random.uniform(0.6, 1.8)
            if self.auto:
                self.auto_t -= dt * (0.4 + self.hunger)
                if self.auto_t <= 0:
                    self.auto_t = random.uniform(3, 7)
                    self.provoke()
            dx, dd = self.tx - self.x, self.td - self.d
            if self.pause > 0:
                self.pause -= dt
            elif math.hypot(dx, dd) > 52 * s:
                heading, speed_t = math.atan2(dd, dx), (40 + self.hunger * 26) * s

        if heading is not None:
            self.angle = wrap(self.angle + clamp(wrap(heading - self.angle), -turn * dt, turn * dt))

        # The good leg throws the body forward, the dead one gets dragged up behind it.
        self.speed += (speed_t - self.speed) * min(1.0, dt * (14 if fast else 3.5))
        lurch = 1.0 if fast else (1.5 if self.feet[1]["step"] else (0.5 if self.feet[0]["step"] else 0.85))
        vx, vd = math.cos(self.angle) * self.speed * lurch, math.sin(self.angle) * self.speed * lurch
        self.x = clamp(self.x + vx * dt, 8.0, self.w - 8.0)
        self.d = clamp(self.d + vd * dt, self.gy0 / TILT, self.gy1 / TILT)

        self.lean += (lean_t - self.lean) * min(1.0, dt * (12 if fast else 5))
        self.crouch += (crouch_t - self.crouch) * min(1.0, dt * 9)
        self.twist += (twist_t - self.twist) * min(1.0, dt * 12)
        self.jaw += (jaw_t - self.jaw) * min(1.0, dt * 16)
        self.head_yaw += (yaw_t - self.head_yaw) * min(1.0, dt * 4)
        self.head_pitch += (pitch_t - self.head_pitch) * min(1.0, dt * 5)
        self.twitch_t -= dt
        if self.twitch_t <= 0:                      # neck-cracking twitch
            self.twitch_t = random.uniform(0.9, 3.5)
            self.roll_t = random.choice((-1, 1)) * random.uniform(0.16, 0.46)
        self.head_roll += (self.roll_t - self.head_roll) * min(1.0, dt * 18)

        # Feet stay planted until the body has drifted too far, then step one at a time.
        rx, rd = -math.sin(self.angle), math.cos(self.angle)
        sway_t = 0.0
        for i, ft in enumerate(self.feet):
            other, side = self.feet[1 - i], (1 if i else -1)
            if not walk:
                ft.update(x=self.x + rx * side * 11 * s, d=self.d + rd * side * 11 * s, lift=0.0, step=False)
                continue
            ix, idd = self.x + rx * side * 11 * s + vx * 0.30, self.d + rd * side * 11 * s + vd * 0.30
            if ft["step"]:
                ft["st"] = min(1.0, ft["st"] + dt * (9.5 if fast else (4.4 if i else 2.5)))
                e = ease_io(ft["st"])
                ft["x"], ft["d"] = lerp(ft["sx"], ft["gx"], e), lerp(ft["sd"], ft["gd"], e)
                ft["lift"] = math.sin(ft["st"] * math.pi) * (1.2 if fast else (1.0 if i else 0.16))
                sway_t = -side * 5
                if ft["st"] >= 1:
                    ft["step"], ft["lift"], ft["ang"] = False, 0.0, self.angle + (-0.1 if i else 0.55)
            else:
                err = math.hypot(ft["x"] - ix, ft["d"] - idd)
                if (err > (22 if fast else 16) * s and not other["step"]) or err > 50 * s:
                    ft.update(step=True, st=0.0, sx=ft["x"], sd=ft["d"], gx=ix + vx * 0.22, gd=idd + vd * 0.22)
        self.sway += (sway_t - self.sway) * min(1.0, dt * 6)
        self.roll += ((self.sway * 0.014 + math.sin(t * 1.3) * 0.035) - self.roll) * min(1.0, dt * 6)

        # Hand targets in body space: (right, forward, up).
        rate = 7
        if arms == "rise":
            tr = (13, 6 + 11 * math.sin(self.pt * 9), 222 + 10 * math.cos(self.pt * 9))
            tl = (-13, 6 + 11 * math.sin(self.pt * 9 + 3.1), 222 + 10 * math.cos(self.pt * 9 + 3.1))
            rate = 14
        elif arms == "windup":
            tr, tl, rate = (40, -10, 214), (-40, -10, 210), 14
        elif arms == "lunge":
            tr, tl, rate = (9, 106, 153), (-9, 104, 148), 16
        elif arms == "bite":
            c = 6 * math.sin(self.pt * 28)
            tr, tl, rate = (7, 88 + c, 147), (-7, 88 - c, 144), 18
        elif arms == "stagger":
            tr, tl, rate = (34, 14, 124), (-34, 6, 112), 9
        else:
            tr = (15, 76 + 4 * math.sin(t * 1.3), 150 + 5 * math.sin(t * 1.7))
            tl = (-23, 12 + 8 * math.sin(t * 2.1), 96)       # the left arm hangs dead
        k = min(1.0, dt * rate)
        for i in range(3):
            self.hl[i] += (tl[i] - self.hl[i]) * k
            self.hr[i] += (tr[i] - self.hr[i]) * k

        # Particles, rings, fog, bats.
        for p in self.parts[:]:
            p[6] -= dt
            if p[6] <= 0:
                self.parts.remove(p)
                continue
            if p[2] > 0:
                p[5] -= 520 * self.unit * dt
                p[0] += p[3] * dt
                p[1] += p[4] * dt
                p[2] += p[5] * dt
                if p[2] <= 0:
                    p[2], p[7] = 0.0, "."
        for rg in self.rings[:]:
            rg[2] += dt * 380 * self.unit
            if rg[2] >= rg[3]:
                self.rings.remove(rg)
        for f in self.fog:
            f[0] += f[2] * dt
            f[4] += dt * 0.7
            if f[0] > self.w + 10:
                f[0], f[1] = -10.0, random.uniform(self.hz + 2, self.h)
        for b in self.bats:
            b[0] += b[2] * dt
            b[3] += dt * 13
            if b[0] > self.w + 5 or b[0] < -5:
                b[2], b[1] = -b[2], self.h * random.uniform(0.06, 0.28)
        for m in self.mounds[:]:
            m[3] -= dt
            if m[3] <= 0:
                self.mounds.remove(m)

        self.rage = self.phase in ("WINDUP", "LUNGE", "BITE")
        self.build_pose()

    # ---- skeleton ----
    def build_pose(self):
        s = self.s
        a = self.angle + self.twist
        sink = self.sink * s
        f = (math.cos(a), math.sin(a), 0.0)
        r = (-math.sin(a), math.cos(a), 0.0)
        fl, fr = self.feet
        spread = math.hypot(fl["x"] - fr["x"], fl["d"] - fr["d"]) / s
        hip_h = (97 - min(13.0, max(0.0, spread - 22) * 0.16) - self.crouch * 26 + math.sin(self.t * 2.1) * 1.1) * s - sink
        P = (self.x + r[0] * self.sway * s, self.d + r[1] * self.sway * s, hip_h)

        cl, sl, cr, sr = math.cos(self.lean), math.sin(self.lean), math.cos(self.roll), math.sin(self.roll)
        up0 = (f[0] * sl, f[1] * sl, cl)
        fT = (f[0] * cl, f[1] * cl, -sl)
        rT = (r[0] * cr + up0[0] * sr, r[1] * cr + up0[1] * sr, up0[2] * sr)
        uT = (up0[0] * cr - r[0] * sr, up0[1] * cr - r[1] * sr, up0[2] * cr)

        def at(o, R, F, V, lx, lf, lh):
            return (o[0] + (R[0] * lx + F[0] * lf + V[0] * lh) * s, o[1] + (R[1] * lx + F[1] * lf + V[1] * lh) * s,
                    o[2] + (R[2] * lx + F[2] * lf + V[2] * lh) * s)

        J = dict(s=s, f=f, r=r, P=P, rT=rT, fT=fT, uT=uT)
        J["chest"] = at(P, rT, fT, uT, 0, 0, 37)
        J["neck"] = at(P, rT, fT, uT, 0, 1, 68)
        J["shL"] = at(P, rT, fT, uT, -22, 0, 57)
        J["shR"] = at(P, rT, fT, uT, 22, 0, 62)
        J["hipL"] = at(P, rT, fT, uT, -10, 0, -4)
        J["hipR"] = at(P, rT, fT, uT, 10, 0, -4)

        ya = a + self.head_yaw
        p = 0.04 - self.lean * 0.18 + self.head_pitch - self.kick * 0.55
        cp, sp, ch, sh = math.cos(p), math.sin(p), math.cos(self.head_roll), math.sin(self.head_roll)
        fH = (math.cos(ya) * cp, math.sin(ya) * cp, sp)
        r0 = (-math.sin(ya), math.cos(ya), 0.0)
        u0 = (-sp * math.cos(ya), -sp * math.sin(ya), cp)
        rH = (r0[0] * ch + u0[0] * sh, r0[1] * ch + u0[1] * sh, u0[2] * sh)
        uH = (u0[0] * ch - r0[0] * sh, u0[1] * ch - r0[1] * sh, u0[2] * ch)
        J["fH"], J["rH"], J["uH"] = fH, rH, uH
        J["head"] = at(J["neck"], rH, fH, uH, 0, 4, 17)
        J["mouth"] = at(J["head"], rH, fH, uH, 0, 15, -7)

        for i, (hip, ft, side) in enumerate(((J["hipL"], fl, -1), (J["hipR"], fr, 1))):
            ankle = (ft["x"], ft["d"], ft["lift"] * 12 * s + 5 * s - sink)
            bend = (f[0] + r[0] * side * 0.25, f[1] + r[1] * side * 0.25, 0.15)
            knee, end = ik(hip, ankle, 48 * s, 47 * s, bend)
            toe = (end[0] + math.cos(ft["ang"]) * 14 * s, end[1] + math.sin(ft["ang"]) * 14 * s, end[2] - 3 * s + ft["lift"] * 3 * s)
            tag = "R" if i else "L"
            J["knee" + tag], J["ank" + tag], J["toe" + tag] = knee, end, toe

        body0 = (self.x, self.d, -sink)
        for i, (sh_, hl, side) in enumerate(((J["shL"], self.hl, -1), (J["shR"], self.hr, 1))):
            tgt = at(body0, r, f, (0, 0, 1), hl[0], hl[1], hl[2])
            bend = (r[0] * side * 0.55 - f[0] * 0.3, r[1] * side * 0.55 - f[1] * 0.3, -0.8)
            elbow, wrist = ik(sh_, tgt, 34 * s, 32 * s, bend)
            tag = "R" if i else "L"
            J["elb" + tag], J["wr" + tag] = elbow, wrist
        self.J = J

    # ---- surface painters: return (colour, glyph or None) or None to leave a hole ----
    def paint_head(self, ux, uf, uh, k, tier):
        ex, ey = abs(ux) - 0.38, uh - 0.16
        if uf > 0.5 and ex * ex + ey * ey < 0.052:
            return (4, ".")
        m_low = -0.44 - 0.36 * self.jaw
        if uf > 0.42 and abs(ux) < 0.46:
            if m_low < uh < -0.22:
                if uh > -0.30:
                    return (0, "v")
                if uh < m_low + 0.08:
                    return (7, "^")
                return (6, ".")
            if m_low - 0.30 < uh <= m_low and abs(ux) < 0.34:
                return (5 if k < 0.6 else 6, None)
        if -0.72 < ux < -0.22 and uh > 0.50 and -0.2 < uf < 0.62:
            return (7, None)
        if uh > 0.56 or (uf < -0.25 and uh > -0.25):
            return (11, "'" if k < 0.3 else None)
        return (SKIN[tier], None)

    def paint_torso(self, ux, uf, uh, k, tier):
        if uh > 0.86:
            return (SKIN[tier], None)
        if 0.02 < ux < 0.80 and -0.52 < uh < 0.14 and uf > 0.10:
            if math.sin(uh * 30 + ux * 3) > 0.05:
                return (7, "=")
            return (6, ".")
        if ux < -0.48 and uh > 0.42:
            return (5 if k < 0.5 else 6, None)
        if uf > 0.2 and -0.05 < uh < 0.86 and abs(ux + 0.20) < 0.10 + 0.14 * (0.86 - uh) and k < 0.78:
            return (6, None)
        if uf < -0.45 and abs(ux) < 0.32 and -0.25 < uh < 0.45:
            return (7, "#") if abs(ux) < 0.09 else (SKIN[min(3, tier + 1)], None)
        if uh < -0.70 + 0.13 * math.sin(math.atan2(ux, uf) * 7):
            return (SKIN[min(3, tier + 1)], None)
        return (SHIRT[tier], None)

    def paint_pelvis(self, ux, uf, uh, k, tier):
        return (11, "=") if uh > 0.62 else (PANTS[tier], None)

    # ---- render ----
    def render(self):
        rows, cols = self.rows, self.cols
        g_ch = [row[:] for row in self.base_ch]
        g_ci = [row[:] for row in self.base_ci]
        g_z = [[-1e9] * cols for _ in range(rows)]
        ox = random.choice((-1, 0, 1)) if self.shake > 0.5 else 0

        def flat(x, sy, ch, ci, z=-1e8):
            c, r = int(round(x)) + ox, int(round(sy * 0.5))
            if 0 <= c < cols and 0 <= r < rows and z >= g_z[r][c]:
                g_z[r][c], g_ch[r][c], g_ci[r][c] = z, ch, ci

        def put(x, d, h, ch, ci, bias=0.0):
            if h < 0:
                return                                   # still under the earth
            c, r = int(round(x)) + ox, int(round((d * TILT - h) * 0.5))
            z = d + h * TILT + bias
            if 0 <= c < cols and 0 <= r < rows and z >= g_z[r][c]:
                g_z[r][c], g_ch[r][c], g_ci[r][c] = z, ch, ci

        t = self.t
        for f in self.fog:
            y = f[1] + math.sin(f[4]) * 1.2
            for k in range(f[3]):
                flat(f[0] + k, y, "~" if k % 3 == 0 else ("-" if k % 3 == 1 else "="), 13)
        for b in self.bats:
            y = b[1] + math.sin(b[3] * 0.21) * 3
            wing = "^" if math.sin(b[3]) > 0 else "v"
            flat(b[0] - 1, y, wing, 14)
            flat(b[0], y, "o", 14)
            flat(b[0] + 1, y, wing, 14)
        for m in self.mounds:
            rng = random.Random(m[4])
            for _ in range(int(46 * min(1.0, m[3] / 5))):
                a, rr = rng.uniform(0, TAU), (8 + rng.random() ** 0.7 * 34) * m[2]
                flat(m[0] + math.cos(a) * rr, (m[1] + math.sin(a) * rr) * TILT, rng.choice("o:.,"), rng.choice((10, 11)))
        for rg in self.rings:
            pts = max(14, int(TAU * rg[2] * 0.8))
            fade = rg[2] / rg[3]
            for k in range(pts):
                a = k / pts * TAU
                flat(rg[0] + math.cos(a) * rg[2], rg[1] * TILT + math.sin(a) * rg[2] * TILT, "+" if fade < 0.5 else "·",
                     rg[4] if fade < 0.5 else (6 if rg[4] == 5 else 11))

        J, s = self.J, self.s
        r = J["r"]
        dens = s * s * 7.0

        def count(n):
            return int(clamp(n * dens, 10, 700))

        def capsule(A, B, r0, r1, n, seed, fn):
            ax, ay, az = B[0] - A[0], B[1] - A[1], B[2] - A[2]
            ln = math.sqrt(ax * ax + ay * ay + az * az) or 1.0
            ux, uy, uz = ax / ln, ay / ln, az / ln
            n1x, n1y, n1z = uy * r[2] - uz * r[1], uz * r[0] - ux * r[2], ux * r[1] - uy * r[0]
            nl = math.sqrt(n1x * n1x + n1y * n1y + n1z * n1z)
            if nl < 0.15:
                n1x, n1y, n1z = uy, -ux, 0.0
                nl = math.hypot(n1x, n1y) or 1.0
            n1x, n1y, n1z = n1x / nl, n1y / nl, n1z / nl
            n2x, n2y, n2z = uy * n1z - uz * n1y, uz * n1x - ux * n1z, ux * n1y - uy * n1x
            smp = samples(seed, False)
            for i in range(count(n)):
                tt, c, sn, ph, k = smp[i]
                nx, ny, nz = n1x * c + n2x * sn, n1y * c + n2y * sn, n1z * c + n2z * sn
                if ny * CAM_D + nz * CAM_H < -0.18:
                    continue
                lit = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
                tier = 0 if lit > 0.5 else (1 if lit > 0.05 else (2 if lit > -0.4 else 3))
                if tier > 1 and nx * RIM[0] + ny * RIM[1] + nz * RIM[2] > 0.80:
                    tier = 1
                res = fn(tt, ph, k, tier)
                rad = r0 + (r1 - r0) * tt
                put(A[0] + ax * tt + nx * rad, A[1] + ay * tt + ny * rad, A[2] + az * tt + nz * rad,
                    res[1] or RAMP[tier][i & 3], res[0])

        def blob(C, R, F, V, rx, rf, rh, n, seed, fn):
            smp = samples(seed, True)
            for i in range(count(n)):
                ux, uf, uh, k = smp[i]
                a, b, c = ux / rx, uf / rf, uh / rh
                il = 1.0 / math.sqrt(a * a + b * b + c * c)
                a, b, c = a * il, b * il, c * il
                nx = R[0] * a + F[0] * b + V[0] * c
                ny = R[1] * a + F[1] * b + V[1] * c
                nz = R[2] * a + F[2] * b + V[2] * c
                if ny * CAM_D + nz * CAM_H < -0.18:
                    continue
                lit = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
                tier = 0 if lit > 0.5 else (1 if lit > 0.05 else (2 if lit > -0.4 else 3))
                if tier > 1 and nx * RIM[0] + ny * RIM[1] + nz * RIM[2] > 0.80:
                    tier = 1
                res = fn(ux, uf, uh, k, tier)
                px, pf, pu = ux * rx, uf * rf, uh * rh
                put(C[0] + R[0] * px + F[0] * pf + V[0] * pu, C[1] + R[1] * px + F[1] * pf + V[1] * pu,
                    C[2] + R[2] * px + F[2] * pf + V[2] * pu, res[1] or RAMP[tier][i & 3], res[0])

        skin = lambda tt, ph, k, tier: (SKIN[tier], None)
        pants = lambda tt, ph, k, tier: (PANTS[tier], None)
        shoe = lambda tt, ph, k, tier: (11, None)
        shin_l = lambda tt, ph, k, tier: (PANTS[tier], None) if tt < 0.3 else ((7, "|") if 0.45 < tt < 0.86 and math.cos(ph - 2.2) > 0.45 else (SKIN[tier], None))
        shin_r = lambda tt, ph, k, tier: (PANTS[tier], None) if tt < 0.78 else (SKIN[tier], None)
        upper_r = lambda tt, ph, k, tier: (SHIRT[tier], None) if tt < 0.66 else (SKIN[tier], None)
        upper_l = lambda tt, ph, k, tier: (SHIRT[tier], None) if tt < 0.24 else ((6, None) if 0.45 < tt < 0.72 and math.cos(ph) > 0.5 else (SKIN[tier], None))
        fore_r = lambda tt, ph, k, tier: (6, None) if tt > 0.66 and k < 0.5 else (SKIN[tier], None)
        fore_l = lambda tt, ph, k, tier: (7, "|") if 0.28 < tt < 0.78 and math.cos(ph - 1) > 0.35 else (SKIN[tier], None)

        uT = J["uT"]
        blob(J["chest"], J["rT"], J["fT"], uT, 22 * s, 13.5 * s, 36 * s, 1500, 1100, self.paint_torso)
        blob((J["P"][0] - uT[0] * 2 * s, J["P"][1] - uT[1] * 2 * s, J["P"][2] - uT[2] * 2 * s), J["rT"], J["fT"], uT,
             18 * s, 12.5 * s, 15 * s, 430, 1200, self.paint_pelvis)
        capsule(J["neck"], J["head"], 6 * s, 5.4 * s, 90, 1300, skin)
        blob(J["head"], J["rH"], J["fH"], J["uH"], 14 * s, 15.5 * s, 17.5 * s, 1050, 1400, self.paint_head)
        capsule(J["hipL"], J["kneeL"], 10 * s, 7.6 * s, 300, 2100, pants)
        capsule(J["kneeL"], J["ankL"], 7.2 * s, 4.4 * s, 240, 2200, shin_l)
        capsule(J["ankL"], J["toeL"], 4.8 * s, 3.6 * s, 90, 2300, skin)
        capsule(J["hipR"], J["kneeR"], 10 * s, 7.6 * s, 300, 2400, pants)
        capsule(J["kneeR"], J["ankR"], 7.2 * s, 4.6 * s, 240, 2500, shin_r)
        capsule(J["ankR"], J["toeR"], 5.4 * s, 4.4 * s, 100, 2600, shoe)
        capsule(J["shL"], J["elbL"], 7 * s, 5.4 * s, 200, 3100, upper_l)
        capsule(J["elbL"], J["wrL"], 5.4 * s, 3.5 * s, 190, 3200, fore_l)
        capsule(J["shR"], J["elbR"], 7.4 * s, 5.6 * s, 200, 3300, upper_r)
        capsule(J["elbR"], J["wrR"], 5.6 * s, 3.7 * s, 190, 3400, fore_r)

        for wr, el, ci in ((J["wrL"], J["elbL"], 1), (J["wrR"], J["elbR"], 5)):    # clawed hands
            dx, dy, dz = wr[0] - el[0], wr[1] - el[1], wr[2] - el[2]
            ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
            for q in (4, 9, 14):
                put(wr[0] + dx / ln * q * s, wr[1] + dy / ln * q * s, wr[2] + dz / ln * q * s, "m" if q == 9 else "'", ci if q < 14 else 7, 2 * s)

        eye_ci = 5 if self.rage else 12                       # glowing eyes, hidden when the head turns away
        for side in (-1, 1):
            e = [J["head"][i] + (J["rH"][i] * 0.40 * 14 * side + J["fH"][i] * 0.92 * 15.5 + J["uH"][i] * 0.16 * 17.5) * s
                 for i in range(3)]
            put(e[0], e[1], e[2], "@" if self.rage else "o", eye_ci, 1.5 * s)

        for p in self.parts:
            flat(p[0], p[1] * TILT - p[2], p[7], 6 if (p[6] < 0.4 and p[8] == 5) else p[8], 1e8)

        out = ["\x1b[H"]
        for rr in range(rows):
            last, line = -1, []
            row_ch, row_ci = g_ch[rr], g_ci[rr]
            for c in range(cols):
                ci = row_ci[c]
                if ci != last:
                    line.append(RESET if ci == -1 else COLORS[ci])
                    last = ci
                line.append(row_ch[c])
            if last != -1:
                line.append(RESET)
            out.append("".join(line))

        label = {"RISE": "CLAWING OUT", "SINK": "BURROWING", "WINDUP": "GROANING", "LUNGE": "LUNGING!",
                 "BITE": "FEEDING!", "STAGGER": "STAGGERING"}.get(self.phase, "SHAMBLING" if self.speed > 6 * s else "STARING")
        hud = (f"{COLORS[12]}ASCII ZOMBIE{RESET} {COLORS[17]}state:{RESET}{COLORS[5]}{label:<11}{RESET} "
               f"{COLORS[17]}hunger:{RESET}{COLORS[1]}{int(self.hunger * 100):>3}%{RESET} {COLORS[17]}pulse:{RESET}{COLORS[1]}0{RESET}  "
               f"{COLORS[17]}[Space] Bite  [R] Rise  [A] Auto:{'ON ' if self.auto else 'OFF'} [Q] Quit{RESET}")
        out.append("\x1b[2K" + hud)
        return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="ASCII zombie terminal screensaver")
    ap.add_argument("--fps", type=int, default=30, help="target frame rate (default 30)")
    ap.add_argument("--mode", choices=["hunt", "wander"], default="hunt", help="hunt lunges on its own (default)")
    args = ap.parse_args()
    fps = max(5, min(60, args.fps))

    saved = term_enter()
    size = shutil.get_terminal_size((100, 34))
    yard = Graveyard(size.columns, size.lines)
    yard.auto = args.mode == "hunt"
    sys.stdout.write("\x1b[?25l\x1b[2J\x1b[H")
    sys.stdout.flush()
    prev = time.perf_counter()
    try:
        while True:
            now = time.perf_counter()
            dt = min(0.05, max(0.001, now - prev))
            prev = now
            sz = shutil.get_terminal_size((100, 34))
            if sz.columns != size.columns or sz.lines != size.lines:
                size = sz
                kx, ky = max(40, sz.columns) / yard.w, (max(14, sz.lines - 1) * 2.0) / yard.h
                yard.layout(sz.columns, sz.lines)
                yard.x, yard.d, yard.tx, yard.td = yard.x * kx, yard.d * ky, yard.tx * kx, yard.td * ky
                yard.mounds.clear()
                yard.s = yard.scale_at(yard.d)
                yard.plant_feet()
                sys.stdout.write("\x1b[2J")
            key = read_key()
            if key:
                k = key.lower()
                if k in ("q", "\x03"):
                    break
                if k in (" ", "j"):
                    yard.provoke()
                elif k == "r":
                    yard.rise_again()
                elif k == "a":
                    yard.auto = not yard.auto
            yard.update(dt)
            sys.stdout.write(yard.render())
            sys.stdout.flush()
            spare = 1.0 / fps - (time.perf_counter() - now)
            if spare > 0:
                time.sleep(spare)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\x1b[2J\x1b[H")
        sys.stdout.flush()
        term_leave(saved)


if __name__ == "__main__":
    main()
