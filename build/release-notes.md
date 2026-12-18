## Xombie OS 1.8: Rising Apps

**New**
- **Store apps rise to the Hub.** Apps you install from the M5 Store appear as their own tile on the Hub home page, with their own icon, within seconds. In My Apps, press P to pin or unpin any app.
- **Battery percentage.** The Hub's status bar shows the charge from the HackberryPi's battery gauge, with ⚡ while charging.
- **Hold key 1 to go home.** Hold the Call key (left of the trackpad) for a second to jump back to the Hub from any app. A tap is still OK.
- **Ready for the trackpad keys.** If keys 2-4 are mapped to F13-F15 in VIAL, they become Hub / Power menu / screenshot, Back / close app, and screen off / TV switch.

**Fixed**
- The low-level "runner" login loop is gone, and the HDMI switcher can swap screens with the cable in.

**Install**
- New card: flash `Xombie-OS-1.8-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
