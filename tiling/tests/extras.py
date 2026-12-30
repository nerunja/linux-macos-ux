#!/usr/bin/env python3
"""Drive the commands in bin/ in a real KWin on a private X display. Usage: extras.py [scenario ...]
LMUX_SHOTS=folder keeps screenshots. Sound, network and power commands are replaced by stand-ins."""
import json, os, subprocess, sys, time
import live
HERE, ROOT = live.HERE, os.path.abspath(live.HERE + "/../..")
BIN = ROOT + "/bin/"
STANDINS = {"wpctl": 'case "$1" in get-volume) echo "Volume: 0.40";; status) printf " ├─ Sinks:\\n │  *   72. Card HDMI [vol: 0.4]\\n │      34. Card Headphones [vol: 0.4]\\n │  \\n";; esac',
    "nmcli": '[ "$#" = 2 ] && echo enabled', "bluetoothctl": '[ "$1" = show ] && echo "Powered: no"',
    "xfce4-session-logout": "", "xflock4": "", "notify-send": "", "pavucontrol": ""}

def prepare(s):
    """Stand-ins, small apps with desktop entries, and the menu theme."""
    d = s.dir + "/standins"; os.mkdir(d); s.calls = s.dir + "/calls"; open(s.calls, "w").close()
    for name, does in STANDINS.items():
        open(f"{d}/{name}", "w").write(f'#!/bin/sh\necho "{name} $*" >> {s.calls}\n{does}\ntrue\n'); os.chmod(f"{d}/{name}", 0o755)
    s.env["PATH"] = d + ":" + s.env["PATH"]
    apps = s.dir + "/data/applications"; os.makedirs(apps)
    for a in "AppA", "AppB", "AppC":
        run = f"{s.dir}/{a}.sh"
        open(run, "w").write(f'#!/bin/sh\nexec /usr/bin/python3 {HERE}/client.py {a} {a}-$$\n'); os.chmod(run, 0o755)
        open(f"{apps}/{a.lower()}.desktop", "w").write(f"[Desktop Entry]\nType=Application\nName={a}\nExec={run}\n")
    for f in "spotlight", "files", "shortcuts":
        os.makedirs(s.dir + "/config/linux-macos-ux", exist_ok=True)
        open(f"{s.dir}/config/linux-macos-ux/{f}.rasi", "w").write(open(f"{ROOT}/config/rofi/{f}.rasi").read())
    # what KWin's session bus needs to know to be reached by busctl --user
    s.env["XDG_CURRENT_DESKTOP"] = "XFCE"

def cmd(s, *a, check=True):
    out = s.dir + "/out"  # a file: started apps would keep a pipe open
    p = subprocess.run([BIN + a[0], *a[1:]], env=s.env, stdout=open(out, "w"), stderr=subprocess.STDOUT, timeout=60)
    said = "\n".join(l for l in open(out).read().strip().split("\n") if "Glycin" not in l)
    assert not check or p.returncode == 0, said
    return said

def begin(s, *a, wait=1.5): p = s.start([BIN + a[0], *a[1:]], s.env, stderr=open(s.dir + "/err", "a")); time.sleep(wait); return p
def errors(s): return "".join(l for l in open(s.dir + "/err") if l.strip() and "Glycin" not in l and "Storing screenshot" not in l) if os.path.exists(s.dir + "/err") else ""
def calls(s): return open(s.calls).read()
def titles(s, start=""): return sorted(t for t in s.state() if t.startswith(start) and t)
def active(s): return s.js("return workspace.activeWindow ? workspace.activeWindow.caption : ''")
def mouse(s, *a): subprocess.run(["/usr/bin/python3", HERE + "/press.py", *map(str, a)], env=s.env, check=True); time.sleep(.6)
def board(s, *a): return subprocess.run(["xclip", "-selection", "clipboard", "-o", *a], env=s.env, capture_output=True, timeout=5).stdout
def shot(s, name):
    if os.environ.get("LMUX_SHOTS"):
        subprocess.run(["/usr/bin/python3", "-c", "import sys,gi;gi.require_version('Gdk','3.0');from gi.repository import Gdk;w=Gdk.get_default_root_window();"
            "Gdk.pixbuf_get_from_window(w,0,0,w.get_width(),w.get_height()).savev(sys.argv[1],'png',[],[])", f"{os.environ['LMUX_SHOTS']}/{name}.png"], env=s.env, stderr=subprocess.DEVNULL)

def clipboard(s):
    begin(s, "clipboard", "--watch"); d = s.dir + "/run/linux-macos-ux/clipboard"
    def copy(data, *a): subprocess.run(["xclip", "-selection", "clipboard", *a], input=data, env=s.env); time.sleep(.5)
    history = lambda: [open(e.path, "rb").read() for e in sorted(os.scandir(d), key=lambda e: -e.stat().st_mtime_ns)]
    copy(b"first copy"); copy(b"second copy"); copy(b"first copy"); assert history() == [b"first copy", b"second copy"], history()
    subprocess.run(["/usr/bin/python3", HERE + "/entry.py", "--secret"], env=s.env); time.sleep(.5); assert len(history()) == 2
    assert os.stat(d).st_mode & 0o77 == 0
    png = s.dir + "/p.png"; subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=80x60", "-frames:v", "1", png], check=True)
    copy(open(png, "rb").read(), "-t", "image/png"); assert len(history()) == 3 and history()[0][:4] == b"\x89PNG"
    out = s.dir + "/typed"
    s.start(["/usr/bin/python3", HERE + "/entry.py", "Field", "field", out], s.env); s.until(lambda: "field" in s.state(), "field"); time.sleep(.5)
    begin(s, "clipboard"); shot(s, "clipboard"); s.press("Down"); s.press("Down"); s.press("Return")
    assert open(out).read() == "second copy", open(out).read()
    begin(s, "clipboard"); s.press("Alt_L", "Delete"); time.sleep(.5); s.press("Escape"); assert b"second copy" not in history() and len(history()) == 2, history()
    begin(s, "clipboard"); s.press("Up"); s.press("Return"); time.sleep(.5); assert history() == []     # last row: clear
    begin(s, "clipboard"); s.press("Return"); time.sleep(.5); copy(b"not kept"); assert history() == []  # only row: pause
    begin(s, "clipboard"); s.press("Return"); time.sleep(.5); copy(b"kept"); assert history() == [b"kept"]
    second = subprocess.run([BIN + "clipboard", "--watch"], env=s.env, timeout=5); assert second.returncode == 0   # only one runs

def jump(s):
    open(s.dir + "/config/linux-macos-ux/jump-apps", "w").write("# mine\nappa\nappb\n")
    assert cmd(s, "jump", "--list") == "1 appa\n2 appb"
    cmd(s, "jump", "1"); s.until(lambda: titles(s, "AppA"), "AppA to start"); time.sleep(.5)
    s.open("AppA", "a2"); s.open("AppA", "a3"); s.open("AppB", "b1"); one = titles(s, "AppA")[0]
    cmd(s, "jump", "1"); time.sleep(.5); assert active(s) == "a3"
    seen = []
    for _ in range(4): cmd(s, "jump", "1"); time.sleep(.4); seen.append(active(s))
    assert seen[:3] == [one, "a2", "a3"] and seen[3] == one, seen
    s.do("b1", "w.desktops=[workspace.desktops[2]];w.minimized=true"); cmd(s, "jump", "2"); time.sleep(.6)
    assert active(s) == "b1" and s.js("return workspace.desktops.indexOf(workspace.currentDesktop)") == 2 and not s.state()["b1"]["min"]
    assert "No such app" in cmd(s, "jump", "nothing", check=False)

def workspaces(s):
    def kinds(d): return sorted((t[:4], w["g"], w["m"]) for t, w in s.state().items() if t.startswith("App") and w["d"] == d)
    for a in "AppA", "AppB", "AppC": cmd(s, "jump", a.lower()); s.until(lambda: titles(s, a), a)
    time.sleep(.5); a, b, c = titles(s, "App")
    s.do(a, "w.frameGeometry={x:900,y:100,width:500,height:400}"); s.do(b, "w.frameGeometry={x:40,y:60,width:600,height:700}"); s.do(c, "w.setMaximize(true,true)")
    before = kinds(0); assert "3 windows" in cmd(s, "workspace", "save", "my work"); assert cmd(s, "workspace", "list") == "my work"
    assert "Opened" in cmd(s, "workspace", "open", "my work"); time.sleep(.5)   # this one is in use, so it goes to the next
    assert kinds(1) == before and kinds(0) == before, (before, kinds(1))
    assert "in use" not in cmd(s, "workspace", "open", "my work")
    s.js("workspace.currentDesktop=workspace.desktops[3]"); s.key("Tile All"); cmd(s, "workspace", "open", "my work"); time.sleep(.8)
    new = [t for t, w in s.state().items() if w["d"] == 3 and t]; assert len(new) == 3; s.tiled(*new)
    assert "Every workspace" in cmd(s, "workspace", "open", "my work"); assert "no saved" in cmd(s, "workspace", "open", "other")
    assert cmd(s, "workspace", "save", "../x", check=False).startswith("Choose a name")
    begin(s, "workspace"); shot(s, "workspaces"); s.press("Alt_L", "Delete"); s.press("Down"); s.press("Return"); assert cmd(s, "workspace", "list") == ""
    assert not errors(s), errors(s)

def quick_settings(s):
    s.open("AppA", "a1"); p = begin(s, "quick-settings", wait=2.5); shot(s, "quick-settings")
    g = s.state()["Quick settings"]["g"]; assert g[0] + g[2] <= 1600 and g[1] < 40, g
    s.press("Right"); assert "wpctl set-volume" in calls(s), calls(s)
    for want, x in ("nmcli radio wifi off", .13), ("bluetoothctl power on", .37):
        y = g[1] + 147
        mouse(s, "--click", int(g[0] + g[2] * x), int(y)); assert want in calls(s), (want, calls(s), g)
    # power asks first
    y = int(g[1] + g[3] - 50); x = int(g[0] + g[2] * .9)
    mouse(s, "--click", x, y); assert "session-logout" not in calls(s); shot(s, "quick-settings-sure")
    mouse(s, "--click", x, y); time.sleep(.5); assert "xfce4-session-logout --halt" in calls(s), calls(s)
    s.until(lambda: p.poll() is not None, "panel to close")
    p = begin(s, "quick-settings", wait=2); begin(s, "quick-settings"); assert p.poll() is not None    # the key closes it
    p = begin(s, "quick-settings", wait=2); s.focus("a1"); time.sleep(.6); assert p.poll() is not None  # so does leaving it
    status = lambda: cmd(s, "quick-settings", "--status").split("\n")
    assert status() == ["Stage Manager: off", "Tiling: off", "Scratchpad: empty"], status()
    s.key("Tile All"); assert status()[1] == "Tiling: all apps", status()
    s.key("Tile App"); assert status()[1] == "Tiling: only AppA", status(); s.key("Tile Off")
    s.press("Super_L", "Shift_L", "s"); assert status()[2] == "Scratchpad: a1 (showing)", status()
    s.press("Super_L", "s"); assert status()[2] == "Scratchpad: a1 (hidden)", status()
    s.press("Super_L", "s"); s.press("Super_L", "Shift_L", "s"); s.open("AppB", "b1"); s.focus("a1")
    p = begin(s, "quick-settings", wait=2.5); shot(s, "quick-settings-status")
    g = s.state()["Quick settings"]["g"]
    for x, want in (.59, "all apps"), (.59, "all apps"), (.84, "only AppA"), (.335, "off"):   # the second click keeps it
        mouse(s, "--click", int(g[0] + g[2] * x), g[1] + 737); shot(s, "quick-settings-tiling")
        assert status()[1] == "Tiling: " + want and p.poll() is None, (want, status(), g)
    s.press("Escape"); s.focus("a1"); s.press("Super_L", "Shift_L", "s")
    p = begin(s, "quick-settings", wait=2.5); g = s.state()["Quick settings"]["g"]
    press = lambda: mouse(s, "--click", int(g[0] + g[2] * .59), g[1] + 786)
    press(); shot(s, "quick-settings-pad"); assert status()[2] == "Scratchpad: a1 (hidden)" and p.poll() is None, (status(), g)
    press(); s.until(lambda: p.poll() is not None, "panel to close"); assert status()[2] == "Scratchpad: a1 (showing)", status()
    cmd(s, "quick-settings", "--flip", "Night light"); assert subprocess.run(["kreadconfig6", "--file", "kwinrc", "--group", "NightColor", "--key", "Active"], env=s.env, capture_output=True, text=True).stdout == "true\n"
    lit = lambda: s.bus("org.kde.KWin", "/org/kde/KWin/NightLight", "org.freedesktop.DBus.Properties", "Get", "ss", "org.kde.KWin.NightLight", "enabled").split()[-1:] == ["true"]
    s.until(lit, "KWin to act on it, not only the file"); cmd(s, "quick-settings", "--flip", "Night light"); s.until(lambda: not lit(), "and off again")
    cmd(s, "quick-settings", "--power", "Lock"); cmd(s, "quick-settings", "--power", "Log out"); assert "xflock4" in calls(s) and calls(s).endswith("xfce4-session-logout \n"), calls(s)
    assert not errors(s), errors(s)

def dock_hides(s):
    """The auto-hide buttons in quick settings: greyed out while the dock is off."""
    open(s.dir + "/standins/plank", "w").write("#!/bin/sh\n"); os.chmod(s.dir + "/standins/plank", 0o755); state = s.dir + "/config/linux-macos-ux/dock-panels"
    subprocess.run(["xfconf-query", "-c", "xfce4-panel", "-p", "/panels", "-n", "-a", "-t", "int", "-s", "1", "-t", "int", "-s", "2"], env=s.env)
    begin(s, "quick-settings", wait=2.5); g = s.state()["Quick settings"]["g"]; at = lambda x, y: mouse(s, "--click", int(g[0] + g[2] * x), g[1] + y); now = lambda: cmd(s, "dock", "autohide")
    was = now(); [at(x, 326) for x in (.84, .59, .335)]; assert now() == was; shot(s, "dock-hides-off")
    at(.62, 218); s.until(lambda: os.path.exists(state), "the dock"); time.sleep(1); assert now() == "off"
    for x, want in (.84, "on"), (.59, "smart"), (.335, "off"), (.84, "on"): at(x, 326); assert now() == want, want
    shot(s, "dock-hides"); cmd(s, "dock", "autohide", "app"); s.press("Escape"); begin(s, "quick-settings", wait=2.5); at(.59, 326); assert now() == "app"   # already as needed, so it is kept
    at(.62, 218); s.until(lambda: not os.path.exists(state), "the dock to go"); cmd(s, "dock", "on"); assert now() == "app"; cmd(s, "dock", "off")        # and remembered
    assert not errors(s), errors(s)

def placing(s):
    """The rows for the Dock's side and Stage Manager's strip."""
    open(s.dir + "/standins/plank", "w").write("#!/bin/sh\n"); os.chmod(s.dir + "/standins/plank", 0o755); state = s.dir + "/config/linux-macos-ux/dock-panels"
    subprocess.run(["xfconf-query", "-c", "xfce4-panel", "-p", "/panels", "-n", "-a", "-t", "int", "-s", "1", "-t", "int", "-s", "2"], env=s.env)
    begin(s, "quick-settings", wait=2.5); g = s.state()["Quick settings"]["g"]; at = lambda x, y: mouse(s, "--click", int(g[0] + g[2] * x), g[1] + y)
    get = lambda k: subprocess.run(["kreadconfig6", "--file", "kwinrc", "--group", "Script-lmux-stage", "--key", k], env=s.env, capture_output=True, text=True).stdout.strip()
    side, uses, hides, left, middle, right = 424, 375, 473, .33, .59, .845
    assert g[1] + g[3] <= 1000, g
    at(left, 277); assert cmd(s, "dock", "place") == "bottom center"                       # greyed while the dock is off
    at(right, side); at(right, hides); assert get("side") == "1" and get("hide") == "2"    # the strip's rows are not
    at(.78, uses); s.until(lambda: os.path.exists(state), "the dock, for the stage to use"); time.sleep(1); assert get("switcher") == "1"
    shot(s, "placing-dock"); at(left, side); at(left, hides); assert get("side") == "1" and get("hide") == "2"
    at(.39, uses); assert get("switcher") == "0"
    at(left, side); at(left, hides); assert get("side") == "0" and get("hide") == "0"
    at(left, 277); assert cmd(s, "dock", "place") == "left center"
    at(left, side); assert get("sideBeside") == "0" and get("shareEdge") == "0"           # the dock's edge: side by side with it
    at(right, side); assert get("sideBeside") == "1" and get("side") == "0"
    at(middle, side); assert get("sideBeside") == "3"; shot(s, "placing")
    at(right, 277); assert cmd(s, "dock", "place") == "right center"
    at(right, side); assert get("sideBeside") == "1" and get("shareEdge") == "1"; at(left, side); assert get("sideBeside") == "0"
    at(middle, 277); assert cmd(s, "dock", "place") == "bottom center"; at(right, side); assert get("side") == "1"
    drag_dock = lambda: mouse(s, "--drag", int(g[0] + g[2] * .6), g[1] + 519, int(g[0] + g[2] * .99), g[1] + 519)
    drag_dock(); got = subprocess.run(["gsettings", "get", "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/", "offset"], env=s.env, capture_output=True, text=True).stdout.strip(); assert got == "100", got
    plank = lambda *a: subprocess.run(["gsettings", *a[:1], "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/", *a[1:]], env=s.env, capture_output=True, text=True).stdout.strip()
    drag = lambda to, y: mouse(s, "--drag", int(g[0] + g[2] * .6), g[1] + y, int(g[0] + g[2] * to), g[1] + y)
    assert get("linkZoom") == "" and get("linkSizes") == ""; at(.91, 670); time.sleep(.5); assert get("linkZoom") == "0"     # both on until turned off
    drag(.99, 562); drag(.99, 648); time.sleep(1.5)
    assert [plank("get", k) for k in ("icon-size", "zoom-percent", "zoom-enabled")] == ["128", "200", "true"]
    assert get("iconSize") == "128", ("linked sizes move together", get("iconSize"))
    drag(.99, 691); time.sleep(1.5); assert get("zoom") == "600", get("zoom"); shot(s, "placing-sizes")
    drag(.01, 648); time.sleep(1.5); assert plank("get", "zoom-enabled") == "false" and get("zoom") == "600"   # each zoom is its own
    drag(.01, 691); assert get("zoom") == "100"
    at(.91, 670); time.sleep(.5); assert get("linkZoom") == "1"
    drag(.99, 691); time.sleep(1.5); assert get("zoom") == "200" and plank("get", "zoom-percent") == "200" and plank("get", "zoom-enabled") == "true", (get("zoom"), plank("get", "zoom-percent")); shot(s, "placing-linked")
    drag(.01, 648); time.sleep(1.5); assert get("zoom") == "100" and plank("get", "zoom-enabled") == "false", get("zoom")
    plank("set", "zoom-enabled", "true"); plank("set", "zoom-percent", "150"); s.until(lambda: get("zoom") == "150", "a linked zoom to follow the Dock's own settings")
    at(.91, 670); time.sleep(.5); assert get("linkZoom") == "0"
    at(.91, 583); time.sleep(.5); assert get("linkSizes") == "0"; drag(.01, 605); time.sleep(1.5)
    assert get("iconSize") == "24" and plank("get", "icon-size") == "128", (get("iconSize"), plank("get", "icon-size"))
    plank("set", "icon-size", "40"); time.sleep(1.5); assert get("iconSize") == "24", "unlinked, the strip keeps its own"
    at(.91, 583); time.sleep(1); assert get("linkSizes") == "1" and get("iconSize") == plank("get", "icon-size"), (get("iconSize"), plank("get", "icon-size"))
    plank("set", "icon-size", "56"); s.until(lambda: get("iconSize") == "56", "the strip to follow the Dock's own settings")
    assert get("barColor").startswith("#") and len(get("textColor")) == 7, (get("barColor"), get("textColor"))
    cmd(s, "dock", "off"); assert not errors(s), errors(s)

def modes(s):
    """Icons in the panel, and messages: large, small or none."""
    told = live.listen(s, "tray"); every = lambda: ([m[1] for m in told() if m[0] == "icons"] or [{}])[-1]; icons = lambda: {k: v for k, v in every().items() if k != "lmux-quick"}; notes = lambda: [m[1:] for m in told() if m[0] == "note"]
    shows = lambda: "IsViewable" in subprocess.run(["xwininfo", "-name", "lmux-message"], env=s.env, capture_output=True, text=True).stdout
    s.env["LMUX_TRAY"] = "new"; s.key("Tile All"); p = begin(s, "modes"); s.until(lambda: icons() == {"lmux-tiling": "Tiling: all apps"}, "an icon for what was on before"); assert not shows()
    s.until(lambda: every().get("lmux-quick") == "Quick settings", "the icon that is always there")
    assert subprocess.run([BIN + "modes"], env=s.env, timeout=10).returncode == 0     # a second one leaves at once
    s.open("AppA", "a1"); s.open("AppB", "b1"); s.focus("a1")
    s.key("Stage Manager"); assert shows() and active(s) == "a1"; time.sleep(.3); shot(s, "message")
    at = {k.strip(): int(v) for k, _, v in (l.partition(":") for l in subprocess.run(["xwininfo", "-name", "lmux-message"], env=s.env, capture_output=True, text=True).stdout.split("\n")) if v.strip().isdigit()}
    assert abs(at["Absolute upper-left X"] * 2 + at["Width"] - 1600) < 3 and abs(at["Absolute upper-left Y"] * 2 + at["Height"] - 1000) < 3, at
    s.until(lambda: len(icons()) == 2, "stage icon"); s.until(lambda: not shows(), "message to go")
    s.press("Super_L", "Shift_L", "s"); assert shows(); shot(s, "message-long"); s.until(lambda: "lmux-scratchpad" in icons(), "scratchpad icon"); assert icons()["lmux-scratchpad"] == "Scratchpad: a1 (showing)"
    s.until(lambda: not shows(), "message to go"); s.press("Super_L", "s"); assert not shows(); s.until(lambda: icons()["lmux-scratchpad"].endswith("(hidden)"), "new title")
    s.js("workspace.currentDesktop=workspace.desktops[1]"); s.until(lambda: list(icons()) == ["lmux-scratchpad"], "icons of the other workspace"); assert not shows(); s.js("workspace.currentDesktop=workspace.desktops[0]")
    s.until(lambda: len(icons()) == 3, "icons at home"); assert notes() == []
    assert cmd(s, "modes", "--messages") == "big"; cmd(s, "modes", "--messages", "small"); s.key("Tile Off"); s.until(lambda: notes() == [["Tiling: off", "Super+Alt+T tiles all apps"]], "small message"); assert not shows()
    cmd(s, "modes", "--say", "--a <b>", "x & <y>"); s.until(lambda: notes()[-1] == ["--a <b>", "x &amp; &lt;y&gt;"], "text with signs in it")
    cmd(s, "modes", "--messages", "off"); s.key("Tile All"); s.until(lambda: "lmux-tiling" in icons(), "icon"); assert not shows() and len(notes()) == 2
    # with every mode off the quick settings icon stays, and a click on it opens them
    s.key("Tile Off"); s.key("Stage Manager"); s.press("Super_L", "s"); s.press("Super_L", "Shift_L", "s")
    s.until(lambda: list(every()) == ["lmux-quick"], "only the quick settings icon")
    s.bus([m for m in told() if m[0] == "icons" and len(m) == 3 and list(m[1])[-1] == "lmux-quick"][0][2], "/StatusNotifierItem", "org.kde.StatusNotifierItem", "Activate", "ii", "1", "1")
    s.until(lambda: "Quick settings" in s.state(), "quick settings")
    assert not errors(s), errors(s); assert p.poll() is None

def timers(s):
    """Typed in the search, started, listed, stopped and over. systemd is replaced: the real one belongs to the desktop."""
    d = s.dir + "/standins/"; u = s.dir + "/units"; os.mkdir(u)
    open(d + "systemd-run", "w").write(f"""#!/usr/bin/python3
import subprocess, sys, time, os
a = sys.argv[1:]; get = lambda k: next(x.split("=", 1)[1] for x in a if x.startswith(k + "=")); f = "{u}/" + get("--unit")
open(f, "w").write(get("--description"))
if os.fork() == 0:
    time.sleep(max(0, int(get("--on-calendar")[1:]) - time.time()))
    if os.path.exists(f): os.unlink(f); subprocess.run(a[a.index("--expand-environment=no") + 1:])
""")
    open(d + "systemctl", "w").write(f"""#!/usr/bin/python3
import json, os, sys
if "list-units" in sys.argv: print(json.dumps([{{"unit": n + ".timer", "description": open("{u}/" + n).read()}} for n in os.listdir("{u}")]))
if "stop" in sys.argv: os.unlink("{u}/" + sys.argv[-1].removesuffix(".timer"))
""")
    for n in "systemd-run", "systemctl": os.chmod(d + n, 0o755)
    e = {**s.env, "ROFI_HEADERS": os.environ.get("ROFI_HEADERS", "/usr/include")}; subprocess.run([ROOT + "/answers/install.sh"], env=e, check=True, stdout=subprocess.DEVNULL)
    begin(s, "modes"); shows = lambda: "IsViewable" in subprocess.run(["xwininfo", "-name", "lmux-message"], env=s.env, capture_output=True, text=True).stdout
    p = begin(s, "spotlight", wait=2)
    for c in "10 min tea": subprocess.run(["/usr/bin/python3", HERE + "/press.py", {" ": "space"}.get(c, c)], env=s.env, check=True)
    time.sleep(.6); shot(s, "timer"); s.press("Return"); s.until(lambda: os.listdir(u), "the timer"); s.until(shows, "message"); shot(s, "timer-set")
    assert open(f"{u}/{os.listdir(u)[0]}").read() == "tea" and abs(int(os.listdir(u)[0].split("-")[2]) - time.time() - 600) < 5, os.listdir(u)
    begin(s, "timer"); shot(s, "timer-list"); s.press("Return"); s.until(lambda: not os.listdir(u), "the timer to stop"); time.sleep(.5); assert "No timers" in calls(s), calls(s)
    s.until(lambda: not shows(), "message to go"); cmd(s, "timer", "--start", "+6", "$HOME & 'x'"); s.until(lambda: not shows(), "message to go")
    s.until(lambda: "-u critical $HOME & 'x' Time is up" in calls(s), "the end of the timer", 12); assert shows(); shot(s, "timer-over"); assert not errors(s), errors(s)

def focus(s):
    loaded = lambda: "true" in s.bus("org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "isEffectLoaded", "s", "diminactive")
    dnd = lambda: subprocess.run(["xfconf-query", "-c", "xfce4-notifyd", "-p", "/do-not-disturb"], env=s.env, capture_output=True, text=True).stdout.strip()
    s.open("AppA", "a1"); s.open("AppB", "b1")
    cmd(s, "focus-mode", "on"); cmd(s, "focus-mode", "on"); time.sleep(1); shot(s, "focus"); assert loaded() and dnd() == "true" and cmd(s, "focus-mode", "status") == "on"
    s.bus("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure"); time.sleep(.5); assert loaded()
    cmd(s, "focus-mode", "toggle"); assert not loaded() and dnd() == "false" and cmd(s, "focus-mode", "status") == "off"
    subprocess.run(["xfconf-query", "-c", "xfce4-notifyd", "-p", "/do-not-disturb", "-s", "true"], env=s.env)
    cmd(s, "focus-mode", "on"); cmd(s, "focus-mode", "off"); assert dnd() == "true"   # it was on before, so it stays on

def zones(s):
    s.open("AppA", "a1"); s.do("a1", "w.frameGeometry={x:600,y:400,width:400,height:300}")
    mouse(s, "--drag", 800, 415, 200, 500, "Shift_L"); shot(s, "zone"); g = s.state()["a1"]["g"]
    assert g[0] < 10 and abs(g[2] - 400) < 12 and g[3] > 980, g                      # KWin's left quarter
    s.open("AppB", "b1"); s.open("AppC", "c1"); s.key("Tile All"); s.tiled("a1", "b1", "c1"); r = s.state()["c1"]["g"]
    mouse(s, "--drag", r[0] + r[2] // 2, r[1] + 12, 800, 500, "Shift_L"); g = s.state()["c1"]["g"]
    assert abs(g[0] - 400) < 12 and abs(g[2] - 800) < 16, g; s.tiled("a1", "b1")     # a dropped window leaves the tiling

def side_zones(s):
    """Shift-drag: halves and quarters on both sides, by where the pointer is."""
    s.key("Side Zones"); s.open("AppA", "a1"); start = s.state()["a1"]["g"]; at = lambda: s.state()["a1"]["g"]
    def drag(x, y): g = at(); mouse(s, "--drag", g[0] + g[2] // 2, g[1] + 12, x, y, "Shift_L")
    L, R, T, B = (8, 788), (804, 788), (8, 488), (504, 488); whole = (8, 984)
    for x, y, h, v in [(1500, 500, R, whole), (1500, 100, R, T), (1500, 900, R, B), (100, 500, L, whole), (100, 100, L, T), (100, 900, L, B)]:
        drag(x, y); assert at() == [h[0], v[0], h[1], v[1]], (x, y, at())
    g = at(); mouse(s, "--drag", g[0] + 394, g[1] + 12, 800, 300); assert at()[2:] == start[2:], (at(), start)    # without Shift: old size
    s.open("AppB", "b1"); s.open("AppC", "c1"); s.focus("a1"); drag(100, 500)
    for w, y in ("b1", 100), ("c1", 900): s.focus(w); g = s.state()[w]["g"]; mouse(s, "--drag", g[0] + 100, g[1] + 12, 1500, y, "Shift_L")
    s.tiled("a1", "b1", "c1"); mouse(s, "--drag", 797, 300, 997, 300); g = at(); assert g[2] > 900, g; s.tiled("a1", "b1", "c1")
    drag(1500, 500); assert at() == [804, 8, 788, 984], at()                                # resizing did not change the zones
    assert open(s.dir + "/config/kwinrc").read().count('"width":0.5') == 6                   # kept for the next login
    p = begin(s, "snap"); shot(s, "snap-side"); assert s.state()["Snap layouts"]["g"][3] < 400; s.press("Escape")   # not offered as a layout
    s.key("Side Zones"); assert s.js("return workspace.tilingForScreen(workspace.activeScreen.name).rootTile.tiles.length") == 6
    mouse(s, "--move", 20, 20); assert not errors(s), errors(s)

def snapbar(s):
    """Dragging to the top edge shows the layouts; dropping on a cell places the window, elsewhere it does not."""
    import threading
    bar = lambda: s.js("return workspace.windowList().filter(function(w){return w.caption==='lmux-snapbar'&&!w.hidden}).length")
    cells = json.loads(subprocess.run(["node", "-e", "const L=require('./tiling/src/logic.js');console.log(JSON.stringify(L.snapBar({x:0,y:0,width:1600,height:1000})))"], cwd=ROOT, capture_output=True, text=True).stdout)["cells"]
    mid = lambda c: (c["x"] + c["width"] // 2, c["y"] + c["height"] // 2); g = lambda t="a1": s.state()[t]["g"]
    s.open("AppA", "a1"); start = g(); assert not bar()
    def drag(*to): r = g(); mouse(s, "--path", r[0] + r[2] // 2, r[1] + 12, *to)
    t = threading.Thread(target=drag, args=(800, 2, *mid(cells[1]))); t.start(); time.sleep(1.55); shot(s, "snapbar"); t.join()
    assert g() == [804, 8, 788, 984], (g(), open(s.log).read()[-1500:]); assert not bar()            # halves, right
    drag(800, 2, *mid(cells[-1])); assert g() == [804, 504, 788, 488], g()                            # quarters, bottom right
    drag(800, 2, 800, 500); assert g()[2:] == start[2:] and g()[1] > 300, g()                         # left the bar again
    r = g(); drag(*mid(cells[1])); assert g()[2:] == r[2:], g()                                       # never touched the edge: no bar, no snap
    s.open("AppB", "b1"); s.key("Tile All"); s.tiled("a1", "b1"); s.focus("b1"); r = g("b1")
    mouse(s, "--path", r[0] + r[2] // 2, r[1] + 12, 800, 2, *mid(cells[0])); assert g("b1") == [8, 8, 788, 984], g("b1"); s.tiled("a1")
    assert not [l for l in open(s.log) if "snapbar" in l and "rror" in l]

def answers(s):
    """Sums and conversions in the app search."""
    e = {**s.env, "ROFI_HEADERS": os.environ.get("ROFI_HEADERS", "/usr/include")}; subprocess.run([ROOT + "/answers/install.sh"], env=e, check=True, stdout=subprocess.DEVNULL)
    keys = {" ": "space", "%": ("Shift_L", "5"), "+": ("Shift_L", "equal"), ".": "period"}
    def type_(text):
        for c in text: k = keys.get(c, c); subprocess.run(["/usr/bin/python3", HERE + "/press.py", *([k] if isinstance(k, str) else k)], env=s.env, check=True)
        time.sleep(.6)
    p = begin(s, "spotlight", wait=2); type_("18% of 2450"); shot(s, "answer"); s.press("Return"); s.until(lambda: p.poll() is not None, "the end"); assert board(s) == b"441", (board(s), errors(s))
    p = begin(s, "spotlight", wait=2); type_("5 miles in km"); shot(s, "answer-km"); s.press("Return"); time.sleep(.3); assert board(s) == b"8.04672", board(s)
    p = begin(s, "spotlight", wait=2); type_("appb"); shot(s, "answer-app"); s.press("Return"); s.until(lambda: titles(s, "AppB"), "an app still opens")
    open(s.dir + "/data/linux-macos-ux/rofi/built-for", "w").write("1 1"); p = begin(s, "spotlight", wait=2); type_("2+3"); shot(s, "answer-none"); s.press("Escape"); assert not errors(s), errors(s)

def look(s):
    """Emoji, snippets and a colour from the screen."""
    out = s.dir + "/typed"; s.start(["/usr/bin/python3", HERE + "/entry.py", "Field", "field", out], s.env); s.until(lambda: "field" in s.state(), "field"); time.sleep(.5)
    def type_(text):
        for c in text: subprocess.run(["/usr/bin/python3", HERE + "/press.py", {" ": "space"}.get(c, c)], env=s.env, check=True)
        time.sleep(.6)
    begin(s, "emoji", wait=2); shot(s, "emoji"); type_("rupee"); shot(s, "emoji-rupee"); s.press("Return"); time.sleep(.5); assert open(out).read() == "\u20b9", (open(out).read(), errors(s))
    begin(s, "emoji", wait=2); type_("thumbs up"); s.press("Alt_L", "Return"); assert board(s).decode().startswith("\U0001f44d"), board(s)
    begin(s, "emoji", wait=2); shot(s, "emoji-recent"); s.press("Down"); s.press("Return"); time.sleep(.5); assert open(out).read() == "\u20b9\u20b9", open(out).read()
    subprocess.run(["xclip", "-selection", "clipboard"], input=b"On {date}:\nhello", env=s.env)
    begin(s, "snippets"); s.press("Return"); time.sleep(.5); type_("greeting"); shot(s, "snippet-name"); s.press("Return"); d = s.dir + "/config/linux-macos-ux/snippets"
    assert open(d + "/greeting.txt").read() == "On {date}:\nhello", os.listdir(d)
    begin(s, "snippets"); shot(s, "snippets"); s.press("Alt_L", "Return"); time.sleep(.5); assert board(s).decode() == time.strftime("On %Y-%m-%d:\nhello"), board(s)
    begin(s, "snippets"); s.press("Alt_L", "Delete"); time.sleep(1); s.press("Escape"); assert not os.listdir(d)
    s.start(["/usr/bin/python3", HERE + "/entry.py", "--menu"], s.env); s.until(lambda: "menu" in s.state(), "menu window"); time.sleep(.5); x, y, w, h = s.state()["menu"]["g"]
    mouse(s, "--click", x + 100, y + 100); s.press("Escape")
    begin(s, "capture", "colour", wait=1.5); mouse(s, "--move", 300, 300); mouse(s, "--move", x + 5, y + 80); shot(s, "colour"); mouse(s, "--click", 20, 900); time.sleep(.5)
    assert board(s) == b"#000000", (board(s), errors(s)); begin(s, "capture", "colour", wait=1.5); mouse(s, "--click", x + 200, y + 200); time.sleep(.5); assert board(s) == b"#f6f5f4", board(s)
    assert not errors(s), errors(s)

def rules(s):
    """App rules: workspace, place and tiling, for the next window of the app."""
    where = lambda t: (s.state()[t]["d"], s.state()[t]["g"])
    s.open("AppA", "a1"); begin(s, "app-rules"); shot(s, "rules"); s.press("Return"); time.sleep(.5); s.press("Down"); s.press("Down"); s.press("Down"); s.press("Return"); time.sleep(1); shot(s, "rules-set"); s.press("Escape")
    s.open("AppA", "a2"); assert where("a2")[0] == 2, (where("a2"), open(s.dir + "/config/kwinrulesrc").read(), errors(s))        # workspace 3
    s.js("workspace.currentDesktop=workspace.desktops[0]"); s.open("AppB", "b1"); assert where("b1")[0] == 0, where("b1")
    s.do("b1", "w.frameGeometry={x:200,y:150,width:640,height:480}"); s.focus("b1")
    begin(s, "app-rules"); s.press("Down"); s.press("Return"); time.sleep(1); s.press("Escape"); s.close("b1"); s.key("Tile All"); s.open("AppB", "b2"); time.sleep(.5)
    assert where("b2") == (0, [200, 150, 640, 480]), (where("b2"), open(s.dir + "/config/kwinrc").read()); s.tiled("a1")
    begin(s, "app-rules"); s.press("Down"); s.press("Down"); s.press("Return"); time.sleep(1); s.press("Escape"); time.sleep(.5); s.tiled("a1", "b2")
    text = open(s.dir + "/config/kwinrulesrc").read(); assert text.count("Description=lmux: ") == 2 and "count=2" in text, text
    open(s.dir + "/config/kwinrulesrc", "w").write(text.replace("count=2", "count=3").replace("rules=", "rules=mine,") + "[mine]\nDescription=Mine\nabove=true\naboverule=2\nwmclass=x\nwmclassmatch=1\n")
    begin(s, "app-rules"); s.press("Up"); s.press("Return"); time.sleep(.5); s.press("Return"); time.sleep(1); s.press("Escape")   # all apps: remove AppA's
    text = open(s.dir + "/config/kwinrulesrc").read(); assert text.count("lmux: ") == 1 and "count=2" in text and "[mine]" in text, text
    s.open("AppA", "a3"); assert where("a3")[0] == 0
    cmd(s, "app-rules", "--remove-all"); text = open(s.dir + "/config/kwinrulesrc").read(); assert "lmux: " not in text and "rules=mine\n" in text and "Description=Mine" in text, text
    assert not errors(s), errors(s)

def white_sur(s):
    for d in "themes/WhiteSur-Light", "themes/WhiteSur-Dark", "icons/WhiteSur-light", "icons/WhiteSur-dark", "aurorae/themes/WhiteSur", "aurorae/themes/WhiteSur-dark": os.makedirs(f"{s.dir}/data/{d}")
    open(s.dir + "/standins/systemctl", "w").write(f'#!/bin/sh\necho "systemctl $*" >> {s.calls}\n'); os.chmod(s.dir + "/standins/systemctl", 0o755)

def colours(s):
    """Light by day and dark in the evening."""
    white_sur(s); now = s.dir + "/now"; open(s.dir + "/standins/date", "w").write(f'#!/bin/sh\n[ "$1" = +%H:%M ] && exec cat {now}\nexec /usr/bin/date "$@"\n'); os.chmod(s.dir + "/standins/date", 0o755)
    def at(t): open(now, "w").write(t + "\n"); cmd(s, "mac-look", "auto", "now"); return cmd(s, "mac-look", "colour")
    cmd(s, "mac-look", "on"); open(now, "w").write("12:00\n"); cmd(s, "mac-look", "auto", "on"); assert cmd(s, "mac-look", "auto", "status") == "07:00 19:00"
    assert [at(t) for t in ("06:59", "07:00", "18:59", "19:00", "23:59", "00:00")] == ["dark", "light", "light", "dark", "dark", "dark"]
    cmd(s, "mac-look", "auto", "on", "20:00", "04:00"); assert [at(t) for t in ("19:59", "20:00", "03:59", "04:00")] == ["dark", "light", "light", "dark"]
    unit = s.dir + "/config/systemd/user/lmux-look"; assert "OnCalendar=20:00" in open(unit + ".timer").read()
    p = subprocess.run(["systemd-analyze", "--user", "verify", unit + ".timer", unit + ".service"], capture_output=True, text=True); assert p.returncode == 0 and "lmux-look" not in p.stderr, p.stderr
    for bad in ("7", "19:00"), ("25:00", "19:00"), ("07:00", "07:00"): assert "imes" in cmd(s, "mac-look", "auto", "on", *bad, check=False)
    cmd(s, "mac-look", "off"); assert at("12:00") == "light" and cmd(s, "mac-look", "status") == "off"        # off stays off
    cmd(s, "mac-look", "on"); begin(s, "spotlight", "--settings", wait=2); s.press("c"); s.press("o"); s.press("l"); s.press("o"); shot(s, "colours"); s.press("Return"); time.sleep(.6); shot(s, "colours-choice"); s.press("Up"); s.press("Return"); time.sleep(2); s.press("Escape")
    assert cmd(s, "mac-look", "colour") == "dark" and cmd(s, "mac-look", "auto", "status") == "off" and not os.path.exists(unit + ".timer"), errors(s)
    assert not errors(s), errors(s)

def undo(s):
    """Everything on, then scripts/undo.sh: xfwm4 runs and nothing of ours is left."""
    white_sur(s); q = lambda *a: subprocess.run(["xfconf-query", *a], env=s.env, capture_output=True, text=True).stdout.strip()
    for a in (["-c", "xfwm4", "-p", "/general/workspace_count", "-n", "-t", "int", "-s", "4"], ["-c", "xfce4-panel", "-p", "/panels", "-n", "-a", "-t", "int", "-s", "1", "-t", "int", "-s", "2"],
              ["-c", "xfce4-keyboard-shortcuts", "-p", "/commands/custom/<Super>e", "-n", "-t", "string", "-s", "mine"],
              ["-c", "xfce4-session", "-p", "/sessions/Failsafe/Client0_Command", "-n", "-a", "-t", "string", "-s", BIN + "start-wm"]): q(*a)
    open(s.dir + "/standins/plank", "w").write("#!/bin/sh\n"); os.chmod(s.dir + "/standins/plank", 0o755)
    open(s.dir + "/standins/pgrep", "w").write("#!/bin/sh\nexit 1\n"); os.chmod(s.dir + "/standins/pgrep", 0o755)      # nothing outside this session counts
    os.makedirs(s.dir + "/config/Thunar"); os.makedirs(s.dir + "/config/linux-macos-ux/snippets"); open(s.dir + "/config/linux-macos-ux/snippets/mine.txt", "w").write("x")
    for script in "setup-search", "setup-extras": subprocess.run([f"{ROOT}/scripts/{script}.sh"], env=s.env, check=True, stdout=subprocess.DEVNULL)
    cmd(s, "mac-look", "on"); cmd(s, "mac-look", "auto", "on"); cmd(s, "dock", "on"); cmd(s, "focus-mode", "on"); assert q("-c", "xfce4-panel", "-p", "/panels").split()[-1] == "1"
    s.open("AppA", "a1"); begin(s, "app-rules"); s.press("Down"); s.press("Return"); time.sleep(.5); s.press("Escape"); s.until(lambda: os.path.exists(s.dir + "/run/linux-macos-ux/clipboard-watch.lock"), "recorder")
    pid = open(s.dir + "/run/linux-macos-ux/clipboard-watch.lock").read(); assert os.path.exists("/proc/" + pid)
    icons = open(s.dir + "/run/linux-macos-ux/modes.lock").read(); assert os.path.exists("/proc/" + icons) and os.path.exists(s.dir + "/config/autostart/lmux-modes.desktop")
    no = subprocess.run([ROOT + "/scripts/undo.sh"], env=s.env, input="no\n", capture_output=True, text=True); assert "Nothing was changed" in no.stdout and no.returncode == 1
    s.open("AppB", "b1"); s.js("workspace.currentDesktop=workspace.desktops[0]"); s.key("Stage Manager"); time.sleep(1); before = s.state(); assert any(w["min"] for w in before.values())
    log = open(s.dir + "/undo.log", "w+"); s.kwin, old = None, s.kwin
    code = subprocess.run([ROOT + "/scripts/undo.sh", "--yes"], env=s.env, stdout=log, stderr=subprocess.STDOUT, timeout=60).returncode; said = open(s.dir + "/undo.log").read()
    assert code == 0 and "FAIL" not in said, said; assert old.wait(10) == 0, old.returncode
    wm = subprocess.run(["bash", "-c", "xprop -id $(xprop -root _NET_SUPPORTING_WM_CHECK | grep -o '0x.*') _NET_WM_NAME"], env=s.env, capture_output=True, text=True).stdout; assert "Xfwm4" in wm, wm
    hidden = subprocess.run("for w in $(xprop -root _NET_CLIENT_LIST | grep -o '0x[0-9a-f]*'); do xprop -id $w _NET_WM_STATE; done", shell=True, env=s.env, capture_output=True, text=True).stdout; assert "HIDDEN" not in hidden, (hidden, before, said)
    keys = q("-c", "xfce4-keyboard-shortcuts", "-lv"); assert ROOT not in keys and "mine" in keys and "Super_L" in keys, keys
    assert q("-c", "xfce4-panel", "-p", "/panels").split()[-2:] == ["1", "2"]; assert q("-c", "xfce4-session", "-p", "/sessions/Failsafe/Client0_Command").split()[-2:] == ["xfwm4", "--replace"]
    time.sleep(.5); assert not os.path.exists("/proc/" + pid) or "Z" in open(f"/proc/{pid}/stat").read().split()[2]
    assert not os.path.exists("/proc/" + icons), "bin/modes still runs"
    left = subprocess.run(["grep", "-rlE", "linux-macos-ux/bin|lmux: |lmux-(tiling|desk|stage|snapbar|clipboard|quick|look)", s.dir + "/config", s.dir + "/data"], capture_output=True, text=True).stdout.split()
    left = [f for f in left if not f.endswith(("before-lmux", ".rasi", "kglobalshortcutsrc", "kwinrc", "xfce4-session.xml", "xfce4-keyboard-shortcuts.xml")) and "/backups/" not in f]; assert not left, (left, [open(f).read()[-600:] for f in left])
    names = [os.path.join(a, x) for a, ds, fs in os.walk(s.dir) for x in ds + fs if x.startswith("lmux-")]; assert not names, names
    assert os.path.exists(s.dir + "/config/linux-macos-ux/snippets/mine.txt")
    again = subprocess.run([ROOT + "/scripts/undo.sh", "--yes"], env=s.env, capture_output=True, text=True, timeout=60); assert again.returncode == 0, again.stdout

def snap(s):
    """Super+Z: a place for this window, then windows for the rest; shared edges stay together."""
    for a, t in ("AppA", "a1"), ("AppB", "b1"), ("AppC", "c1"): s.open(a, t)
    p = begin(s, "snap"); assert "Snap layouts" in s.state(), errors(s); shot(s, "snap-picker")
    s.press("6"); shot(s, "snap-numbers"); s.press("Escape"); s.press("6"); s.press("1")      # half and two
    s.until(lambda: "Choose a window" in s.state(), "the first choice"); time.sleep(.5); shot(s, "snap-fill"); s.press("Return")
    s.until(lambda: s.state()["b1"]["g"][0] > 700, "b1 to be placed"); time.sleep(1); assert "Choose a window" in s.state(), errors(s)
    s.press("Return"); s.until(lambda: p.poll() is not None, "the end"); s.tiled("a1", "b1", "c1"); g = s.state(); shot(s, "snap-done")
    assert g["c1"]["g"][0] == 8 and g["b1"]["g"][1] == 8 and g["a1"]["g"][1] > 400, g
    s.do("a1", "workspace.activeWindow=w")
    x, y, w, h = g["c1"]["g"]; mouse(s, "--drag", x + w + 1, 500, x + w + 201, 500); g = s.state(); shot(s, "snap-resize")
    assert g["c1"]["g"][2] > w + 100, g; s.tiled("a1", "b1", "c1")                            # both neighbours followed
    # with tiling on, a snapped window leaves it; closing half way keeps what is done
    s.key("Tile All"); s.tiled("a1", "b1", "c1"); s.focus("a1")
    p = begin(s, "snap"); s.press("2"); s.press("2"); s.until(lambda: "Choose a window" in s.state(), "choice"); time.sleep(.5); s.press("Escape")
    s.until(lambda: p.poll() is not None, "Esc to end it"); g = s.state()["a1"]["g"]; assert g[0] > 1000 and g[2] < 540, g; s.tiled("b1", "c1")
    s.key("Tile Off")
    # own layouts, KWin's zones, a click, and a minimized window for the empty place
    open(s.dir + "/config/linux-macos-ux/snap-layouts", "w").write("# mine\nReading: 0 0 70 100, 70 0 30 100\nbroken: 1 2\n")
    s.js("var t=workspace.tilingForScreen(workspace.activeScreen.name).rootTile.tiles[1]; t.split(2)")
    s.do("c1", "w.minimized=true"); s.focus("b1"); p = begin(s, "snap"); shot(s, "snap-own"); assert "snap-layouts" in calls(s)
    s.press("9"); s.press("1"); s.until(lambda: "Choose a window" in s.state(), "choice"); time.sleep(.5)
    s.press("Down"); s.press("Return"); s.until(lambda: p.poll() is not None, "the end"); g = s.state()
    assert abs(g["b1"]["g"][2] - 1106) < 3 and not g["c1"]["min"] and g["c1"]["g"][0] > 1100, g
    assert "no zones" not in open(s.log).read(); s.focus("c1")
    p = begin(s, "snap"); g = s.state()["Snap layouts"]["g"]; mouse(s, "--click", g[0] + 40, g[1] + 60)
    s.until(lambda: "Choose a window" in s.state(), "choice after a click"); mouse(s, "--click", 300, 500)
    s.until(lambda: p.poll() is not None, "a click elsewhere to end it"); assert s.state()["c1"]["g"][0] == 8
    p = begin(s, "snap"); subprocess.run([BIN + "snap"], env=s.env, timeout=5); s.until(lambda: p.poll() is not None, "the key to close it")
    assert not errors(s), errors(s)

def capture(s):
    s.start(["/usr/bin/python3", HERE + "/entry.py", "--show", "Hello capture 42"], s.env); s.until(lambda: "show" in s.state(), "text"); time.sleep(.8)
    x, y, w, h = s.state()["show"]["g"]; box = (x + 10, y + 60, x + w - 10, y + h - 20)
    begin(s, "capture", "text", wait=2); shot(s, "select"); mouse(s, "--drag", *box); time.sleep(4)
    assert board(s).decode().strip() == "Hello capture 42", (board(s), errors(s))
    p = begin(s, "capture", "area", wait=2); mouse(s, "--drag", *box); s.until(lambda: "Screenshot" in s.state(), "editor"); time.sleep(.5)
    g = s.state()["Screenshot"]["g"]; mid = (g[0] + g[2] // 2, g[1] + g[3] // 2)
    mouse(s, "--drag", mid[0] - 200, mid[1] + 60, mid[0], mid[1] + 10); shot(s, "editor"); s.press("Return"); s.until(lambda: p.poll() is not None, "editor to close")
    data = board(s, "-t", "image/png"); assert data[:4] == b"\x89PNG", errors(s)
    size = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big"); assert abs(size[0] - (box[2] - box[0])) < 3, size
    p = begin(s, "capture", "area", wait=2); s.press("Escape"); assert p.poll() is not None
    p = begin(s, "capture", "screen", wait=3); s.press("Control_L", "s"); s.until(lambda: p.poll() is not None, "save"); 
    found = [os.path.join(a, f) for a, _, fs in os.walk(s.dir) for f in fs if f.startswith("Screenshot")]; assert len(found) == 1, found
    cmd(s, "capture", "record", "screen"); time.sleep(2); cmd(s, "capture")       # running it again stops
    found = [os.path.join(a, f) for a, _, fs in os.walk(s.dir) for f in fs if f.startswith("Recording")]; assert len(found) == 1, (found, calls(s))
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", found[0]], capture_output=True, text=True).stdout)
    assert info["streams"][0]["width"] == 1600 and float(info["format"]["duration"]) > 1.5, info
    assert not errors(s), errors(s)

def delayed(s):
    """A delay: chosen, remembered, cancelled, and used with a menu open."""
    kept = s.dir + "/config/linux-macos-ux/capture-delay"; size = lambda: (lambda d: (int.from_bytes(d[16:20], "big"), int.from_bytes(d[20:24], "big")))(board(s, "-t", "image/png"))
    waiting = lambda: subprocess.run(["xwininfo", "-name", "Countdown"], env=s.env, capture_output=True, text=True).stdout.count("IsViewable")
    begin(s, "capture"); shot(s, "capture-menu"); s.press("Up"); s.press("Return"); shot(s, "capture-delays"); [s.press("Down") for _ in range(3)]; s.press("Return")   # Another number
    for k in "4", "Return": s.press(k)
    assert open(kept).read() == "4\n"; shot(s, "capture-menu-2"); s.press("Escape"); assert not errors(s), errors(s)
    s.start(["/usr/bin/python3", HERE + "/entry.py", "--menu"], s.env); s.until(lambda: "menu" in s.state(), "menu window"); time.sleep(.5)
    x, y, w, h = s.state()["menu"]["g"]
    begin(s, "capture"); s.press("Down"); s.press("Alt_L", "d"); s.until(waiting, "countdown"); shot(s, "countdown")    # row 2, whole screen
    mouse(s, "--click", x + 100, y + 100); s.until(lambda: "Screenshot" in s.state(), "editor"); time.sleep(.6); shot(s, "delayed-editor"); assert not waiting()
    s.press("Return"); s.until(lambda: "Screenshot" not in s.state(), "Enter to reach the editor"); assert size() == (1600, 1000), size()
    data = s.dir + "/menu.png"; open(data, "wb").write(board(s, "-t", "image/png"))
    pixel = lambda a, b: subprocess.run(["ffmpeg", "-loglevel", "error", "-i", data, "-vf", f"format=rgb24,crop=1:1:{a}:{b}", "-f", "rawvideo", "-"], capture_output=True).stdout
    assert pixel(x + 130, y + 115) == b"\xff\x00\xff", pixel(x + 130, y + 115)                       # the open menu is in the picture
    assert pixel(1560, 960) == b"\0\0\0", pixel(1560, 960)                                          # the countdown is not
    p = begin(s, "capture", "area", "--delay", "2", wait=.3); mouse(s, "--click", x + 100, y + 100); time.sleep(2.5); shot(s, "delayed-area")
    mouse(s, "--drag", x + 50, y + 50, x + 250, y + 200); s.until(lambda: "Screenshot" in s.state(), "editor for the area", 5); time.sleep(.5); s.press("Return"); assert abs(size()[0] - 200) < 3, size()
    p = begin(s, "capture", "screen", "--delay", "30"); assert waiting(); cmd(s, "capture"); s.until(lambda: p.poll() is not None, "cancel"); assert not waiting()
    t = time.time(); cmd(s, "capture", "record", "screen", "--delay"); assert time.time() - t > 4; time.sleep(1); cmd(s, "capture"); assert "Recording saved" in calls(s)
    for bad in "0", "x", "601": assert "whole number" in cmd(s, "capture", "area", "--delay", bad, check=False)
    assert not errors(s), errors(s)

def quick_look(s):
    d = s.dir + "/files"; os.mkdir(d); ff = lambda *a: subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", *a], check=True, cwd=d)
    open(d + "/b.py", "w").write("def hello():\n    return 'world'\n" * 30); os.mkdir(d + "/folder"); open(d + "/folder/in side.txt", "w").write("x")
    ff("-i", "testsrc=s=640x360", "-frames:v", "1", "a.png"); ff("-i", "testsrc=s=320x180:d=3", "-pix_fmt", "yuv420p", "c.mp4"); ff("-i", "sine=d=2", "d.wav")
    subprocess.run(["/usr/bin/python3", "-c", "import cairo;s=cairo.PDFSurface('e.pdf',400,500);c=cairo.Context(s);c.move_to(50,80);c.set_font_size(40);c.show_text('PDF page')"], cwd=d, check=True)
    subprocess.run(["tar", "-czf", "f.tar.gz", "b.py"], cwd=d, check=True); open(d + "/g.bin", "wb").write(bytes(range(256)) * 9)
    p = begin(s, "quick-look", d + "/a.png", wait=2)
    for i, name in enumerate(["a.png", "b.py", "c.mp4", "d.wav", "e.pdf", "f.tar.gz", "g.bin", "a.png"]):
        assert name in s.state(), (name, titles(s), errors(s)); shot(s, f"look-{i}"); s.press("Right")
    s.press("space"); assert p.poll() is not None
    p = begin(s, "quick-look", d + "/folder", wait=2); assert "folder" in s.state(); s.press("Escape"); assert p.poll() is not None
    p = begin(s, "quick-look", d + "/gone.txt", wait=2); assert "gone.txt" in s.state(); s.press("Escape")
    bad = [l for l in errors(s).split("\n") if "Traceback" in l or "Error" in l]; assert not bad, errors(s)

def file_search(s):
    """Ctrl+Space previews a file and comes back with the same search."""
    open(s.dir + "/find me.txt", "w").write("x"); open(s.dir + "/other.txt", "w").write("x")
    begin(s, "spotlight", "--files", wait=2); s.press("f"); s.press("i"); s.press("n"); s.press("d"); time.sleep(.5)
    s.press("Control_L", "space"); s.until(lambda: "find me.txt" in s.state(), "preview"); s.press("space"); time.sleep(1.5); shot(s, "file-search")
    s.press("Control_L", "space"); s.until(lambda: "find me.txt" in s.state(), "preview again"); s.press("Escape"); time.sleep(1); s.press("Escape")
    assert not errors(s), errors(s)

def gear(s):
    """The settings view: by the gear, by key, from files, and the dock's options."""
    subprocess.run([ROOT + "/scripts/setup-toggles.sh"], env=s.env, check=True, stdout=subprocess.DEVNULL)
    open(s.dir + "/standins/plank", "w").write(f'#!/bin/sh\necho "plank $*" >> {s.calls}\n'); os.chmod(s.dir + "/standins/plank", 0o755)
    open(s.dir + "/config/linux-macos-ux/dock-panels", "w").write("1\n2\n")               # the dock counts as on
    get = lambda k: subprocess.run(["gsettings", "get", "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/", k], env=s.env, capture_output=True, text=True).stdout.strip().strip("'")
    p = begin(s, "spotlight", wait=2); shot(s, "gear"); mouse(s, "--click", 1144, 290); time.sleep(2); shot(s, "gear-list")
    s.press("Down"); s.press("Return"); time.sleep(.5); shot(s, "gear-place"); [s.press("Up") for _ in range(3)]; s.press("Return"); time.sleep(1.5)
    assert (get("position"), get("alignment")) == ("right", "center"), (get("position"), get("alignment"), errors(s))
    s.press("Down"); s.press("Return"); time.sleep(.5); s.press("a"); s.press("l"); s.press("w"); s.press("Return"); time.sleep(1.5); assert get("hide-mode") == "auto", get("hide-mode")
    cmd(s, "dock", "autohide", "app"); assert get("hide-mode") == "intelligent"
    shot(s, "gear-after"); s.press("Tab"); time.sleep(1); assert p.poll() is None; s.press("Tab"); time.sleep(1); shot(s, "gear-files")            # apps, then files
    s.press("Alt_L", "s"); time.sleep(1.5); [s.press("Down") for _ in range(3)]; s.press("Return"); s.until(lambda: p.poll() is not None, "the end")
    assert "plank --preferences" in calls(s), calls(s)
    p = begin(s, "spotlight", wait=2); s.press("Alt_L", "s"); time.sleep(1.5); s.press("c"); s.press("o"); s.press("r"); shot(s, "gear-filter"); s.press("Escape"); time.sleep(.5); assert p.poll() is not None
    assert not errors(s), errors(s)

def thunar(s):
    """The setup script: keys through Xfce, and Space in the file manager."""
    d = s.dir + "/files"; os.mkdir(d); [open(f"{d}/{n}.txt", "w").write(n * 20) for n in ("aaa", "bbb")]
    c = s.dir + "/config/Thunar"; os.mkdir(c)
    open(c + "/uca.xml", "w").write('<?xml version="1.0"?>\n<actions>\n<action>\n<name>Mine</name>\n<unique-id>1-1</unique-id>\n<command>true</command>\n<patterns>*</patterns>\n<directories/>\n</action>\n</actions>\n')
    # Thunar may be running on the real display; the setup script must look at it as a stranger
    open(s.dir + "/standins/pgrep", "w").write("#!/bin/sh\nexit 1\n"); os.chmod(s.dir + "/standins/pgrep", 0o755)
    for _ in 1, 2:
        p = subprocess.run([ROOT + "/scripts/setup-extras.sh"], env=s.env, capture_output=True, text=True); assert p.returncode == 0, p.stdout + p.stderr
    text = open(c + "/uca.xml").read(); assert text.count("<action>") == 2 and "Mine" in text, text
    assert "Clipboard history" in cmd(s, "shortcuts", "--print") and "Edit zones" in cmd(s, "shortcuts", "--print")
    subprocess.run(["xfconf-query", "-c", "xfce4-keyboard-shortcuts", "-p", "/commands/custom/override", "-n", "-t", "bool", "-s", "true"], env=s.env)
    s.start(["xfsettingsd", "--no-daemon"], s.env); time.sleep(2)
    s.press("Super_L", "Escape"); s.until(lambda: "Quick settings" in s.state(), "quick settings by key"); s.press("Escape")
    s.open("AppA", "k1"); s.press("Super_L", "z"); s.until(lambda: "Snap layouts" in s.state(), "snap layouts by key"); s.press("Escape"); s.close("k1")
    s.press("Super_L", "Shift_L", "z"); time.sleep(1.5); shot(s, "zones-editor"); s.press("Escape")
    s.start(["thunar", d], s.env); s.until(lambda: "files - Thunar" in s.state(), "thunar", 40); time.sleep(1.5)
    s.press("Down"); s.press("space"); s.until(lambda: any(t.endswith(".txt") for t in s.state()), "quick look"); shot(s, "thunar-look"); s.press("space"); time.sleep(.5)
    assert not [t for t in s.state() if t.endswith(".txt")]
    s.press("Control_L", "l"); s.press("space"); time.sleep(1); assert not [t for t in s.state() if t.endswith(".txt")], "Space in the location bar opened a file"

SCENARIOS = {f.__name__: f for f in (thunar, file_search, gear, capture, delayed, clipboard, quick_look, workspaces, quick_settings, dock_hides, placing, modes, timers, jump, focus, zones, side_zones, snap, snapbar, answers, look, rules, colours, undo)}
live.SCENARIOS = {n: ((lambda s, f=f: (prepare(s), f(s))), {}) for n, f in SCENARIOS.items()}
if __name__ == "__main__":
    names = sys.argv[1:] or list(SCENARIOS)
    with live.ThreadPoolExecutor(4) as ex: results = list(ex.map(live.run, names))
    for n, err, t in results: print(f"{'FAIL' if err else 'ok  '} {n} ({t:.0f}s)" + (f"\n{err}" if err else ""))
    sys.exit(any(e for _, e, _ in results))
