#!/usr/bin/env bash
# Let the Dock (Plank) zoom its icons to 280% instead of 200%, for this user only. Past 280% Plank cuts the icons off.
#   dock-zoom.sh         raise the limit
#   dock-zoom.sh remove  put Plank's own back
# Plank reads its limit when it starts, so restart it (or log in again) afterwards.
set -euo pipefail
name=net.launchpad.plank.gschema.xml
system="/usr/share/glib-2.0/schemas/$name"
dir="${XDG_DATA_HOME:-$HOME/.local/share}/glib-2.0/schemas"
dock=net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/
command -v glib-compile-schemas >/dev/null || exit 0
if [ "${1:-}" = remove ]; then
  [ -e "$dir/$name" ] || exit 0
  # A larger stored value would be refused afterwards, so bring it down while it is still allowed.
  now="$(gsettings get "$dock" zoom-percent 2>/dev/null || echo 0)"
  [ "$now" -le 200 ] || gsettings set "$dock" zoom-percent 200
  rm "$dir/$name"
else
  grep -qs '<range min="100" max="200"/>' "$system" || exit 0   # no Plank here, or one with other limits
  mkdir -p "$dir"
  sed 's|<range min="100" max="200"/>|<range min="100" max="280"/>|' "$system" > "$dir/$name"
fi
if ls "$dir"/*.gschema.xml >/dev/null 2>&1; then glib-compile-schemas "$dir"; else rm -f "$dir/gschemas.compiled"; fi
