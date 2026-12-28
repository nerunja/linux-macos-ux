#!/usr/bin/env bash
# Set everything up on this computer: packages, KWin, keys, search and the rest. Safe to run again.
#   ./setup.sh            asks before each choice
#   ./setup.sh --yes      asks nothing (sudo may still want your password); leaves out the dock and Mac look
#   ./setup.sh --dock --mac-look      turn these on without asking; --mac-look=dark for the dark one
#   ./setup.sh --check    only say what is missing; changes nothing
# Run it in a terminal on the desktop, as yourself: Xubuntu, or KDE Plasma on Wayland. With both, run it once in each. Settings you changed after an earlier run are kept.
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
    -h|--help) sed -n '2,8s/^# \{0,1\}//p' "$0"; exit 0 ;;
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
)
# On Plasma, KWin and its settings are part of the desktop.
plasma_packages=(
  kwin-style-aurorae libkf6config-bin rofi wl-clipboard python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 libnotify-bin
  libglib2.0-bin fonts-noto-color-emoji xdg-utils procps wireplumber
  gir1.2-gtksource-4 gir1.2-gstreamer-1.0 gstreamer1.0-gtk3 gstreamer1.0-plugins-base gstreamer1.0-plugins-good
  gstreamer1.0-libav gstreamer1.0-pipewire poppler-utils unzip tesseract-ocr tesseract-ocr-eng
)
. "$here/scripts/key.sh"
! plasma || packages=("${plasma_packages[@]}")
# To build the answers row in the search. The .deb brings it ready-made for one version of rofi.
building=(gcc libc6-dev pkgconf libglib2.0-dev libcairo2-dev)
built() { [ "$(cat "$here/answers/built/built-for" 2>/dev/null)" = "$(stat -Lc '%s %Y 2' "$(command -v rofi)" 2>/dev/null)" ]; }
built || packages+=("${building[@]}")
undo="$here/scripts/undo.sh" again="this"
[ "$here" != /usr/lib/linux-macos-ux ] || { undo="linux-macos-ux undo"; again="linux-macos-ux setup"; }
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
set_up="$cfg/linux-macos-ux/plasma"   # on Plasma nothing changes at login, so this says that an earlier run got to the end
at_login() { if plasma; then [ -e "$set_up" ]; else login_command | grep -qF "$1/bin/start-wm"; fi; }

[ "$(id -u)" != 0 ] || die "Run this as yourself, not with sudo. It asks for your password when it installs packages."
command -v apt-get >/dev/null || die "This needs Ubuntu (apt was not found)."
if ! plasma; then
  [ "${XDG_SESSION_TYPE:-x11}" != wayland ] || die "On Wayland this works in KDE Plasma only. On Xfce, log in to the X11 session."
  [ -n "${DISPLAY:-}" ] || die "Run this in a terminal on the desktop."
  [[ "${XDG_CURRENT_DESKTOP:-}" = *XFCE* ]] || die "This desktop is neither Xfce nor KDE Plasma on Wayland."
fi

mapfile -t need < <(missing "${packages[@]}")
if [ "$check" = 1 ]; then
  if [ "${#need[@]}" -gt 0 ]; then echo "Packages to install: ${need[*]}"; else echo "Packages: all installed"; fi
  if kwin_runs; then echo "KWin: running"; else echo "KWin: not running"; fi
  if plasma; then if at_login "$here"; then echo "Setup: finished"; else echo "Setup: not finished here"; fi
  elif at_login "$here"; then echo "Login: starts KWin from $here"; else echo "Login: $(login_command | head -1), so setup has not finished here"; fi
  exit 0
fi

if [ "$yes" = 0 ]; then
  [ "$dock" != ask ] || ! ask "Use a macOS-style dock?" || dock=1
  [ "$look" != ask ] || ! ask "Use the macOS look (downloads the WhiteSur theme from GitHub)?" || look=light
fi
if [ "$dock" = 1 ]; then if plasma; then packages+=(crystal-dock); else packages+=(plank); fi; fi
[ "$look" = ask ] || packages+=(git xz-utils)
mapfile -t need < <(missing "${packages[@]}")

if [ "${#need[@]}" -gt 0 ]; then
  say "Packages: ${need[*]}"
  sudo apt-get update || echo "The package lists could not all be refreshed; going on with what is there." >&2
  for p in "${need[@]}"; do
    apt-cache show "$p" >/dev/null 2>&1 || die "Ubuntu has no package called $p here. This was made for Ubuntu 26.04; this is $(. /etc/os-release; echo "$PRETTY_NAME")."
  done
  opts=(); [ "$yes" = 0 ] || opts=(-y)
  sudo apt-get install --no-install-recommends "${opts[@]}" "${need[@]}" || die "The packages were not installed, so nothing was changed. Run $again again to go on."
fi

# The login command is set last, so it tells whether an earlier run got to the end. If so, your own changes to corners,
# workspaces and window keys are left alone.
first=1; ! at_login "$here" && ! at_login linux-macos-ux || first=0   # or from another copy of this
if [ "$first" = 1 ]; then
  say "Saving your current settings"
  "$here/scripts/backup.sh" || die "The settings could not be saved, so nothing was changed."
fi

if plasma; then
  kwin_runs || die "KWin does not answer. Log in to Plasma again, then run $again again."
  [ "$first" = 0 ] || step "Corners and workspaces" "$here/scripts/configure-kwin.sh"
elif ! kwin_runs; then
  say "Starting KWin"
  if [ "$yes" = 0 ] && [ "$first" = 1 ]; then
    "$here/scripts/trial-kwin.sh" || die "KWin was not started."
  else
    [ "$first" = 0 ] || "$here/scripts/configure-kwin.sh" || die "KWin could not be configured."
    "$here/bin/wm-switch" kwin
  fi
  for _ in $(seq 20); do ! kwin_runs || break; sleep .5; done
  kwin_runs || die "You are on xfwm4, and nothing starts KWin at login. Run $again again to try once more."
  sleep 2
fi
mkdir -p "$cfg/linux-macos-ux"
plasma || echo kwin > "$cfg/linux-macos-ux/wm"

say "Window features"
[ "$first" = 0 ] || plasma || step "Window keys" "$here/scripts/configure-shortcuts.sh"
for s in tiling desk stage snapbar; do step "$s" "$here/$s/install.sh"; done

say "Search, keys and tools"
step "Search" "$here/scripts/setup-search.sh"
built || step "Sums and timers in the search" "$here/answers/install.sh"
. "$here/scripts/thunar.sh"
if command -v thunar >/dev/null && ! grep -qs 'uca-action-lmux-quick-look" "space"' "$cfg/Thunar/accels.scm"; then
  if [ "$yes" = 0 ] && thunar_runs && thunar_windows; then read -r -p "Close the file manager's windows, then press Enter. " _; fi
  thunar_stop || true
fi
step "Keys and tools" "$here/scripts/setup-extras.sh"
! command -v thunar >/dev/null || thunar_start

if [ "$dock" = 1 ]; then say "Dock"; step "The dock" "$here/bin/dock" on; fi
if [ "$look" != ask ]; then
  say "Mac look"
  if [ -d "$data/themes/WhiteSur-Light" ] || "$here/scripts/install-mac-theme.sh"; then step "The Mac look" "$here/bin/mac-look" on "$look"
  else notes+=("The WhiteSur theme was not downloaded"); fi
fi

if [ -e "$cfg/linux-macos-ux/look-auto" ]; then   # its timer names this folder
  read -r day night < "$cfg/linux-macos-ux/look-auto"; step "Automatic colours" "$here/bin/mac-look" auto on "$day" "$night"
fi

if plasma; then : > "$set_up"; else
say "At login"
now="$(login_command | tr '\n' ' ')"
case "$now" in
  xfwm4*|*/bin/start-wm*)
    # through sh, so there is still a window manager if this folder or package is ever removed
    xfconf-query -c xfce4-session -p /sessions/Failsafe/Client0_Command -n -a -t string -s sh -t string -s -c \
      -t string -s "[ -x '$here/bin/start-wm' ] && exec '$here/bin/start-wm'; exec xfwm4 --replace" ||
      notes+=("KWin will not start at login; run $again again") ;;
  *) notes+=("Login starts '$now' rather than xfwm4, so that was left alone and KWin will not start by itself") ;;
esac
if [ "$(xfconf-query -c xfce4-session -p /general/SaveOnExit 2>/dev/null)" = true ]; then
  notes+=("Xfce saves your session at logout, which can bring xfwm4 back. Turn off 'Automatically save session on logout' in Session and Startup")
fi
fi
if [ "${#notes[@]}" -gt 0 ]; then
  echo "Done, except for:"
  printf '  - %s\n' "${notes[@]}"
  echo "It is safe to run $again again."
  exit 1
fi
keep="Keep this folder: the desktop runs from it."; [ "$here" != /usr/lib/linux-macos-ux ] || keep=""
echo "Done. Super+Space searches, Super+K lists the keys. $keep"
echo "To go back: $undo"
