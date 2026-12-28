"""A window with one text field; entry.py CLASS TITLE FILE writes what is typed or pasted to FILE.
entry.py --secret claims the clipboard with the mark that password managers use; entry.py --show TEXT shows large text;
entry.py --menu opens a purple menu when clicked."""
import sys
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk
if sys.argv[1] == "--secret":
    import subprocess
    subprocess.run(["xclip", "-selection", "clipboard", "-t", "x-kde-passwordManagerHint"], input=b"secret")
    sys.exit()
if sys.argv[1] == "--menu":
    css = Gtk.CssProvider()
    css.load_from_data(b"menu, menuitem, menuitem:hover { background: #ff00ff; color: #ff00ff; }")
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 900)
    w, m = Gtk.Window(title="menu"), Gtk.Menu()
    for _ in range(4):
        m.append(Gtk.MenuItem(label="A long menu entry"))
    m.show_all()
    m.attach_to_widget(w)
    w.set_default_size(400, 300)
    w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    w.connect("button-press-event", lambda _, e: m.popup_at_pointer(e))
    w.show_all()
    Gtk.main()
cls, title, out = ("Show", "show", "") if sys.argv[1] == "--show" else sys.argv[1:]
GLib.set_prgname(cls)
Gdk.set_program_class(cls)
w = Gtk.Window(title=title)
if out:
    e = Gtk.Entry()
    e.connect("changed", lambda x: open(out, "w").write(x.get_text()))
    w.set_default_size(400, 80)
else:
    e = Gtk.Label()
    e.set_markup(f'<span font="Sans 30" foreground="black" background="white">{sys.argv[2]}</span>')
    w.set_default_size(700, 300)
w.add(e)
w.connect("destroy", Gtk.main_quit)
w.show_all()
Gtk.main()
