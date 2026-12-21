## Xombie OS 2.5: Sharpened

No new features this time: everything you already have, faster, cleaner and more reliable.

**Faster**
- **Back to the Hub quicker.** The home key and leaving an app now wake the Hub directly, saving a second or two every time.
- **Instant tile moving.** Carrying a tile only shifts the tiles in between.
- **Quicker Dock Mode.** Shorter waits when the TV cable goes in or out.

**Cleaner**
- **Settings in a sensible order.** Wi-Fi, Bluetooth, Sound and Display come first. Rise is the one update tile; the Debian system update moved to Advanced > Update everything else.
- **A real storage bar.** Settings > Storage shows a fill bar that turns red when the card is nearly full.
- **Bigger small text.** The smallest text across the Hub is a step larger.

**More reliable**
- **Bluetooth pairing.** Shows each step (looking, pairing, connecting), tries a second time by itself, and reconnects an already-paired device in about 10 seconds.
- **Xombie Link.** After a Wi-Fi drop it reconnects by itself instead of showing an error.
- **Website.** Updates to xombie-os.pages.dev now reach returning visitors without a hard refresh.

**Install**
- New card: flash `Xombie-OS-2.5-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
