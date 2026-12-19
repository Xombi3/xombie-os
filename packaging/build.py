#!/usr/bin/env python3
"""Build the Xombie OS Debian packages from overlay/ (the files exactly as installed on the device).

    python3 packaging/build.py [--out dist]

Packages
  xombie-base    system plumbing: services, key bridge, boot animation, app fixes, settings files (arm64)
  xombie-hub     the Hub, app runner, Rise, Settings, icons, themes (all)
  xombie-extras  Zombie pet, Ghost Analyzer (all)
  xombie         metapackage that pulls in all of the above: "the Xombie OS version" (all)
"""
import argparse, hashlib, os, shutil, stat, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OVERLAY = os.path.join(ROOT, "overlay")
SCRIPTS = os.path.join(ROOT, "packaging", "scripts")
VERSION = open(os.path.join(ROOT, "packaging", "VERSION")).read().strip()
MAINT = "Xombi3 <Xombi3@users.noreply.github.com>"
HOME = "https://xombie-os.pages.dev/"

EXTRAS = ("/usr/bin/xombie-zombie", "/usr/bin/xombie-ghost", "/usr/share/xombie/apps/",
          "/usr/share/xombie/zombie/")
HUB = ("/usr/bin/", "/usr/share/xombie/", "/usr/share/applications/", "/usr/share/APPLaunch/",
       "/usr/share/wayland-sessions/", "/usr/share/themes/", "/usr/share/icons/")
BASE_KEEP = ("/usr/bin/xombie-fetch", "/usr/share/xombie/boot/")       # system-level, even though in HUB paths

PACKAGES = {
    "xombie-base": dict(arch="arm64", depends="python3, python3-gi, gir1.2-gtk-3.0, labwc, swaybg, lxterminal, "
                        "sudo, network-manager, lightdm, iw, rfkill, curl, ca-certificates",
                        desc="Xombie OS system layer",
                        long="Services, keyboard bridge, boot animation, Cardputer app fixes, update and repair "
                             "helpers, and the Xombie identity (os-release, login banner)."),
    "xombie-hub": dict(arch="all", depends=f"xombie-base (= {VERSION}), python3-gi-cairo, grim, wtype, python3-usb, gir1.2-gtklayershell-0.1, gammastep",
                       desc="Xombie OS Hub, Settings and Rise",
                       long="The full-screen home screen, Settings, the Cardputer app runner and the Rise "
                            "over-the-air updater, with icons and themes."),
    "xombie-extras": dict(arch="all", depends=f"xombie-hub (= {VERSION})",
                          desc="Xombie OS extras: Zombie pet and Ghost Analyzer",
                          long="The ASCII graveyard Zombie and the Wi-Fi field Ghost Analyzer."),
    "xombie": dict(arch="all", depends=f"xombie-base (= {VERSION}), xombie-hub (= {VERSION}), "
                   f"xombie-extras (= {VERSION})",
                   desc="Xombie OS: the operating system that refuses to die",
                   long="Metapackage for the complete Xombie OS on the HackberryPi Zero. Upgrading this "
                        "package upgrades Xombie OS."),
}


def owner(path):
    if path.startswith(BASE_KEEP):
        return "xombie-base"
    if path.startswith(EXTRAS):
        return "xombie-extras"
    if path.startswith(HUB):
        return "xombie-hub"
    return "xombie-base"


def collect():
    files = {p: [] for p in PACKAGES}
    for dirpath, dirnames, filenames in os.walk(OVERLAY):
        names = filenames + [d for d in dirnames if os.path.islink(os.path.join(dirpath, d))]
        for n in names:
            local = os.path.join(dirpath, n)
            rel = "/" + os.path.relpath(local, OVERLAY)
            if "__pycache__" in rel:
                continue
            files[owner(rel)].append(rel)
    return files


def build(pkg, paths, out):
    meta = PACKAGES[pkg]
    tmp = tempfile.mkdtemp(prefix=f"{pkg}-")
    size = 0
    for rel in sorted(paths):
        src, dst = os.path.join(OVERLAY, rel.lstrip("/")), os.path.join(tmp, rel.lstrip("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.islink(src):
            os.symlink(os.readlink(src), dst)
        else:
            shutil.copy2(src, dst)
            size += os.path.getsize(src)
    for d, _dirs, _f in os.walk(tmp):
        os.chmod(d, 0o755)
    deb = os.path.join(tmp, "DEBIAN")
    os.makedirs(deb, exist_ok=True)
    with open(os.path.join(deb, "control"), "w") as f:
        f.write(f"Package: {pkg}\nVersion: {VERSION}\nArchitecture: {meta['arch']}\nMaintainer: {MAINT}\n"
                f"Installed-Size: {max(1, size // 1024)}\nDepends: {meta['depends']}\nSection: misc\n"
                f"Priority: optional\nHomepage: {HOME}\nDescription: {meta['desc']}\n {meta['long']}\n")
    for script in ("preinst", "postinst", "prerm", "postrm"):
        s = os.path.join(SCRIPTS, f"{pkg}.{script}")
        if os.path.exists(s):
            shutil.copy(s, os.path.join(deb, script))
            os.chmod(os.path.join(deb, script), 0o755)
    if paths:
        with open(os.path.join(deb, "md5sums"), "w") as f:
            for rel in sorted(paths):
                p = os.path.join(tmp, rel.lstrip("/"))
                if os.path.isfile(p) and not os.path.islink(p):
                    f.write(f"{hashlib.md5(open(p, 'rb').read()).hexdigest()}  {rel.lstrip('/')}\n")
    name = f"{pkg}_{VERSION}_{meta['arch']}.deb"
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", tmp, os.path.join(out, name)],
                   check=True, stdout=subprocess.DEVNULL)
    shutil.rmtree(tmp)
    return name, len(paths)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "dist"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for pkg, paths in collect().items():
        name, n = build(pkg, paths, a.out)
        print(f"{name}: {n} files")


if __name__ == "__main__":
    sys.exit(main())
