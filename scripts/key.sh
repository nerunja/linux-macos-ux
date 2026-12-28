# To be sourced: bind a key in Xfce, unless it already runs something of yours. $here is this copy's folder.
key() { # key, command
  local path="/commands/custom/$1" old
  old="$(xfconf-query -c xfce4-keyboard-shortcuts -p "$path" 2>/dev/null || true)"
  # the same command from another copy of this (a git folder, or the package) moves over to this one
  if [ -n "$old" ] && [ "$old" != "$2" ] && [[ "$old" != *linux-macos-ux*/bin/"${2#"$here/bin/"}" ]]; then
    echo "$1 already runs: $old. Not changed." >&2; return 1
  fi
  xfconf-query -c xfce4-keyboard-shortcuts -p "$path" -n -t string -s "$2"
}
