#!/usr/bin/env bash
# Turn on an installed KWin script and load its current version now.   load-script.sh NAME MESSAGE
set -euo pipefail
name="$1"
s=(org.kde.KWin /Scripting org.kde.kwin.Scripting)
loaded() { [ "$(busctl --user call "${s[@]}" isScriptLoaded s "$name" 2>/dev/null)" = "b true" ]; }
kwriteconfig6 --file kwinrc --group Plugins --key "${name}Enabled" true
if ! busctl --user status org.kde.KWin >/dev/null 2>&1; then
  echo "Installed; it loads the next time KWin starts."; exit 0
fi
# KWin answers each of these before it has acted, and takes longer when it has just started.
busctl --user call "${s[@]}" unloadScript s "$name" >/dev/null
for _ in $(seq 40); do loaded || break; sleep .25; done
sleep .5
busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure
for _ in $(seq 20); do
  sleep 1
  if loaded; then echo "$2"; exit 0; fi
  busctl --user call "${s[@]}" start
done
echo "KWin did not load $name" >&2; exit 1
