## Xombie OS 3.6: Rest in Updates

**New**
- **Update and shut down.** When a new Xombie is waiting, Hub > Power has an Update tile. It downloads and installs the update, then switches the device off, so you can walk away. The new version is there the next time you turn it on.
- **Finds updates sooner.** Opening Power looks for an update right away, and Xombie remembers one it found, so it still shows after a restart.

**Safer updates**
- If an install stops halfway, Rise now repairs it and tries once more by itself.
- With the battery at 15% or less and no charger, Update leaves the update for later and just shuts down.
- No Wi-Fi? Update says so, changes nothing and shuts down after 10 seconds. Q keeps the device on.

**Good to know**
- Shut down and Restart work as before. The Update tile is only there when there is something to install.

**Install**
- New card: flash `Xombie-OS-3.6-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
