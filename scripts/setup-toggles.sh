#!/usr/bin/env bash
# Make the switches and settings pages available in the app search and menu.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
dir="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
exclude="${XDG_CONFIG_HOME:-$HOME/.config}/linux-macos-ux/search-exclude"
mkdir -p "$dir"
. "$here/scripts/key.sh"
x=_x11 dock="plank --preferences"
if plasma; then x="" dock="$here/bin/dock settings"; fi
entry() { # id, name, command, icon, program that must exist
  printf '[Desktop Entry]\nType=Application\nName=%s\nExec=%s\nIcon=%s\nTryExec=%s\nCategories=Settings;\n' \
    "$2" "$3" "$4" "${5:-${3%% *}}" > "$dir/lmux-$1.desktop"
}
entry dock "Dock: on or off" "$here/bin/dock toggle" user-desktop
entry mac-look "Mac look: on or off" "$here/bin/mac-look toggle" preferences-desktop-theme
entry focus "Focus mode: on or off" "$here/bin/focus-mode toggle" view-fullscreen
entry quick-settings "Quick settings" "$here/bin/quick-settings" preferences-system
entry clipboard "Clipboard history" "$here/bin/clipboard" edit-paste
entry workspaces "Saved workspaces" "$here/bin/workspace" preferences-desktop-workspaces
entry capture "Screenshot, copy text or record" "$here/bin/capture" applets-screenshooter
entry emoji "Emoji and symbols" "$here/bin/emoji" face-smile
entry snippets "Text snippets" "$here/bin/snippets" accessories-text-editor
entry app-rules "App rules" "$here/bin/app-rules" preferences-system-windows-actions
entry colour "Copy a colour from the screen" "$here/bin/capture colour" color-picker
entry snap "Snap layouts" "$here/bin/snap" preferences-system-windows
entry zones "Zones: edit the layout" "busctl --user call org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component invokeShortcut s \"Edit Tiles\"" preferences-system-windows busctl
entry side-zones "Zones: halves and quarters" "busctl --user call org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component invokeShortcut s \"lmux Side Zones\"" preferences-system-windows busctl

entry set-tiling "Settings: Tiling and Stage Manager" "systemsettings kcm_kwin_scripts$x" preferences-system-windows
entry set-corners "Settings: Hot corners" "systemsettings kcm_kwinscreenedges$x" preferences-desktop-display
entry set-workspaces "Settings: Workspaces" "systemsettings kcm_kwin_virtualdesktops$x" preferences-desktop-workspaces
entry set-effects "Settings: Window effects" "systemsettings kcm_kwin_effects$x" preferences-desktop-effects
entry set-rules "Settings: Window rules" "systemsettings kcm_kwinrules$x" preferences-system-windows-actions
entry set-dock "Settings: Dock" "$dock" preferences-desktop
entry set-search "Settings: Folders left out of file search" "xdg-open $exclude" system-search
entry shortcuts "Keyboard shortcuts" "$here/bin/shortcuts" preferences-desktop-keyboard-shortcuts
echo "Press Super+Space and type: settings, dock, mac look or shortcuts."
