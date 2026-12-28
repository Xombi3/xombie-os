# Store apps on the HackberryPi

The app Store is made for M5Stack's CardputerZero, and it doesn't say which apps run on a HackberryPi.
This list does. Every app here was tried on a real device, not guessed from its description.

Tested on: HackberryPi Zero, Xombie OS 3.2 to 3.4. Last updated 2026-12-28.

"Runs" means the app opens and draws on the screen. It doesn't mean every feature was tested.

## Runs (11)

Opens and shows up on the HackberryPi's screen.

| App | Notes |
|---|---|
| AstroBox | Opens on Xombie OS 3.4 or newer. The first start needs Wi-Fi to fetch a missing library. |
| Bruce CardputerZero | Opens to its menu. |
| CardTube | Opens. Needs an internet connection. |
| Clock | Opens and works. |
| Coinflip | Opens. |
| Freedoom Zero | Fills the whole 4 inch screen. Needs Xombie OS 3.2 or newer. |
| GhostWatch | Opens. |
| Marauder | Opens. Some functions need a USB Wi-Fi adapter or GPS. |
| Quartermaster | Opens, with its settings pages. |
| RaspyJack | Opens straight to its menu on Xombie OS 3.3 or newer. Its optional extra tools are not installed. |
| Weather | Opens and its keys work on Xombie OS 3.3 or newer. Trackpad moves, hold Back to go home. |

## Runs, but needs extra hardware (6)

The app opens. Its main job needs the hardware listed.

| App | Notes |
|---|---|
| ADS-B Radar | Opens. Needs an RTL-SDR dongle, or another receiver's feed. |
| BLEShark Refresh | Opens. Needs a BLEShark Nano plugged in to flash. |
| Controller | Opens. Needs a Bluetooth game controller. |
| FM Radio | Opens. Needs a TEA5767 tuner module, which plugs into the CardputerZero, not USB. |
| LoRa Scanner | Opens, then shows "Radio problem": it only works with the CardputerZero's own LoRa add-on, not a USB one. |
| Pwnagotchi | Opens. It is only a dashboard: it needs an existing Pwnagotchi setup and a USB Wi-Fi adapter. |

## Doesn't work yet (1)

| App | Notes |
|---|---|
| Snow | Decorates M5Stack's own launcher, which the Hub replaces. Try the Christmas Lights theme instead. |

## Tried one that isn't here?

[Tell us how it went](https://github.com/Xombi3/xombie-os/issues/new?title=App%20report%3A%20&body=App%3A%20%0AXombie%20OS%20version%3A%20%0ADoes%20it%20open%3F%20%0ADo%20the%20keys%20work%3F%20%0AExtra%20hardware%20used%3A%20). An app that isn't listed just hasn't been tried yet.

If an app ignores its letter keys, open the quick panel while it runs (Call key, two quick taps) and
switch **App keys** to letters.

The apps belong to their authors. Security tools are listed for whether they open, nothing more: use them
only on networks and devices you own or have permission to test.
