"""Deliver camera pointer events to the local X display without polling."""
import ctypes as c
import sys

x11 = c.CDLL("libX11.so.6")
xtst = c.CDLL("libXtst.so.6")
x11.XOpenDisplay.restype = c.c_void_p
display = c.c_void_p(x11.XOpenDisplay(None))
if not display:
    sys.exit("could not open the desktop display")
for line in sys.stdin:
    fields = line.split()
    if len(fields) != 3:
        continue
    op, x, y = fields
    if op in ("click", "move", "tab"):
        xtst.XTestFakeMotionEvent(display, -1, int(x), int(y), 0)
    if op == "click":
        # Give the window manager time to route enter/press and acquire its
        # pointer grab before the release, especially during a cold launch.
        xtst.XTestFakeButtonEvent(display, 1, 1, 12)
        xtst.XTestFakeButtonEvent(display, 1, 0, 65)
    elif op == "tab":
        code = x11.XKeysymToKeycode(display, 0xff09)
        xtst.XTestFakeKeyEvent(display, code, 1, 0)
        xtst.XTestFakeKeyEvent(display, code, 0, 0)
    elif op == "key":
        xtst.XTestFakeKeyEvent(display, int(x), int(y), 0)
    elif op == "button":
        xtst.XTestFakeButtonEvent(display, int(x), int(y), 0)
    elif op == "scroll":
        for _ in range(abs(int(y))):
            xtst.XTestFakeButtonEvent(display, int(x), 1, 0)
            xtst.XTestFakeButtonEvent(display, int(x), 0, 0)
    x11.XFlush(display)
