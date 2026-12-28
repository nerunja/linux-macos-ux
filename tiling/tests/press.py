"""Hold the given keys in order, then release them (XTest)."""
import ctypes as C
import sys
import time
x, t = C.CDLL("libX11.so.6"), C.CDLL("libXtst.so.6")
x.XOpenDisplay.restype = C.c_void_p
x.XStringToKeysym.restype = C.c_ulong
d = C.c_void_p(x.XOpenDisplay(None))
codes = [x.XKeysymToKeycode(d, C.c_ulong(x.XStringToKeysym(k.encode()))) for k in sys.argv[1:]]
for down, keys in ((1, codes), (0, codes[::-1])):
    for k in keys:
        t.XTestFakeKeyEvent(d, k, down, 0)
        x.XSync(d, 0)
        time.sleep(.08)
