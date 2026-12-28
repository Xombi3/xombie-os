#!/usr/bin/env python3
"""Rebuild APPS.md from docs/apps.json (the website reads the same file). Run from the repo root."""
import json
d = json.load(open("docs/apps.json"))
groups = [("runs", "Runs", "Opens and shows up on the HackberryPi's screen."),
          ("hardware", "Runs, but needs extra hardware", "The app opens. Its main job needs the hardware listed."),
          ("not-yet", "Doesn't work yet", "")]
out = ["# Store apps on the HackberryPi", "",
       "The app Store is made for M5Stack's CardputerZero, and it doesn't say which apps run on a HackberryPi.",
       "This list does. Every app here was tried on a real device, not guessed from its description.", "",
       f"Tested on: {d['tested_on']}. Last updated {d['updated']}.", "",
       "\"Runs\" means the app opens and draws on the screen. It doesn't mean every feature was tested.", ""]
for key, title, text in groups:
    apps = sorted((a for a in d["apps"] if a["status"] == key), key=lambda a: a["name"].lower())
    out += [f"## {title} ({len(apps)})", ""] + ([text, ""] if text else []) + ["| App | Notes |", "|---|---|"]
    out += [f"| {a['name']} | {a['note']} |" for a in apps] + [""]
out += ["## Tried one that isn't here?", "",
        f"[Tell us how it went]({d['report']}). An app that isn't listed just hasn't been tried yet.", "",
        "If an app ignores its letter keys, open the quick panel while it runs (Call key, two quick taps) and",
        "switch **App keys** to letters.", "",
        "The apps belong to their authors. Security tools are listed for whether they open, nothing more: use them",
        "only on networks and devices you own or have permission to test.", ""]
open("APPS.md", "w").write("\n".join(out))
