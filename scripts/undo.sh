#!/usr/bin/env bash
# Take everything here off the desktop again and go back to xfwm4.
#   undo.sh         say what will happen, then ask
#   undo.sh --yes   without asking
# Your own things stay: snippets, layouts and choices in ~/.config/linux-macos-ux, saved backups, packages, WhiteSur.
set -uo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
cat <<T
This will
  - turn off focus mode, the Mac look and the dock, and bring the bottom panel back
  - go back to the xfwm4 window manager, now and at login
  - remove the keys, search entries, KWin scripts, app rules, clipboard recorder and Quick Look added from here
It keeps the packages, the WhiteSur theme files, your snippets and layouts, KWin's own settings, and this folder.
T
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
recorder() {
  local lock="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/linux-macos-ux/clipboard-watch.lock" pid
  rm -f "$cfg/autostart/lmux-clipboard.desktop"
  [ -s "$lock" ] || return 0
  pid="$(cat "$lock")"
  if tr '\0' ' ' 2>/dev/null < "/proc/$pid/cmdline" | grep -q 'bin/clipboard --watch'; then kill "$pid"; fi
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
entries() { rm -f "$data"/applications/lmux-*.desktop "$data"/kglobalaccel/lmux-*.desktop && rm -rf "${data:?}/linux-macos-ux/rofi"; }

step "focus mode off" "$here/bin/focus-mode" off
step "automatic colours off" "$here/bin/mac-look" auto off
step "Mac look off" "$here/bin/mac-look" off
step "dock off" "$here/bin/dock" off
step "app rules removed" "$here/bin/app-rules" --remove-all
step "clipboard recorder stopped" recorder
step "keys removed" keys
step "Quick Look removed from Thunar" thunar_
step "xfwm4 at login" login
step "xfwm4 now" "$here/bin/wm-switch" xfwm4
step "KWin scripts removed" scripts_
step "search entries removed" entries
if [ "$bad" = 0 ]; then echo "Done. To set it up again, run $again."; else echo "Some steps failed; it is safe to run this again."; exit 1; fi
