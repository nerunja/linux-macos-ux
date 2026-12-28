#!/usr/bin/env bash
# Try KWin in the running session. Returns to xfwm4 unless confirmed in time.
# Nothing here changes which window manager starts at login.
set -euo pipefail
seconds="${1:-60}"
command -v kwin_x11 >/dev/null || { echo "kwin_x11 is not installed" >&2; exit 1; }
[ "${XDG_SESSION_TYPE:-}" = x11 ] || { echo "Run this in the X11 session" >&2; exit 1; }
logdir="${XDG_STATE_HOME:-$HOME/.local/state}/linux-macos-ux"
mkdir -p "$logdir"
done_=0
here="$(cd "$(dirname "$0")" && pwd)"
workspaces="$(xfconf-query -c xfwm4 -p /general/workspace_count 2>/dev/null || echo 1)"
"$here/configure-kwin.sh"
"$here/super-menu.sh" kwin
# Shortcut service: its autostart entry is for KDE sessions only.
systemctl --user start plasma-kglobalaccel.service || echo "Warning: KDE shortcuts unavailable" >&2
restore() {
  [ "$done_" = 1 ] && return
  done_=1
  setsid -f xfwm4 --replace >"$logdir/xfwm4.log" 2>&1 </dev/null
  sleep 2
  xfconf-query -c xfwm4 -p /general/workspace_count -n -t int -s "$workspaces"
  "$here/super-menu.sh" xfce
  systemctl --user stop plasma-kglobalaccel.service || true
  echo "Back on xfwm4."
}
trap restore EXIT
trap 'exit 1' INT TERM HUP
setsid kwin_x11 --replace >"$logdir/kwin-trial.log" 2>&1 </dev/null &
pid=$!
sleep 4
kill -0 "$pid" 2>/dev/null || { echo "KWin exited early; see $logdir/kwin-trial.log" >&2; exit 1; }
echo "KWin is running. Check that windows move, resize and have borders."
if read -r -t "$seconds" -p "Press Enter within ${seconds}s to KEEP KWin, or type q and Enter to go back: " a \
   && [ "$a" != q ] && kill -0 "$pid" 2>/dev/null; then
  done_=1
  echo "Staying on KWin until you log out. To go back: xfwm4 --replace & disown"
else
  echo
fi
