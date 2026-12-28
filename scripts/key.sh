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
stop_ours() { # name [option]    end our background program that holds the lock of that name
  local lock="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/linux-macos-ux/$1.lock" pid
  [ -s "$lock" ] || return 0
  pid="$(cat "$lock")"
  tr '\0' ' ' 2>/dev/null < "/proc/$pid/cmdline" | grep -q "bin/${2:-$1}" || return 0
  kill "$pid"
  for _ in $(seq 30); do [ -e "/proc/$pid" ] || break; sleep .1; done
}
