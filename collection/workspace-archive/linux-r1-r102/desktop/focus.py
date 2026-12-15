"""Activate a managed X11 window on the input reader's existing connection."""
import ctypes as c
import subprocess


class ClientMessage(c.Structure):
    _fields_ = [("type", c.c_int), ("serial", c.c_ulong), ("send", c.c_int),
                ("display", c.c_void_p), ("window", c.c_ulong), ("message", c.c_ulong),
                ("format", c.c_int), ("data", c.c_long * 5)]


class Event(c.Union):
    _fields_ = [("client", ClientMessage), ("padding", c.c_long * 24)]


class WindowLauncher:
    def __init__(self, x11, display):
        self.x = x11
        self.display = display
        x11.XDefaultRootWindow.restype = c.c_ulong
        self.root = c.c_ulong(x11.XDefaultRootWindow(display))
        x11.XInternAtom.restype = c.c_ulong
        self.atoms = {name: c.c_ulong(x11.XInternAtom(display, name.encode(), 0))
                      for name in ("_NET_CLIENT_LIST_STACKING", "_NET_CLIENT_LIST",
                                   "_NET_ACTIVE_WINDOW", "WM_CLASS", "WM_NAME")}
        # A window can disappear between the list and the property request.
        callback = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p)
        self.error_handler = callback(lambda *_: 0)
        x11.XSetErrorHandler(self.error_handler)
        self.starting = {}

    def prop(self, window, name):
        actual, count, remaining = c.c_ulong(), c.c_ulong(), c.c_ulong()
        fmt, ptr = c.c_int(), c.c_void_p()
        rc = self.x.XGetWindowProperty(self.display, window, self.atoms[name],
                                       c.c_long(0), c.c_long(1024), 0, c.c_ulong(0),
                                       c.byref(actual), c.byref(fmt), c.byref(count),
                                       c.byref(remaining), c.byref(ptr))
        try:
            if rc or not ptr.value or not count.value:
                return ()
            if fmt.value == 32:
                return tuple(c.cast(ptr, c.POINTER(c.c_ulong))[:count.value])
            if fmt.value == 8:
                return c.string_at(ptr, count.value).lower().split(b"\0")
            return ()
        finally:
            if ptr.value:
                self.x.XFree(ptr)

    def open(self, app):
        if app not in ("web", "settings"):
            return
        clients = (self.prop(self.root, "_NET_CLIENT_LIST_STACKING")
                   or self.prop(self.root, "_NET_CLIENT_LIST"))
        for wid in reversed(clients):
            window = c.c_ulong(wid)
            if app == "settings":
                matches = b"xfce4-settings-manager" in self.prop(window, "WM_CLASS")
            else:
                matches = (b"browser.py" in self.prop(window, "WM_CLASS")
                           and b"browser" in self.prop(window, "WM_NAME"))
            if matches:
                event = Event()
                msg = event.client
                msg.type, msg.display, msg.window = 33, self.display.value, wid
                msg.message, msg.format, msg.data[0] = self.atoms["_NET_ACTIVE_WINDOW"].value, 32, 2
                self.x.XSendEvent(self.display, self.root, 0, c.c_long(0x180000), c.byref(event))
                self.x.XFlush(self.display)
                return
        proc = self.starting.get(app)
        if proc is None or proc.poll() is not None:
            self.starting[app] = subprocess.Popen(["sh", "/opt/z50/launch.sh", "--cold", app])
