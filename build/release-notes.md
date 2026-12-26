## Xombie OS 3.3: Every Key Counts

**New**
- **App keys.** Some Store apps use S, D or W for their own commands, but Xombie turns W A S D into arrows. Open the quick panel while an app is running (Call key, two quick taps) and switch "App keys" to letters: every letter then reaches the app and the trackpad moves. Xombie remembers your choice for each app.

**Fixed**
- **Weather's controls.** S for settings now works, and Back goes back. While you type a place name, Back still deletes. News, Sat Tracker, LoRa Scanner, SysMon and Trail Recorder had the same clash and get the same fix.
- **RaspyJack stuck on "Setting up".** It waited for a background installer that Xombie keeps switched off, because it ran on every boot and locked up the Store. RaspyJack now opens straight to its menu.

**Good to know**
- In apps set to letters, hold Back to return to the Hub. Everywhere else, three taps of Back still works.
- RaspyJack's optional extras that the installer would have added are still not installed, same as before.

**Install**
- New card: flash `Xombie-OS-3.3-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
