## Xombie OS 1.7: Big Screen

**New**
- **HDMI out.** Plug a mini-HDMI cable into a TV or monitor and everything moves there; the 4" screen turns off to save battery. Unplug and it comes straight back. The HackberryPi keyboard and trackpad drive the big screen.
- **Sound follows the screen.** While docked, audio plays through the TV, then switches back when you unplug.
- **TV settings.** Settings > Display adds TV resolution (720p, 1080p or the TV's choice), TV sound, and an on/off switch for using the TV.
- **Boot on the big screen.** With a TV connected, the boot animation is centered on the TV.

**Fixed**
- Terminal opens full screen.

**Install**
- New card: flash `Xombie-OS-1.7-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or 1.6: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
