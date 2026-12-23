## Xombie OS 2.8: Say Cheese

**New**
- **Screenshots.** Tap the Call key twice to open the quick panel, then pick "Take a screenshot". The panel steps aside, so the picture is of what was underneath. Screenshots are saved in Pictures (Xombie Link > Files) and copied to a folder called `xombie-screenshots` on the boot drive at shutdown, so you can grab them on any PC straight from the card.
- **Themes page.** Settings > Theme now opens a list: Teal Crypt, Moonlight, Dusk, and the colors of any mod you have switched on. Pick one and it applies, with "in use" next to the current one.
- **Memory guard.** A HackberryPi Zero has 512 MB. If an app eats all of it, Xombie now closes that app and tells you, instead of slowing to a crawl and looking frozen.

**Fixed**
- **The Theme tile froze the Hub.** Pressing it on the 4 inch screen hung everything until the power was pulled. It had been broken since 1.4.
- **Theme changes you couldn't see.** With a theme mod switched on, the built-in themes changed silently underneath it. You can now pick either.

**Install**
- New card: flash `Xombie-OS-2.8-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
