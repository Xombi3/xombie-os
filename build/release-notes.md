## Xombie OS 2.0: Xombie Link

**New**
- **Xombie Link.** Control your HackberryPi from a phone or PC on the same Wi-Fi: open the address shown in Settings > Xombie Link and enter its PIN. Off until you turn it on, with a fresh PIN every start.
- **Files both ways.** Drag files onto the HackberryPi from your phone or PC and download anything from its home folder. Deleting buries things in a .graveyard bin instead of erasing them.
- **See the screen.** Take screenshots of the HackberryPi from your phone, or keep them refreshing for a live view.
- **Type from your phone.** Send long text, Wi-Fi passwords or commands straight into whatever is open, plus arrow, Enter and Esc keys.
- **Raise apps remotely.** Open any installed Store app, or jump back to the Hub, from your phone.
- **Tomb Sync.** Download a backup of your settings, pinned apps, themes, Pictures, Documents and Notes (optionally Wi-Fi networks) and restore it after a reflash.
- **What's new.** After a Rise update the Hub shows what changed, once.

**Install**
- New card: flash `Xombie-OS-2.0-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Xombie Link uses plain HTTP on your own network: use it at home, not on public Wi-Fi. Always shut down from Hub > Power before switching off.
