## Xombie OS 2.1: Haunted Gadgets

**New**
- **IR Remote.** For HackberryPis with a USB IR blaster: plug one (Ocrustar / ElkSmart family) into a top USB port and teach it your TV, soundbar, AC or other remotes: pick a button, point the remote at the blaster, press. Then control them from Hub > Settings > IR Remote.
- **Remote on your phone.** Xombie Link has a Remote tab with every button you've taught, grouped by device.
- **BLE Scanner.** Settings > BLE Scanner lists the Bluetooth gadgets around you, closest first, with a rough distance and a guess at what each one is (earbuds, watches, trackers, keyboards). It only listens; nothing is connected or kept.
- **Pair from the scanner.** Enter twice on a gadget to pair and connect it. Pairing (here and in Settings > Bluetooth) now keeps scanning while it pairs and connects in one go, so earbuds and headphones pair reliably.
- **Big status letters.** The IR Remote and BLE Scanner show countdowns and results in large text you can read at arm's length.

**Install**
- New card: flash `Xombie-OS-2.1-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

The IR driver is the open-source Ocrustar-USB-IR project (MIT license). Always shut down from Hub > Power before switching off.
