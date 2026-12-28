# To be sourced: Thunar's background process rewrites its key file when it ends, so it must be stopped to change that file.
thunar=0
thunar_runs() { pgrep -u "$UID" -x -i thunar >/dev/null; }
thunar_windows() {
  /usr/bin/python3 - 2>/dev/null <<'P'
import sys, gi
gi.require_version("Wnck", "3.0")
from gi.repository import Wnck
s = Wnck.Screen.get_default(); s.force_update()
sys.exit(0 if any((w.get_class_group_name() or "").lower() == "thunar" for w in s.get_windows()) else 1)
P
}
thunar_stop() { # fails, and leaves it running, when it has windows open
  thunar_runs || return 0
  ! thunar_windows || return 1
  thunar=1; thunar -q
  for _ in $(seq 20); do thunar_runs || return 0; sleep .25; done
  return 1
}
thunar_start() { [ "$thunar" = 0 ] || setsid -f thunar --daemon >/dev/null 2>&1 </dev/null; thunar=0; }
