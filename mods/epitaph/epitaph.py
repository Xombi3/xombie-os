#!/usr/bin/env python3
"""Epitaph tile: type a name, get a gravestone, keep it if you like it (Documents/epitaphs.txt)."""
import os
import random
import textwrap

LINES = ["Forgot to save.", "It worked on my machine.", "Pressed the red button to see what it did.",
         "Said 'one more turn' at midnight.", "Finally offline.", "Still waiting for the update to finish.",
         "Never read the manual.", "Gone to see a ghost about a dog.", "Loved by all, except the printer.",
         "Do not disturb. Rising later.", "Told you I was ill.", "Out of memory, never out of mind."]
G, D, X = "\033[1;32m", "\033[2m", "\033[0m"
WIDE = 24


def stone(name, words, born, died):
    rows = ["", "R. I. P.", ""] + textwrap.wrap(name.upper(), WIDE - 4)[:2] + [f"{born} - {died}", ""] \
        + textwrap.wrap(words, WIDE - 4)[:4] + [""]
    top = ["   " + "_" * (WIDE - 4), "  /" + " " * (WIDE - 4) + "\\", " /" + " " * (WIDE - 2) + "\\"]
    body = ["|" + r.center(WIDE) + "|" for r in rows]
    return "\n".join(["  " + t for t in top + body] + ["~^" + "~" * 2 + "^" * WIDE + "~~^~"])


def ask(text):
    try:
        return input(text).strip()
    except (EOFError, KeyboardInterrupt):
        return ""


name = "".join(c for c in ask(f"\n  {G}Name on the stone:{X} ") if c.isprintable())[:36] or "Nobody"
words = "".join(c for c in ask(f"  {G}Last words{X} {D}(Enter = surprise me){X}: ") if c.isprintable())[:76] or random.choice(LINES)
died = random.randint(1890, 2026)
text = stone(name, words, died - random.randint(27, 99), died)
print(f"\n{text}\n")
if ask(f"  Keep it? {D}(y = save to Documents){X} ").lower().startswith("y"):
    folder = os.path.expanduser("~/Documents")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "epitaphs.txt"), "a") as f:
        f.write(text + "\n\n")
    print("  Saved in Documents/epitaphs.txt")
