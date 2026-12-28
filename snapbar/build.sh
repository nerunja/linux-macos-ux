#!/usr/bin/env bash
# Put the installable KWin script in the given folder. It shares the layouts with tiling/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${1:?destination folder}"
mkdir -p "$dest/contents/code"
cp -r "$here/package/." "$dest/"
cp "$here/../tiling/src/logic.js" "$dest/contents/code/logic.js"
