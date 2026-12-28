"""Test window: client.py CLASS TITLE [dialog|max|dock]"""
import subprocess
import sys
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkX11, GLib, Gtk  # GdkX11 adds get_xid
cls, title, *kind = sys.argv[1:]
GLib.set_prgname(cls)
Gtk.init([])
Gdk.set_program_class(cls)
w = Gtk.Window(title=title)
w.set_default_size(400, 300)
if "max" in kind:
    w.maximize()
if "dock" in kind:  # a 100 px bar that reserves the left edge
    w.set_type_hint(Gdk.WindowTypeHint.DOCK)
    w.set_default_size(100, 1000)
    w.realize()
    subprocess.run(["xprop", "-id", str(w.get_window().get_xid()), "-f", "_NET_WM_STRUT", "32c",
                    "-set", "_NET_WM_STRUT", "100, 0, 0, 0"], check=True)
w.connect("destroy", Gtk.main_quit)
w.show_all()
if "dialog" in kind:
    d = Gtk.Dialog(title=title + "-dialog", transient_for=w)
    d.set_default_size(200, 100)
    d.show_all()
Gtk.main()
