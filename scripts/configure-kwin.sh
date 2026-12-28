#!/usr/bin/env bash
# Hot corners and workspaces for KWin. Safe to run again.
# Corner numbers: 1 top-right, 3 bottom-right, 5 bottom-left, 7 top-left, 9 none.
set -euo pipefail
set_() { kwriteconfig6 --file kwinrc --group "$1" --key "$2" "$3"; }
. "$(dirname "$0")/key.sh"
if plasma; then
  s=(org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager)
  n="$(busctl --user get-property "${s[@]}" count)"; n="${n#u }"
  # a new Plasma has only one; Super+1 to 4 need four
  [ "$n" -gt 1 ] || for i in 2 3 4; do busctl --user call "${s[@]}" createDesktop us $((i - 1)) "Desktop $i"; done
else
workspaces="$(xfconf-query -c xfwm4 -p /general/workspace_count 2>/dev/null || echo 1)"
[ "$workspaces" -gt 1 ] || workspaces=4         # a new Xubuntu has only one; Super+1 to 4 need four
set_ Desktops Number "$workspaces"
fi
set_ Effect-overview BorderActivate 7          # all windows
set_ Effect-windowview BorderActivateClass 1   # current app's windows
set_ ElectricBorders BottomLeft ShowDesktop
set_ Effect-overview GridBorderActivate 3      # workspaces grid
set_ Windows ElectricBorderDelay 150
set_ Windows ElectricBorderCooldown 350
! plasma || busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure
