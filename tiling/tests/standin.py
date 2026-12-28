#!/usr/bin/env python3
"""Stands in for a program on the session bus and prints, one JSON line each, what it is told.
standin.py modes   bin/modes: [kind, state, asked]
standin.py tray    the panel's tray and the notifications: ["icons", {id: title}, its owner] and ["note", title, text]"""
import json
import sys
from gi.repository import Gio, GLib
bus, icons = Gio.bus_get_sync(Gio.BusType.SESSION), {}
say = lambda *a: print(json.dumps(a), flush=True)

def serve(name, path, xml, does):
    def called(_bus, sender, _path, _interface, method, args, call):
        call.return_value(does(sender, method, args.unpack()))
    bus.register_object(path, Gio.DBusNodeInfo.new_for_xml(f'<node><interface name="{name}">{xml}</interface></node>').interfaces[0], called, None, None)
    Gio.bus_own_name_on_connection(bus, name, Gio.BusNameOwnerFlags.REPLACE, lambda *a: say("ready"), None)

def report(_sender, _method, a): say(a[0], json.loads(a[1]), a[2])

def look(owner):
    def got(b, r):
        p = b.call_finish(r)[0]; assert p["IconPixmap"][0][0] == 22 and p["ToolTip"][2] == p["Title"] and p["Menu"]
        icons[owner] = p["Id"], p["Title"]; say("icons", dict(icons.values()), owner)
    bus.call(owner, "/StatusNotifierItem", "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", ("org.kde.StatusNotifierItem",)),
             None, 0, -1, None, got)

def register(sender, _method, a):
    look(sender)
    bus.signal_subscribe(sender, "org.kde.StatusNotifierItem", "NewTitle", None, None, 0, lambda *_: look(sender))
    def gone(*_):
        if icons.pop(sender, None): say("icons", dict(icons.values()))
    Gio.bus_watch_name_on_connection(bus, sender, 0, None, gone)

def note(_sender, method, a):
    say("note", a[3], a[4]); return GLib.Variant("(u)", (7,))

arg = lambda t, d="in": f'<arg type="{t}" direction="{d}"/>'
if sys.argv[1] == "modes":
    serve("org.lmux.Modes", "/", f'<method name="Report">{arg("s")}{arg("s")}{arg("b")}</method>', report)
else:
    serve("org.kde.StatusNotifierWatcher", "/StatusNotifierWatcher", f'<method name="RegisterStatusNotifierItem">{arg("s")}</method>', register)
    serve("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
          f'<method name="Notify">{"".join(map(arg, ("s", "u", "s", "s", "s", "as", "a{sv}", "i")))}{arg("u", "out")}</method>', note)
GLib.MainLoop().run()
