#!/usr/bin/env bash
# Install or update Stage Manager for this user and load it now.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/lmux-stage"
mkdir -p "$dest"
cp -r "$here/package/." "$dest/"
rc=(--file kwinrc --group Script-lmux-stage) # the auto-hide tick box became a choice of three
if [ "$(kreadconfig6 "${rc[@]}" --key autoHide)" = true ]; then
  kwriteconfig6 "${rc[@]}" --key hide 2
  kwriteconfig6 "${rc[@]}" --key autoHide --delete
fi
"$here/../scripts/load-script.sh" lmux-stage "Stage Manager is loaded. Super+A turns it on or off."
