## Xombie OS 1.6: Built From the Ground Up

**New**
- **Built from plain Debian.** The image is now assembled from scratch by GitHub Actions from Debian 13 and the Raspberry Pi archive, with no leftover base image underneath. Every build is reproducible from this repo (`build/`).
- **A much smaller download.** About 645 MB, down from 1.78 GB for 1.5.
- **Newest M5 Store.** Each build includes the M5 CardputerZero App Store from M5's latest official image (0.6.111 at release).
- **The card fills itself.** The first boot grows the system to the full size of your SD card, so big Store apps have room.
- **Store installs just work.** Package lists ship with the image and refresh daily, so apps that need extra Debian packages install cleanly.
- **Rise animation redesign.** Rise's update screen is redrawn as a graveyard of glyphs.

**Fixed**
- Settings could fail with "Permission denied" because parts of the home folder were owned by the wrong account.
- The hardware groups (gpio, i2c, spi) now exist, so your user can reach the Pi's pins.

**Install**
- New card: flash `Xombie-OS-1.6-HackberryPi-Zero.img.xz` with Raspberry Pi Imager ("Use custom") or balenaEtcher. Login `xombie` / `xombie`. The first boot grows the card and takes a minute longer, once.
- On 1.5: Hub > Settings > Rise.
- On 1.3 or 1.4: Hub > Settings > Rise, twice (the first moves you onto packages, the second brings you to 1.6).
- On 1.2 or older: put `xombie-update-1.5.tar.gz` on the boot drive as `xombie-update.tar.gz`, boot, then use Rise.

Always shut down from Hub > Power before switching off.
