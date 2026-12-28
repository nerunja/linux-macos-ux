#!/usr/bin/env bash
# KWin shortcuts: keep the xfwm4 keys and avoid Xfce's own. Needs KWin running.
set -euo pipefail
M=$((0x10000000)); C=$((0x04000000)); A=$((0x08000000))
F() { echo $((0x01000030 + $1 - 1)); }
Left=$((0x01000012)); Up=$((0x01000013)); Right=$((0x01000014)); Down=$((0x01000015))
bind() { # action, then zero or more key codes
  local action="$1"; shift
  local args=() k
  for k in "$@"; do args+=(4 "$k" 0 0 0); done
  busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel \
    setForeignShortcutKeys 'asa(ai)' 4 kwin "$action" KWin "$action" "$#" "${args[@]}" >/dev/null
}
bind Overview                                   # Super+W opens the browser in Xfce
bind "Edit Tiles" $((M + 0x02000000 + 0x5a))    # Super+Shift+Z; Super+T opens a terminal in Xfce, Super+Z is bin/snap
for n in 1 2 3 4; do bind "Switch to Desktop $n" $((M + 0x30 + n)) $((C + $(F "$n"))); done
bind "Window Maximize" $((M + 0x01000016)) $((A + $(F 7)))
bind "Window Minimize" $((M + 0x01000017)) $((A + $(F 9)))
bind "Window Operations Menu" $((A + 0x20))     # Alt+F3 is the app finder in Xfce
bind "Window Fullscreen" $((A + $(F 11)))
bind "Window Above Other Windows" $((A + $(F 12)))
bind "Window On All Desktops" $((A + $(F 8)))
bind "Switch One Desktop to the Left" $((M + C + Left)) $((C + A + Left))
bind "Switch One Desktop to the Right" $((M + C + Right)) $((C + A + Right))
bind "Switch One Desktop Up" $((M + C + Up)) $((C + A + Up))
bind "Switch One Desktop Down" $((M + C + Down)) $((C + A + Down))
