# Guide

How each feature works, its keys and its limits. For an overview and setup, see the [README](../README.md).

This describes Xfce. On KDE Plasma with Wayland [a few things differ](../README.md#wayland).

Paths such as `bin/dock` are in a clone of the repository; with the package, use `linux-macos-ux dock`.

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
a dock-like strip at an edge of the screen; click one to bring it in. Switching by Alt+Tab, the dock or the panel works too.

[Settings](#settings) cover the mode at login, the edge (left, right, top or bottom), where the icons sit along it
(start, centre or end), window titles, icon size, strip size, when the stage strip hides and apps to leave alone.

[Quick settings](#quick-settings-and-focus-mode) (Super+Esc) has the everyday choices, and remembers them:

- **Stage uses:** the strip, or the Dock. With the Dock there is no strip; pick an app there to bring it in. Choosing it
  turns the Dock on if it is off, which hides the bottom panel. If the Dock is not running, the strip shows.
- **Stage strip side:** left, bottom or right. At first the strip keeps off the Dock's edge: with the Dock at the bottom it goes
  left, and with the Dock at a side it goes to the bottom, moving by itself when the Dock does. Pick the Dock's own edge
  and the two share it, side by side in one row. The picks for "Dock at the bottom" and "Dock at a side" are remembered
  separately.
- **Drag the strip** along its edge with the mouse to put it anywhere; a click still picks an app. The spot is remembered
  for each edge, and dropping it near the middle centres it again. Beside the Dock it never covers it: it slides just
  clear, and gets shorter if there is no room on either side.
- On the Dock's own edge the strip is drawn like the Dock: same height, colour, transparency, corners, icon spacing and
  running marks. It reads them off the Dock, so a new size or theme shows on both.
- **Stage strip hides:** never, when a window needs the space, or always until the pointer touches the edge.
- **Dock side** and **Dock hides** do the same for the Dock, and **Dock position** moves it along its edge. You
  can also hold Ctrl and drag the Dock itself; near the middle it snaps back to the centre. While the Dock is
  hidden a slim blue line marks the stretch of edge that brings it out, and moving the slider shows the Dock for a
  moment. Drag without
  Ctrl and a message reminds you of it, at most once a minute (unless mode messages are off).
- **Dock icons** and **Stage strip icons** set each icon size. With **Link** on (as at first) the two move together to
  the same value, and a new size from Plank's own preferences carries over to the strip. **Dock zoom** and **Stage strip zoom** have their own **Link** button, on at first like the icons'; with it on, both take
  the same value and stop at the Dock's limit. Each is how much
  the icon under the pointer grows, from 100% (not at all). The strip goes to 600%, the Dock to 280%; past that Plank
  cuts its icons off. (Plank's own limit is 200%. Setup raises it for you alone, with `scripts/dock-zoom.sh`. It takes
  effect when Plank next starts. If a Plank update brings new settings, run setup again.)

The strip acts like a second dock: icons magnify under the pointer, the window's name shows beside it, a dot marks each
running app, and the colours follow the desktop theme. Plasma keeps the strip's own colours, the sliders there set
the strip only, and a strip sharing the Dock's edge is not moved clear of it.

- The strip shows each app's icon and number of windows, not a live preview. It is as wide as the icons need: 72 pixels
  at first, or 110 with titles on. A strip that hides leaves the whole screen to your windows; with tiling on, one that
  hides when needed is mostly hidden, because tiled windows fill the screen.
- A panel or dock that keeps space for itself is left clear.
- When the centred app's last window closes, the app used before it comes in.
- All-windows views, such as the top-left corner, still show the waiting apps.
- Waiting apps are minimised, so they stay in the panel's window list. Turning it off brings them back and returns
  windows it moved to their old place.
- With tiling on, the centred app's windows are tiled beside the strip.
- It works on one screen. If KWin crashes while it is on, waiting windows stay minimised; open them from the panel.

## Scratchpad, workspace keys and shortcut list

| Keys | Action |
|---|---|
| Super+S | Show or hide the scratchpad, whichever window is active; the first press opens a terminal in it |
| Super+Shift+S | Put the current window in the scratchpad, or take it out |
| Super+1 to 4 | Go to a workspace |
| Super+Shift+1 to 4 | Go there and take the current window |
| Super+K | Searchable list of all shortcuts (`bin/shortcuts --print` for the terminal) |

A window in the scratchpad stays above all others, on every workspace, so windows you switch to can open behind it.
If you put one there by mistake, click it and press Super+Shift+S again. A [message](#modes-icons-and-messages) says when a window goes in or out.

The scratchpad holds one window. Super+Shift+number assumes a US keyboard layout. If KWin restarts, a scratchpad
terminal is picked up again; any other window stays on all workspaces and above others until changed by hand
(Alt+F8, Alt+F12).

## Modes: icons and messages

The panel shows an icon for each of these while it is on, for the workspace you are on: Stage Manager, tiling and the scratchpad. Point
at an icon for its name and state; click it for quick settings. A **Quick settings** icon, drawn as three sliders, is
there all the time, so they are one click away with every mode off too.

Large text in the centre of the screen says when you switch one of them, and which key undoes it. It never takes the keyboard, and clicks go
through it. Super+S, which only shows or hides the scratchpad, says nothing. To get small notifications instead, or none, press Super+Space,
click the gear and choose Messages, or run `bin/modes --messages big|small|off`.

Both come from `bin/modes`, a small program that starts at login and sleeps until a mode changes.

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
need the internet. After an update of rofi answers and timers stop until `answers/install.sh` is run again.

The search also does things: type `tile`, `stage`, `scratchpad`, `do not disturb`, `night light`, `dark`, `light`, `lock`, `sleep` or
`log out`. Log out opens the desktop's own window, which asks first. The two Mac look entries turn the Mac look on, and keep those colours
in the evening too.

### Timers

Type a time and a name in the app search and press Enter: `10 min tea`, `1h 30m`, `at 15:30 call` or `at 3pm`. When it is over, you get the
large message and a notification that stays until you close it. Search for `timers` to see them, and to stop one with Enter.

Logging out or restarting ends them. If the computer is asleep at the time, the message comes when it wakes up.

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
last three ask for a second click. With the dock on, you also choose there which edge it is on and when it hides: never, when a
window needs the space, or always. The dock remembers this when you turn it off and on. The rows for
[Stage Manager](#stage-manager) set what it switches with, where its strip goes and when that hides. The Tiling buttons set how the current workspace is tiled: off, all apps, or only
the app you were in. The button below shows or hides the scratchpad, or opens a terminal in an empty one;
showing it closes the panel. `bin/quick-settings --status` prints both.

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
