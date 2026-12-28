#!/usr/bin/env bash
# Build the .deb from the committed files.   packaging/build-deb.sh VERSION [folder to put it in]
# Run it on the Ubuntu version it is for: the answers row is built for the rofi installed here.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
version="${1:?version, such as 1.1.0}"
out="$(realpath "${2:-$repo/dist}")"
name=linux-macos-ux
arch="$(dpkg --print-architecture)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
root="$tmp/root" lib="$tmp/root/usr/lib/$name" doc="$tmp/root/usr/share/doc/$name"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git -C "$repo" log -1 --format=%ct)}"
umask 022
mkdir -p "$root/DEBIAN" "$lib" "$doc" "$root/usr/bin" "$out"

git -C "$repo" archive "${LMUX_TREE:-HEAD}" | tar xf - -C "$lib"
install -m755 "$lib/packaging/$name" "$root/usr/bin/$name"
mv "$lib/README.md" "$lib/docs/guide.md" "$doc/"
rm -rf "$lib/docs" "$lib/packaging" "$lib/.gitignore" "$lib"/*/tests

XDG_DATA_HOME="$tmp/data" "$lib/answers/install.sh" >/dev/null
mkdir "$lib/answers/built"
install -m644 "$tmp/data/$name/rofi/"{answers.so,built-for} "$lib/answers/built/"
strip --strip-unneeded "$lib/answers/built/answers.so"

# The same packages setup.sh asks for, without those only needed to build.
depends="$(sed -n '/^packages=(/,/^)/p' "$lib/setup.sh" | grep -vE '^ *#|[()]' | xargs | sed 's/ /, /g')"
building="$(sed -n 's/^building=(\(.*\))$/\1/p' "$lib/setup.sh" | sed 's/ /, /g')"
# Each desktop brings its own half of these, so that neither pulls in the other.
depends="${depends/kwin-x11/kwin-x11 | kwin-wayland}"
for p in pavucontrol nm-connection-editor blueman; do depends="${depends/$p/$p | plasma-workspace}"; done
plasma="$(sed -n '/^plasma_packages=(/,/^)/p' "$lib/setup.sh" | grep -vE '[()]$' | xargs -n1 | grep -vxFf <(tr -d ' ' <<< "$depends" | tr ',|' '\n\n') | xargs | sed 's/ /, /g')"
who="$(git -C "$repo" log -1 --format='%an <%ae>')"
cat > "$root/DEBIAN/control" <<C
Package: $name
Version: $version
Architecture: $arch
Maintainer: $who
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Section: x11
Priority: optional
Depends: libc6, libcairo2, libglib2.0-0t64, python3, xfce4-session | plasma-workspace, xfconf | plasma-workspace, xfwm4 | kwin-wayland, thunar | dolphin | plasma-workspace, systemd, $depends
Recommends: plank | crystal-dock, git, xz-utils, xfce4-terminal | konsole, xfce4-whiskermenu-plugin | plasma-workspace
Suggests: $plasma, $building
Description: macOS-, Windows- and Hyprland-style window features for Xfce and Plasma
 Hot corners, tiling, snap layouts, Stage Manager, search, clipboard history,
 saved workspaces, Quick Look, screenshots, a dock and more. On Xubuntu,
 Xfce keeps the panels and menu, and KWin manages the windows. It also works
 in KDE Plasma's Wayland session.
 .
 Installing changes nothing on your desktop. Then run, as yourself:
 linux-macos-ux setup
C
cat > "$root/DEBIAN/postinst" <<'P'
#!/bin/sh
set -e
if [ "$1" = configure ]; then
  py3compile -p linux-macos-ux /usr/lib/linux-macos-ux/lib || true
  if [ -n "$2" ]; then echo "linux-macos-ux: updated. To use the new version, run as yourself: linux-macos-ux setup"
  else echo "linux-macos-ux: nothing on your desktop has changed yet. Run as yourself, without sudo: linux-macos-ux setup"; fi
fi
P
cat > "$root/DEBIAN/prerm" <<'P'
#!/bin/sh
set -e
rm -rf /usr/lib/linux-macos-ux/lib/__pycache__
if [ "$1" = remove ]; then
  for f in /home/*/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-session.xml; do
    if grep -qs /usr/lib/linux-macos-ux/bin/start-wm "$f"; then
      user="${f#/home/}"
      echo "linux-macos-ux: ${user%%/*} still uses it. Their next login goes back to xfwm4, but the keys stay behind and do nothing." >&2
      echo "  To clean up: install it again, run 'linux-macos-ux undo' as ${user%%/*}, then remove it." >&2
    fi
  done
  for f in /home/*/.config/linux-macos-ux/plasma; do
    [ -e "$f" ] || continue
    user="${f#/home/}"
    echo "linux-macos-ux: ${user%%/*} still uses it in Plasma. To clean up: install it again, run 'linux-macos-ux undo' there, then remove it." >&2
  done
fi
P
chmod 755 "$root/DEBIAN/postinst" "$root/DEBIAN/prerm"
cat > "$doc/copyright" <<C
Copyright: $(git -C "$repo" log -1 --format=%ad --date=format:%Y) ${who%% <*}
License: the KWin scripts are marked MIT; no licence has been chosen for the rest yet.
C
printf '%s (%s) unstable; urgency=medium\n\n  * See the release notes of v%s.\n\n -- %s  %s\n' "$name" "$version" "$version" "$who" \
  "$(date -Rud "@$SOURCE_DATE_EPOCH")" | gzip -9n > "$doc/changelog.gz"
(cd "$root" && find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums)
find "$root" -exec touch -hd "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$root" "$out/${name}_${version}_$arch.deb"
