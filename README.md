# linux-macos-ux

**The best ideas from macOS, Windows, Hyprland and Omarchy, together on your Linux desktop.**

Stage Manager and hot corners from the Mac. Snap layouts and clipboard history from Windows. Tiling and a scratchpad from
Hyprland and Omarchy. Keep the Xfce or KDE Plasma you already have, and give its windows superpowers.

![Tiling, Stage Manager with its magnifying strip, the strip beside the Dock, the window overview and a sum in the search](docs/images/demo.gif)

**[Download the .deb](https://github.com/nerunja/linux-macos-ux/releases/latest)** · [Set it up](#setup) · [Read the guide](docs/guide.md)

> [!IMPORTANT]
> Works on **Xfce with X11** (Xubuntu 26.04) and, new in 1.2, on **KDE Plasma with Wayland** (Plasma 6.6 on Ubuntu 26.04), on one screen.
> Xfce is in daily use on a real computer. Plasma has so far been tested on virtual screens only, and
> [a few things differ there](#wayland). Other desktops, such as GNOME, Hyprland or Xfce's own Wayland session, are not supported.

## Why you might like it

- **One desktop, the best of each.** Nothing to choose between: use the parts you like and ignore the rest.
- **Everything has a key.** Super+K lists them all, and you can search the list.
- **Try it without risk.** Setup saves your settings and lets you test the new window manager first. One command takes it all off again.
- **Private.** Search, clipboard history and text recognition run on your computer. Nothing you type or copy is sent anywhere.

## A mix, not a copy

It began with macOS features, hence the name, and grew from there.

Already know one of these systems? Then you know part of this one:

| Feature | Here | You may know it from | There |
|---|---|---|---|
| Tiling | Super+Alt+T | **Hyprland, Omarchy** | automatic there |
| Scratchpad | Super+S | **Omarchy, Hyprland** | Super+S in Omarchy |
| Workspace keys | Super+1 to 4 | **Omarchy, Hyprland** | Super+1 to 4 in Omarchy |
| List of all keys | Super+K | **Omarchy** | Super+K |
| App rules | Super+Shift+R | **Hyprland** | window rules in its config file |
| Stage Manager | Super+A | **macOS** | a switch in Control Center |
| Hot corners | push into a corner | **macOS** | the same |
| Search | Super+Space | **macOS Spotlight** | Cmd+Space |
| Quick Look | Space | **macOS** | Space |
| Dock and Mac look | the gear in search | **macOS** |  |
| Snap layouts | Super+Z, or drag to the top edge | **Windows 11** | Win+Z, or the same drag |
| Clipboard history | Super+V | **Windows** | Win+V |
| Emoji and symbols | Super+. | **Windows** | Win+. |
| Go to an app | Super+Alt+1 to 9 | **Windows** | Win+1 to 9 |
| Your own drag zones | hold Shift and drag | **Windows PowerToys** | Shift and drag |
| Text from the screen | Super+Print | **Windows PowerToys** | Win+Shift+T |
| Colour picker | Super+Print | **Windows PowerToys** | Win+Shift+C |
| Saved workspaces | Super+O | **Windows PowerToys** | `` Win+Ctrl+` `` |
| Quick settings | Super+Esc | **macOS and Windows** | Control Center, or quick settings |
| Focus mode | Super+Shift+F | **macOS and Windows** | Focus |

New here: tiling just the current app (Super+Alt+C), and Stage Manager and tiling working together.

This is an independent project, not connected to Apple, Microsoft, Hyprland or Omarchy.

## Your windows, your way

### Tiling when you want it, floating when you don't

<sub>from Hyprland and Omarchy</sub>

<img src="docs/images/tiled.webp" alt="Four windows tiled side by side with even gaps">

**Super+Alt+T** arranges every window on the workspace, Hyprland style. **Super+Alt+C** tiles only the current app's windows
and leaves the others alone. Press again and each window goes back to where it was. [More](docs/guide.md#tiling)

### Stage Manager: one app in focus, the rest one click away

<sub>from macOS</sub>

<img src="docs/images/stage.webp" alt="One app in the centre, with the other apps waiting as icons on the left">

**Super+A** clears the stage. The app you are using stays in the centre and the others wait in a strip that acts like a
second dock: icons grow under the pointer, and it can stay, hide when a window needs the space, or always hide.
[More](docs/guide.md#stage-manager)

<img src="docs/images/stage-dock.webp" alt="The stage strip and the Dock side by side in one row at the bottom of the screen">

- **Put it where you like.** Left, right or bottom, or drag it along the edge. It keeps off your Dock's edge unless you pick
  that edge, and then the two share one row and look alike.
- **Or use the Dock itself.** Choose **Stage uses: Dock** in quick settings and pick apps there instead.
- **Size it.** Icon size and zoom for the strip and the Dock, moving together or each on its own.

### Every window at a glance

<sub>from macOS</sub>

<img src="docs/images/overview.webp" alt="All open windows spread out next to each other">

Push the pointer into a corner: all windows, only the current app's, the bare desktop, or all workspaces.
[More](docs/guide.md#hot-corners)

<table>
<tr>
<td width="50%" valign="top">

<img src="docs/images/snap.webp" alt="Eight window layouts to choose from">

**[Snap layouts](docs/guide.md#snap-layouts)** · Super+Z · <sub>from Windows 11</sub><br>
Halves, thirds, quarters and mixes of them, then pick what fills the other places.

</td>
<td width="50%" valign="top">

<img src="docs/images/snapbar.webp" alt="A window dragged to layouts at the top edge">

**[Drag to snap](docs/guide.md#snap-layouts)** · drag to the top edge · <sub>from Windows 11 and PowerToys</sub><br>
The layouts drop down as you get there. Or hold Shift and drop on a side or corner.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<img src="docs/images/grid.webp" alt="Four workspaces in a grid">

**[Workspaces](docs/guide.md#scratchpad-workspace-keys-and-shortcut-list)** · Super+1 to 4, Super+G · <sub>from Hyprland and Omarchy</sub><br>
Jump to one, or take the window along with Shift.

</td>
<td width="50%" valign="top">

<img src="docs/images/scratchpad.webp" alt="A terminal floating above the other windows">

**[Scratchpad](docs/guide.md#scratchpad-workspace-keys-and-shortcut-list)** · Super+S · <sub>from Omarchy</sub><br>
A terminal that drops in over anything and vanishes again.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<img src="docs/images/workspaces.webp" alt="A list with one saved workspace">

**[Saved workspaces](docs/guide.md#saved-workspaces)** · Super+O · <sub>from PowerToys</sub><br>
Save a set of apps with their places, and bring it back later.

</td>
<td width="50%" valign="top">

<img src="docs/images/rules.webp" alt="Choices for how an app opens">

**[App rules](docs/guide.md#app-rules)** · Super+Shift+R · <sub>from Hyprland</sub><br>
Decide where an app opens, how big, and whether it is tiled.

</td>
</tr>
</table>

> [!WARNING]
> **One window stays on top of everything, and switching windows seems broken?** That window is in the scratchpad.
> **Super+Shift+S** puts the current window there, and it is easy to press by mistake: on Windows it takes a screenshot.
> Click the window and press **Super+Shift+S** again to take it out. A large message tells you each time a window goes in or out.

### Always know which mode is on

**[Icons in the panel](docs/guide.md#modes-icons-and-messages)** show when Stage Manager, tiling or the scratchpad is on, next to a quick
settings icon that is always there. Click any of them for quick settings, where you can change it. And when a key switches a mode, large text in the middle of the screen says so, with the key
that undoes it. Prefer small notifications, or none? That is in the settings.

**Icon missing?** A mode's icon shows only while that mode is on, so first turn the mode on (Super+A for Stage
Manager). If it still does not appear, or the quick settings icon is gone, start the program that draws the icons again. From the repository folder:

```bash
kill "$(cat "$XDG_RUNTIME_DIR/linux-macos-ux/modes.lock")" 2>/dev/null; sleep 1   # stop the old one, if any
setsid -f bin/modes >/dev/null 2>&1                                               # start it; closing the terminal is fine
```

It also starts by itself at the next login.

## Find anything, do anything

<table>
<tr>
<td width="50%" valign="top">

<img src="docs/images/search.webp" alt="Search results for apps">

**[Search](docs/guide.md#search)** · Super+Space · <sub>from macOS Spotlight</sub><br>
Apps, open windows and settings in one box. Recent ones come first.

</td>
<td width="50%" valign="top">

<img src="docs/images/answer.webp" alt="18% of 2450 answered as 441 in the search box">

**[Instant answers](docs/guide.md#search)** · Super+Space<br>
`18% of 2450`, `5 miles in km`, `255 in hex`. Enter copies the answer.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<img src="docs/images/files.webp" alt="Search results for files">

**[File search](docs/guide.md#search)** · Super+Shift+Space<br>
Finds files in your home folder as you type; Ctrl+Space previews one.

</td>
<td width="50%" valign="top">

<img src="docs/images/look.webp" alt="A picture shown in a preview window">

**[Quick Look](docs/guide.md#quick-look)** · Space in the file manager · <sub>from macOS</sub><br>
Pictures, PDFs, code, video, sound and archives, without opening an app.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<img src="docs/images/clipboard.webp" alt="A list of copied texts and a picture">

**[Clipboard history](docs/guide.md#clipboard-history)** · Super+V · <sub>from Windows</sub><br>
The last 100 texts and 15 pictures. Gone when you log out.

</td>
<td width="50%" valign="top">

<img src="docs/images/snippets.webp" alt="A list of saved pieces of text">

**[Snippets](docs/guide.md#snippets-and-emoji)** · Super+Shift+V<br>
Text you use often, with today's date filled in.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<img src="docs/images/emoji.webp" alt="Emoji found by the word smile">

**[Emoji and symbols](docs/guide.md#snippets-and-emoji)** · Super+. · <sub>from Windows</sub><br>
Type `smile`, `arrow` or `rupee` and press Enter.

</td>
<td width="50%" valign="top">

<img src="docs/images/capture.webp" alt="A menu of ways to capture the screen">

**[Capture](docs/guide.md#screenshots-text-and-recording)** · Super+Print · <sub>from macOS and PowerToys</sub><br>
Screenshots to draw on, text out of a picture, colours, recordings and a delay.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<img src="docs/images/quick.webp" alt="A panel with volume, switches and power buttons">

**[Quick settings](docs/guide.md#quick-settings-and-focus-mode)** · Super+Esc · <sub>from macOS and Windows</sub><br>
Night light, the Dock, the stage strip, tiling, sound, networks and power in one panel.

</td>
<td width="50%" valign="top">

<img src="docs/images/focus.webp" alt="All windows dimmed except one">

**[Focus mode](docs/guide.md#quick-settings-and-focus-mode)** · Super+Shift+F · <sub>from macOS and Windows</sub><br>
Dims all but the current window and holds back notifications.

</td>
</tr>
</table>

Type `10 min tea` or `at 15:30 call` in the search to set a [timer](docs/guide.md#timers), or `lock`, `tile`, `do not disturb` or `dark` to
[do it from there](docs/guide.md#search).

Super+Alt+1 to 9 also start or go to the [apps in the dock](docs/guide.md#go-to-an-app).

## Dressed for the occasion

<table>
<tr>
<td width="50%" valign="top">

<img src="docs/images/desktop.webp" alt="The desktop with a light Mac look and a dock">

**[Light](docs/guide.md#dock-and-mac-look)** · optional<br>
The WhiteSur look and a dock, each with its own switch.

</td>
<td width="50%" valign="top">

<img src="docs/images/dark.webp" alt="The desktop with a dark Mac look and a dock">

**[Dark](docs/guide.md#dock-and-mac-look)** · optional<br>
Changes by itself in the evening, if you like.

</td>
</tr>
</table>

Put the dock on any edge and let it hide. Prefer your own theme? Leave both off; everything else works the same.

## All in one place

<table>
<tr>
<td width="50%" valign="top">

<img src="docs/images/settings.webp" alt="A searchable list of settings">

**[Settings](docs/guide.md#settings)** · Super+Space, then the gear<br>
Dock, look, corners, tiling and effects, all from the search box.

</td>
<td width="50%" valign="top">

<img src="docs/images/keys.webp" alt="A searchable list of shortcuts">

**[All shortcuts](docs/guide.md#scratchpad-workspace-keys-and-shortcut-list)** · Super+K · <sub>from Omarchy</sub><br>
Forgot a key? Look it up here.

</td>
</tr>
</table>

The pictures show a demo desktop with made-up files.

## Setup

On Xubuntu 26.04, or Ubuntu 26.04 with KDE Plasma on Wayland (64-bit Intel or AMD), download the `.deb` from the
[latest release](https://github.com/nerunja/linux-macos-ux/releases/latest). Then, in a terminal on the desktop:

```bash
sudo apt install --no-install-recommends ~/Downloads/linux-macos-ux_*_amd64.deb
linux-macos-ux setup       # as yourself, without sudo
```

`--no-install-recommends` leaves out several hundred optional KDE and GNOME packages that nothing here needs.

The package is the same for both, and setup sees which desktop you are on. If you use both, run setup once in each.

Setup asks whether you want the dock and the Mac look and saves your current settings. On Xfce it then tries KWin. Press Enter to keep it; after
60 seconds without an answer it goes back to xfwm4 and stops. The rest needs no answers, except that it may ask you to close the
file manager's windows. Nothing needs a new login.

| Command | What it does |
|---|---|
| `linux-macos-ux setup --check` | Say what is missing, and change nothing |
| `linux-macos-ux setup --yes` | Ask nothing; leaves out the dock and Mac look, and does not wait for you to confirm KWin |
| `linux-macos-ux setup --yes --dock --mac-look=dark` | The same, with those two |
| `linux-macos-ux undo` | Take everything off your desktop again; do this before `sudo apt remove linux-macos-ux` |
| `linux-macos-ux help` | The other commands |

To update, install the newer `.deb` and run setup again. Also run it after a step failed, or if rofi gets a new version; it then
builds the part for sums in the search again. Later runs keep the corners, workspaces and window keys you changed. After an update, log out and in once: KWin keeps
the old Stage Manager until then.

Snippets, layouts, saved workspaces and other choices are in `~/.config/linux-macos-ux`, not in the package or repository.

### From the repository

To change the code, use a clone instead. `setup.sh` takes the same options, and installs the packages itself:

```bash
sudo apt install git
git clone https://github.com/nerunja/linux-macos-ux.git
linux-macos-ux/setup.sh
```

Keep that folder where it is: the keys and the login command point into it. Running the setup of the other copy, package or clone,
moves them over. Keep `linux-macos-ux` in the folder's name for that. Elsewhere in this README, `bin/dock` and the like are paths in
the clone; with the package, use `linux-macos-ux dock`, and `/usr/lib/linux-macos-ux/` for the rest.

On Plasma nothing changes at login, as KWin is already there. On Xfce, setup makes the session start `bin/start-wm` at login. That uses the window manager chosen with `wm-switch`, and falls back to
xfwm4 if KWin or the whole folder is missing, or if KWin crashes. The separate steps are in `scripts/` and in each part's `install.sh`.

The dock and Mac look can also be [added later](docs/guide.md#dock-and-mac-look). After changing the code, run the
matching `install.sh` again to load it. To remove everything, see [Undo](#undo).

A tap on Super still opens the Whisker menu, but KDE's shortcut service handles it (`scripts/super-menu.sh`).
Xfce's own binding for Super swallows KWin's Super shortcuts. Switching to xfwm4 restores it.

## Good to know

- Made for one screen; several are not tested
- On Wayland it needs KDE Plasma, and [a few things differ](#wayland)
- Clipboard history is not kept after you log out
- Conversions leave out currencies, text recognition reads English, and recordings have no sound
- There are no touchpad gestures yet

## Undo

To go back for now on Xfce, run `bin/wm-switch xfwm4`; `bin/wm-switch kwin` returns.

To remove everything, run `linux-macos-ux undo`, or `scripts/undo.sh` in a clone. It says what it will do and asks first. It turns everything off, goes back to
xfwm4, and takes away the keys, search entries, KWin scripts, app rules, clipboard recorder, mode icons, timers and Quick Look. If it asks you to
close Thunar, do so and run it again. It keeps the packages, the WhiteSur files, KWin's own settings, and your snippets and
layouts in `~/.config/linux-macos-ux`. On Plasma it also gives back the keys Plasma had before. If tiling is on, windows stay where it put them.

The settings saved by `scripts/backup.sh` are in `~/.local/share/linux-macos-ux/backups/`.

## Layout

| Path | Contents |
|---|---|
| `bin/` | The commands, one per feature; each file starts with how to use it |
| `lib/` | Code shared by the Python commands |
| `setup.sh` | Sets everything up; runs the scripts below |
| `scripts/` | The separate setup steps, and undo |
| `config/` | Search window styles and the default list of folders to skip |
| `tiling/`, `desk/`, `stage/`, `snapbar/` | KWin scripts: tiling and snapping; scratchpad and workspace keys; Stage Manager; layouts at the top edge |
| `answers/` | rofi add-on for sums, conversions and timers |
| `docs/` | The [guide](docs/guide.md) and the pictures |
| `packaging/` | `build-deb.sh VERSION` builds the `.deb` from the last commit into `dist/`; run it on Ubuntu 26.04 |

## Tests

```bash
node --test tiling/tests/logic.test.js stage/tests/logic.test.js
python3 tiling/tests/test_answer.py  # sums, conversions and timers
python3 tiling/tests/live.py         # everything, in real KWin on private virtual displays; needs Xvfb and GTK 3
python3 tiling/tests/live.py stage   # only the named scenarios
python3 tiling/tests/live.py --wayland  # those that need no real mouse or keyboard, in kwin_wayland on a virtual screen
python3 tiling/tests/extras.py       # clipboard, snap layouts, saved workspaces, app keys, panels, capture and Quick Look
```

`live.py` covers tiling, Stage Manager, the scratchpad and the workspace keys. In `extras.py`, stand-ins replace the
commands for sound, network and power, so it does not change yours. Both use the system Python because the GTK
bindings come from Ubuntu, and need nothing else.

## Wayland

On Wayland a desktop decides what programs may do, so each one needs its own support. Here that is KDE Plasma, whose window
manager is the same KWin that this project uses on Xfce. The keys and features are the same, except for these:

| Feature | On Plasma with Wayland |
|---|---|
| Emoji, snippets | They are copied, and you press Ctrl+V; Wayland lets no program press keys for you |
| Clipboard history (Super+V) | Plasma's own; its settings decide whether copies are kept after you log out |
| Super+1 to 4, Super+. | Setup takes these from Plasma's panel and emoji window, tells you so, and undo gives them back |
| Screenshots and recording | Plasma asks for permission the first time; recordings are `.webm` |
| Dock | Crystal Dock instead of Plank; Plasma's panel moves to the top while the dock is on. It is always in the middle of its edge |
| Mac look | Also switches Plasma's colours between light and dark |
| Quick Look | In Dolphin it is in the right-click menu; Space works in Thunar |
| Mode icons and messages, timers, tiling and scratchpad buttons in quick settings | Written for it, but not tried there yet |
| Scratchpad | Konsole if you have it, else Xfce's terminal |

## License

[MIT](LICENSE). The WhiteSur theme, which the Mac look downloads, is a separate project with its own license.
