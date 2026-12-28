#!/usr/bin/python3
"""Keys on KDE Plasma, through its shortcut service.

  plasma.py key '<Super>z' /path/bin/snap     run a command
  plasma.py kwin '<Super>1' 'Switch to Desktop 1'   add a key to one of KWin's actions
  plasma.py undo      remove all of these, and give back the keys that something else had before

A key that another program has is taken from it, and noted in ~/.config/linux-macos-ux/plasma-keys.
"""
import json
import os
import re
import runpy
import sys

from gi.repository import Gio, GLib

HOME = os.path.expanduser("~")
CONFIG = os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config"
ENTRIES = (os.environ.get("XDG_DATA_HOME") or HOME + "/.local/share") + "/kglobalaccel"
TAKEN = CONFIG + "/linux-macos-ux/plasma-keys"
MODIFIERS = {"Super": 0x10000000, "Primary": 0x04000000, "Alt": 0x08000000, "Shift": 0x02000000}
KEYS = {"space": 0x20, "period": 0x2e, "Escape": 0x01000000, "Print": 0x01000009, "F35": 0x01000052}
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)


def call(method, signature, *args):
    return bus.call_sync("org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel", method, GLib.Variant(signature, args),
                         None, Gio.DBusCallFlags.NONE, 5000, None).unpack()


def code(key):
    name = re.sub(r"<\w+>", "", key)
    return sum(MODIFIERS[m] for m in re.findall(r"<(\w+)>", key)) + (KEYS.get(name) or ord(name.upper()))


def seq(k):
    return ([k, 0, 0, 0],)


def owner(k):
    """[component, action, their names] of what has a key, or None."""
    found = call("actionList", "((ai))", seq(k))[0]
    return found if found and found[0] else None


def keys(action):
    return [s[0] for s in call("shortcutKeys", "(as)", action)[0] if any(s[0])]


def put(action, codes):
    call("setForeignShortcutKeys", "(asa(ai))", action, [(c,) for c in codes])


def own(action, codes):
    """Set the keys of an entry of ours; 6 marks it as present, without which its keys are not listened to."""
    call("setShortcutKeys", "(asa(ai)u)", action, [(c,) for c in codes], 6)


def noted():
    try:
        with open(TAKEN, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    except OSError:
        return []


def take(key, action):
    """Give a key to an action; whatever had it goes without."""
    k = code(key)
    had = owner(k)
    if had and had[:2] != action[:2]:
        put(had, [c for c in keys(had) if c != [k, 0, 0, 0]])
        if not had[0].startswith("lmux-"):
            print(f"{key.replace('<', '').replace('>', '+')} was: {had[3]} ({had[2]}). Undo gives it back.", file=sys.stderr)
            os.makedirs(os.path.dirname(TAKEN), exist_ok=True)
            with open(TAKEN, "a", encoding="utf-8") as f:
                f.write(json.dumps([k, had, action if action[0] == "kwin" else None]) + "\n")
    return k


def entry(name, title, command, shortcut="none"):
    """The service only runs what has an entry of its own, marked as executable."""
    os.makedirs(ENTRIES, exist_ok=True)
    path = f"{ENTRIES}/{name}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"[Desktop Entry]\nType=Application\nName={title}\nExec={command}\nNoDisplay=true\nX-KDE-Shortcuts={shortcut}\n")
    os.chmod(path, 0o755)
    action = [name, "_launch", title, title]
    call("doRegister", "(as)", action)
    return action


def key(shortcut, command):
    known = runpy.run_path(os.path.join(os.path.dirname(os.path.realpath(__file__)), "../bin/shortcuts"))["NAMES"]
    title = next((n for c, n in known.items() if command.endswith("/" + c)), command)
    order = [m for m in MODIFIERS if f"<{m}>" in shortcut] + [re.sub(r"<\w+>", "", shortcut)]
    name = "lmux-key-" + "-".join(order).lower() + ".desktop"
    text = "+".join({"Super": "Meta", "Escape": "Esc", "space": "Space", "period": "."}.get(o, o.upper() if len(o) == 1 else o) for o in order)
    action = entry(name, title, command, text)
    own(action, [[take(shortcut, action), 0, 0, 0]])


def kwin(shortcut, name):
    action = ["kwin", name, "KWin", name]
    k = [take(shortcut, action), 0, 0, 0]
    have = keys(action)
    if k not in have:
        put(action, have + [k])


def undo():
    for f in sorted(os.listdir(ENTRIES)) if os.path.isdir(ENTRIES) else []:
        if f.startswith("lmux-") and f.endswith(".desktop"):
            call("unregister", "(ss)", f, "_launch")
            os.unlink(f"{ENTRIES}/{f}")
    for k, had, now in reversed(noted()):
        if now:
            put(now, [c for c in keys(now) if c != [k, 0, 0, 0]])
        if not owner(k):  # you may have given the key to something else since
            put(had, keys(had) + [[k, 0, 0, 0]])
    if os.path.exists(TAKEN):
        os.unlink(TAKEN)


if __name__ == "__main__":
    what, *rest = sys.argv[1:] or [""]
    if what not in ("key", "kwin", "entry", "undo"):
        sys.exit(__doc__)
    if what == "entry":  # name, title, command: something other parts here start by name
        a = entry(*rest, "Meta+F35")  # an entry without a key is forgotten at the next login; no keyboard has this one
        own(a, [[code("<Super>F35"), 0, 0, 0]])
    else:
        {"key": key, "kwin": kwin, "undo": undo}[what](*rest)
