"""Shared by the commands in bin/: paths, menus, apps and windows. For Xfce on X11, and Plasma on Wayland."""
import ctypes
import fcntl
import json
import os
import re
import subprocess
import sys
import time

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib  # noqa: E402

HOME = os.path.expanduser("~")
CONFIG = (os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config") + "/linux-macos-ux"
RUNTIME = (os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") + "/linux-macos-ux"  # memory only
BIN = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "bin")
WAYLAND = os.environ.get("XDG_SESSION_TYPE") == "wayland" and bool(os.environ.get("WAYLAND_DISPLAY"))
TERMINALS = "xfce4-terminal gnome-terminal konsole xterm uxterm alacritty kitty foot wezterm tilix lmux-scratchpad".split()


def runtime(*parts):
    os.makedirs(RUNTIME, mode=0o700, exist_ok=True)
    return os.path.join(RUNTIME, *parts)


def run(*cmd, **kw):
    """Output of a command, or "" if it is missing or fails."""
    kw = {"timeout": 10, **kw}
    try:
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, **kw).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def start(*cmd, **kw):
    """Run a program that outlives us."""
    return subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True, **kw)


# --- Stage Manager's settings, and the Dock's, which its strip is made to match ---

def stage_read(key, default=""):
    return run("kreadconfig6", "--file", "kwinrc", "--group", "Script-lmux-stage", "--key", key) or default


def stage_write(values, reload=True):
    """Write what differs, and have Stage Manager read it."""
    changed = {k: str(v) for k, v in values.items() if str(v) != stage_read(k)}
    for key, value in changed.items():
        run("kwriteconfig6", "--file", "kwinrc", "--group", "Script-lmux-stage", "--key", key, value)
    if changed and reload:
        run("busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")


def plank_max(plank):
    """The most zoom Plank's settings take: 200, or more after scripts/dock-zoom.sh."""
    return plank.get_property("settings-schema").get_key("zoom-percent").get_range().unpack()[1][1]


def plank():
    """The Dock's settings on X11, or None without Plank."""
    name, source = "net.launchpad.plank.dock.settings", Gio.SettingsSchemaSource.get_default()
    if WAYLAND or not source or not source.lookup(name, True):
        return None
    return Gio.Settings.new_with_path(name, "/net/launchpad/plank/docks/dock1/")


def notify(title, text="", icon="dialog-information"):
    start("notify-send", "-a", "linux-macos-ux", "-i", icon, title, text)


def only_one(name):
    """A lock held until we exit, or None if another copy is running. The file holds the owner's process id."""
    f = open(runtime(name + ".lock"), "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return None
    f.truncate(0)
    f.write(str(os.getpid()))
    f.flush()
    return f


def stop_other(name):
    """Close the copy that holds the lock."""
    with open(runtime(name + ".lock"), encoding="utf-8") as f:
        pid = f.read().strip()
    if pid.isdigit():
        os.kill(int(pid), 15)


# --- menus ---

def menu(rows, hint, prompt, keys=(), lines=10, width=760, selected=0, custom=False, more=()):
    """rows: (text, icon). keys: extra keys. Returns (row number or typed text, key number); key 0 is Enter; None if closed."""
    if WAYLAND:  # see paste()
        hint = re.sub(r"Enter: (insert|paste)  ·  Alt\+Enter: copy", "Enter: copy", hint)
    cmd = ["rofi", "-dmenu", "-i", "-format", "f" if custom else "i", "-show-icons", "-matching", "normal", "-no-sort",
           "-theme", CONFIG + "/spotlight.rasi", "-selected-row", str(selected), "-theme-str",
           # one property per line: rofi misreads lines with two quoted values
           f'textbox-hint {{\ncontent: "{hint}";\n}}\nentry {{\nplaceholder: "{prompt}";\n}}\n'
           f"listview {{\nlines: {lines};\n}}\nwindow {{\nwidth: {width}px;\n}}"]
    cmd += more  # further rofi options
    if not custom:
        cmd.append("-no-custom")
    for i, k in enumerate(keys, 1):
        cmd += [f"-kb-custom-{i}", k]
    text = "".join(re.sub(r"\s+", " ", t).strip() + (f"\0icon\x1f{icon}" if icon else "") + "\n" for t, icon in rows)
    p = subprocess.run(cmd, input=text.encode("utf-8", "replace"), stdout=subprocess.PIPE)
    out = p.stdout.decode().rstrip("\n")
    if p.returncode != 0 and not 10 <= p.returncode < 10 + len(keys):
        return None
    if not custom and not out.isdigit():
        return None
    return (out if custom else int(out)), (p.returncode - 9 if p.returncode else 0)


# --- apps ---

def app(desktop_id):
    """The app with this .desktop id, or None."""
    try:
        return Gio.DesktopAppInfo.new(desktop_id if desktop_id.endswith(".desktop") else desktop_id + ".desktop")
    except TypeError:
        return None


def names(info):
    """Window classes that an app's windows may carry, lower case."""
    out = {info.get_id()[:-8], info.get_startup_wm_class() or "", os.path.basename((info.get_executable() or "").strip('"'))}
    out.add(info.get_id()[:-8].rsplit(".", 1)[-1])
    return {n.lower() for n in out if n} - {"env", "sh", "bash", "python3", "flatpak", "snap"}


def app_for(classes):
    """The app that a window with these classes belongs to."""
    classes = [c.lower() for c in classes if c]
    for c in classes:
        for a in Gio.DesktopAppInfo.search(c):
            for i in a:
                info = app(i)
                if info and i[:-8].lower() == c:
                    return info
    for info in Gio.AppInfo.get_all():
        if info.should_show() and (info.get_startup_wm_class() or "").lower() in classes:
            return info
    for info in Gio.AppInfo.get_all():
        if info.should_show() and names(info) & set(classes):
            return info
    return None


def launch(info, new_window=False):
    if new_window:
        for a in info.list_actions():
            if a.lower().replace("_", "-") in ("new-window", "new-empty-window", "newwindow", "window"):
                info.launch_action(a, None)
                return
    info.launch([], None)


# --- windows ---

def screen():
    if WAYLAND:
        import kwin
        return kwin.Screen()
    gi.require_version("Wnck", "3.0")
    from gi.repository import Wnck
    Wnck.set_client_type(Wnck.ClientType.PAGER)  # KWin lets a pager switch windows
    s = Wnck.Screen.get_default()
    s.force_update()
    return s


def classes(w):
    return [w.get_class_group_name() or "", w.get_class_instance_name() or ""]


def normal(w):
    if WAYLAND:
        return w.is_normal()
    return w.get_window_type().value_nick == "normal" and not w.is_skip_tasklist()


_clock = None


def now():
    """The X server's current time, needed to switch windows. Wayland has no such thing."""
    if WAYLAND:
        return 0
    gi.require_version("GdkX11", "3.0")
    from gi.repository import Gdk, GdkX11
    global _clock
    if not _clock:  # asking needs a window of our own that listens for property changes, or it waits for ever
        want = Gdk.WindowAttr()
        want.window_type, want.wclass, want.width, want.height = Gdk.WindowType.TEMP, Gdk.WindowWindowClass.INPUT_ONLY, 1, 1
        want.event_mask = Gdk.EventMask.PROPERTY_CHANGE_MASK
        _clock = Gdk.Window.new(None, want, 0)
    return GdkX11.x11_get_server_time(_clock)


def show(w):
    """Bring a window to the front, going to its workspace first."""
    t = now()
    space = w.get_workspace()
    if space and space != w.get_screen().get_active_workspace():
        space.activate(t)
    w.activate(t)


def press(*keys):
    """Send a key combination to the focused window."""
    x, t = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXtst.so.6")
    x.XOpenDisplay.restype = ctypes.c_void_p
    x.XStringToKeysym.restype = ctypes.c_ulong
    d = ctypes.c_void_p(x.XOpenDisplay(None))
    codes = [x.XKeysymToKeycode(d, ctypes.c_ulong(x.XStringToKeysym(k.encode()))) for k in keys]
    for down, order in ((1, codes), (0, codes[::-1])):
        for c in order:
            t.XTestFakeKeyEvent(d, c, down, 0)
            x.XSync(d, 0)
            time.sleep(.02)


def klipper(method, *args):
    """KDE's clipboard history. It keeps the text after we have gone."""
    out = run("busctl", "--user", "--json=short", "call", "org.kde.klipper", "/klipper", "org.kde.klipper.klipper", method, *args)
    return (json.loads(out).get("data") or [""])[0] if out else ""


def copy_text(text):
    if WAYLAND:
        return klipper("setClipboardContents", "s", text)
    # xclip stays behind to hand the text out, so it must not hold our output open
    subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode("utf-8", "replace"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def paste():
    """Paste into the window in front, once a menu has closed. Wayland does not let programs press keys, so there you do it."""
    if WAYLAND:
        return notify("Copied", "Press Ctrl+V to paste it, or Ctrl+Shift+V in a terminal.", "edit-paste")
    time.sleep(.25)  # let the window get the focus back
    w = screen().get_active_window()
    terminal = w and any(c.lower() in TERMINALS for c in classes(w))
    press(*(["Control_L", "Shift_L", "v"] if terminal else ["Control_L", "v"]))


def kwin_action(name):
    """Run one of KWin's registered actions."""
    run("busctl", "--user", "call", "org.kde.kglobalaccel", "/component/kwin", "org.kde.kglobalaccel.Component",
        "invokeShortcut", "s", name)


# --- modes: what is on, as the KWin scripts report it to bin/modes ---

MODES = "org.lmux.Modes"
MESSAGES = "big", "small", "off"


def app_name(cls):
    info = app_for([cls])
    return info.get_display_name() if info else cls


def pad_name(data):
    return "Terminal" if data["app"] == "lmux-scratchpad" else data["title"] or app_name(data["app"])


def mode_on(kind, data):
    return bool(data) and data.get("on", True) and data.get("scope") != "off"


def describe(kind, data):
    """(name, state) in words for what a script reported."""
    if kind == "stage":
        return "Stage Manager", "on" if data["on"] else "off"
    if kind == "tiling":
        if data["scope"] == "app":
            return "Tiling", f"only {app_name(data['app'])}" if data["app"] else "one app, none chosen yet"
        return "Tiling", {"all": "all apps", "off": "off"}[data["scope"]]
    return "Scratchpad", f"{pad_name(data)} ({'hidden' if data['hidden'] else 'showing'})" if data else "empty"


def messages(change=None):
    """How messages show: one of MESSAGES."""
    path = CONFIG + "/messages"
    if change:
        os.makedirs(CONFIG, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(change + "\n")
    try:
        with open(path, encoding="utf-8") as f:
            now = f.read().strip()
    except OSError:
        now = ""
    return now if now in MESSAGES else MESSAGES[0]


def say(title, text=""):
    """A message in the style the user chose. Nothing if bin/modes does not run."""
    run("busctl", "--user", "--auto-start=no", "--", "call", MODES, "/", MODES, "Say", "ss", title, text)


# --- GTK look ---

def layer(w, keyboard=True, whole=False, **edges):
    """On Wayland a window cannot place itself; this puts it over the others, at a distance from the edges given (top, left,
    right, bottom) or else in the middle; whole fills the screen in use. Returns False on X11. The first call must come before the window is shown."""
    if not WAYLAND:
        return False
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import GtkLayerShell as L
    if not L.is_layer_window(w):
        L.init_for_window(w)
        L.set_namespace(w, "lmux")
        L.set_layer(w, L.Layer.OVERLAY)
        L.set_keyboard_mode(w, L.KeyboardMode.EXCLUSIVE if whole else L.KeyboardMode.ON_DEMAND if keyboard else L.KeyboardMode.NONE)
    if whole:
        L.set_exclusive_zone(w, -1)  # over panels too
        edges = dict.fromkeys(("top", "left", "right", "bottom"), 0)
    for name, distance in edges.items():
        edge = getattr(L.Edge, name.upper())
        L.set_anchor(w, edge, True)
        L.set_margin(w, edge, int(distance))
    return True


CSS = b"""
.lmux { background-color: #26262a; color: #f2f2f7; border-radius: 14px; font-family: "Noto Sans"; font-size: 14px; }
.lmux label { color: #f2f2f7; } .lmux .dim { color: #8e8e93; font-size: 12px; }
.lmux button { background: #3a3a40; color: #f2f2f7; border: none; border-radius: 10px; padding: 8px 12px; box-shadow: none;
  text-shadow: none; }
.lmux button:disabled { opacity: .4; }
.lmux button:hover { background: #4a4a52; } .lmux button:focus { outline: 2px solid #0a84ff; }
.lmux button.on, .lmux button:checked { background: #0a84ff; } .lmux button.warn { background: #d1383d; }
.lmux scale trough { background: #3a3a40; min-height: 6px; border: none; border-radius: 3px; }
.lmux scale highlight { background: #0a84ff; border: none; border-radius: 3px; }
.lmux textview, .lmux textview text, .lmux scrolledwindow, .lmux viewport { background-color: #1e1e21; color: #f2f2f7; }
"""


def style(widget):
    from gi.repository import Gdk, Gtk
    p = Gtk.CssProvider()
    p.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    widget.get_style_context().add_class("lmux")
