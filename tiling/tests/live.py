#!/usr/bin/env python3
"""Drive the tiling script in a real KWin on a private X display and D-Bus session.
Usage: live.py [--wayland] [scenario ...]   (each scenario gets its own KWin)
--wayland uses kwin_wayland on a virtual screen, and leaves out what needs a real mouse or keyboard."""
import fcntl, json, os, re, shutil, signal, subprocess, sys, tempfile, time
import gi
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
WAYLAND = "--wayland" in sys.argv
KGA = "/usr/lib/x86_64-linux-gnu/libexec/kglobalacceld"

class Session:
    def __init__(self, name, config):
        self.dir = tempfile.mkdtemp(prefix=f"lmux-{name}-")
        self.procs, self.wins, self.n = [], {}, 0
        cfg, data, run = (os.path.join(self.dir, d) for d in ("config", "data", "run"))
        for d in (cfg, data): os.mkdir(d)
        os.mkdir(run, 0o700)
        subprocess.run([HERE + "/../build.sh", data + "/kwin/scripts/lmux-tiling"], check=True)
        subprocess.run([HERE + "/../../desk/build.sh", data + "/kwin/scripts/lmux-desk"], check=True)
        subprocess.run([HERE + "/../../snapbar/build.sh", data + "/kwin/scripts/lmux-snapbar"], check=True)
        shutil.copytree(HERE + "/../../stage/package", data + "/kwin/scripts/lmux-stage")
        keys = "\n".join(f"{k}={v}" for k, v in config.items())
        open(cfg + "/kwinrc", "w").write(
            f"[Plugins]\nlmux-tilingEnabled=true\nlmux-deskEnabled=true\nlmux-stageEnabled=true\nlmux-snapbarEnabled=true\n[Desktops]\nNumber=4\n[Script-lmux-tiling]\n{keys}\n")
        if WAYLAND:
            return self.wayland(cfg, data, run)
        turn = open(os.path.join(tempfile.gettempdir(), f"lmux-tests-{os.getuid()}.lock"), "w")
        fcntl.flock(turn, fcntl.LOCK_EX)  # displays started together can clash over a number
        r, w = os.pipe()
        self.start(["Xvfb", "-displayfd", str(w), "-screen", "0", "1600x1000x24", "-nolisten", "tcp", "-noreset"], os.environ, pass_fds=(w,), stderr=open(self.dir + "/xvfb.log", "w"))
        os.close(w)
        display = os.fdopen(r).readline().strip(); turn.close()
        self.env = {k: v for k, v in os.environ.items() if not re.match("KDE|QT_|SESSION_|WAYLAND|DBUS|XAUTH", k)}
        self.env.update(DISPLAY=":" + display, HOME=self.dir, XDG_CONFIG_HOME=cfg, XDG_DATA_HOME=data,
                        XDG_CACHE_HOME=self.dir + "/cache", XDG_RUNTIME_DIR=run, XDG_SESSION_TYPE="x11",
                        QT_QPA_PLATFORM="xcb", KDE_DEBUG="1",  # a crash is then final; KWin would restart itself
                         LIBGL_ALWAYS_SOFTWARE="1", GDK_BACKEND="x11", NO_AT_BRIDGE="1")
        out = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"], env=self.env,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.procs.append(out)
        self.env["DBUS_SESSION_BUS_ADDRESS"] = out.stdout.readline().strip()
        subprocess.run([HERE + "/../../scripts/super-menu.sh", "service", f"touch {self.dir}/menu"], env=self.env, check=True)
        subprocess.run([HERE + "/../../desk/service.sh", f"/usr/bin/python3 {HERE}/client.py lmux-scratchpad pad"], env=self.env, check=True)
        self.start([KGA], self.env)
        self.log = self.dir + "/kwin.log"
        self.kwin = self.start(["kwin_x11"], self.env, stdout=open(self.log, "w"), stderr=subprocess.STDOUT)
        self.until(lambda: "lmux Tile All" in self.shortcuts(), "tiling script to load", 25)

    def wayland(self, cfg, data, run):
        self.env = {k: v for k, v in os.environ.items() if not re.match("KDE|QT_|SESSION_|WAYLAND|DISPLAY|DBUS|XAUTH", k)}
        self.env.update(HOME=self.dir, XDG_CONFIG_HOME=cfg, XDG_DATA_HOME=data, XDG_CACHE_HOME=self.dir + "/cache", XDG_RUNTIME_DIR=run,
                        XDG_SESSION_TYPE="wayland", XDG_CURRENT_DESKTOP="KDE", KDE_FULL_SESSION="true", KDE_SESSION_VERSION="6",
                        LIBGL_ALWAYS_SOFTWARE="1", GDK_BACKEND="wayland", NO_AT_BRIDGE="1",
                        QT_LOGGING_RULES="js.debug=true;kwin_scripting.debug=true", QT_FORCE_STDERR_LOGGING="1")
        out = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"], env=self.env,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.procs.append(out)
        self.env["DBUS_SESSION_BUS_ADDRESS"] = out.stdout.readline().strip()
        self.log = self.dir + "/kwin.log"
        self.kwin = self.start(["kwin_wayland", "--virtual", "--width", "1600", "--height", "1000", "--socket", "lmux-test", "--no-lockscreen"],
                               self.env, stdout=open(self.log, "w"), stderr=subprocess.STDOUT)
        self.env["WAYLAND_DISPLAY"] = "lmux-test"
        self.until(lambda: "lmux Tile All" in self.shortcuts(), "tiling script to load", 25)
        subprocess.run([HERE + "/../../desk/service.sh", f"/usr/bin/python3 {HERE}/client.py lmux-scratchpad pad"], env=self.env, check=True)

    def start(self, cmd, env, **kw):
        kw.setdefault("stdout", subprocess.DEVNULL); kw.setdefault("stderr", subprocess.DEVNULL)
        p = subprocess.Popen(cmd, env=env, **kw); self.procs.append(p); return p

    def bus(self, *a):
        return subprocess.run(["busctl", "--address=" + self.env["DBUS_SESSION_BUS_ADDRESS"], "call", *a],
                              env=self.env, capture_output=True, text=True).stdout

    def shortcuts(self):
        return self.bus("org.kde.kglobalaccel", "/component/kwin", "org.kde.kglobalaccel.Component", "shortcutNames")

    def press(self, *keys):
        if WAYLAND:  # programs cannot press keys there
            return self.key({"s": "Scratchpad", "Shift_L s": "Scratchpad Send", "a": "Stage Manager"}[" ".join(keys[1:])]) or time.sleep(1)
        subprocess.run(["/usr/bin/python3", HERE + "/press.py", *keys], env=self.env, check=True); time.sleep(1)

    def key(self, name):
        self.bus("org.kde.kglobalaccel", "/component/kwin", "org.kde.kglobalaccel.Component", "invokeShortcut", "s", "lmux " + name)
        time.sleep(.5)

    def js(self, code):
        self.n += 1; tag = f"T{self.n}"
        path = f"{self.dir}/{tag}.js"
        open(path, "w").write(
            "function win(t){return workspace.windowList().filter(function(w){return w.caption===t})[0]}\n"
            f"var out=(function(){{{code}}})(); print('{tag}='+JSON.stringify(out===undefined?null:out)+'=END');")
        n = self.bus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "loadScript", "ss", path, tag).split()[1]
        self.bus("org.kde.KWin", f"/Scripting/Script{n}", "org.kde.kwin.Script", "run")
        found = self.until(lambda: re.search(f"{tag}=(.*)=END", open(self.log).read()), "script result")
        self.bus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", tag)
        return json.loads(found[1])

    def until(self, f, what, limit=8):
        end = time.time() + limit
        while time.time() < end:
            v = f()
            if v: return v
            time.sleep(.1)
        raise AssertionError(f"timed out waiting for {what}\n" + ("" if WAYLAND else f"Xvfb: {self.procs[0].poll()} {open(self.dir + '/xvfb.log').read()[-600:]}\n") + open(self.log).read()[-1500:])

    def state(self):
        ws = self.js("return workspace.windowList().filter(function(w){return (w.normalWindow||w.dialog)&&!/^lmux-/.test(w.caption)}).map(function(w){"
                     "var g=w.frameGeometry;return {t:w.caption,g:[g.x,g.y,g.width,g.height],"
                     "d:workspace.desktops.indexOf(w.desktops[0]),m:w.maximizeMode,min:w.minimized}})")
        return {w["t"]: w for w in ws}

    def open(self, cls, title, *kind):
        self.wins[title] = self.start(["/usr/bin/python3", HERE + "/client.py", cls, title, *kind], self.env)
        self.until(lambda: title in self.state(), title); time.sleep(.3)

    def close(self, title):
        self.wins[title].terminate(); self.until(lambda: title not in self.state(), title + " to close"); time.sleep(.3)

    def focus(self, title): self.js(f"workspace.activeWindow=win('{title}')"); time.sleep(.2)
    def do(self, title, code): self.js(f"var w=win('{title}');{code}"); time.sleep(.5)

    def tiled(self, *titles, area=(0, 0, 1600, 1000), gap=8):
        """The titles exactly fill the area with the given gap and never overlap."""
        st = self.state(); r = [st[t]["g"] for t in titles]
        for i, a in enumerate(r):
            assert a[0] >= gap and a[1] >= gap and a[0]+a[2] <= area[2]-gap and a[1]+a[3] <= area[3]-gap, (titles[i], a)
            for b in r[i+1:]:
                assert a[0]+a[2]+gap <= b[0] or b[0]+b[2]+gap <= a[0] or a[1]+a[3]+gap <= b[1] or b[1]+b[3]+gap <= a[1], (a, b)
        assert abs(sum((a[2]+gap)*(a[3]+gap) for a in r) - (area[2]-gap)*(area[3]-gap)) < 2, r

    def stop(self):
        """End the session. Returns what is wrong with the way KWin ended, or None."""
        kwin = getattr(self, "kwin", None); early = kwin and kwin.poll()
        if kwin and early is None:  # on its own first, while its display is still there
            kwin.terminate()
            try: kwin.wait(10)
            except subprocess.TimeoutExpired: pass
        for p in reversed(self.procs):
            if p.poll() is None: p.terminate()
        for p in self.procs:
            try: p.wait(5)
            except subprocess.TimeoutExpired: p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)
        if early is not None: return f"KWin ended during the test: {early}"
        if kwin and kwin.returncode not in (0, 15):  # 15: it was asked to stop
             return f"KWin did not end cleanly: {kwin.returncode}"

def geo(s): return {t: (w["g"], w["d"], w["m"], w["min"]) for t, w in s.state().items()}

def all_apps(s):
    s.open("AppA", "a1"); s.open("AppB", "b1"); s.open("AppA", "a2", "max")
    before = geo(s); s.key("Tile All"); s.tiled("a1", "b1", "a2")
    s.key("Tile All"); assert geo(s) == before, (before, geo(s))
    s.key("Tile All"); s.open("AppC", "c1", "dialog"); s.open("AppC", "c2")
    s.tiled("a1", "b1", "a2", "c1", "c2"); assert s.state()["c1-dialog"]["g"][2] < 400
    s.close("b1"); s.tiled("a1", "a2", "c1", "c2")
    s.do("a2", "w.minimized=true"); s.tiled("a1", "c1", "c2")
    s.do("a2", "w.minimized=false"); s.tiled("a1", "a2", "c1", "c2")

def controls(s):
    for t in "abc": s.open("App" + t, t)
    before = geo(s); s.key("Tile All"); g = s.state(); s.focus("a"); s.key("Swap Right"); h = s.state(); s.tiled("a", "b", "c")
    assert h["a"]["g"] != g["a"]["g"]
    s.key("Ratio Grow"); s.tiled("a", "b", "c"); assert s.state() != h
    s.key("Float"); s.tiled("b", "c"); s.key("Float"); s.tiled("a", "b", "c")
    s.do("b", "w.setMaximize(true,true)"); s.tiled("a", "c"); s.do("b", "w.setMaximize(false,false)"); s.tiled("a", "b", "c")
    s.do("b", "w.fullScreen=true"); s.tiled("a", "c"); assert s.state()["b"]["g"] == [0, 0, 1600, 1000]; s.do("b", "w.fullScreen=false"); s.tiled("a", "b", "c")
    s.do("c", "w.desktops=[workspace.desktops[1]]"); s.tiled("a", "b")
    s.key("Tile Off"); s.key("Tile Off"); after = geo(s)
    assert after["a"] == before["a"] and after["b"] == before["b"], (before, after)

def app_leave(s):
    s.open("AppA", "a1"); s.open("AppB", "b1"); s.open("AppA", "a2"); before = geo(s)
    s.focus("a1"); s.key("Tile App"); s.tiled("a1", "a2"); assert geo(s)["b1"] == before["b1"]
    assert s.js("return workspace.stackingOrder.filter(function(w){return w.normalWindow})[0].caption") == "b1"
    s.open("AppA", "a3"); s.tiled("a1", "a2", "a3"); s.close("a3")
    s.key("Tile App"); assert geo(s) == before, (before, geo(s))

def app_move(s):
    s.open("AppA", "a1"); s.open("AppB", "b1", "dialog"); s.open("AppA", "a2"); before = geo(s)
    s.focus("a1"); s.key("Tile App Alternate"); s.tiled("a1", "a2"); st = s.state()
    assert st["b1"]["d"] == 1 and st["b1-dialog"]["d"] == 1, st
    s.key("Tile Off"); assert geo(s) == before, (before, geo(s))
    s.focus("a1"); s.key("Tile App Alternate"); s.close("a1"); s.close("a2"); assert s.state()["b1"]["d"] == 0

def app_move_full(s):
    for i in range(1, 4):
        s.open("AppX", f"x{i}"); s.do(f"x{i}", f"w.desktops=[workspace.desktops[{i}]]")
    s.open("AppB", "b1"); s.open("AppA", "a1"); s.focus("a1"); s.key("Tile App")
    n = "return workspace.desktops.length"
    assert s.state()["b1"]["d"] == 4 and s.js(n) == 5
    s.key("Tile App"); assert s.state()["b1"]["d"] == 0 and s.js(n) == 4

def settings_change(s):
    def put(k, v):
        subprocess.run(["kwriteconfig6", "--file", "kwinrc", "--group", "Script-lmux-tiling", "--key", k, v], env=s.env, check=True)
        s.bus("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure"); time.sleep(.8)
    s.open("AppA", "a1"); s.open("AppB", "b1"); before = geo(s)
    put("loginMode", "1"); s.tiled("a1", "b1")
    put("gap", "30"); s.tiled("a1", "b1", gap=30)
    put("loginMode", "0"); assert geo(s) == before, (before, geo(s))

def real_keys(s):
    """Physical-style key presses, with Xfce's settings daemon owning its own shortcuts."""
    menu, app = s.dir + "/menu", s.dir + "/app"
    def xf(k, t, v): subprocess.run(["xfconf-query", "-c", "xfce4-keyboard-shortcuts", "-p", "/commands/custom/" + k,
                                     "-n", "-t", t, "-s", v], env=s.env, check=True)
    xf("override", "bool", "true"); xf("<Super>e", "string", "touch " + app)
    s.start(["xfsettingsd", "--no-daemon"], s.env); time.sleep(2)
    s.open("AppA", "a1"); s.open("AppB", "b1"); before = geo(s)
    press = lambda *k: (subprocess.run(["/usr/bin/python3", HERE + "/press.py", *k], env=s.env, check=True), time.sleep(1))
    press("Super_L", "Alt_L", "t"); s.tiled("a1", "b1"); press("Alt_L", "Super_L", "t"); assert geo(s) == before
    s.focus("a1"); press("Super_L", "Alt_L", "c"); s.tiled("a1"); press("Super_L", "Alt_L", "c"); assert geo(s) == before
    press("Super_L", "e"); assert os.path.exists(app), "Xfce shortcut did not run"
    assert not os.path.exists(menu), "menu opened after a combination"
    press("Super_L"); assert os.path.exists(menu), "menu did not open on a Super tap"

def listen(s, what):
    """Start a stand-in program; returns a function that gives all it was told so far."""
    heard = f"{s.dir}/heard-{what}"; s.start(["/usr/bin/python3", HERE + "/standin.py", what], s.env, stdout=open(heard, "w"))
    told = lambda: [json.loads(l) for l in open(heard).read().splitlines()]
    s.until(lambda: ["ready"] in told(), "stand-in " + what); return lambda: [m for m in told() if m != ["ready"]]

def reports(s):
    """What the scripts tell bin/modes, and which of it a key caused."""
    told = listen(s, "modes"); last = lambda k: [m[1:] for m in told() if m[0] == k][-1:]; n = lambda: len([m for m in told() if m[-1] is True])
    s.open("AppA", "a1"); s.open("AppB", "b1"); s.focus("b1"); scope = lambda: last("tiling")[0][0]["scope"]
    s.key("Tile All"); s.until(lambda: last("tiling") == [[{"scope": "all", "app": "", "front": "appb"}, True]], "tiling report")
    s.js("workspace.currentDesktop=workspace.desktops[1]"); s.until(lambda: last("tiling")[0][0]["scope"] == "off" and last("tiling")[0][1] is False, "report for the other workspace")
    s.key("Stage Manager"); s.until(lambda: last("stage") == [[{"on": True}, True]], "stage report")
    s.js("workspace.currentDesktop=workspace.desktops[0]"); s.until(lambda: last("stage") == [[{"on": False}, False]] and scope() == "all", "reports at home"); assert n() == 2, told()
    s.key("Set Tile All"); assert scope() == "all"; s.key("Set Tile Front App"); s.key("Set Tile Front App"); s.until(lambda: scope() == "app" and n() == 5, "one app"); s.tiled("b1")
    s.close("b1"); s.until(lambda: last("tiling")[0][0]["scope"] == "off" and last("tiling")[0][1] is False, "the end of the app"); assert n() == 5, told()
    k = len(told()); [s.key("Status " + x) for x in ("Stage", "Tiling", "Scratchpad")]; s.until(lambda: len(told()) == k + 3, "answers"); assert told()[-1] == ["scratchpad", None, False], told()

def scratchpad(s):
    middle = [320, 200, 960, 600]; told = listen(s, "modes")
    said = lambda: [m[1] and m[1]["title"] for m in told() if m[0] == "scratchpad" and m[2]]
    s.open("AppA", "a1"); s.open("AppB", "b1", "max"); s.tiled("a1", "b1")
    hidden = lambda t: s.state()[t]["min"]
    s.press("Super_L", "s"); s.until(lambda: "pad" in s.state(), "scratchpad to start"); time.sleep(.6)
    assert s.state()["pad"]["g"] == middle, s.state()["pad"]; s.tiled("a1", "b1")
    s.press("Super_L", "s"); assert hidden("pad"); s.js("workspace.currentDesktop=workspace.desktops[2]")
    s.press("Super_L", "s"); assert not hidden("pad") and s.js("return win('pad').onAllDesktops && win('pad').keepAbove")
    s.js("workspace.currentDesktop=workspace.desktops[0]")
    s.focus("b1"); s.press("Super_L", "s"); assert hidden("pad") and active(s) == "b1"   # hides from any window
    s.press("Super_L", "s"); assert not hidden("pad") and active(s) == "pad"
    s.focus("b1"); s.do("b1", "w.fullScreen=true"); s.press("Super_L", "s"); assert not hidden("pad") and active(s) == "pad"   # was covered
    s.focus("b1"); s.do("b1", "w.fullScreen=false")
    s.focus("b1"); s.press("Super_L", "Shift_L", "s"); time.sleep(.3)   # swap b1 in; the terminal becomes a normal window
    assert s.state()["b1"]["g"] == middle, s.state()["b1"]; s.tiled("a1", "pad")
    s.until(lambda: said() == ["b1"], "message about the scratchpad")
    s.press("Super_L", "Shift_L", "s"); s.tiled("a1", "b1", "pad")      # and back out
    s.until(lambda: said() == ["b1", None], "message about leaving the scratchpad")
    s.key("Tile Off"); s.key("Tile Off"); assert s.state()["b1"]["m"] == 3, s.state()["b1"]
    s.focus("a1"); s.press("Super_L", "Shift_L", "s"); s.close("a1")
    s.js("win('pad').closeWindow()"); s.until(lambda: "pad" not in s.state(), "pad to close")
    s.press("Super_L", "s"); s.until(lambda: "pad" in s.state(), "scratchpad to start again")

def workspace_keys(s):
    subprocess.run([HERE + "/../../scripts/configure-shortcuts.sh"], env=s.env, check=True)
    cur = lambda: s.js("return workspace.desktops.indexOf(workspace.currentDesktop)")
    s.open("AppA", "a1"); s.open("AppB", "b1")
    for k, d in (("3", 2), ("4", 3), ("1", 0)): s.press("Super_L", k); assert cur() == d, (k, cur())
    s.press("Control_L", "F2"); assert cur() == 1
    s.press("Super_L", "1"); s.focus("b1")
    for k in "2", "4", "3", "1", "2":
        s.press("Super_L", "Shift_L", k); st = s.state()
        assert cur() == int(k) - 1 == st["b1"]["d"] and st["a1"]["d"] == 0, (k, cur(), st)
        assert s.js("return workspace.activeWindow.caption") == "b1"
    s.press("Super_L", "3"); s.press("Super_L", "Shift_L", "4"); assert cur() == 3   # empty workspace: just go there

def dock_space(s):
    s.open("AppA", "a1"); s.open("AppB", "b1"); before = geo(s); s.key("Tile All"); s.tiled("a1", "b1")
    bar = s.start(["/usr/bin/python3", HERE + "/client.py", "Bar", "bar", "dock"], s.env); time.sleep(2.5)
    r = [s.state()[t]["g"] for t in ("a1", "b1")]
    assert r[0][0] == 108 and r[1][0] + r[1][2] == 1592, r
    bar.terminate(); time.sleep(2); s.tiled("a1", "b1"); s.key("Tile All"); assert geo(s) == before

def strip(s):
    """The visible strip's rectangle, or None."""
    r = s.js("return workspace.windowList().filter(function(w){return !w.managed&&!w.hidden&&(w.frameGeometry.height>500||w.frameGeometry.width>500)})"
             ".map(function(w){var g=w.frameGeometry;return [g.x,g.y,g.width,g.height,String(w.resourceClass)]})")
    return r[0] if r else None

def click(s, x, y): subprocess.run(["/usr/bin/python3", HERE + "/press.py", "--click", str(x), str(y)], env=s.env, check=True); time.sleep(.8)
def shown(s): return sorted(t for t, w in s.state().items() if t and not w["min"])  # the strip has no title
def active(s): return s.js("return workspace.activeWindow ? workspace.activeWindow.caption : ''")

def stage(s):
    s.open("AppA", "a1"); s.open("AppA", "a2"); s.open("AppB", "b1", "max"); s.open("AppC", "c1"); s.open("AppC", "c2")
    s.do("c2", "w.minimized=true"); s.do("a1", "w.frameGeometry={x:20,y:100,width:400,height:300}")
    before = geo(s); assert strip(s) is None
    s.focus("a1"); s.press("Super_L", "a"); time.sleep(1.2)
    assert shown(s) == ["a1", "a2"] and strip(s)[:4] == [0, 0, 72, 1000], (shown(s), strip(s))
    assert s.state()["a1"]["g"] == [72, 100, 400, 300], s.state()["a1"]     # moved clear of the strip
    s.focus("b1"); time.sleep(1.5); assert shown(s) == ["b1"], shown(s)       # as Alt+Tab or the panel would
    assert s.state()["b1"]["g"] == [72, 0, 1528, 1000], s.state()["b1"]
    click(s, 36, 464); assert shown(s) == ["a1", "a2"], shown(s)              # top card: the last app used
    s.open("AppD", "d1", "dialog"); time.sleep(.5); assert shown(s) == ["d1", "d1-dialog"], shown(s)
    s.close("d1"); time.sleep(.6); assert shown(s) == ["a1", "a2"] and active(s) in ("a1", "a2"), (shown(s), active(s))
    s.focus("c1"); time.sleep(.5); assert shown(s) == ["c1"], shown(s)       # c2 stays as the user left it
    s.js("workspace.currentDesktop=workspace.desktops[1]"); time.sleep(.5); assert strip(s) is None
    s.js("workspace.currentDesktop=workspace.desktops[0]"); time.sleep(.5); assert strip(s)
    s.press("Super_L", "a"); time.sleep(.5); assert strip(s) is None and geo(s) == before, (before, geo(s))
    # removing the script part-way must not leave windows hidden
    s.focus("b1"); s.press("Super_L", "a"); time.sleep(1.5); assert shown(s) == ["b1"]
    s.bus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", "lmux-stage"); time.sleep(1)
    # KWin numbers scripts by how many are loaded; fill the gap so the next check does not get a number in use
    open(s.dir + "/gap.js", "w").close(); s.bus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "loadScript", "ss", s.dir + "/gap.js", "gap")
    assert geo(s) == before, (before, geo(s))

def stage_quit(s):
    """When KWin ends, for a logout or another window manager, no window stays hidden."""
    s.open("AppA", "a1"); s.open("AppB", "b1"); s.key("Stage Manager"); time.sleep(1); assert shown(s) == ["b1"]
    seen = lambda: "IsViewable" in subprocess.run(["xwininfo", "-name", "a1"], env=s.env, capture_output=True, text=True).stdout
    assert not seen(); s.kwin.terminate(); s.kwin.wait(10); assert s.kwin.returncode == 15 and seen(), s.kwin.returncode
    s.kwin = s.start(["kwin_x11"], s.env, stdout=open(s.log, "a"), stderr=subprocess.STDOUT); time.sleep(4); assert seen()

def stage_tiled(s):
    for c, t in ("AppA", "a1"), ("AppA", "a2"), ("AppB", "b1"), ("AppC", "c1"): s.open(c, t)
    s.tiled("a1", "a2", "b1", "c1"); s.focus("a1"); s.key("Stage Manager"); time.sleep(1.5)
    def right_of_strip(*titles):
        assert shown(s) == sorted(titles), shown(s); g = [s.state()[t]["g"] for t in titles]
        assert min(r[0] for r in g) == 80 and max(r[0] + r[2] for r in g) == 1592, g
    right_of_strip("a1", "a2"); s.focus("b1"); time.sleep(1); right_of_strip("b1")
    for side, want in ("1", [8, 8, 1512, 984]), ("2", [8, 80, 1584, 912]), ("3", [8, 8, 1584, 912]), ("0", [80, 8, 1512, 984]):
        stage_put(s, 1.8, side=side); assert s.state()["b1"]["g"] == want, (side, s.state()["b1"], strip(s))
    s.key("Tile App Alternate"); time.sleep(.5); assert all(w["d"] == 0 for t, w in s.state().items() if t)  # nothing is moved away
    s.key("Tile All"); s.key("Stage Manager"); time.sleep(1.2); s.tiled("a1", "a2", "b1", "c1")

def stage_put(s, wait=1, **settings):
    for k, v in settings.items():
        subprocess.run(["kwriteconfig6", "--file", "kwinrc", "--group", "Script-lmux-stage", "--key", k, v], env=s.env, check=True)
    s.bus("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure"); time.sleep(wait)

def stage_places(s):
    """The one card is where each alignment says, on every edge."""
    s.open("AppA", "a1"); s.open("AppB", "b1"); stage_put(s, loginMode="1")
    for side, align, x, y in (("2", "0", 40, 36), ("2", "1", 800, 36), ("2", "2", 1560, 36), ("3", "0", 40, 964), ("3", "2", 1560, 964),
                              ("0", "0", 36, 40), ("0", "2", 36, 960), ("1", "0", 1564, 40), ("1", "1", 1564, 500)):
        stage_put(s, side=side, align=align); now = shown(s); click(s, x, y); assert shown(s) != now, (side, align)

def lens(s):
    """The magnified copy of the strip: its rectangle, or None."""
    out = subprocess.run(["xwininfo", "-name", "lmux-stage-lens"], env=s.env, capture_output=True, text=True).stdout
    if "IsViewable" not in out: return None
    at = {k.strip(): int(v) for k, _, v in (l.partition(":") for l in out.split("\n")) if v.strip().lstrip("-").isdigit()}
    return [at[k] for k in ("Absolute upper-left X", "Absolute upper-left Y", "Width", "Height")]

def hover(s, x, y): subprocess.run(["/usr/bin/python3", HERE + "/press.py", "--move", str(x), str(y)], env=s.env, check=True); time.sleep(.6)

def stage_zoom(s):
    """The pointer on the strip brings up a wider copy with magnified icons; the strip and the windows stay as they are."""
    for c, t in ("AppA", "a1"), ("AppB", "b1"), ("AppC", "c1"): s.open(c, t)
    stage_put(s, loginMode="1"); s.focus("a1"); time.sleep(.5)
    for side, rest, on, off, wide in (("0", (800, 500), (36, 464), (400, 464), 2), ("1", (800, 500), (1564, 464), (1200, 464), 2),
                                      ("3", (800, 500), (764, 964), (764, 700), 3), ("2", (800, 500), (764, 36), (764, 300), 3)):
        hover(s, *rest); stage_put(s, side=side); where = lambda: {t: w for t, w in geo(s).items() if t}; was = (strip(s), active(s), where()); assert lens(s) is None
        hover(s, *on); got = lens(s); assert got and got[wide] > 80, (side, got); assert (strip(s), active(s), where()) == was, (side, was, strip(s), active(s), where())
        hover(s, *off); assert lens(s) is None, (side, lens(s))
        hover(s, *on); before = shown(s); click(s, *on); assert shown(s) != before and lens(s), (side, shown(s), lens(s))
    hover(s, 800, 500); stage_put(s, side="0", zoom="100"); hover(s, 36, 464); assert lens(s)     # no zoom still has the names
    before = shown(s); click(s, 36, 536); assert shown(s) != before, shown(s)
    hover(s, 800, 500); stage_put(s, zoom="200"); hover(s, 36, 464); small = lens(s); hover(s, 800, 500)
    stage_put(s, zoom="600"); hover(s, 36, 464); big = lens(s); assert big and big[2] > small[2] + 150, (small, big)
    if os.environ.get("LMUX_SHOTS"):
        subprocess.run(["/usr/bin/python3", "-c", "import sys,gi;gi.require_version('Gdk','3.0');from gi.repository import Gdk;w=Gdk.get_default_root_window();"
            "Gdk.pixbuf_get_from_window(w,0,0,w.get_width(),w.get_height()).savev(sys.argv[1],'png',[],[])", os.environ["LMUX_SHOTS"] + "/stage-zoom-600.png"], env=s.env)
    before = shown(s); click(s, 36, 464); assert shown(s) != before and lens(s), (shown(s), lens(s))
    hover(s, 1500, 500); assert lens(s) is None, lens(s)
    s.press("Super_L", "a"); assert lens(s) is None and strip(s) is None

def stage_edges(s):
    """The magnified copy comes only with the pointer level with the icons, and never stays behind."""
    name = lambda: re.findall(r"Window id: (0x\w+)", subprocess.run(["xwininfo", "-name", "lmux-stage-lens"], env=s.env, capture_output=True, text=True).stdout)
    gone = lambda: not any(lens(s) or time.sleep(.05) for _ in range(15))     # not even for a moment
    for c, t in ("AppA", "a1"), ("AppB", "b1"), ("AppC", "c1"): s.open(c, t)
    stage_put(s, loginMode="1"); s.focus("a1"); time.sleep(.5)
    hover(s, 800, 500); hover(s, 36, 464); one = name(); time.sleep(1); assert one and name() == one, (one, name())   # on an icon: one, which stays
    hover(s, 800, 500); hover(s, 36, 620); assert gone(), "past the end of the bar"
    hover(s, 800, 500); stage_put(s, side="3"); hover(s, 1000, 964); assert gone(), "beside the bar at the bottom"
    hover(s, 800, 500); stage_put(s, side="0")
    for n in range(5):   # across the icons and gone before the copy is up
        hover(s, 800, 500)
        subprocess.run(["/usr/bin/python3", HERE + "/press.py", "--flick", "36", "464", "800", "500"], env=s.env, check=True)
        time.sleep(1); assert lens(s) is None, ("left behind", n, lens(s))
    stage_put(s, hide="2"); hover(s, 1, 100); hover(s, 800, 100); time.sleep(1)     # the edge, far from the icons
    assert lens(s) is None and strip(s)[2] == 4, ("the hiding strip", lens(s), strip(s))

def stage_settings(s):
    put = lambda k, v: stage_put(s, **{k: v})
    s.open("AppA", "a1"); s.open("AppB", "b1"); put("loginMode", "1"); assert shown(s) == ["b1"] and strip(s)[2] == 72
    s.do("b1", "w.frameGeometry={x:20,y:20,width:400,height:300}")
    at = lambda: s.state()["b1"]["g"]
    put("showTitles", "true"); time.sleep(1); assert strip(s)[2] == 110 and at() == [110, 20, 400, 300], (strip(s), at())
    put("side", "2"); time.sleep(1); assert strip(s)[:4] == [0, 0, 1600, 92] and at() == [20, 92, 400, 300], (strip(s), at())
    put("showTitles", "false"); time.sleep(1); assert strip(s)[3] == 72 and at() == [20, 72, 400, 300], (strip(s), at())
    # KWin rereading its settings must not cost the strip its clicks
    put("align", "1"); put("align", "1")
    for _ in range(2): now = shown(s); click(s, 800, 36); assert shown(s) != now
    put("side", "3"); put("hide", "2"); assert strip(s)[:4] == [0, 996, 1598, 4], strip(s)
    put("hide", "0"); put("align", "1")
    put("side", "1"); put("stripWidth", "200"); assert strip(s)[:3] == [1400, 0, 200], strip(s)
    put("hide", "2"); assert strip(s)[:3] == [1596, 0, 4], strip(s)
    subprocess.run(["/usr/bin/python3", HERE + "/press.py", "--move", "1598", "500"], env=s.env); time.sleep(.6); assert strip(s)[2] == 200, strip(s)
    # only while a window needs the space
    subprocess.run(["/usr/bin/python3", HERE + "/press.py", "--move", "800", "500"], env=s.env)
    put("showTitles", "false"); put("stripWidth", "0"); put("side", "0"); s.do("b1", "w.frameGeometry={x:200,y:20,width:400,height:300}")
    put("hide", "1"); assert strip(s)[:4] == [0, 0, 72, 998], strip(s)
    s.do("b1", "w.frameGeometry={x:30,y:20,width:400,height:300}"); assert strip(s)[2] == 4 and at() == [30, 20, 400, 300], (strip(s), at())
    s.do("b1", "w.frameGeometry={x:300,y:20,width:400,height:300}"); assert strip(s)[2] == 72, strip(s)
    put("hide", "0"); assert strip(s)[:4] == [0, 0, 72, 1000], strip(s)
    put("loginMode", "0"); assert shown(s) == ["a1", "b1"] and strip(s) is None

def stage_dock(s):
    """With a real Plank: the strip keeps off its edge and follows it, or the Dock takes the strip's place."""
    s.env["GSETTINGS_BACKEND"] = "keyfile"   # this test's own Plank settings
    put = lambda k, v: subprocess.run(["gsettings", "set", "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/", k, v], env=s.env, check=True)
    side = lambda: strip(s) and ("bottom" if strip(s)[2] > 500 else "left" if strip(s)[0] == 0 else "right")
    on = lambda want, what: s.until(lambda: side() == want, f"{what}: the strip at {want}, not {side()}", 6)
    s.open("AppA", "a1"); s.open("AppB", "b1"); stage_put(s, loginMode="1"); on("left", "no dock")
    put("position", "bottom"); dock = s.start(["plank"], s.env)
    s.until(lambda: s.js("return workspace.windowList().some(w=>w.dock)"), "plank", 60); time.sleep(1); on("left", "dock at the bottom")
    put("position", "left"); on("bottom", "dock on the left")
    put("position", "right"); on("bottom", "dock on the right")
    stage_put(s, sideBeside="0"); on("left", "picked left")
    put("position", "left"); on("bottom", "the dock took the pick")
    put("position", "bottom"); stage_put(s, side="1"); on("right", "picked right")
    put("position", "left"); put("hide-mode", "auto"); stage_put(s, sideBeside="1"); on("right", "a hiding dock")
    stage_put(s, switcher="1"); s.until(lambda: side() is None, "no strip beside the dock"); assert len(shown(s)) == 1
    other = sorted({"a1", "b1"} - set(shown(s))); s.focus(other[0]); time.sleep(1); assert shown(s) == other   # as the dock would
    dock.terminate(); dock.wait(); on("right", "the dock has gone")
    s.press("Super_L", "a"); time.sleep(.5); assert strip(s) is None and shown(s) == ["a1", "b1"]

def dock_hidden(s):
    """With a real Plank: a line marks where the hidden Dock is, and it comes out while it is being moved."""
    s.env["GSETTINGS_BACKEND"] = "keyfile"
    schema = "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/"
    put = lambda k, v: subprocess.run(["gsettings", "set", schema, k, v], env=s.env, check=True)
    get = lambda k: subprocess.run(["gsettings", "get", schema, k], env=s.env, capture_output=True, text=True).stdout.strip()
    def mark():
        out = subprocess.run(["xwininfo", "-name", "lmux-dock-mark"], env=s.env, capture_output=True, text=True).stdout
        at = {k.strip(): int(v) for k, _, v in (l.partition(":") for l in out.split("\n")) if v.strip().lstrip("-").isdigit()}
        return [at[k] for k in ("Absolute upper-left X", "Absolute upper-left Y", "Width", "Height")] if "IsViewable" in out else None
    modes = lambda: s.start(["/usr/bin/python3", HERE + "/../../bin/modes"], s.env)
    put("position", "left"); program = modes(); s.start(["plank"], s.env); s.until(lambda: s.js("return workspace.windowList().some(w=>w.dock)"), "plank", 60)
    s.open("AppA", "a1"); time.sleep(2); hover(s, 800, 500); assert mark() is None, mark()
    put("hide-mode", "auto"); s.until(mark, "the line"); at = mark(); assert at[0] == 0 and at[2] == 4 and at[3] > 40, at
    hover(s, 0, at[1] + at[3] // 2); s.until(lambda: not mark(), "the Dock to come out over the line"); hover(s, 800, 500); s.until(mark, "the line again")
    put("offset", "60"); s.until(lambda: mark() and mark()[1] > at[1] + 40, "the line to follow the Dock")
    s.do("a1", "w.fullScreen=true"); s.focus("a1"); s.until(lambda: not mark(), "no line over full screen"); s.do("a1", "w.fullScreen=false"); s.until(mark, "the line after it")
    peek = lambda on: (s.bus("org.lmux.Modes", "/", "org.lmux.Modes", "Peek", "b", on), time.sleep(.6))
    peek("true"); assert get("hide-mode") == "'none'" and not mark(), (get("hide-mode"), mark()); s.until(lambda: get("hide-mode") == "'auto'", "it hides again", 4)
    peek("true"); peek("false"); time.sleep(2); assert get("hide-mode") == "'none'"      # a choice made meanwhile stands
    put("hide-mode", "window-dodge"); time.sleep(.5); peek("true"); program.kill(); program.wait(); assert get("hide-mode") == "'none'"
    modes(); s.until(lambda: get("hide-mode") == "'window-dodge'", "a peek cut short is put right", 6)

def dock_reveal(s):
    """With a real Plank: a window tiled to the full width does not keep the hidden Dock from coming out."""
    s.env["GSETTINGS_BACKEND"] = "keyfile"
    put = lambda k, v: subprocess.run(["gsettings", "set", "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/", k, v], env=s.env, check=True)
    hidden = lambda: "IsViewable" in subprocess.run(["xwininfo", "-name", "lmux-dock-mark"], env=s.env, capture_output=True, text=True).stdout
    put("position", "right"); put("hide-mode", "window-dodge")
    s.start(["/usr/bin/python3", HERE + "/../../bin/modes"], s.env); s.start(["plank"], s.env)
    s.until(lambda: s.js("return workspace.windowList().some(w=>w.dock)"), "plank", 60); time.sleep(2)
    s.open("AppA", "a1"); s.open("AppB", "b1", "max"); s.do("a1", "w.minimized=true"); s.until(lambda: s.state()["b1"]["g"][2] > 1500, "one window across the screen")
    s.until(hidden, "the Dock to hide")
    hover(s, 800, 500); hover(s, 1599, 500); s.until(lambda: not hidden(), "the Dock to come out at the edge", 4)

def dock_zoom(s):
    """With a real Plank: the raised zoom limit is taken, the stage strip's zoom stays its own, and removing it puts 200 back."""
    s.env["GSETTINGS_BACKEND"] = "keyfile"
    schema = "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/"
    script = lambda *a: subprocess.run([HERE + "/../../scripts/dock-zoom.sh", *a], env=s.env, check=True)
    put = lambda k, v: subprocess.run(["gsettings", "set", schema, k, v], env=s.env, capture_output=True).returncode == 0
    get = lambda: subprocess.run(["gsettings", "get", schema, "zoom-percent"], env=s.env, capture_output=True, text=True).stdout.strip()
    stage = lambda: subprocess.run(["kreadconfig6", "--file", "kwinrc", "--group", "Script-lmux-stage", "--key", "zoom"], env=s.env, capture_output=True, text=True).stdout.strip()
    assert not put("zoom-percent", "280"); script()
    assert put("zoom-enabled", "true") and put("zoom-percent", "280") and not put("zoom-percent", "290")
    stage_put(s, zoom="600", linkZoom="0")
    s.start(["/usr/bin/python3", HERE + "/../../bin/modes"], s.env); plank = s.start(["plank"], s.env)
    s.until(lambda: s.js("return workspace.windowList().some(w=>w.dock)"), "plank", 60)
    put("icon-size", "40"); put("zoom-percent", "250"); time.sleep(2); assert stage() == "600", ("the strip's zoom is its own", stage())
    put("zoom-percent", "280"); stage_put(s, linkZoom="1"); put("zoom-percent", "260"); s.until(lambda: stage() == "260", "a linked zoom to follow")
    put("zoom-percent", "280")
    plank.terminate(); plank.wait(); script("remove"); assert get() == "200" and not put("zoom-percent", "280"), get()

def stage_beside(s):
    """With a real Plank: the strip shares its edge in one row, is dragged along it, stays clear of it, and tiling leaves room."""
    s.env["GSETTINGS_BACKEND"] = "keyfile"
    put = lambda k, v: subprocess.run(["gsettings", "set", "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/", k, v], env=s.env, check=True)
    s.start(["/usr/bin/python3", HERE + "/../../bin/modes"], s.env)     # says where the Dock is, and keeps the dragged spot
    put("position", "left"); s.start(["plank"], s.env); s.until(lambda: s.js("return workspace.windowList().some(w=>w.dock)"), "plank", 60)
    for c, t in ("AppA", "a1"), ("AppB", "b1"), ("AppC", "c1"): s.open(c, t)
    dock = lambda: [int(v) for v in s.bus("org.lmux.Modes", "/", "org.lmux.Modes", "DockSpan").split('"')[1].split(",")]
    get = lambda k: subprocess.run(["kreadconfig6", "--file", "kwinrc", "--group", "Script-lmux-stage", "--key", k], env=s.env, capture_output=True, text=True).stdout.strip()
    vertical = lambda: strip(s)[3] > strip(s)[2]
    def clear(what):   # the strip is a short one at the screen's edge, and not over the Dock
        d, g = dock(), strip(s); i, n = (1, 3) if vertical() else (0, 2)
        assert g[n] < 500 and (g[i] + g[n] <= d[i] or g[i] >= d[i] + d[n]), (what, g, d)
        assert (g[0] == 0 if vertical() else g[1] + g[3] == 1000), (what, g)
        return g
    strip = lambda s: s.js("return workspace.windowList().filter(w=>!w.managed&&!w.hidden&&String(w.caption)!=='lmux-stage-lens'&&w.frameGeometry.width>20).map(w=>{var g=w.frameGeometry;return [g.x,g.y,g.width,g.height]})[0]")
    s.focus("a1"); stage_put(s, loginMode="1", sideBeside="0", shareEdge="0", iconSize="48", at0="0"); time.sleep(3)
    g = clear("left edge")
    s.focus("a1"); was = (shown(s), strip(s)); hover(s, 800, 500)
    # drag it to the far end, then back over the Dock: it stays clear and the spot is kept
    drag = lambda a, b: (subprocess.run(["/usr/bin/python3", HERE + "/press.py", "--drag", *map(str, (*a, *b))], env=s.env, check=True), time.sleep(2))
    drag((g[0] + 20, g[1] + 40), (20, 990)); assert int(get("at0")) == 100 and shown(s) == was[0], (get("at0"), shown(s))
    g = clear("dragged to the end"); assert g[1] + g[3] >= 990, g
    hover(s, 800, 500); drag((g[0] + 20, g[1] + 40), (20, 475)); assert get("at0") == "50", get("at0")
    hover(s, 800, 500); g = clear("dropped on the Dock")
    stage_put(s, at0="100"); time.sleep(1.5); assert clear("at the end")[1] > 500
    before = shown(s); click(s, 20, strip(s)[1] + 40); assert shown(s) != before, shown(s)   # a click still picks
    hover(s, 800, 500)
    # the Dock can still be used
    d = dock(); hover(s, d[0] + 10, d[1] + d[3] // 2); assert lens(s) is None, lens(s); hover(s, 800, 500)
    # tiling keeps clear of the strip as of the Dock
    s.key("Tile All"); time.sleep(3); front = [w for t, w in s.state().items() if t and not w["min"]][0]["g"]
    assert front[0] >= strip(s)[2] and front[0] <= strip(s)[2] + 24, (front, strip(s), d); s.key("Tile Off"); time.sleep(1)
    # Ctrl+drag moves the Dock itself; without Ctrl it stays
    off = lambda: subprocess.run(["gsettings", "get", "net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/", "offset"], env=s.env, capture_output=True, text=True).stdout.strip()
    def pull(by, *key):
        d = dock(); x, y = d[0] + d[2] // 3, d[1] + d[3] // 2
        subprocess.run(["/usr/bin/python3", HERE + "/press.py", "--drag", str(x), str(y), str(x), str(y + by), *key], env=s.env, check=True); time.sleep(.3)
        told = "IsViewable" in subprocess.run(["xwininfo", "-name", "lmux-message"], env=s.env, capture_output=True, text=True).stdout
        time.sleep(3.2); hover(s, 800, 500); return told
    d = dock(); assert pull(150, "+Control_L") is False; pull(-150, "+Control_L"); time.sleep(.5)     # Ctrl needs no reminder
    d = dock(); assert pull(150), "a reminder"; assert off() == "0" and dock() == d, ("a plain drag", off(), dock())
    assert not pull(100), "not again so soon"
    pull(150, "+Control_L"); assert int(off()) > 10 and abs(dock()[1] - d[1] - 150) < 12, ("Ctrl+drag", off(), d, dock())
    pull(-150, "+Control_L"); assert off() == "0", ("back to the middle", off())
    # along the bottom, in one row
    put("position", "bottom"); stage_put(s, side="3", shareEdge="3", at3="0"); time.sleep(4); assert not vertical(), strip(s); clear("bottom edge")
    # as tall as the Dock at every size, growing as well as shrinking
    for size in "80", "32", "96":
        hover(s, 800, 500); put("icon-size", size); time.sleep(5); d, g = dock(), strip(s); assert abs(g[3] - d[3]) <= 1 and g[3] > int(size), (size, g, d)
    put("icon-size", "48"); time.sleep(3)
    # and drawn like it: a pixel of the bar beside an icon is the colour of the Dock's
    hover(s, 800, 500)
    look = lambda: s.bus("org.lmux.Modes", "/", "org.lmux.Modes", "DockLook").split('"')[1].split(";")
    d, g = dock(), strip(s); assert len(look()) == 6, look()
    was = look()[0]; put("theme", "Matte"); s.until(lambda: look()[0] != was, "the new theme to be read", 8); time.sleep(3)
    subprocess.run(["/usr/bin/python3", "-c", "import sys,gi;gi.require_version('Gdk','3.0');from gi.repository import Gdk;w=Gdk.get_default_root_window();"
        "Gdk.pixbuf_get_from_window(w,0,0,w.get_width(),w.get_height()).savev(sys.argv[1],'png',[],[])", s.dir + "/skin.png"], env=s.env, check=True)
    gi.require_version("GdkPixbuf", "2.0"); from gi.repository import GdkPixbuf
    p = GdkPixbuf.Pixbuf.new_from_file(s.dir + "/skin.png"); px = lambda x, y: tuple(p.get_pixels()[y * p.get_rowstride() + x * p.get_n_channels():][:3])
    d, g = dock(), strip(s); a, b = (px(r[0] + 3, r[1] + r[3] - 6) for r in (d, g))
    assert max(abs(i - j) for i, j in zip(a, b)) <= 6 and sum(a) > 100, (a, b, d, g, look())
    # and its icons stand as close as the Dock's: the two waiting apps (the third is on the stage) take two of its steps
    step = int(look()[5].split(",")[0]); assert step > 0 and abs(g[2] - 2 * step) <= 2 * int(look()[5].split(",")[1]) + 2, (g, look()[5])
    if os.environ.get("LMUX_SHOTS"): shutil.copy(s.dir + "/skin.png", os.environ["LMUX_SHOTS"] + "/skin.png")
    # the Dock moves away: the whole edge is the strip's again
    put("position", "right"); time.sleep(4); assert strip(s)[0] == 0 and strip(s)[3] >= 998, strip(s)

def login_all(s):
    s.open("AppA", "a1"); s.open("AppB", "b1", "max"); s.tiled("a1", "b1", gap=20)
    s.open("Never", "n1"); s.tiled("a1", "b1", gap=20)
    s.js("workspace.currentDesktop=workspace.desktops[2]"); s.open("AppA", "a2"); s.tiled("a2", gap=20)

def login_per(s):
    s.open("AppA", "a1"); assert s.state()["a1"]["g"][2] < 600
    s.js("workspace.currentDesktop=workspace.desktops[1]"); s.open("AppA", "a2"); s.open("AppB", "b2"); s.tiled("a2", "b2")
    s.js("workspace.currentDesktop=workspace.desktops[2]"); s.open("AppA", "a3"); s.open("AppB", "b3"); s.tiled("a3")
    assert s.state()["b3"]["g"][2] < 600

SCENARIOS = {"all_apps": (all_apps, {}), "controls": (controls, {}), "app_leave": (app_leave, {}),
    "app_move": (app_move, {}), "app_move_full": (app_move_full, {"otherApps": 1}),
    "settings_change": (settings_change, {}), "real_keys": (real_keys, {}),
    "dock_space": (dock_space, {}), "stage": (stage, {}), "stage_quit": (stage_quit, {}), "stage_tiled": (stage_tiled, {"loginMode": 1}),
    "stage_settings": (stage_settings, {}), "stage_places": (stage_places, {}), "stage_zoom": (stage_zoom, {}), "stage_edges": (stage_edges, {}), "stage_dock": (stage_dock, {}), "stage_beside": (stage_beside, {}), "dock_zoom": (dock_zoom, {}), "dock_hidden": (dock_hidden, {}), "dock_reveal": (dock_reveal, {"loginMode": 1}), "scratchpad": (scratchpad, {"loginMode": 1}), "workspace_keys": (workspace_keys, {}), "reports": (reports, {}),
    "login_all": (login_all, {"loginMode": 1, "gap": 20, "neverTile": "never"}),
    "login_per": (login_per, {"loginMode": 2, "workspaceModes": "off,all,app,off"})}

REAL = ("real_keys", "stage", "stage_quit", "stage_settings", "stage_places", "stage_dock", "stage_beside", "dock_zoom", "dock_hidden", "dock_reveal", "stage_zoom", "stage_edges", "workspace_keys")

def run(name):
    f, config = SCENARIOS[name]; s = Session.__new__(Session); s.procs = []; t = time.time(); err = None
    try:
        s.__init__(name, config); f(s)
    except Exception as e:
        import traceback
        err = "".join(traceback.format_exception(e)[-3:])
    ended = s.stop()
    return name, "\n".join(x for x in (err, ended) if x) or None, time.time() - t

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a != "--wayland"] or [n for n in SCENARIOS if not WAYLAND or n not in REAL]
    with ThreadPoolExecutor(3) as ex: results = list(ex.map(run, names))
    for n, err, t in results: print(f"{'FAIL' if err else 'ok  '} {n} ({t:.0f}s)" + (f"\n{err}" if err else ""))
    sys.exit(any(e for _, e, _ in results))
