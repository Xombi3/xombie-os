# Xombie OS

**The operating system that refuses to die.** A graveyard-themed OS for the HackberryPi Zero
(Raspberry Pi Zero 2 W, 4" 720x720 screen, BlackBerry keyboard), built on the M5Stack CardputerZero
Debian image with the CardputerZero app Store working.

🌐 **Website: [xombie-os.pages.dev](https://xombie-os.pages.dev/)**

## Download

**[Download the latest Xombie OS](https://github.com/Xombi3/xombie-os/releases/latest)** (or from
[the website](https://xombie-os.pages.dev/#download)): grab the
`Xombie-OS-<version>-HackberryPi-Zero.img.xz` file and flash it to a microSD card (8 GB or bigger) with
Raspberry Pi Imager ("Use custom") or balenaEtcher. No need to unpack it first.

Login: `xombie` / `xombie` (change it in Hub > Settings > Password).

## Updating

Already running Xombie OS 1.3 or newer? Connect to Wi-Fi and open **Hub > Settings > Rise**. It checks
this repo's latest release, downloads the update, checks it against the release's SHA256SUMS file and
restarts to install it (it restarts twice). The Hub also lets you know on its own when an update is out.

On 1.2 or older, or with no Wi-Fi: download `xombie-update-<version>.tar.gz` from the latest release,
put it on the card's boot drive renamed to `xombie-update.tar.gz`, and boot.

## Publishing a release (maintainers)

Rise and the website both read **the latest GitHub release**, so a release must have:

| Asset | Used by |
|---|---|
| `Xombie-OS-<version>-HackberryPi-Zero.img.xz` | the website's Download button (xombie-os.pages.dev) |
| `xombie-update-<version>.tar.gz` | Rise (over-the-air updates) |
| `SHA256SUMS-<version>.txt` | Rise checks the download against it |

Tag it `v<version>` (for example `v1.3`) and mark it **Latest**. The version inside the update
(`/etc/xombie-release`) must match the tag, or devices will keep offering the same update.

## Controls

| Key | Does |
|---|---|
| W A S D / trackpad | move |
| Call / Enter | open, OK |
| Back x3 (or hold) | leave any app, back to the Hub |
| Hub > Power > Shut down | turn off safely (always do this before switching off) |

Built on the M5Stack CardputerZero Debian image. The Store, the M5 launcher and the apps belong to
their authors. Fonts: Creepster and Metamorphous (SIL Open Font License).
