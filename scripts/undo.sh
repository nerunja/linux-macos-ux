#!/usr/bin/env bash
# Take everything here off the desktop again and go back to xfwm4.
#   undo.sh         say what will happen, then ask
#   undo.sh --yes   without asking
# Your own things stay: snippets, layouts and choices in ~/.config/linux-macos-ux, saved backups, packages, WhiteSur.
set -uo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
. "$here/scripts/key.sh"
if plasma; then cat <<T
This will
  - turn off focus mode, the Mac look and the dock, and put Plasma's panel back
  - remove the keys, search entries, KWin scripts, app rules and Quick Look added from here
  - stop the mode icons and messages, and any timers
  - give back the keys that Plasma had before, such as Super+1 to 4
It keeps the packages, the WhiteSur theme files, your snippets and layouts, corners and workspaces, and this folder.
T
else cat <<T
This will
  - turn off focus mode, the Mac look and the dock, and bring the bottom panel back
  - go back to the xfwm4 window manager, now and at login
  - remove the keys, search entries, KWin scripts, app rules, clipboard recorder and Quick Look added from here
  - stop the mode icons and messages, and any timers
It keeps the packages, the WhiteSur theme files, your snippets and layouts, KWin's own settings, and this folder.
T
fi
if [ "${1:-}" != --yes ]; then
  read -r -p "Type yes to go on: " a
  [ "$a" = yes ] || { echo "Nothing was changed."; exit 1; }
fi
again=setup.sh; [ "$here" != /usr/lib/linux-macos-ux ] || again="linux-macos-ux setup"
bad=0
. "$here/scripts/thunar.sh"
step() { # what, command...
  local what="$1" out; shift
  if out="$("$@" 2>&1 </dev/null)"; then echo "ok    $what"; else echo "FAIL  $what: ${out##*$'\n'}"; bad=1; fi
}
keys() {
  local all path command
  all="$(xfconf-query -c xfce4-keyboard-shortcuts -lv)" || return 1
  while read -r path command; do
    case "$path $command" in
      "/commands/custom/"*" $here/bin/"* | "/commands/custom/"*linux-macos-ux*/bin/*) xfconf-query -c xfce4-keyboard-shortcuts -p "$path" -r || return 1 ;;
    esac
  done <<< "$all"
}
recorder() { rm -f "$cfg/autostart/lmux-clipboard.desktop"; stop_ours clipboard-watch "clipboard --watch"; }
modes() {
  rm -f "$cfg/autostart/lmux-modes.desktop"
  stop_ours modes
  systemctl --user stop 'lmux-timer-*.timer' 2>/dev/null || true
}
login() {
  # only if it is ours; the list is what Xfce ships
  xfconf-query -c xfce4-session -p /sessions/Failsafe/Client0_Command 2>/dev/null | grep -qF /bin/start-wm || return 0
  xfconf-query -c xfce4-session -p /sessions/Failsafe/Client0_Command -n -a -t string -s xfwm4 -t string -s --replace
}
thunar_() {
  local f="$cfg/Thunar"
  grep -qs lmux-quick-look "$f/uca.xml" "$f/accels.scm" || return 0
  thunar_stop || { echo "close the file manager's windows, then run this again"; return 1; }
  /usr/bin/python3 - "$f" <<'P'
import re, sys
def edit(path, change):
    text = open(path, encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(change(text))
edit(sys.argv[1] + "/uca.xml", lambda t: re.sub(r"<action>(?:(?!</action>).)*<unique-id>lmux-quick-look</unique-id>.*?</action>\n?", "", t, flags=re.S))
edit(sys.argv[1] + "/accels.scm", lambda t: "".join(l for l in t.splitlines(True) if "lmux-quick-look" not in l))
P
  local done=$?
  thunar_start
  return $done
}
scripts_() {
  local s
  for s in tiling desk stage snapbar; do
    kwriteconfig6 --file kwinrc --group Plugins --key "lmux-${s}Enabled" --delete ""
    rm -rf "${data:?}/kwin/scripts/lmux-$s"
  done
}
menu_() { rm -f "$data/kio/servicemenus/lmux-quick-look.desktop" "$cfg/linux-macos-ux/plasma"; }
xfce() { command -v xfconf-query >/dev/null; }   # may be missing where only Plasma is used
unload() {
  local s
  for s in stage tiling desk snapbar; do busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting unloadScript s "lmux-$s"; done
}
entries() { rm -f "$data"/applications/lmux-*.desktop "$data"/kglobalaccel/lmux-*.desktop && rm -rf "${data:?}/linux-macos-ux/rofi"; }

step "focus mode off" "$here/bin/focus-mode" off
step "automatic colours off" "$here/bin/mac-look" auto off
step "Mac look off" "$here/bin/mac-look" off
step "dock off" "$here/bin/dock" off
step "Dock zoom limit as it was" "$here/scripts/dock-zoom.sh" remove
step "app rules removed" "$here/bin/app-rules" --remove-all
step "clipboard recorder stopped" recorder
step "mode icons and timers stopped" modes
! xfce || step "keys removed" keys
! busctl --user status org.kde.kglobalaccel >/dev/null 2>&1 || step "KDE's keys given back" "$here/lib/plasma.py" undo
step "Dolphin menu removed" menu_
! command -v thunar >/dev/null || step "Quick Look removed from Thunar" thunar_
! xfce || step "xfwm4 at login" login
if plasma; then step "KWin scripts stopped" unload; else step "xfwm4 now" "$here/bin/wm-switch" xfwm4; fi
step "KWin scripts removed" scripts_
step "search entries removed" entries
if [ "$bad" = 0 ]; then echo "Done. To set it up again, run $again."; else echo "Some steps failed; it is safe to run this again."; exit 1; fi
