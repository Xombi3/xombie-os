## Xombie OS 2.3: Dock & Mods

**New**
- **Dock Mode.** Plug the HackberryPi into a TV and it becomes a desktop computer: taskbar and app menu, windows you move and resize with the trackpad, and the Hub as a window tucked into the taskbar. Unplug and it's a handheld again. Settings > Display > Dock Mode switches between this and the big-Hub TV view.
- **Clean screen switching.** The 4" screen goes fully dark while docked and lights up only after a fresh picture is back, so no more ghost lines.
- **Xombie Mods.** Add Hub tiles, color themes and boot animations made by anyone. Copy a mod's .zip into a xombie-mods folder on the boot drive (or upload it with Xombie Link > Mods), then switch it on in Settings > Mods. Switching it off puts everything back.
- **Make your own mods.** The guide is MODS.md in the Xombie OS repository, with Blood Moon as a complete example: a blood-red Hub, a red-sky boot animation and a fortune tile.

**Install**
- New card: flash `Xombie-OS-2.3-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Mods with tiles run their own programs: only install mods from people you trust. Always shut down from Hub > Power before switching off.
