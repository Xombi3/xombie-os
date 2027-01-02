# Xombie OS

**The operating system that refuses to die.** A graveyard-themed OS for the
[HackberryPi Zero](https://github.com/ZitaoTech/Hackberry-Pi_Zero): a Raspberry Pi Zero 2 W with a
4" 720x720 screen and a BlackBerry keyboard. Everything is driven from the keyboard, no mouse needed.

🌐 **Website: [xombie-os.pages.dev](https://xombie-os.pages.dev/)** · 
⬇️ **[Download the latest release](https://github.com/Xombi3/xombie-os/releases/latest)**

| | | |
|---|---|---|
| ![The Hub](docs/screenshots/hub.png) | ![The quick panel](docs/screenshots/quick-panel.png) | ![The mod gallery](docs/screenshots/mod-gallery.png) |
| The Hub: every app is a tile | The quick panel, anywhere | The mod gallery |
| ![Christmas Lights theme](docs/screenshots/theme-christmas.webp) | ![Witching Hour theme](docs/screenshots/theme-witching.webp) | ![Candlelight Vigil theme](docs/screenshots/theme-candles.webp) |
| Theme: Christmas Lights | Theme: Witching Hour | Theme: Candlelight Vigil |
| ![Christmas boot screen](docs/screenshots/boot-christmas.webp) | ![Witching Hour boot screen](docs/screenshots/boot-witching.webp) | ![Candlelight boot screen](docs/screenshots/boot-candles.webp) |
| Every theme has its own boot screen | Bats and a bubbling cauldron | Someone lit a candle for you |

## What you get

- **The Hub.** A full-screen launcher built for the 4" screen. Move with W A S D or the trackpad,
  open with Enter. Press **M** to pick a tile up and rearrange your Hub.
- **Summon.** Press **Space** on the Hub, type a few letters, press Enter. It finds apps, settings and
  your files, so `wifi` goes straight to Wi-Fi and `bright` to the screen brightness.
- **Quick panel.** Tap the **Call key** (the phone key, far left of the row beside the trackpad)
  twice, anywhere, even inside an app: volume, brightness, Wi-Fi, Bluetooth and a screenshot button.
- **An app Store.** The M5Stack CardputerZero App Store runs on the HackberryPi, and anything you
  install can be pinned to the Hub.
  See [which apps run on the HackberryPi](APPS.md).
- **Rise.** Over-the-air updates from a signed package repository. The Hub shows a dot on Settings
  when a new version is out, and **Power > Update** installs it and then shuts down.
- **Xombie Link.** Open the HackberryPi from the browser on your phone or PC: move files, type on
  it remotely, take screenshots, back up and restore your things. Protected by a PIN shown only on
  the device's own screen.
- **Dock Mode.** Plug in an HDMI TV and get a desktop on the big screen, still driven from the
  HackberryPi's keyboard.
- **Themes.** Seven of them, four with something moving under the header, and each with its own animated
  boot screen.
- **Mods.** Add Hub tiles, color themes and boot animations without touching the system. Get them from the
  gallery in Settings > Mods, or see [MODS.md](MODS.md) to make your own.
- **A first-boot tour.** A new card opens with a one-minute tour of the keys. Skip it with Back,
  or take it again from Settings > Advanced.
- **Built-in toys.** Zombie, an ASCII graveyard pet that needs feeding, and the Ghost Analyzer,
  which turns the Wi-Fi signal around you into a "presence" meter.
- **Gadget support.** An IR Remote for USB infrared blasters and a Bluetooth LE scanner, both in
  Settings.
- **It looks after itself.** A clean automatic shutdown before the battery runs flat, a memory
  guard that closes a runaway app instead of freezing, and a storage page with one-press clean-up.

![Zombie, the ASCII graveyard pet](docs/screenshots/zombie.png)

## Install

1. Download `Xombie-OS-<version>-HackberryPi-Zero.img.xz` from the
   [latest release](https://github.com/Xombi3/xombie-os/releases/latest).
2. Flash it to a microSD card (8 GB or bigger) with Raspberry Pi Imager ("Use custom") or
   balenaEtcher. No need to unpack it first.
3. Put the card in the HackberryPi and switch on. The first boot takes a little longer while it
   grows to fill the card.

Login: `xombie` / `xombie`. Change it in **Hub > Settings > Password**.

## Controls

| Key | Does |
|---|---|
| W A S D or the trackpad | move |
| Enter, or one tap of the Call key | open, OK |
| Call key, two quick taps | quick panel; twice more goes back to the Hub |
| M (on the Hub) | pick up a tile, move it with W A S D, drop it with Enter |
| Space (on the Hub) | Summon: type to find an app, a setting or a file, Enter opens it |
| U (in the Store) | update the highlighted app |
| Back, three taps (or hold) | leave any app, back to the Hub |
| Quick panel > App keys | for apps that need W A S D as letters: switch to letters, then the trackpad moves and holding Back goes home |
| Hub > Power > Shut down | turn off safely |
| Hub > Power > Update | when a new version is waiting: install it, then turn off safely |

Always shut down from **Hub > Power** before switching off. Cutting the power mid-write is how
SD cards get corrupted.

## Updating

Connect to Wi-Fi and open **Hub > Settings > Rise**.

- On 1.5 or newer: Rise once.
- On 1.3 or 1.4: Rise twice.
- On 1.2 or older, or with no Wi-Fi: download `xombie-update-1.5.tar.gz` from the latest release,
  put it on the card's boot drive renamed to `xombie-update.tar.gz`, boot, then use Rise.

## Getting screenshots and logs off the card

Put the card in a PC and open its small boot drive:

- `xombie-screenshots` holds your newest 40 screenshots.
- `xombie-logs` holds logs from the last boot and shutdown, which are what to attach when you
  [report a problem](https://github.com/Xombi3/xombie-os/issues).

## How it's built

Xombie OS is plain Debian 13 for the Raspberry Pi, plus four packages (`xombie-base`, `xombie-hub`,
`xombie-extras` and the `xombie` meta-package) served from a signed apt repository on this repo's
GitHub Pages. The image is built from scratch by a GitHub Actions workflow.

| Where | What |
|---|---|
| `overlay/` | every file Xombie adds to the system |
| `packaging/` | builds the `.deb` packages and the signed repository |
| `build/` | builds the flashable image |
| `src/` | the two small C programs (boot animation, key bridge) |
| `mods/` | the mods in the gallery |
| `website/` | the script behind xombie-os.pages.dev |

Maintainers: pushing `main` to the `release` branch builds the image and drafts a GitHub release.
Rise and the website both read the **latest** release, so publish the draft to ship it.

## Credits

- Built on [Debian](https://www.debian.org/) for the Raspberry Pi.
- The app Store is M5Stack's CardputerZero App Store. It belongs to M5Stack; it is fetched from
  their official image when the Xombie image is built and is not stored in this repository. The
  apps in it belong to their authors.
- The IR Remote uses the open-source `ocrustar.py` driver (MIT).
- Fonts: Creepster and Metamorphous (SIL Open Font License).
- The HackberryPi Zero is made by ZitaoTech.
