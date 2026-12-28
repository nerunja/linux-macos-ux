#!/usr/bin/env bash
# Install the search theme. Bind search to Super+Space and the shortcut list to Super+K, through Xfce.
set -euo pipefail
command -v rofi >/dev/null || { echo "Install rofi first: sudo apt install rofi" >&2; exit 1; }
here="$(cd "$(dirname "$0")/.." && pwd)"
theme="${XDG_CONFIG_HOME:-$HOME/.config}/linux-macos-ux/spotlight.rasi"
install -Dm644 "$here/config/rofi/spotlight.rasi" "$theme"
for f in shortcuts files; do install -m644 "$here/config/rofi/$f.rasi" "$(dirname "$theme")/$f.rasi"; done
exclude="$(dirname "$theme")/search-exclude"
[ -e "$exclude" ] || install -m644 "$here/config/search-exclude" "$exclude"   # yours to edit
. "$here/scripts/key.sh"
old="$(xfconf-query -c xfce4-keyboard-shortcuts -p '/commands/custom/<Super>space' 2>/dev/null || true)"
if [ "$old" = "rofi -show combi -theme $theme" ]; then xfconf-query -c xfce4-keyboard-shortcuts -p '/commands/custom/<Super>space' -r; fi  # an early version
key '<Super>space' "$here/bin/spotlight"
key '<Shift><Super>space' "$here/bin/spotlight --files"
key '<Super>k' "$here/bin/shortcuts"
echo "Ready: Super+Space to search apps, Super+Shift+Space for files, Super+K for the shortcut list."
