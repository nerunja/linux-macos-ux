"""Windows and workspaces on Wayland, asked from KWin. It offers the parts of Wnck that the commands in bin/ use, so they
need not care which of the two they get. Everything is read at once; changes are sent as they are made."""
import json
import os

from gi.repository import Gio, GLib

NAME, KWIN, SCRIPTS = "org.lmux.Windows", "org.kde.KWin", "org.kde.kwin.Scripting"
XML = f'<node><interface name="{NAME}"><method name="Answer"><arg type="s" direction="in"/></method></interface></node>'
READ = """
var spaces = workspace.desktops.map(function (d) { return String(d.id); });
var s = workspace.activeScreen.geometry, on = workspace.stackingOrder.map(function (w) { return String(w.internalId); });
answer({ spaces: spaces, space: String(workspace.currentDesktop.id), width: s.width, height: s.height,
    x: s.x, y: s.y, all: [workspace.virtualScreenSize.width, workspace.virtualScreenSize.height],
    windows: workspace.windowList().map(function (w) {
        var g = w.frameGeometry;
        return { id: String(w.internalId), app: String(w.resourceClass), name: String(w.resourceName), file: String(w.desktopFileName),
            title: w.caption, pid: w.pid, normal: w.normalWindow && !w.skipTaskbar && String(w.resourceClass) !== "", active: w.active, all: w.onAllDesktops,
            spaces: w.desktops.map(function (d) { return String(d.id); }), max: w.maximizeMode === 3, at: on.indexOf(String(w.internalId)),
            place: [g.x, g.y, g.width, g.height].map(Math.round) };
    }) });
"""


class Kwin:
    def __init__(self):
        self.bus, self.answer, self.count = Gio.bus_get_sync(Gio.BusType.SESSION, None), None, 0
        self.bus.register_object_with_closures2("/lmux", Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self.answered, None, None)

    def answered(self, _bus, _sender, _path, _interface, _method, args, call):
        self.answer = args[0]
        call.return_value(None)

    def call(self, path, interface, method, args=None):
        return self.bus.call_sync(KWIN, path, interface, method, args, None, Gio.DBusCallFlags.NONE, 5000, None)

    def run(self, code, wait=False):
        """Run a piece of KWin script; with wait, return what it gives to answer()."""
        self.count += 1
        name = f"lmux-ask-{os.getpid()}-{self.count}"
        path = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", name + ".js")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f'function answer(x) {{ callDBus("{self.bus.get_unique_name()}", "/lmux", "{NAME}", "Answer", JSON.stringify(x)); }}\n'
                    "function win(id) { return workspace.windowList().filter(function (w) { return String(w.internalId) === id; })[0]; }\n"
                    "function space(id) { return workspace.desktops.filter(function (d) { return String(d.id) === id; })[0]; }\n"
                    f"(function () {{ {code}\n}})();" + ("" if wait else "\nanswer(null);"))
        try:
            n = self.call("/Scripting", SCRIPTS, "loadScript", GLib.Variant("(ss)", (path, name)))[0]
            self.answer = None
            self.call(f"/Scripting/Script{n}", "org.kde.kwin.Script", "run")
            context, late = GLib.MainContext.default(), []
            timer = GLib.timeout_add(3000, lambda: late.append(1))
            while self.answer is None and not late:
                context.iteration(True)
            if not late:
                GLib.source_remove(timer)
            self.call("/Scripting", SCRIPTS, "unloadScript", GLib.Variant("(s)", (name,)))
        finally:
            os.unlink(path)
        if self.answer is None:
            raise RuntimeError("KWin did not answer")
        return json.loads(self.answer)


class Space:
    def __init__(self, screen, ident):
        self.screen, self.id = screen, ident

    def __eq__(self, other): return isinstance(other, Space) and other.id == self.id
    def __hash__(self): return hash(self.id)
    def activate(self, _time): self.screen.kwin.run(f"workspace.currentDesktop = space({json.dumps(self.id)});")


class Window:
    def __init__(self, screen, data):
        self.screen, self.d = screen, data

    def __eq__(self, other): return isinstance(other, Window) and other.d["id"] == self.d["id"]
    def __hash__(self): return hash(self.d["id"])

    def do(self, code):
        self.screen.kwin.run(f"var w = win({json.dumps(self.d['id'])}); if (!w) return; {code}")

    def get_xid(self): return self.d["id"]
    def get_name(self): return self.d["title"]
    def get_pid(self): return self.d["pid"]
    def get_class_group_name(self): return self.d["app"]
    def get_class_instance_name(self): return self.d["file"] or self.d["name"]
    def get_geometry(self): return tuple(self.d["place"])
    def get_screen(self): return self.screen
    def get_workspace(self): return None if self.d["all"] or not self.d["spaces"] else Space(self.screen, self.d["spaces"][0])
    def is_on_workspace(self, space): return self.d["all"] or space.id in self.d["spaces"]
    def is_pinned(self): return self.d["all"]
    def is_maximized(self): return self.d["max"]
    def is_normal(self): return self.d["normal"]

    def activate(self, _time=0): self.do("w.minimized = false; workspace.activeWindow = w;")
    def move_to_workspace(self, space): self.do(f"w.desktops = [space({json.dumps(space.id)})];")
    def maximize(self): self.do("w.setMaximize(true, true);")
    def unmaximize(self): self.do("w.setMaximize(false, false);")

    def put(self, x, y, width, height):
        self.do("w.frameGeometry = " + json.dumps({"x": x, "y": y, "width": width, "height": height}) + ";")


class Screen:
    def __init__(self):
        self.kwin = Kwin()
        self.force_update()

    def force_update(self): self.d = self.kwin.run(READ, wait=True)
    def get_windows(self): return [Window(self, w) for w in self.d["windows"]]
    def get_windows_stacked(self): return sorted(self.get_windows(), key=lambda w: w.d["at"])  # the one in front last
    def get_active_window(self): return next((w for w in self.get_windows() if w.d["active"]), None)
    def get_workspaces(self): return [Space(self, i) for i in self.d["spaces"]]
    def get_active_workspace(self): return Space(self, self.d["space"])
    def get_width(self): return self.d["width"]
    def get_height(self): return self.d["height"]
    def staged(self): return any(w["title"] == "lmux-stage" and not w["app"] for w in self.d["windows"])
