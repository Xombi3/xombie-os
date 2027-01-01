# Making Xombie Mods

A Xombie Mod adds things to Xombie OS without touching the system:

- **Tiles:** up to 6 extra tiles on the Hub home screen that run your own program or script.
- **A theme:** the Hub's accent and background colors.
- **A boot animation:** your own graveyard scene, and optionally the hand frames, for the boot screen and Rise.

## The mod gallery

**Settings > Mods > Mod gallery** shows free mods with a picture of each. Enter opens one, then Install, then Switch on.
When a mod in the gallery gets a new version, its page offers Update.

The list is signed with the same key as Xombie's own updates and every download is checked against it, so what
arrives is exactly what was published.

**Want yours in it?** Open a pull request that adds your mod as a folder in `mods/`, or open an issue with the zip attached.
Every file in a mod is read before it goes in. It has a good chance if:

- the folder name matches the `id`, and it has a `version` (raise it for every change)
- you made the art and code, or their license lets you share them
- tiles are plain scripts that can be read (sh or python3), work with what Xombie OS already has, and do only what the description says
- nothing in it attacks, tracks or collects from anyone

## Sharing a mod yourself

A mod is a folder with a `mod.json`. To share it, zip the folder. People install it either way:

- copy the `.zip` into a folder called `xombie-mods` on the card's boot drive (from a PC), then **Settings > Mods > Import from the boot drive**, or
- upload it from a phone or PC with **Xombie Link > Mods**.

Then switch it on in **Settings > Mods**.

## mod.json

```json
{
  "id": "blood-moon",
  "name": "Blood Moon",
  "author": "you",
  "version": "1",
  "description": "A blood-red Hub, a red-sky boot and a fortune tile.",

  "tiles": [
    { "name": "Fortune", "sub": "From the grave", "icon": "icon.png",
      "run": "sh fortune.sh", "terminal": true }
  ],

  "theme": { "accent": "#ff4d5e", "top": "#2b0a10", "middle": "#1b0609", "bottom": "#0d0204",
             "decor": "bats" },

  "boot": true
}
```

| field | |
|---|---|
| `name` | required, up to 40 characters |
| `id` | optional; made from the name if missing. Installing a mod with the same id updates it |
| `tiles[]` | `name` (18 chars), `sub` (small text), `icon` (a PNG in the mod, about 128×128), `run` (a shell command, run from the mod's folder as the user), `terminal: true` to run it in a full-screen terminal that waits for a key at the end |
| `theme` | four `#rrggbb` colors: `accent` (highlights, wordmark), and the background gradient `top`, `middle`, `bottom`. Tiles and lists are tinted to match. Optional `decor`: a moving strip under the header, one of `lights`, `bats`, `candles`, `snow`, and from 3.7 `fireworks` (Xombie OS 3.5 and later) |
| `boot` | `true` if the mod has `boot/art.txt` and `boot/art.col` (and optionally `boot/hand.txt`, `boot/hand.col`) |

A mod needs at least one tile, a theme or a boot animation.

## Boot animations

The boot screen is a 60 × 36 grid of characters (12×20 pixels each, on the 720×720 screen).

- `art.txt`: the scene, 36 lines of 60 characters. Rows 30–36 are the console under the scene.
- `art.col`: the same grid, one color letter per character:

| letter | color | | letter | color |
|---|---|---|---|---|
| `r` | blood red | | `t` | sky blue-grey |
| `g` | matrix green | | `f` | fog |
| `d` | iron grey | | `s` | stone |
| `k` | pine green | | `z` | zombie flesh |
| `n` | grave dirt | | `o` | flame orange * |
| `y` | candle yellow * | | `p` | purple * |
| `v` | dark violet * | | `m` | pink * |
| `b` | ice blue * | | `i` | night blue * |
| `e` | evergreen * | | `c` | brown * |
| `w` | white | | space | not drawn |

\* Xombie OS 3.5 and later. Older versions draw these white.

- `hand.txt` / `hand.col` (optional): animation frames of the hand rising, as 36-line blocks, one after another.

  Since 3.8 the first line can end in `LOOP` (`FRAMES <n> RISE <r> LOOP`, up to 120 frames): all frames then play round
  and round, a new one every tenth of a second, and Rise uses the first `r` of them as the way up. Xombie's own skeleton
  works like that; `src/make_skeleton.py` draws it. Leave these files out and your scene gets the skeleton.
- `sky.txt` / `sky.col` (optional, 3.5 and later): a moving layer that loops behind the hand, such as snow, bats or
  blinking lights. The first line of both is `FRAMES <n> EVERY <k>` (up to 90 frames, a new one every k thirtieths of a
  second), then the frames as 36-line blocks. A space shows the scene underneath; color `x` is an empty black cell.

The easiest start is copying Xombie's own scene from `/usr/share/xombie/boot/`, or a theme's from
`/usr/share/xombie/themes/<theme>/boot/`, and editing it. `src/make_boot_themes.py` shows how those were drawn.

## Rules and safety

- Mods are zips of at most 25 MB and 400 files, with no absolute paths or `..` in them.
- Tiles run your commands as the desktop user (never as root). Only install mods from people you trust, and tell people what your tiles do.
- Boot scenes are copied by the system into `/var/lib/xombie/boot`. Switching the mod off puts Xombie's own scene back.

## Example

`mods/blood-moon/` in this repository is a complete mod with all three kinds, and the other folders in `mods/` are the
rest of the gallery. Zip a folder to try it:

```sh
cd mods && zip -r blood-moon.zip blood-moon
```

## For developers

`xombie-mod list | install FILE.zip | remove ID | import | gallery | get ID | preview ID` is the command-line tool behind Settings and Link.
Installed mods live in `~/.local/share/xombie/mods/<id>/`; the switched-on ones are listed in `~/.config/xombie/mods-on`.

`packaging/make-mods.py` builds the gallery from `mods/`: zips, pictures, and the signed `index.json`.
