#!/usr/bin/env python3
"""Pumpkin Patch tile: knock on a door and see what you get. Uses nothing but the terminal."""
import random
import time

O, G, Y, R, X = "\033[38;5;208m", "\033[32m", "\033[1;33m", "\033[1;31m", "\033[0m"
FACE = {True: ("^   ^", " \\_u_/ "), False: ("\\   /", " vVvVv ")}
TREATS = ["a full-size candy bar", "a warm slice of pumpkin pie", "a caramel apple, no worms",
          "three jellybeans and a kind word", "a fully charged battery"]
TRICKS = ["a rock. Just a rock.", "a toothbrush from the dentist next door", "a cold hand from under the porch",
          "the porch light going out", "one (1) raisin"]

treat = random.random() < 0.55
eyes, mouth = FACE[treat]
print(f"\n   {O}Knock", end="", flush=True)
for _ in range(2):
    time.sleep(0.45)
    print(", knock", end="", flush=True)
time.sleep(0.8)
print(f"...{X}\n")
print(f"""          {G}_||_{X}
      {O}.-'      '-.
     /   {Y}{eyes}{O}    \\
    |     {Y} ^ {O}      |
     \\   {Y}{mouth}{O}  /
      '-.______.-'{X}
""")
time.sleep(0.5)
print(f"   {G + 'TREAT!' if treat else R + 'TRICK!'}{X} You get {random.choice(TREATS if treat else TRICKS)}\n")
