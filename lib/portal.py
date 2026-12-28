"""Pictures and film of the screen on Wayland, where only the desktop itself may take them. It asks you the first time."""
import os
import re
import signal

import gi
from gi.repository import Gio, GLib

DESKTOP, OBJECT = "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop"
_bus, _count = None, 0


def _connect():
    global _bus
    _bus = _bus or Gio.bus_get_sync(Gio.BusType.SESSION, None)
    return _bus


def ask(interface, method, signature, *args, **options):
    """Make a request and wait for the answer, which may take the user a while. None if it was refused."""
    global _count
    bus, _count = _connect(), _count + 1
    token, loop, got = f"lmux{os.getpid()}_{_count}", GLib.MainLoop(), []
    path = f"{OBJECT}/request/{bus.get_unique_name()[1:].replace('.', '_')}/{token}"
    heard = bus.signal_subscribe(DESKTOP, "org.freedesktop.portal.Request", "Response", path, None, 0,
                                 lambda *a: (got.append(a[5].unpack()), loop.quit()))
    options["handle_token"] = GLib.Variant("s", token)
    try:
        bus.call_sync(DESKTOP, OBJECT, "org.freedesktop.portal." + interface, method, GLib.Variant(signature, (*args, options)),
                      None, 0, 10000, None)
        if not got:
            loop.run()
    except GLib.Error:
        return None
    finally:
        bus.signal_unsubscribe(heard)
    return got[0][1] if got[0][0] == 0 else None


def screenshot():
    """The screen in use as a picture, or None if it was not allowed."""
    from gi.repository import GdkPixbuf
    import lmux
    answer = ask("Screenshot", "Screenshot", "(sa{sv})", "", interactive=GLib.Variant("b", False))
    if not answer:
        return None
    path = Gio.File.new_for_uri(answer["uri"]).get_path()
    picture = GdkPixbuf.Pixbuf.new_from_file(path)
    os.unlink(path)  # made for us
    s = lmux.screen().d  # with several screens it shows them all
    r = picture.get_width() / s["all"][0]
    x, y = round(s["x"] * r), round(s["y"] * r)
    return picture.new_subpixbuf(x, y, min(round(s["width"] * r), picture.get_width() - x), min(round(s["height"] * r), picture.get_height() - y))


def record(box, name, remember, started):
    """Film the screen, or the box (x, y, width, height) of it, until SIGINT. Returns an error text, or None."""
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    token = open(remember, encoding="utf-8").read().strip() if os.path.exists(remember) else ""
    v, cast = GLib.Variant, "ScreenCast"
    session = ask(cast, "CreateSession", "(a{sv})", session_handle_token=v("s", f"lmux{os.getpid()}"))
    if not session:
        return "The desktop does not offer it."
    session = session["session_handle"]
    more = {"restore_token": v("s", token)} if token else {}
    ask(cast, "SelectSources", "(oa{sv})", session, types=v("u", 1), cursor_mode=v("u", 2), persist_mode=v("u", 2), **more)
    answer = ask(cast, "Start", "(osa{sv})", session, "")
    if not answer or not answer.get("streams"):
        return "It was not allowed."
    if answer.get("restore_token"):
        os.makedirs(os.path.dirname(remember), exist_ok=True)
        with open(remember, "w", encoding="utf-8") as f:
            f.write(answer["restore_token"])
    node = answer["streams"][0][0]
    _, fds = _connect().call_with_unix_fd_list_sync(DESKTOP, OBJECT, "org.freedesktop.portal.ScreenCast", "OpenPipeWireRemote",
                                                    v("(oa{sv})", (session, {})), None, 0, 10000, None, None)
    line = Gst.parse_launch(
        f"pipewiresrc fd={fds.get(0)} path={node} do-timestamp=true keepalive-time=200 ! videoconvert ! videocrop name=crop ! videorate ! "
        "video/x-raw,framerate=30/1 ! queue ! vp8enc deadline=1 cpu-used=8 threads=4 end-usage=cq cq-level=12 target-bitrate=20000000 "
        "keyframe-max-dist=150 ! webmmux ! filesink name=out")
    line.get_by_name("out").set_property("location", name)
    loop, bad = GLib.MainLoop(), []

    def fit(pad, event):  # the size is only known once the film arrives
        if event.type == Gst.EventType.CAPS:
            c = event.parse_caps().get_structure(0)
            w, h = c.get_value("width"), c.get_value("height")
            x, y, bw, bh = box or (0, 0, w, h)
            bw, bh = min(bw, w - x) // 2 * 2, min(bh, h - y) // 2 * 2
            crop = line.get_by_name("crop")
            for side, n in ("left", x), ("top", y), ("right", w - x - bw), ("bottom", h - y - bh):
                crop.set_property(side, max(0, n))
        return Gst.PadProbeReturn.OK
    line.get_by_name("crop").get_static_pad("sink").add_probe(Gst.PadProbeType.EVENT_DOWNSTREAM, lambda p, i: fit(p, i.get_event()))

    def message(_, m):
        if m.type == Gst.MessageType.ERROR:
            bad.append(m.parse_error()[0].message)
            loop.quit()
        elif m.type == Gst.MessageType.EOS:
            loop.quit()
        elif m.type == Gst.MessageType.STATE_CHANGED and m.src == line and m.parse_state_changed()[1] == Gst.State.PLAYING:
            started()
    line.get_bus().add_signal_watch()
    line.get_bus().connect("message", message)
    GLib.unix_signal_add(GLib.PRIORITY_HIGH, signal.SIGINT, lambda: line.send_event(Gst.Event.new_eos()) and True)
    line.set_state(Gst.State.PLAYING)
    loop.run()
    line.set_state(Gst.State.NULL)
    return re.sub(r"\s+", " ", bad[0]) if bad else None
