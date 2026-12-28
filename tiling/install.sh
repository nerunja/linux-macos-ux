#!/usr/bin/env bash
# Install or update the tiling script for this user and load it now.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/lmux-tiling"
"$here/build.sh" "$dest"
"$here/../scripts/load-script.sh" lmux-tiling "Tiling is loaded (off until you press Super+Alt+T or Super+Alt+C)."
