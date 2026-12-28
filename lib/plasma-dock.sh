#!/usr/bin/env bash
# The dock on KDE Plasma: Crystal Dock at the bottom, with Plasma's own panel moved to the top. Called by bin/dock.
set -euo pipefail
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
state="$cfg/linux-macos-ux/dock-plasma"   # Plasma's panels that were moved; exists only while the dock is on
autostart="$cfg/autostart/lmux-dock-plasma.desktop"
conf="$cfg/crystal-dock/KDE/panel_1.conf"
edges=(top bottom left right)             # as Crystal Dock numbers them
is_on() { [ -e "$state" ]; }
have() { command -v crystal-dock >/dev/null || { echo "Install the dock first: sudo apt install --no-install-recommends crystal-dock" >&2; exit 1; }; }
get() { sed -n "s/^$1=//p" "$conf" 2>/dev/null | head -1; }
stop() { pkill -u "$UID" -x crystal-dock || true; for _ in $(seq 20); do pgrep -u "$UID" -x crystal-dock >/dev/null || break; sleep .1; done; }
start() { setsid -f crystal-dock >/dev/null 2>&1 </dev/null; }
set_() { # key, value; it writes its file when it ends and reads it when it starts
  stop
  sed -i "s/^$1=.*/$1=$2/" "$conf"
  ! is_on || start
}
shell_() { busctl --user --json=short call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s "$1" | sed 's/.*\["\(.*\)"\].*/\1/'; }
panels() { shell_ "panels().forEach(function(p){if(p.location=='bottom')print(p.id+' ')})"; }
move() { # where to
  local ids; ids="$(tr -s ' \n' ',' < "$state" | sed 's/^,//; s/,$//')"
  [ -z "$ids" ] || shell_ "[$ids].forEach(function(i){var p=panelById(i);if(p)p.location='$1'})" >/dev/null
}
first() { # first run only, so your own dock is never touched
  local app f dir apps=""
  [ ! -e "$conf" ] || return 0
  dir="$(dirname "$conf")"; mkdir -p "$dir"
  for app in org.kde.dolphin thunar google-chrome firefox firefox_firefox org.kde.konsole xfce4-terminal code_code com.anthropic.Claude; do
    for f in "$HOME/.local/share/applications" /usr/share/applications /var/lib/snapd/desktop/applications; do
      [ ! -e "$f/$app.desktop" ] || { apps+="$app;"; break; }
    done
  done
  cat > "$conf" <<C
[General]
autoHide=false
launchers="${apps}separator"
position=1
screen=0
showApplicationMenu=true
showBatteryIndicator=false
showClock=false
showKeyboardLayout=false
showPager=false
showTaskManager=true
showTrash=true
showVersionChecker=false
showVolumeControl=false
showWifiManager=false
visibility=0
C
  [ -e "$dir/appearance.conf" ] || printf '[General]\nmaximumIconSize=96\nminimumIconSize=48\npanelStyle=6\n' > "$dir/appearance.conf"
}
on() {
  have
  if ! is_on; then
    first
    mkdir -p "$(dirname "$state")" "$(dirname "$autostart")"
    panels > "$state"
    [ "$(get position)" = 0 ] || move top
    printf '[Desktop Entry]\nType=Application\nName=Dock\nExec=crystal-dock\nOnlyShowIn=KDE;\n' > "$autostart"
  fi
  pgrep -u "$UID" -x crystal-dock >/dev/null || start
  echo "Dock is on."
}
off() {
  rm -f "$autostart"
  if is_on; then stop; move bottom; rm -f "$state"; fi
  echo "Dock is off."
}
place() { # edge
  local i
  for i in 0 1 2 3; do
    [ "${edges[$i]}" = "$1" ] || continue
    [ "${2:-center}" = center ] || echo "This dock is always in the middle of its edge." >&2
    set_ position "$i"
    ! is_on || if [ "$1" = top ]; then move bottom; else move top; fi
    echo "Dock is at the $1."; return
  done
  echo "Usage: dock place bottom|top|left|right" >&2; exit 2
}
case "${1:-}" in
  on) on ;;
  off) off ;;
  toggle) if is_on; then off; else on; fi ;;
  status) if is_on; then echo on; else echo off; fi ;;
  settings) notify-send -a linux-macos-ux -i user-desktop "Dock" "Right-click an empty part of the dock for its settings." ;;
  restart) if is_on; then stop; start; fi ;;
  autohide|place) have; first ;;&
  autohide)
    case "${2:-}" in
      "") case "$(get visibility)" in 1) echo on ;; 3) echo smart ;; *) echo off ;; esac ;;
      on) set_ visibility 1 ;;
      smart|app) set_ visibility 3 ;;
      off) set_ visibility 0 ;;
      *) echo "Usage: dock autohide on|smart|off" >&2; exit 2 ;;
    esac ;;
  place) if [ -z "${2:-}" ]; then echo "${edges[$(get position)]} center"; else place "$2" "${3:-center}"; fi ;;
  *) echo "Usage: dock on|off|toggle|status|settings|autohide on|smart|off|place EDGE" >&2; exit 2 ;;
esac
