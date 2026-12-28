#!/usr/bin/env bash
# Who opens the menu on a plain Super tap.
#   kwin   KDE's shortcut service, so Super combinations reach KWin
#   xfce   Xfce, as Xubuntu ships it (use with xfwm4)
#   service [command]   only write the service's entry
#   open   open the menu of the desktop in use; the entry is there in a Plasma session too
# Xfce's own binding grabs Super and swallows KWin's Super shortcuts.
set -euo pipefail
name=lmux-menu.desktop
cmd=xfce4-popup-whiskermenu
self="$(realpath "$0")"
keys() { # set | clear
  local k p
  for k in Super_L Super_R; do
    p="/commands/custom/$k"
    if [ "$1" = set ]; then
      xfconf-query -c xfce4-keyboard-shortcuts -p "$p" -n -t string -s "$cmd"
    elif [ "$(xfconf-query -c xfce4-keyboard-shortcuts -p "$p" 2>/dev/null || true)" = "$cmd" ]; then
      xfconf-query -c xfce4-keyboard-shortcuts -p "$p" -r
    fi
  done
}
service() {
  local dir="${XDG_DATA_HOME:-$HOME/.local/share}/kglobalaccel"
  mkdir -p "$dir"
  printf '[Desktop Entry]\nType=Application\nName=Applications menu\nExec=%s\nNoDisplay=true\nX-KDE-Shortcuts=Meta\n' "$1" > "$dir/$name"
  chmod +x "$dir/$name"
  kwriteconfig6 --file kglobalshortcutsrc --group services --group "$name" --key _launch Meta
}
case "${1:-}" in
  open)
    if [[ "${XDG_CURRENT_DESKTOP:-}" = *KDE* ]]; then exec busctl --user call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell activateLauncherMenu
    else exec "$cmd"; fi ;;
  kwin) service "$self open"; keys clear ;;
  xfce) keys set ;;
  service) service "${2:-$self open}" ;;
  *) echo "Usage: super-menu.sh kwin|xfce" >&2; exit 2 ;;
esac
