# linux-macos-ux

macOS-style window features on Xubuntu: Xfce for the panels and menu, KWin (X11) as the window manager.

## Setup

```bash
sudo apt install --no-install-recommends kwin-x11 kwin-style-aurorae kwin-style-breeze systemsettings \
  libkf6config-bin milou qml6-module-org-kde-kcmutils qml6-module-org-kde-kitemmodels \
  qml6-module-org-kde-newstuff qml6-module-qtquick-dialogs rofi
scripts/backup.sh              # save current settings outside the repo
scripts/trial-kwin.sh          # try KWin; returns to xfwm4 unless confirmed
scripts/configure-shortcuts.sh # needs KWin running
scripts/setup-search.sh        # Super+Space and Super+K
tiling/install.sh
desk/install.sh
bin/wm-switch kwin             # now and at login
```

Login uses `bin/start-wm`, set as the first client of the Xfce failsafe session. It falls back to xfwm4 if KWin
is missing or crashes. `bin/wm-switch xfwm4` goes back.

A tap on Super still opens the Whisker menu, but KDE's shortcut service handles it (`scripts/super-menu.sh`).
Xfce's own binding for Super swallows KWin's Super shortcuts. Switching to xfwm4 restores it.

## Hot corners

Top-left: all windows. Top-right: current app's windows. Bottom-left: show desktop. Bottom-right: workspaces.
Change them in `systemsettings` under Screen Edges, or in `scripts/configure-kwin.sh`.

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

Settings: `systemsettings` > KWin Scripts > Dwindle Tiling. They cover the mode at login (off, all apps, or per
workspace), what happens to other apps, gap, split and apps never to tile. Changes apply
as soon as you press Apply.

Limits: original window positions are kept in memory, so they are lost if KWin restarts while tiling is on. Apps
with a large minimum size can overlap their neighbours.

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

Super+Space (`bin/spotlight`) searches apps and open windows. The last 25 apps opened from it are listed first,
most recent at the top. To forget them, delete `~/.cache/rofi3.druncache`.

## Tests

```bash
node --test tiling/tests/logic.test.js
python3 tiling/tests/live.py   # real KWin on a private virtual display; needs Xvfb and GTK 3
```

`live.py` uses the system Python because the GTK bindings come from Ubuntu. It has no other dependencies.

## Wayland

Not tested. The tiling script uses only KWin's scripting API, so it is meant to carry over to a Plasma Wayland
session. `bin/` is X11-only.
