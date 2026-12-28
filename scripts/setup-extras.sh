#!/usr/bin/env bash
# Keys, autostart and file manager action for: clipboard history, snippets, emoji, app rules, snap layouts and zones, saved workspaces,
# app keys, quick settings, Quick Look, capture and focus mode. Safe to run again.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
[ -e "$cfg/linux-macos-ux/spotlight.rasi" ] || { echo "Run scripts/setup-search.sh first" >&2; exit 1; }

taken=0
key() { # key, command
  local path="/commands/custom/$1" old
  old="$(xfconf-query -c xfce4-keyboard-shortcuts -p "$path" 2>/dev/null || true)"
  if [ -n "$old" ] && [ "$old" != "$2" ]; then echo "$1 already runs: $old. Not changed." >&2; taken=1; return 0; fi
  xfconf-query -c xfce4-keyboard-shortcuts -p "$path" -n -t string -s "$2"
}
# Super+Shift+Z: KWin's zone editor. Set first, as it had Super+Z before. 0x12000000 is Super+Shift, 0x5a is Z.
busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel setForeignShortcutKeys 'asa(ai)' \
  4 kwin "Edit Tiles" KWin "Edit Tiles" 1 4 $((0x12000000 + 0x5a)) 0 0 0 >/dev/null ||
  { echo "Super+Shift+Z not set: KWin's shortcut service is not running" >&2; taken=1; }

key '<Super>z' "$here/bin/snap"
key '<Super>v' "$here/bin/clipboard"
key '<Shift><Super>v' "$here/bin/snippets"
key '<Super>period' "$here/bin/emoji"
key '<Shift><Super>r' "$here/bin/app-rules"
key '<Super>o' "$here/bin/workspace"
key '<Super>Escape' "$here/bin/quick-settings"
key '<Super>Print' "$here/bin/capture"
key '<Shift><Super>f' "$here/bin/focus-mode toggle"
for n in 1 2 3 4 5 6 7 8 9; do key "<Alt><Super>$n" "$here/bin/jump $n"; done

# Zones for dragging with Shift held: halves and quarters, unless the user has drawn their own.
if ! grep -s '^tiles=' "$cfg/kwinrc" | grep -qvF 'tiles={"layoutDirection":"horizontal","tiles":[{"width":0.25},{"width":0.5},{"width":0.25}]}'; then
  busctl --user call org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component invokeShortcut s "lmux Side Zones" >/dev/null || taken=1
fi

mkdir -p "$cfg/autostart"
printf '[Desktop Entry]\nType=Application\nName=Clipboard history\nExec=%s --watch\nOnlyShowIn=XFCE;\n' "$here/bin/clipboard" \
  > "$cfg/autostart/lmux-clipboard.desktop"
setsid -f "$here/bin/clipboard" --watch >/dev/null 2>&1 </dev/null   # does nothing if it already runs

# Space in the file manager. Thunar rewrites its key file when it closes, so it must not be running.
if pgrep -u "$USER" -x -i thunar >/dev/null && ! grep -qs 'uca-action-lmux-quick-look" "space"' "$cfg/Thunar/accels.scm"; then
  echo "Quick Look not added to Thunar: close its windows, run 'thunar -q', then run this again." >&2; taken=1
else
  /usr/bin/python3 - "$cfg/Thunar" "$here/bin/quick-look" <<'P'
import os, re, shutil, sys
folder, command = sys.argv[1:]
os.makedirs(folder, exist_ok=True)
actions, keys = folder + "/uca.xml", folder + "/accels.scm"
item = f"""<action>
	<icon>view-preview</icon>
	<name>Quick Look</name>
	<submenu></submenu>
	<unique-id>lmux-quick-look</unique-id>
	<command>{command} %F</command>
	<description>Look at the file without opening it</description>
	<range>*</range>
	<patterns>*</patterns>
	<directories/><audio-files/><image-files/><other-files/><text-files/><video-files/>
</action>
"""
def read(path, default):
    if not os.path.exists(path):
        return default
    if not os.path.exists(path + ".before-lmux"):
        shutil.copy2(path, path + ".before-lmux")
    return open(path, encoding="utf-8").read()
text = read(actions, '<?xml version="1.0" encoding="UTF-8"?>\n<actions>\n</actions>\n')
text = re.sub(r"<action>(?:(?!</action>).)*<unique-id>lmux-quick-look</unique-id>.*?</action>\n?", "", text, flags=re.S)
if "</actions>" not in text:
    sys.exit("Thunar's action list has an unexpected form; not changed")
open(actions, "w", encoding="utf-8").write(text.replace("</actions>", item + "</actions>"))
text = read(keys, "")
text = "\n".join(l for l in text.split("\n") if "uca-action-lmux-quick-look" not in l).rstrip("\n")
open(keys, "w", encoding="utf-8").write(text + '\n(gtk_accel_path "<Actions>/ThunarActions/uca-action-lmux-quick-look" "space")\n')
P
fi
"$here/scripts/setup-toggles.sh" >/dev/null
[ "$taken" = 0 ] && echo "Ready. Super+K lists the new keys." || { echo "Done, except for the lines above."; exit 1; }
