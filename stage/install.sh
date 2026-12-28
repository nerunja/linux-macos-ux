#!/usr/bin/env bash
# Install or update Stage Manager for this user and load it now.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/lmux-stage"
mkdir -p "$dest"
cp -r "$here/package/." "$dest/"
"$here/../scripts/load-script.sh" lmux-stage "Stage Manager is loaded. Super+A turns it on or off."
