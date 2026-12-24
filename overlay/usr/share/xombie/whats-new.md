## Xombie OS 2.9: U for Update

**New**
- **U updates an app from the Store's list.** Highlight an installed app in the Store and press U. Xombie opens the app's page and brings up the Store's own upgrade prompt. Before, U only did anything if you had already opened the app's page, so the only way to update from the list was to reinstall.
- **The Store's hint bar now says so:** "U = update" sits next to the other keys at the bottom of the screen.

**Good to know**
- If the app is already current, the Store says "Already latest" after you confirm.
- I (install or reinstall) and U (update) both also work on an app's own page, as they always have.

**Install**
- New card: flash `Xombie-OS-2.9-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
