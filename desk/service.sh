#!/usr/bin/env bash
# Entry that lets the KWin script start the scratchpad terminal.
# Run it while the shortcut service is stopped.
set -euo pipefail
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
