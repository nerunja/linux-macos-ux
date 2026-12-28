#!/usr/bin/env bash
# Entry that lets the KWin script start the scratchpad terminal.
# Run it while the shortcut service is stopped.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
. "$here/scripts/key.sh"
if plasma; then
  # On Wayland neither terminal can be given a class, so the script knows it by its title
  terminal="xfce4-terminal --disable-server --title=Scratchpad"
  ! command -v konsole >/dev/null || terminal="konsole --separate -p LocalTabTitleFormat=Scratchpad -p RemoteTabTitleFormat=Scratchpad"
  "$here/lib/plasma.py" entry lmux-scratchpad.desktop "Scratchpad terminal" "${1:-$terminal}"
  exit 0
fi
dir="${XDG_DATA_HOME:-$HOME/.local/share}/kglobalaccel"
mkdir -p "$dir"
cat > "$dir/lmux-scratchpad.desktop" <<D
[Desktop Entry]
Type=Application
Name=Scratchpad terminal
Exec=${1:-xfce4-terminal --disable-server --class=lmux-scratchpad --title=Scratchpad}
NoDisplay=true
D
kwriteconfig6 --file kglobalshortcutsrc --group services --group lmux-scratchpad.desktop --key _launch none
