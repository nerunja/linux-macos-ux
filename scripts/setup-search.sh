#!/usr/bin/env bash
# Install the search theme. Bind search to Super+Space and the shortcut list to Super+K, through Xfce.
set -euo pipefail
command -v rofi >/dev/null || { echo "Install rofi first: sudo apt install rofi" >&2; exit 1; }
here="$(cd "$(dirname "$0")/.." && pwd)"
theme="${XDG_CONFIG_HOME:-$HOME/.config}/linux-macos-ux/spotlight.rasi"
install -Dm644 "$here/config/rofi/spotlight.rasi" "$theme"
install -m644 "$here/config/rofi/shortcuts.rasi" "$(dirname "$theme")/shortcuts.rasi"
bind() { # key, command
  local path="/commands/custom/$1" old
  old="$(xfconf-query -c xfce4-keyboard-shortcuts -p "$path" 2>/dev/null || true)"
  if [ -n "$old" ] && [ "$old" != "$2" ] && [ "$old" != "rofi -show combi -theme $theme" ]; then
    echo "$1 already runs: $old. Not changed." >&2; return 1
  fi
  xfconf-query -c xfce4-keyboard-shortcuts -p "$path" -n -t string -s "$2"
}
bind '<Super>space' "$here/bin/spotlight"
bind '<Super>k' "$here/bin/shortcuts"
echo "Ready: Super+Space to search, Super+K for the shortcut list."
