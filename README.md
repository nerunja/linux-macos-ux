# linux-macos-ux

macOS-style window features on Xubuntu: Xfce for the panels and menu, KWin (X11) as the window manager.
Built and used on Ubuntu 26.04 with Xfce 4.20 and KWin 6.6, on one screen.

| Feature | How to use it |
|---|---|
| [Hot corners](#hot-corners) | Push the pointer into a corner of the screen |
| [Tiling](#tiling), all apps or only the current one | Super+Alt+T, Super+Alt+C |
| [Stage Manager](#stage-manager) | Super+A |
| [Scratchpad and workspace keys](#scratchpad-workspace-keys-and-shortcut-list) | Super+S, Super+1 to 4 |
| [Search](#search) for apps, sums and conversions, or for files | Super+Space, Super+Shift+Space |
| [Clipboard history](#clipboard-history) and [snippets](#snippets-and-emoji) | Super+V, Super+Shift+V |
| [Emoji and symbols](#snippets-and-emoji) | Super+. |
| [Snap layouts](#snap-layouts) | Super+Z, or drag a window to the top edge, or with Shift held |
| [App rules](#app-rules) | Super+Shift+R |
| [Saved workspaces](#saved-workspaces) | Super+O |
| [Go to an app](#go-to-an-app) | Super+Alt+1 to 9 |
| [Quick settings and power](#quick-settings-and-focus-mode) | Super+Esc |
| [Focus mode](#quick-settings-and-focus-mode) | Super+Shift+F |
| [Screenshots, text, colours and recording](#screenshots-text-and-recording) | Super+Print |
| [Quick Look](#quick-look) | Space in the file manager |
| [Dock and Mac look](#dock-and-mac-look) | Super+Space, then the gear or Alt+S |
| [Settings](#settings) | Super+Space, then the gear or Alt+S |
| List of all shortcuts | Super+K |

## Setup

On Xubuntu 26.04 (64-bit Intel or AMD), download the `.deb` from the
[latest release](https://github.com/nerunja/linux-macos-ux/releases/latest). Then, in a terminal on the desktop:

```bash
sudo apt install ~/Downloads/linux-macos-ux_*_amd64.deb
linux-macos-ux setup       # as yourself, without sudo
```

Setup asks whether you want the dock and the Mac look, saves your current settings, then tries KWin. Press Enter to keep it; after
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
builds the part for sums in the search again. Later runs keep the corners, workspaces and window keys you changed.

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

Setup makes Xfce start `bin/start-wm` at login. That uses the window manager chosen with `wm-switch`, and falls back to
xfwm4 if KWin or the whole folder is missing, or if KWin crashes. The separate steps are in `scripts/` and in each part's `install.sh`.

The dock and Mac look can also be [added later](#dock-and-mac-look). After changing the code, run the
matching `install.sh` again to load it. To remove everything, see [Undo](#undo).

A tap on Super still opens the Whisker menu, but KDE's shortcut service handles it (`scripts/super-menu.sh`).
Xfce's own binding for Super swallows KWin's Super shortcuts. Switching to xfwm4 restores it.

## Hot corners

Top-left: all windows. Top-right: current app's windows. Bottom-left: show desktop. Bottom-right: workspaces.
Change them in [Settings](#settings) > Hot corners. Running `scripts/configure-kwin.sh` or the trial again puts these
defaults back.

The same views have keys: Ctrl+F9 for this workspace's windows, Ctrl+F7 for the current app's, Super+D for the desktop
and Super+G for the workspaces.

## Settings

Press Super+Space and click the gear, or press Alt+S. The dock comes first: on or off, position, when it hides, and its
own options. Then come the Mac look, quick settings, Tiling and Stage Manager, Hot corners, Workspaces, Window effects,
Window rules, drag zones, folders left out of file search, and the shortcut list. On the Tiling and Stage Manager page, use the settings button
next to Dwindle Tiling or Stage Manager. Changes apply as soon as you press Apply.

## Tiling

| Keys | Action |
|---|---|
| Super+Alt+T | Tile all apps on this workspace; again to turn off |
| Super+Alt+C | Tile only the current app's windows; again to turn off |
| Super+Alt+Shift+C | The same, handling the other apps the other way (move or leave) |
| Super+Alt+O | Off |
| Super+Alt+F | Float or re-tile this window (dragging a window out also floats it) |
| Super+Alt+arrows | Move focus (built into KWin) |
| Super+Alt+Shift+arrows | Swap windows |
| Super+Alt+= / - | Change the first window's share |

[Settings](#settings) cover the mode at login (off, all apps, or per workspace), what happens to the other apps when
only one is tiled (leave them, or move them to an unused workspace), gap, split and apps never to tile.

Limits: original window positions are kept in memory, so they are lost if KWin restarts while tiling is on. Apps
with a large minimum size can overlap their neighbours.

## Stage Manager

Super+A turns it on or off for the current workspace. One app's windows stay in the centre and the other apps wait in
a strip at an edge of the screen; click one to bring it in. Switching by Alt+Tab, the dock or the panel works too.

[Settings](#settings) cover the mode at login, the edge (left, right, top or bottom), where the icons sit along it
(start, centre or end), window titles, icon size, strip size, auto-hide and apps to leave alone.

- The strip shows each app's icon and number of windows, not a live preview. It is as wide as the icons need: 72 pixels
  at first, or 110 with titles on. Auto-hide leaves the whole screen to your windows.
- A panel or dock that keeps space for itself is left clear. A dock set to hide does not keep any, so put the strip on
  another edge.
- When the centred app's last window closes, the app used before it comes in.
- All-windows views, such as the top-left corner, still show the waiting apps.
- Waiting apps are minimised, so they stay in the panel's window list. Turning it off brings them back and returns
  windows it moved to their old place.
- With tiling on, the centred app's windows are tiled beside the strip.
- It works on one screen. If KWin crashes while it is on, waiting windows stay minimised; open them from the panel.

## Scratchpad, workspace keys and shortcut list

| Keys | Action |
|---|---|
| Super+S | Show or hide the scratchpad; the first press opens a terminal in it |
| Super+Shift+S | Put the current window in the scratchpad, or take it out |
| Super+1 to 4 | Go to a workspace |
| Super+Shift+1 to 4 | Go there and take the current window |
| Super+K | Searchable list of all shortcuts (`bin/shortcuts --print` for the terminal) |

The scratchpad holds one window. Super+Shift+number assumes a US keyboard layout. If KWin restarts, a scratchpad
terminal is picked up again; any other window stays on all workspaces and above others until changed by hand
(Alt+F8, Alt+F12).

## Search

| Keys | Action |
|---|---|
| Super+Space | Search apps and open windows; recently opened apps come first |
| Super+Shift+Space | Search files; recently opened files come first |
| Tab | Switch between the two |
| Alt+S, or the gear | [Settings](#settings), with the dock first |
| Alt+Enter | In files: show the file in its folder |
| Ctrl+Space | In files: Quick Look |

A sum or a conversion typed in the app search is answered in the list, and Enter copies the answer: `18% of 2450`,
`200 + 10%`, `sqrt(2)`, `5 miles in km`, `72 f to c`, `255 in hex`, `5 lakh * 3`. There are no currencies, as rates would
need the internet. After an update of rofi the answers stop until `answers/install.sh` is run again.

Files never appear among the apps. File search reads your home folder each time, so new files show at once. It skips
hidden files and whatever is listed in `~/.config/linux-macos-ux/search-exclude`. To forget recent items, delete
`~/.cache/rofi3.druncache` (apps) or `~/.cache/linux-macos-ux/recent-files`.

## Clipboard history

Super+V lists the last 100 texts and 15 pictures you copied. Enter pastes, Alt+Enter only copies, Alt+Delete removes
one. The last rows pause recording and clear the list.

The history is kept in memory and is gone after you log out. Copies that a password manager marks as secret are left
out; KeePassXC marks them, but browser extensions usually cannot, so pause recording or remove those yourself.

## Snippets and emoji

Super+Shift+V lists saved pieces of text; Enter pastes one. To add one, copy the text and choose "Save the copied text as a
snippet". Each is a text file in `~/.config/linux-macos-ux/snippets`, where `{date}` and `{time}` stand for today's date and
the time. They are not encrypted, so do not keep passwords there.

Super+. finds an emoji or symbol by name, such as `rupee`, `arrow` or `smile`, and inserts it. Recent ones come first. Both
paste through the clipboard, so the text replaces what you copied last; Super+V still has that.

## App rules

Super+Shift+R sets how the app in front opens from now on: on which workspace, always at its present size and place, and
tiled or never tiled. A fixed place also means never tiled. When an app opens on another workspace, you are taken there.
"All apps with rules" removes them. The rules are KWin's own, so the settings show them too, under Window rules.

## Snap layouts

Super+Z shows eight layouts: halves, thirds, quarters and mixes of them. Click a place for the current window, or press
the layout's number and then the place's. Each place left over then offers your other windows; Enter or a click picks one,
Esc leaves the rest empty. Dragging the edge between snapped windows resizes the ones on both sides when you let go.

Add your own layouts in `~/.config/linux-macos-ux/snap-layouts`, one per line. Each place is x, y, width and height in
percent of the screen:

```
Reading: 0 0 70 100, 70 0 30 100
```

Drag a window to the middle of the top edge and the eight layouts appear there: drop it on a place. Letting go at the very
edge maximizes it, as before. `snapbar/` does this; to turn it off, untick "Snap layouts at the top edge" on the settings
page with Dwindle Tiling.

You can also drag a window with Shift held and drop it on a side of the screen. Near the top corner it takes the top
quarter, near the bottom corner the bottom quarter, and in between the whole side; the place lights up before you let go.
Dragging a snapped window away gives it back its old size.

Super+Shift+Z edits those zones. Zones that do not overlap also appear in Super+Z as "Your zones". To go back to halves
and quarters, press Super+Space and choose "Zones: halves and quarters". Do that too after connecting another screen.

With tiling on, a snapped window leaves the tiling; Super+Alt+F puts it back. The gap is the one set for tiling. While
Stage Manager is on, minimized windows are not offered. Super+Z needs the tiling script installed, but tiling can be off.

## Saved workspaces

Super+O saves the apps on this workspace with their places, and opens them again later: here if this workspace is empty,
otherwise on the first empty one. From a terminal: `bin/workspace save|open|edit|delete NAME`.

Terminals reopen in their folder and VS Code reopens its folder. Other apps open without their documents or tabs unless
you add a command: Alt+Enter in the list opens the file, where `"command": ["google-chrome", "--new-window",
"https://…"]` replaces `null`.

## Go to an app

Super+Alt+1 to 9 are the dock's apps in order. The key starts the app, brings it forward, or goes round its windows. To
choose the apps yourself, list their names, one per line, in `~/.config/linux-macos-ux/jump-apps`; `bin/jump --list`
shows the result.

## Quick settings and focus mode

Super+Esc opens volume, sound output, brightness of the laptop's own screen, Wi-Fi, Bluetooth, do not disturb, night
light and its warmth, the switches for this project's features, and lock, sleep, log out, restart and shut down. The
last three ask for a second click.

Super+Shift+F turns focus mode on or off: it dims every window but the current one and holds back notifications. Change
how dark under [Settings](#settings) > Window effects > Dim Inactive.

## Screenshots, text and recording

Super+Print offers:

- an area or the whole screen, to draw on (arrow, box, pen, text, blur), copy or save
- the text in an area, copied to the clipboard; it reads English
- the colour of a point, copied as for example `#0a84ff`; a lens helps to hit it
- a recording of an area or the screen, without sound; Super+Print again stops it
- an area or the whole screen after a delay, so you can first open a menu that should be in the picture

"Change the delay" sets the seconds, 1 to 600; it starts at 5 and is remembered. Alt+D starts any other row with that delay.
A number counts down in the corner and is not in the picture. Super+Print cancels it, unless a menu is open. After a delay,
open menus are closed once the picture is taken. For a recording you choose the area first. From a terminal or a key of your
own, use for example `bin/capture area --delay 10`.

Pictures go to the Pictures folder and recordings to Videos. Print, Alt+Print and Shift+Print still open Xfce's own
tool.

## Quick Look

Space in Thunar shows the selected file: pictures, text, code, PDF (the first 10 pages), video, sound, the contents of
archives and folders. Left and Right go to the next file, Enter opens it, Space or Esc closes it.

## Dock and Mac look

```bash
sudo apt install --no-install-recommends plank
scripts/install-mac-theme.sh     # WhiteSur, fixed versions, into your home folder
bin/dock on                      # or off, toggle, status
bin/dock autohide smart          # hide when any window needs the space; or app (only the current app), on (always), off (never)
bin/dock place left center       # bottom|top with left|center|right, left|right with top|center|bottom
bin/mac-look on                  # or on dark, off, toggle, status
bin/mac-look auto on 07:00 19:00 # light from the first time, dark from the second; or auto off
```

The gear in the search window has all of this too.

The dock replaces the bottom Xfce panel; `off` brings the panel back. `mac-look on` records the current theme, icons
and window buttons, and `off` restores them. Snap apps and apps that draw their own style may not follow the theme.

## Undo

To go back for now, run `bin/wm-switch xfwm4`; `bin/wm-switch kwin` returns.

To remove everything, run `linux-macos-ux undo`, or `scripts/undo.sh` in a clone. It says what it will do and asks first. It turns everything off, goes back to
xfwm4, and takes away the keys, search entries, KWin scripts, app rules, clipboard recorder and Quick Look. If it asks you to
close Thunar, do so and run it again. It keeps the packages, the WhiteSur files, KWin's own settings, and your snippets and
layouts in `~/.config/linux-macos-ux`. If tiling is on, windows stay where it put them.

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
| `answers/` | rofi add-on for sums and conversions |
| `packaging/` | `build-deb.sh VERSION` builds the `.deb` from the last commit into `dist/`; run it on Ubuntu 26.04 |

## Tests

```bash
node --test tiling/tests/logic.test.js stage/tests/logic.test.js
python3 tiling/tests/test_answer.py  # sums and conversions
python3 tiling/tests/live.py         # everything, in real KWin on private virtual displays; needs Xvfb and GTK 3
python3 tiling/tests/live.py stage   # only the named scenarios
python3 tiling/tests/extras.py       # clipboard, snap layouts, saved workspaces, app keys, panels, capture and Quick Look
```

`live.py` covers tiling, Stage Manager, the scratchpad and the workspace keys. In `extras.py`, stand-ins replace the
commands for sound, network and power, so it does not change yours. Both use the system Python because the GTK
bindings come from Ubuntu, and need nothing else.

## Wayland

Not tested. The tiling and Stage Manager scripts use only KWin's scripting API, so they are meant to carry over to a
Plasma Wayland session; the strip's window may need changes there. `bin/` is X11-only.
