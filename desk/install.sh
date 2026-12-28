#!/usr/bin/env bash
# Install or update the scratchpad and workspace keys, and load them now.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
"$here/build.sh" "${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/lmux-desk"
. "$here/../scripts/key.sh"
# on X11 the shortcut service has to start again to see the entry
running() { ! plasma && busctl --user status org.kde.KWin >/dev/null 2>&1; }
if running; then
  busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting unloadScript s lmux-desk >/dev/null
  systemctl --user stop plasma-kglobalaccel.service
fi
"$here/service.sh"
if running; then
  systemctl --user start plasma-kglobalaccel.service
  for _ in $(seq 40); do # until KWin has given it the window keys again
    sleep .5
    ! busctl --user call org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component shortcutNames 2>/dev/null | grep -q Overview || break
  done
fi
"$here/../scripts/load-script.sh" lmux-desk "Loaded: Super+S scratchpad, Super+Shift+1 to 4 to move a window."
