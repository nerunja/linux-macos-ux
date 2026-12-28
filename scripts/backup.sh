#!/usr/bin/env bash
# Save the current desktop settings to a new dated folder outside the repo.
set -euo pipefail
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
root="${XDG_DATA_HOME:-$HOME/.local/share}/linux-macos-ux/backups"
dest="$root/$(date +%Y%m%d-%H%M%S)"
umask 077
mkdir -p "$root"
mkdir "$dest"          # fails rather than overwriting an earlier backup
files=()
for c in xfce4-session xfce4-panel xfwm4 xsettings xfce4-keyboard-shortcuts; do
  files+=("xfce4/xfconf/xfce-perchannel-xml/$c.xml")
done
files+=(xfce4/panel kwinrc kglobalshortcutsrc kdeglobals plasmanotifyrc plasma-org.kde.plasma.desktop-appletsrc)
: > "$dest/ABSENT"     # paths that did not exist, so rollback knows we created them
for f in "${files[@]}"; do
  if [ -e "$cfg/$f" ]; then
    mkdir -p "$dest/$(dirname "$f")"
    cp -a "$cfg/$f" "$dest/$f"
  else
    echo "$f" >> "$dest/ABSENT"
  fi
done
echo "$dest"
