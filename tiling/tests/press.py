"""Hold the given keys in order, then release them; or --move X Y, or --click X Y;
or --drag X1 Y1 X2 Y2 [KEY held while moving, +KEY held from before the press]; or --path X Y X Y ... (a slow drag along points);
or --flick X1 Y1 X2 Y2 (to the first point and at once on to the second, quicker than a new window comes up) (XTest)."""
import ctypes as C
import sys
import time
x, t = C.CDLL("libX11.so.6"), C.CDLL("libXtst.so.6")
x.XOpenDisplay.restype = C.c_void_p
x.XStringToKeysym.restype = C.c_ulong
d = C.c_void_p(x.XOpenDisplay(None))
if sys.argv[1] in ("--move", "--click"):
    t.XTestFakeMotionEvent(d, -1, int(sys.argv[2]), int(sys.argv[3]), 0)
    x.XSync(d, 0)
    time.sleep(.3)
    for down in (1, 0) if sys.argv[1] == "--click" else ():
        t.XTestFakeButtonEvent(d, 1, down, 0)
        x.XSync(d, 0)
        time.sleep(.08)
    sys.exit()
if sys.argv[1] == "--flick":
    for a, b in zip(map(int, sys.argv[2::2]), map(int, sys.argv[3::2])):
        t.XTestFakeMotionEvent(d, -1, a, b, 0)
        x.XSync(d, 0)
        time.sleep(.004)
    sys.exit()
if sys.argv[1] == "--path":
    pts = list(zip(map(int, sys.argv[2::2]), map(int, sys.argv[3::2])))
    for n, (a, b) in enumerate(pts):
        old = pts[n - 1] if n else (a, b)
        for i in range(1, 13):
            t.XTestFakeMotionEvent(d, -1, old[0] + (a - old[0]) * i // 12, old[1] + (b - old[1]) * i // 12, 0)
            x.XSync(d, 0)
            time.sleep(.04)
        if n == 0:
            time.sleep(.2)
            t.XTestFakeButtonEvent(d, 1, 1, 0)
        time.sleep(.15)
    time.sleep(.5)
    t.XTestFakeButtonEvent(d, 1, 0, 0)
    x.XSync(d, 0)
    sys.exit()
if sys.argv[1] == "--drag":
    x1, y1, x2, y2 = map(int, sys.argv[2:6])
    code = lambda k: x.XKeysymToKeycode(d, C.c_ulong(x.XStringToKeysym(k.encode())))
    held = [code(k) for k in sys.argv[6:] if k[0] != "+"]
    before = [code(k[1:]) for k in sys.argv[6:] if k[0] == "+"]
    for k in before:
        t.XTestFakeKeyEvent(d, k, 1, 0)
    steps = [(x1, y1)] + [(x1 + (x2 - x1) * i // 12, y1 + (y2 - y1) * i // 12) for i in range(1, 13)]
    for i, (a, b) in enumerate(steps):
        t.XTestFakeMotionEvent(d, -1, a, b, 0)
        if i == 0:
            x.XSync(d, 0)
            time.sleep(.3)
            t.XTestFakeButtonEvent(d, 1, 1, 0)
        if i == 3:
            for k in held:
                t.XTestFakeKeyEvent(d, k, 1, 0)
        x.XSync(d, 0)
        time.sleep(.05)
    time.sleep(.4)
    t.XTestFakeButtonEvent(d, 1, 0, 0)
    x.XSync(d, 0)
    time.sleep(.2)
    for k in held + before:
        t.XTestFakeKeyEvent(d, k, 0, 0)
    x.XSync(d, 0)
    sys.exit()
codes = [x.XKeysymToKeycode(d, C.c_ulong(x.XStringToKeysym(k.encode()))) for k in sys.argv[1:]]
for down, keys in ((1, codes), (0, codes[::-1])):
    for k in keys:
        t.XTestFakeKeyEvent(d, k, down, 0)
        x.XSync(d, 0)
        time.sleep(.08)
