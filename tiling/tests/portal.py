#!/usr/bin/env python3
"""Stands in for the desktop portal and prints each message it is asked to show, as [title, body]."""
import json
from gi.repository import Gio, GLib
NAME = "org.freedesktop.portal.Desktop"
node = Gio.DBusNodeInfo.new_for_xml('<node><interface name="org.freedesktop.portal.Notification"><method name="AddNotification">'
    '<arg type="s" direction="in"/><arg type="a{sv}" direction="in"/></method></interface></node>')

def call(bus, sender, path, interface, method, args, invocation):
    message = args.unpack()[1]
    print(json.dumps([message["title"], message["body"]]), flush=True)
    invocation.return_value(None)

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
bus.register_object("/org/freedesktop/portal/desktop", node.interfaces[0], call, None, None)
Gio.bus_own_name_on_connection(bus, NAME, Gio.BusNameOwnerFlags.REPLACE, lambda *a: print("ready", flush=True), None)
GLib.MainLoop().run()
