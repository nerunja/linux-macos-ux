#!/usr/bin/env bash
# Install or update Stage Manager for this user and load it now.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/lmux-stage"
mkdir -p "$dest"
cp -r "$here/package/." "$dest/"
kwriteconfig6 --file kwinrc --group Plugins --key lmux-stageEnabled true
s=(org.kde.KWin /Scripting org.kde.kwin.Scripting)
if busctl --user status org.kde.KWin >/dev/null 2>&1; then
  busctl --user call "${s[@]}" unloadScript s lmux-stage >/dev/null
  busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure
  sleep 1
  busctl --user call "${s[@]}" start
  sleep 1
  [ "$(busctl --user call "${s[@]}" isScriptLoaded s lmux-stage)" = "b true" ] || { echo "KWin did not load the script" >&2; exit 1; }
  echo "Stage Manager is loaded. Super+A turns it on or off."
else
  echo "Installed; it loads the next time KWin starts."
fi
