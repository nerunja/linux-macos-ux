"""Test window: client.py CLASS TITLE [dialog|max]"""
import sys
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk
cls, title, *kind = sys.argv[1:]
GLib.set_prgname(cls)
Gtk.init([])
Gdk.set_program_class(cls)
w = Gtk.Window(title=title)
w.set_default_size(400, 300)
if "max" in kind:
    w.maximize()
w.connect("destroy", Gtk.main_quit)
w.show_all()
if "dialog" in kind:
    d = Gtk.Dialog(title=title + "-dialog", transient_for=w)
    d.set_default_size(200, 100)
    d.show_all()
Gtk.main()
