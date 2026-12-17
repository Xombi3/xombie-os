"""Glowing green Xombie cursor theme (Xcursor), sizes 24/32/48/64."""
import math, os, subprocess, sys
import cairocffi as cairo
OUT = sys.argv[1]
GREEN = (0.45, 1.0, 0.25)
SIZES = [24, 32, 48, 64]

def glow_path(c, path_fn, s):
    for lw, a in [(7 * s, 0.10), (4.5 * s, 0.18), (2.5 * s, 0.35)]:
        c.new_path(); path_fn(c, s); c.set_source_rgba(*GREEN, a); c.set_line_width(lw)
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.new_path(); path_fn(c, s)
    g = cairo.LinearGradient(0, 0, 0, 22 * s); g.add_color_stop_rgb(0, 0.75, 1.0, 0.55); g.add_color_stop_rgb(1, 0.25, 0.75, 0.1)
    c.set_source(g); c.fill_preserve()
    c.set_source_rgb(0.02, 0.15, 0.02); c.set_line_width(1.0 * s); c.stroke()

def arrow(c, s):
    o = 4 * s
    pts = [(0, 0), (0, 17), (4, 13.2), (7, 19.5), (9.6, 18.3), (6.7, 12.2), (12, 12)]
    c.move_to(o + pts[0][0] * s, o + pts[0][1] * s)
    for x, y in pts[1:]: c.line_to(o + x * s, o + y * s)
    c.close_path()

def hand(c, s):
    o = 4 * s
    c.move_to(o + 5 * s, o + 1 * s)
    c.arc(o + 6.5 * s, o + 2 * s, 1.5 * s, math.pi, 0)        # index finger tip
    c.line_to(o + 8 * s, o + 8 * s)
    for fx in (10.5, 13, 15.5):
        c.arc(o + fx * s, o + 8.5 * s, 1.25 * s, math.pi, 0)
    c.line_to(o + 16.75 * s, o + 15 * s)
    c.curve_to(o + 16.75 * s, o + 19 * s, o + 14 * s, o + 21 * s, o + 11 * s, o + 21 * s)
    c.curve_to(o + 7 * s, o + 21 * s, o + 5 * s, o + 18 * s, o + 2 * s, o + 13 * s)
    c.curve_to(o + 1 * s, o + 11 * s, o + 3.5 * s, o + 10.5 * s, o + 5 * s, o + 12.5 * s)
    c.close_path()

def ibeam(c, s):
    o = 4 * s; x = o + 6 * s
    c.rectangle(x - 4 * s, o, 8 * s, 2 * s); c.rectangle(x - 1 * s, o, 2 * s, 20 * s); c.rectangle(x - 4 * s, o + 18 * s, 8 * s, 2 * s)

def skull(c, s):
    o = 4 * s; cx, cy = o + 10 * s, o + 9 * s
    c.arc(cx, cy, 8 * s, math.pi * 0.85, math.pi * 0.15)
    c.line_to(cx + 5 * s, cy + 10 * s); c.line_to(cx - 5 * s, cy + 10 * s); c.close_path()
    c.new_sub_path(); c.arc_negative(cx - 3.3 * s, cy, 2.3 * s, 0, -2 * math.pi)
    c.new_sub_path(); c.arc_negative(cx + 3.3 * s, cy, 2.3 * s, 0, -2 * math.pi)

def crosshair(c, s):
    o = 4 * s; cx = cy = o + 10 * s
    c.rectangle(cx - 1 * s, o, 2 * s, 20 * s); c.rectangle(o, cy - 1 * s, 20 * s, 2 * s)

SHAPES = {  # name: (fn, hotspot in 24px design units)
    "left_ptr": (arrow, (4, 4)), "hand2": (hand, (10.5, 5)), "xterm": (ibeam, (10, 14)),
    "watch": (skull, (14, 13)), "crosshair": (crosshair, (14, 14)),
}
ALIASES = {
    "left_ptr": ["default", "arrow", "top_left_arrow", "left_arrow", "right_ptr", "context-menu", "help",
                 "question_arrow", "move", "fleur", "all-scroll", "grab", "dnd-none", "size_all",
                 "sb_h_double_arrow", "sb_v_double_arrow", "col-resize", "row-resize", "ew-resize", "ns-resize",
                 "nwse-resize", "nesw-resize", "e-resize", "w-resize", "n-resize", "s-resize", "ne-resize",
                 "nw-resize", "se-resize", "sw-resize", "top_side", "bottom_side", "left_side", "right_side",
                 "top_left_corner", "top_right_corner", "bottom_left_corner", "bottom_right_corner", "not-allowed",
                 "no-drop", "copy", "alias", "progress", "left_ptr_watch"],
    "hand2": ["pointer", "hand", "hand1", "pointing_hand", "grabbing", "closedhand", "openhand",
              "e29285e634086352946a0e7090d73106", "9d800788f1b08800ae810202380a0822"],
    "xterm": ["text", "ibeam", "vertical-text"],
    "watch": ["wait"],
    "crosshair": ["cross", "cell", "tcross", "plus"],
}
cdir = os.path.join(OUT, "Xombie", "cursors"); os.makedirs(cdir, exist_ok=True)
tmp = "/tmp/xcur"; os.makedirs(tmp, exist_ok=True)
for name, (fn, (hx, hy)) in SHAPES.items():
    cfg = []
    for size in SIZES:
        s = size / 24 * 0.92
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(size * 1.25), int(size * 1.25))
        glow_path(cairo.Context(surf), fn, s)
        p = f"{tmp}/{name}_{size}.png"; surf.write_to_png(p)
        cfg.append(f"{size} {round(hx * s)} {round(hy * s)} {p}")
    open(f"{tmp}/{name}.cfg", "w").write("\n".join(cfg) + "\n")
    subprocess.run(["xcursorgen", f"{tmp}/{name}.cfg", os.path.join(cdir, name)], check=True)
    for a in ALIASES.get(name, []):
        os.symlink(name, os.path.join(cdir, a))
open(os.path.join(OUT, "Xombie", "index.theme"), "w").write("[Icon Theme]\nName=Xombie\nComment=Glowing green undead cursors\nInherits=Adwaita\n")
