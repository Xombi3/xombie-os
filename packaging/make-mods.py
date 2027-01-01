#!/usr/bin/env python3
"""Build the mod gallery that Settings > Mods > Mod gallery reads.

    python3 packaging/make-mods.py <out-dir>        (out-dir = the "mods" folder on gh-pages)

Packs every folder in mods/ into a zip, draws its picture, writes index.json and signs it with the
Xombie key in $GNUPGHOME (the same key as the update repository). Before adding someone's mod to
mods/: read every file in it. A mod's tiles run as the user, and signing it vouches for it.
"""
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import types
import zipfile

import cairo
import gi
gi.require_version("Gtk", "3.0")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True


def load(name):
    ld = importlib.machinery.SourceFileLoader(name.replace("-", "_"), f"{ROOT}/overlay/usr/bin/{name}")
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
    ld.exec_module(m)
    return m


modtool, hub = load("xombie-mod"), load("xombie-hub")
W, H = 400, 190
# the boot screen's own colors (boot_glyph in src/compositor.c)
GLYPH = {"r": (235, 50, 50), "g": (158, 255, 89), "d": (120, 130, 130), "k": (38, 120, 104), "t": (52, 104, 104),
         "f": (104, 136, 142), "s": (186, 200, 204), "z": (172, 214, 150), "n": (150, 108, 66),
         "o": (255, 150, 40), "y": (255, 226, 130), "p": (178, 120, 245), "v": (92, 62, 150), "b": (143, 205, 255),
         "i": (58, 88, 150), "e": (56, 170, 80), "c": (128, 72, 40), "m": (255, 115, 190)}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def rounded(cr, x, y, w, h, r):
    cr.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        cr.arc(cx, cy, r, a * 3.14159 / 180, (a + 90) * 3.14159 / 180)
    cr.close_path()


def text(cr, s, x, y, size, color, face="Inter", bold=False, center=False):
    cr.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    if center:
        x -= cr.text_extents(s).x_advance / 2
    cr.move_to(x, y)
    cr.set_source_rgb(*color)
    cr.show_text(s)


def draw_hub(cr, x, y, w, h, m):
    """A small Hub wearing the mod's colors, moving strip and tiles."""
    th = m["theme"] or dict(hub.BACKGROUND, accent=hub.ACCENTS["teal"])
    cr.save()
    rounded(cr, x, y, w, h, 10)
    cr.clip()
    cr.translate(x, y)
    g = cairo.RadialGradient(w / 2, 0, 0, w / 2, 0, h * 1.25)
    for at, k in ((0, "top"), (0.7, "middle"), (1, "bottom")):
        g.add_color_stop_rgb(at, *rgb(th[k]))
    cr.set_source(g)
    cr.paint()
    accent = rgb(th["accent"])
    text(cr, "XOMBIE", 9, 23, 19, accent, "Creepster")
    top = 32
    if th.get("decor"):
        d = types.SimpleNamespace(**{k: getattr(hub.Decor, k) for k in ("HEIGHT", "BULBS", "SWAGS", "glow", "bat")})
        d.wire_y = lambda a, b: hub.Decor.wire_y(d, a, b)
        cr.save()
        cr.translate(0, 28)
        cr.rectangle(0, 0, w, 34)
        cr.clip()
        getattr(hub.Decor, "draw_" + th["decor"])(d, cr, w, 23)
        cr.restore()
        top = 68
    names = [(t["name"], t["icon"]) for t in m["tiles"]] + [(n, "") for n in ("Store", "Files", "Zombie", "Settings")]
    cols, gap = 2, 7
    tw, th_ = (w - 18 - gap) / cols, 34
    for i, (n, icon) in enumerate(names[:2 * int((h - top) // (th_ + gap))]):
        tx, ty = 9 + (i % cols) * (tw + gap), top + (i // cols) * (th_ + gap)
        rounded(cr, tx, ty, tw, th_, 8)
        cr.set_source_rgba(*(accent + (0.34,) if i == 0 else (1, 1, 1, 0.07)))
        cr.fill_preserve()
        cr.set_line_width(1.5)
        cr.set_source_rgba(*accent, 1 if i == 0 else 0.25)
        cr.stroke()
        off = 0
        if icon:
            im = cairo.ImageSurface.create_from_png(os.path.join(m["path"], icon))
            cr.save()
            cr.translate(tx + 5, ty + 5)
            cr.scale(24 / im.get_width(), 24 / im.get_height())
            cr.set_source_surface(im)
            cr.paint()
            cr.restore()
            off = 13
        text(cr, n, tx + tw / 2 + off, ty + 21, 10 if len(n) > 9 else 12, (0.95, 1, 0.98), bold=True, center=True)
    cr.restore()


def draw_boot(cr, x, y, size, m):
    big = cairo.ImageSurface(cairo.FORMAT_RGB24, 720, 720)
    c = cairo.Context(big)
    c.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(19)
    art, col = (open(os.path.join(m["path"], "boot", f)).read().split("\n") for f in ("art.txt", "art.col"))
    sky = [os.path.join(m["path"], "boot", f) for f in ("sky.txt", "sky.col")]
    if all(os.path.exists(f) for f in sky):              # the busiest moment of the moving layer goes on top
        st, sc = (open(f).read().split("\n")[1:] for f in sky)
        n = max(range(len(st) // 36), key=lambda i: sum(len(x.replace(" ", "")) for x in st[i * 36:i * 36 + 36]))
        art, col = ([list(x.ljust(60)) for x in (g + [""] * 36)[:36]] for g in (art, col))
        for r in range(36):
            for q, ch in enumerate(st[n * 36 + r]):
                if ch != " ":
                    art[r][q], col[r][q] = (" ", " ") if sc[n * 36 + r][q] == "x" else (ch, sc[n * 36 + r][q])
    for r, line in enumerate(art[:36]):
        for q, ch in enumerate(line[:60]):
            k = col[r][q] if r < len(col) and q < len(col[r]) else " "
            if ch != " " and k != " ":
                c.set_source_rgb(*(v / 255 for v in GLYPH.get(k, (235, 235, 235))))
                c.move_to(q * 12, r * 20 + 16)
                c.show_text(ch)
    cr.save()
    rounded(cr, x, y, size, size, 10)
    cr.clip()
    cr.translate(x, y)
    cr.scale(size / 720, size / 720)
    cr.set_source_surface(big)
    cr.get_source().set_filter(cairo.FILTER_BEST)
    cr.paint()
    cr.restore()


def picture(m, path):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(s)
    if m["boot"]:
        draw_hub(cr, 0, 0, W - H - 10, H, m)
        draw_boot(cr, W - H, 0, H, m)
    else:
        draw_hub(cr, 70, 0, W - 140, H, m)
    s.write_to_png(path)


def pack(folder, path):
    """Same files in, same zip out (fixed dates and order), so an unchanged mod keeps its checksum."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for d, dirs, files in os.walk(folder):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for f in sorted(files):
                full = os.path.join(d, f)
                if os.path.islink(full):
                    sys.exit(f"{full}: links aren't allowed in a mod")
                i = zipfile.ZipInfo(os.path.relpath(full, folder), (2026, 1, 1, 0, 0, 0))
                i.external_attr = 0o644 << 16
                i.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(i, open(full, "rb").read())


def main(out):
    os.makedirs(out, exist_ok=True)
    mods, keep = [], {"index.json", "index.json.sig"}
    for name in sorted(os.listdir(f"{ROOT}/mods")):
        folder = f"{ROOT}/mods/{name}"
        if not os.path.isfile(f"{folder}/mod.json"):
            continue
        m, probs = modtool.check(json.load(open(f"{folder}/mod.json")), folder)
        if probs or m["id"] != name or not m["version"]:
            sys.exit(f"{name}: {probs or 'the id must match the folder and it needs a version'}")
        m["path"] = folder
        zname, pname = f"{name}-{m['version']}.zip", f"{name}-{m['version']}.png"
        pack(folder, f"{out}/{zname}")
        picture(m, f"{out}/{pname}")
        data, png = open(f"{out}/{zname}", "rb").read(), open(f"{out}/{pname}", "rb").read()
        keep |= {zname, pname}
        mods.append({"id": name, "name": m["name"], "author": m["author"], "version": m["version"],
                     "description": m["description"], "tiles": [t["name"] for t in m["tiles"]],
                     "theme": bool(m["theme"]), "boot": m["boot"], "file": zname, "size": len(data),
                     "sha256": hashlib.sha256(data).hexdigest(), "preview": pname,
                     "preview_sha256": hashlib.sha256(png).hexdigest()})
    for f in os.listdir(out):
        if f not in keep:
            os.remove(f"{out}/{f}")
    mods.sort(key=lambda m: m["name"].lower())
    with open(f"{out}/index.json", "w") as f:
        json.dump({"format": 1, "mods": mods}, f, indent=1)
    subprocess.check_call(["gpg", "--batch", "--yes", "--detach-sign", "-o", f"{out}/index.json.sig", f"{out}/index.json"])
    print(f"gallery: {len(mods)} mods, signed: " + ", ".join(f"{m['name']} {m['version']}" for m in mods))


if __name__ == "__main__":
    main(sys.argv[1])
