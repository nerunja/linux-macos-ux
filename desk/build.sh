#!/usr/bin/env bash
# Put the installable KWin script in the given folder.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${1:?destination folder}"
mkdir -p "$dest/contents/code"
cp "$here/package/metadata.json" "$dest/"
cp "$here/src/main.js" "$dest/contents/code/main.js"
