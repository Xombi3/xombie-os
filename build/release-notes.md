## Xombie OS 2.6: Last Breath

**New**
- **Low-battery safe shutdown.** A battery that runs flat cuts the power mid-write, which is how cards get corrupted. Now, at 5%, the Hub comes to the front with a 30 second countdown and Xombie shuts itself down cleanly. Plug in the charger during the countdown and it stays on.
- **Low-battery warnings.** The Hub tells you at 15% and again at 10%, and the battery reading in the status bar turns red.
- **Your call.** Settings > Advanced > Low-battery safe shutdown switches it off. Test low-battery shutdown, right below it, runs the real countdown on demand so you can see it work.

**Install**
- New card: flash `Xombie-OS-2.6-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
