## Xombie OS 3.4: Missing Pieces

**New**
- **Store apps get their missing pieces.** Some Store apps need a library that isn't on the HackberryPi and closed the moment you opened them. Xombie now shows "Getting a missing piece for this app...", fetches the library, and opens the app. It needs Wi-Fi, and happens once per app.
- **AstroBox works.** It was the first app to need this.
- **Works on HackberryPi.** A list of Store apps tried on a real HackberryPi Zero, on the website and in APPS.md. If you try one that isn't there, tell us how it went.

**Better logs**
- The logs on the card now list the USB devices and Wi-Fi adapters that are plugged in and which driver each one uses, without serial numbers or addresses. That helps when a dongle isn't recognised.

**Good to know**
- Libraries come from the same signed Debian and Raspberry Pi sources as the rest of the system. If one can't be installed normally, Xombie keeps a private copy that only Store apps use, so nothing on the system changes.
- An app that needs special hardware still needs it. The list says which ones do.

**Install**
- New card: flash `Xombie-OS-3.4-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
