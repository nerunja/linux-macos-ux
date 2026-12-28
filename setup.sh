#!/usr/bin/env bash
# Set everything up on this computer: packages, KWin, keys, search and the rest. Safe to run again.
#   ./setup.sh            asks before each choice
#   ./setup.sh --yes      asks nothing (sudo may still want your password); leaves out the dock and Mac look
#   ./setup.sh --dock --mac-look      turn these on without asking; --mac-look=dark for the dark one
#   ./setup.sh --check    only say what is missing; changes nothing
# Run it in a terminal on the Xubuntu desktop, as yourself. Settings you changed after an earlier run are kept.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
yes=0 check=0 dock=ask look=ask
for a in "$@"; do
  case "$a" in
    --yes) yes=1 ;;
    --check) check=1 ;;
    --dock) dock=1 ;;
    --mac-look|--mac-look=light) look=light ;;
    --mac-look=dark) look=dark ;;
    -h|--help) sed -n '2,7s/^# \{0,1\}//p' "$0"; exit 0 ;;
    *) echo "Unknown option: $a (see --help)" >&2; exit 2 ;;
  esac
done

packages=(
  # window manager, its settings pages and border styles
  kwin-x11 kglobalacceld kwin-style-aurorae kwin-style-breeze systemsettings libkf6config-bin milou
  qml6-module-org-kde-kcmutils qml6-module-org-kde-kitemmodels qml6-module-org-kde-newstuff qml6-module-qtquick-dialogs
  # search, menus and panels
  rofi xclip python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 libxtst6 libnotify-bin libglib2.0-bin
  fonts-noto-color-emoji xdg-utils procps x11-utils x11-xserver-utils
  # quick settings
  pavucontrol nm-connection-editor blueman wireplumber
  # Quick Look, text from the screen and recording
  gir1.2-gtksource-4 gir1.2-gstreamer-1.0 gstreamer1.0-gtk3 gstreamer1.0-plugins-base gstreamer1.0-plugins-good
  gstreamer1.0-libav poppler-utils unzip ffmpeg tesseract-ocr tesseract-ocr-eng
  # to build the answers row in the search
  gcc libc6-dev pkgconf libglib2.0-dev libcairo2-dev
)
die() { echo "$*" >&2; exit 1; }
say() { printf '\n== %s\n' "$*"; }
notes=()
step() { # what, command...    a step that fails is listed at the end; the others still run
  local what="$1"; shift
  "$@" || notes+=("$what did not finish; see its message above")
}
ask() { local a; [ "$yes" = 0 ] || return 1; read -r -p "$1 [y/N] " a && [[ "$a" = [yY]* ]]; }
missing() { local p; for p in "$@"; do [ "$(dpkg-query -W -f '${db:Status-Status}' "$p" 2>/dev/null)" = installed ] || echo "$p"; done; }
kwin_runs() { busctl --user status org.kde.KWin >/dev/null 2>&1; }
login_command() { xfconf-query -c xfce4-session -p /sessions/Failsafe/Client0_Command 2>/dev/null | tail -n +3; }
at_login() { login_command | grep -qxF "$here/bin/start-wm"; }

[ "$(id -u)" != 0 ] || die "Run this as yourself, not with sudo. It asks for your password when it installs packages."
command -v apt-get >/dev/null || die "This needs Xubuntu (apt was not found)."
[ -n "${DISPLAY:-}" ] && [ "${XDG_SESSION_TYPE:-x11}" != wayland ] || die "Run this in a terminal on the desktop, in an X11 session."
[[ "${XDG_CURRENT_DESKTOP:-}" = *XFCE* ]] || die "This desktop is not Xfce."

mapfile -t need < <(missing "${packages[@]}")
if [ "$check" = 1 ]; then
  if [ "${#need[@]}" -gt 0 ]; then echo "Packages to install: ${need[*]}"; else echo "Packages: all installed"; fi
  if kwin_runs; then echo "KWin: running"; else echo "KWin: not running"; fi
  if at_login; then echo "Login: starts KWin from $here"; else echo "Login: $(login_command | head -1), so setup has not finished here"; fi
  exit 0
fi

if [ "$yes" = 0 ]; then
  [ "$dock" != ask ] || ! ask "Use a macOS-style dock?" || dock=1
  [ "$look" != ask ] || ! ask "Use the macOS look (downloads the WhiteSur theme from GitHub)?" || look=light
fi
[ "$dock" != 1 ] || packages+=(plank)
[ "$look" = ask ] || packages+=(git xz-utils)
mapfile -t need < <(missing "${packages[@]}")

if [ "${#need[@]}" -gt 0 ]; then
  say "Packages: ${need[*]}"
  sudo apt-get update || echo "The package lists could not all be refreshed; going on with what is there." >&2
  for p in "${need[@]}"; do
    apt-cache show "$p" >/dev/null 2>&1 || die "Ubuntu has no package called $p here. This was made for Ubuntu 26.04; this is $(. /etc/os-release; echo "$PRETTY_NAME")."
  done
  opts=(); [ "$yes" = 0 ] || opts=(-y)
  sudo apt-get install --no-install-recommends "${opts[@]}" "${need[@]}" || die "The packages were not installed, so nothing was changed. Run this again to go on."
fi

# The login command is set last, so it tells whether an earlier run got to the end. If so, your own changes to corners,
# workspaces and window keys are left alone.
first=1; ! at_login || first=0
if [ "$first" = 1 ]; then
  say "Saving your current settings"
  "$here/scripts/backup.sh" || die "The settings could not be saved, so nothing was changed."
fi

if ! kwin_runs; then
  say "Starting KWin"
  if [ "$yes" = 0 ] && [ "$first" = 1 ]; then
    "$here/scripts/trial-kwin.sh" || die "KWin was not started."
  else
    [ "$first" = 0 ] || "$here/scripts/configure-kwin.sh" || die "KWin could not be configured."
    "$here/bin/wm-switch" kwin
  fi
  for _ in $(seq 20); do ! kwin_runs || break; sleep .5; done
  kwin_runs || die "You are on xfwm4, and nothing starts KWin at login. Run this again to try once more."
  sleep 2
fi
mkdir -p "$cfg/linux-macos-ux"
echo kwin > "$cfg/linux-macos-ux/wm"

say "Window features"
[ "$first" = 0 ] || step "Window keys" "$here/scripts/configure-shortcuts.sh"
for s in tiling desk stage snapbar; do step "$s" "$here/$s/install.sh"; done

say "Search, keys and tools"
step "Search" "$here/scripts/setup-search.sh"
step "Sums in the search" "$here/answers/install.sh"
# Thunar's background process rewrites its key file when it ends, so Quick Look needs it stopped for a moment.
thunar=0
thunar_windows() {
  /usr/bin/python3 - 2>/dev/null <<'P'
import sys, gi
gi.require_version("Wnck", "3.0")
from gi.repository import Wnck
s = Wnck.Screen.get_default(); s.force_update()
sys.exit(0 if any((w.get_class_group_name() or "").lower() == "thunar" for w in s.get_windows()) else 1)
P
}
if pgrep -u "$UID" -x -i thunar >/dev/null && ! grep -qs 'uca-action-lmux-quick-look" "space"' "$cfg/Thunar/accels.scm"; then
  if thunar_windows && [ "$yes" = 0 ]; then read -r -p "Close the file manager's windows, then press Enter. " _; fi
  if ! thunar_windows; then
    thunar=1; thunar -q
    for _ in $(seq 20); do pgrep -u "$UID" -x -i thunar >/dev/null || break; sleep .25; done
  fi
fi
step "Keys and tools" "$here/scripts/setup-extras.sh"
[ "$thunar" = 0 ] || setsid -f thunar --daemon >/dev/null 2>&1 </dev/null

if [ "$dock" = 1 ]; then say "Dock"; step "The dock" "$here/bin/dock" on; fi
if [ "$look" != ask ]; then
  say "Mac look"
  if [ -d "$data/themes/WhiteSur-Light" ] || "$here/scripts/install-mac-theme.sh"; then step "The Mac look" "$here/bin/mac-look" on "$look"
  else notes+=("The WhiteSur theme was not downloaded"); fi
fi

say "At login"
now="$(login_command | head -1)"
case "$now" in
  xfwm4|*/bin/start-wm)
    xfconf-query -c xfce4-session -p /sessions/Failsafe/Client0_Command -n -a -t string -s "$here/bin/start-wm" ||
      notes+=("KWin will not start at login; run this again") ;;
  *) notes+=("Login starts '$now' rather than xfwm4, so that was left alone and KWin will not start by itself") ;;
esac
if [ "$(xfconf-query -c xfce4-session -p /general/SaveOnExit 2>/dev/null)" = true ]; then
  notes+=("Xfce saves your session at logout, which can bring xfwm4 back. Turn off 'Automatically save session on logout' in Session and Startup")
fi
if [ "${#notes[@]}" -gt 0 ]; then
  echo "Done, except for:"
  printf '  - %s\n' "${notes[@]}"
  echo "It is safe to run this again."
  exit 1
fi
echo "Done. Super+Space searches, Super+K lists the keys. Keep this folder: the desktop runs from it."
echo "To go back: scripts/undo.sh"
