## Xombie OS 3.0: The Tour

**New**
- **First-boot tour.** A new card now opens with a one-minute tour of the keys: moving around, going back, the quick panel, moving tiles, the Store and Rise, and shutting down safely. Enter is next, A goes back a step, and Back skips it. It shows itself only once, on a card that has never been set up, then first-time setup follows as before.
- **Take it any time.** Settings > Advanced > Take the tour. Step 4 of first-time setup opens it too.
- **Bigger quick panel.** The text in the quick panel (Call key, two quick taps) is about a third bigger at the default text size and on a TV in Dock Mode.

**Fixed**
- **Quick panel at the largest text sizes.** At the two largest Text size settings the panel cut off its labels and its hint. It now uses a tighter layout that fits.

**Good to know**
- Updating with Rise does not spring the tour on you. It is in Settings > Advanced when you want it.

**Install**
- New card: flash `Xombie-OS-3.0-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
