#!/usr/bin/env bash
# Install or update the scratchpad and workspace keys, and load them now.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
"$here/build.sh" "${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/lmux-desk"
kwriteconfig6 --file kwinrc --group Plugins --key lmux-deskEnabled true
running() { busctl --user status org.kde.KWin >/dev/null 2>&1; }
s=(org.kde.KWin /Scripting org.kde.kwin.Scripting)
if running; then busctl --user call "${s[@]}" unloadScript s lmux-desk >/dev/null; systemctl --user stop plasma-kglobalaccel.service; fi
"$here/service.sh"
if running; then
  systemctl --user start plasma-kglobalaccel.service; sleep 2
  busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure; sleep 1
  busctl --user call "${s[@]}" start; sleep 1
  [ "$(busctl --user call "${s[@]}" isScriptLoaded s lmux-desk)" = "b true" ] || { echo "KWin did not load the script" >&2; exit 1; }
  echo "Loaded: Super+S scratchpad, Super+Shift+1 to 4 to move a window."
else
  echo "Installed; it loads the next time KWin starts."
fi
