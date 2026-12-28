#!/usr/bin/env bash
# Build the search window's answers row for the installed rofi. Run it again after rofi gets a new version.
# Needs gcc and libglib2.0-dev, libcairo2-dev. rofi-dev is fetched for the build only, unless it is installed.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${XDG_DATA_HOME:-$HOME/.local/share}/linux-macos-ux/rofi"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
headers="${ROFI_HEADERS:-/usr/include}"
if [ ! -e "$headers/rofi/mode.h" ]; then
  version="$(dpkg-query -W -f '${Version}' rofi)"
  (cd "$tmp" && apt-get download "rofi-dev=$version" >/dev/null && dpkg-deb -x rofi-dev_*.deb x)
  headers="$tmp/x/usr/include"
fi
mkdir -p "$dest"
gcc -shared -fPIC -O2 -Wall -o "$tmp/answers.so" "$here/answers.c" -I"$headers" $(pkg-config --cflags --libs glib-2.0 gmodule-2.0 cairo)
mv "$tmp/answers.so" "$dest/answers.so"
stat -Lc "%s %Y 2" "$(command -v rofi)" > "$dest/built-for"   # bin/spotlight leaves the row out for any other rofi, or if it is older than the 2
echo "Search now answers sums and conversions, and starts timers."
