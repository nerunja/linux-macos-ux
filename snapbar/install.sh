#!/usr/bin/env bash
# Install or update the snap bar for this user and load it now.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/lmux-snapbar"
"$here/build.sh" "$dest"
"$here/../scripts/load-script.sh" lmux-snapbar "Loaded: drag a window to the top edge."
