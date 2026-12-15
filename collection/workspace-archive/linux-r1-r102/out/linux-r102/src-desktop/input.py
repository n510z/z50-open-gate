"""Deliver camera pointer events to the local X display without polling."""
import ctypes as c
import os
from pathlib import Path
import sys

x11 = c.CDLL("libX11.so.6")
xtst = c.CDLL("libXtst.so.6")
x11.XOpenDisplay.restype = c.c_void_p
display = c.c_void_p(x11.XOpenDisplay(None))
if not display:
    sys.exit("could not open the desktop display")
def watch_damage():
    # One notification per group of X11 drawing requests. The LCD reader
    # samples this counter and still checks pixels periodically on its own.
    import mmap
    import struct
    damage = c.CDLL("libXdamage.so.1")
    event_base, error_base = c.c_int(), c.c_int()
    if not damage.XDamageQueryExtension(display, c.byref(event_base), c.byref(error_base)):
        return
    major, minor = c.c_int(), c.c_int()
    if not damage.XDamageQueryVersion(display, c.byref(major), c.byref(minor)):
        return
    x11.XDefaultRootWindow.restype = c.c_ulong
    root = c.c_ulong(x11.XDefaultRootWindow(display))
    damage.XDamageCreate.restype = c.c_ulong
    handle = c.c_ulong(damage.XDamageCreate(display, root, 3))  # NonEmpty
    x11.XSync(display, 0)
    event = (c.c_long * 24)()
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    with (runtime / "damage.tmp").open("w+b") as f:
        f.truncate(4)
        with mmap.mmap(f.fileno(), 4) as counter:
            (runtime / "damage.tmp").replace(runtime / "damage")
            generation = 0
            while True:
                x11.XNextEvent(display, c.byref(event))
                if c.cast(event, c.POINTER(c.c_int))[0] == event_base.value:
                    damage.XDamageSubtract(display, handle, 0, 0)
                    x11.XSync(display, 0)
                    generation = (generation + 1) & 0xffffffff
                    struct.pack_into("<I", counter, 0, generation)


if "--damage" in sys.argv:
    watch_damage()
    sys.exit(0)

from focus import WindowLauncher
launcher = WindowLauncher(x11, display)

for line in sys.stdin:
    fields = line.split()
    if len(fields) != 3:
        continue
    op, x, y = fields
    if op == "open":
        launcher.open(x)
        continue
    if op == "ready":
        if os.environ.get("XDG_CURRENT_DESKTOP") == "XFCE":
            import time
            x11.XInternAtom.restype = c.c_ulong
            atom = c.c_ulong(x11.XInternAtom(display, b"_XSETTINGS_S0", 0))
            deadline = time.monotonic() + 90
            while not x11.XGetSelectionOwner(display, atom):
                if time.monotonic() >= deadline:
                    sys.exit("XFCE settings service did not claim its X selection")
                time.sleep(.2)
        x11.XSync(display, 0)
        (Path(os.environ["XDG_RUNTIME_DIR"]) / "input-ready").touch()
        continue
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
