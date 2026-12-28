#!/usr/bin/env bash
# Download the WhiteSur theme at fixed versions into your home folder. Changes no settings.
# The window and GTK parts are copied directly; only the icon theme's own installer is run.
set -euo pipefail
data="${XDG_DATA_HOME:-$HOME/.local/share}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
get() { # repo, commit
  git init -q "$tmp/$1"
  git -C "$tmp/$1" fetch -q --depth 1 "${WHITESUR_FROM:-https://github.com/vinceliuice}/$1" "$2"
  git -C "$tmp/$1" checkout -q FETCH_HEAD
  [ "$(git -C "$tmp/$1" rev-parse HEAD)" = "$2" ]
}
get WhiteSur-gtk-theme d5782652d412137e26fb8ff55b55a5572e4c6995 & a=$!
get WhiteSur-icon-theme 73d8040da51a9ed74e47c7366e7e9ff437601a5c & b=$!
get WhiteSur-kde cf4df59ce91004f7ea39358b1b8ff917d5c329f7 & c=$!
wait $a; wait $b; wait $c

mkdir -p "$data/themes" "$data/icons" "$data/aurorae/themes"
for v in Light Dark; do
  rm -rf "$data/themes/WhiteSur-$v"
  tar xJf "$tmp/WhiteSur-gtk-theme/release/WhiteSur-$v.tar.xz" -C "$data/themes"
done
src="$tmp/WhiteSur-kde/aurorae"
for v in "" -dark; do
  t="$data/aurorae/themes/WhiteSur$v"
  rm -rf "$t"
  cp -r "$src/main/WhiteSur$v" "$t"
  cp "$src/common/assets$v/"*.svg "$src/metadata.desktop" "$src/metadata.json" "$src/main/WhiteSur${v}rc" "$t/"
  sed -i "s/WhiteSur/WhiteSur$v/g" "$t/metadata.desktop" "$t/metadata.json"
done
(cd "$tmp/WhiteSur-icon-theme" && bash ./install.sh -d "$data/icons" >/dev/null)
echo "WhiteSur is installed. Turn it on with: bin/mac-look on"
