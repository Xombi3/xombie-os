## Xombie OS 3.2: Every App Rises

**Fixed: Store apps that wouldn't open**
- **Apps that drew to a screen you couldn't see.** Many CardputerZero apps draw straight to the CardputerZero's own screen device. On the HackberryPi that is the main screen hidden behind the desktop, so they ran but showed nothing. Now they appear in the app window, including helpers an app starts in the background. Bruce, CoinFlip, Controller, FM Radio, GhostWatch, BLEShark Refresh, CardTube and ADS-B Radar all show up now.
- **Keyboard not found.** Several apps look for the CardputerZero's own keyboard by name. Xombie's keyboard now answers to those names, so they get your keys.
- **Wrong screen size.** Some apps read the screen's size from the system and got the HackberryPi's 720x720. They now get the 320x170 they expect.
- **Freedoom Zero and other games that take over the whole screen.** They now open as a full-screen window, so Doom fills the HackberryPi's screen.
- **Text apps** (like DeepSeek TUI) open full screen in a terminal.
- **FM Radio and PocketFish** no longer fail with "program not found".

**Good to know**
- Some apps need hardware to do their main job. ADS-B Radar waits for an RTL-SDR dongle. FM Radio, LoRa and MeshCore apps expect CardputerZero add-on boards that the HackberryPi has no connector for, so their screens open but those features won't work.
- Apps that look for a desktop no longer see one: on a CardputerZero they draw on the small screen, and now they do here too. Xombie's own apps are unchanged.
- The logs on the card now note which screen each app used and whether it drew, which helps when something won't open.

**Install**
- New card: flash `Xombie-OS-3.2-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`.
- On 1.5 or newer: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice.
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
