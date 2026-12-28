#!/usr/bin/env bash
# Put the installable KWin script in the given folder.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${1:?destination folder}"
mkdir -p "$dest"
cp -r "$here/package/." "$dest/"
mkdir -p "$dest/contents/code"
cat "$here/src/logic.js" "$here/src/kwin.js" > "$dest/contents/code/main.js"
