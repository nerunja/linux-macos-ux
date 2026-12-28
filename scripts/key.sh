# To be sourced: bind a key, unless it already runs something of yours. $here is this copy's folder.
plasma() { [ "${XDG_SESSION_TYPE:-}" = wayland ] && [[ "${XDG_CURRENT_DESKTOP:-}" = *KDE* ]]; }
key() { # key, command
  if plasma; then "$here/lib/plasma.py" key "$1" "$2"; return; fi
  local path="/commands/custom/$1" old
  old="$(xfconf-query -c xfce4-keyboard-shortcuts -p "$path" 2>/dev/null || true)"
  # the same command from another copy of this (a git folder, or the package) moves over to this one
  if [ -n "$old" ] && [ "$old" != "$2" ] && [[ "$old" != *linux-macos-ux*/bin/"${2#"$here/bin/"}" ]]; then
    echo "$1 already runs: $old. Not changed." >&2; return 1
  fi
  xfconf-query -c xfce4-keyboard-shortcuts -p "$path" -n -t string -s "$2"
}
