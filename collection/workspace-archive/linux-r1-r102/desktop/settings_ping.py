"""Time an existing GTK window's event loop using the X11 _NET_WM_PING protocol."""
import ctypes as c
import json
import os
import select
import sys
import time

from focus import Event


def measure(window):
    x = c.CDLL("libX11.so.6")
    x.XOpenDisplay.restype = c.c_void_p
    display = c.c_void_p(x.XOpenDisplay(None))
    if not display:
        raise RuntimeError("X display unavailable")
    x.XDefaultRootWindow.restype = x.XInternAtom.restype = c.c_ulong
    root = c.c_ulong(x.XDefaultRootWindow(display))
    protocols = x.XInternAtom(display, b"WM_PROTOCOLS", 0)
    ping = x.XInternAtom(display, b"_NET_WM_PING", 0)
    x.XSelectInput(display, root, c.c_long(1 << 19))
    fd = x.XConnectionNumber(display)
    token = os.getpid() << 12
    times = []
    for i in range(17):
        token += 1
        event = Event()
        msg = event.client
        msg.type, msg.display, msg.window = 33, display.value, window
        msg.message, msg.format = protocols, 32
        msg.data[0], msg.data[1], msg.data[2] = ping, token, window
        start = time.monotonic_ns()
        x.XSendEvent(display, c.c_ulong(window), 0, c.c_long(0), c.byref(event))
        x.XFlush(display)
        while True:
            remaining = 2 - (time.monotonic_ns() - start) / 1e9
            if remaining <= 0 or (not x.XPending(display) and not select.select([fd], [], [], remaining)[0]):
                raise RuntimeError("Settings did not answer the X11 ping")
            x.XNextEvent(display, c.byref(event))
            if (msg.type == 33 and msg.window == root.value and msg.message == protocols
                    and tuple(msg.data[:3]) == (ping, token, window)):
                break
        if i:
            times.append((time.monotonic_ns() - start) // 1000)
        time.sleep(.06)
    x.XCloseDisplay(display)
    return times


if __name__ == "__main__":
    print(json.dumps(measure(int(sys.argv[1]))))
