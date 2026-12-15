"""QEMU test receiver in the unprivileged, production X session."""
import os
from pathlib import Path
from bluetooth import Settings, Gtk, GLib, device_name
from gi.repository import Gdk

sample = {"Address":"11:22:33:44:55:66", "Alias":"11-22-33-44-55-66", "Name":"8BitDo"}
assert device_name(sample) == "8BitDo"
assert device_name(dict(sample, Alias="Desk pad")) == "Desk pad"
assert device_name(dict(sample, Name="", Icon="input-mouse")) == "Mouse (55:66)"
settings = Settings()
seen = set()
target = Gtk.Window(title="HID input test")
target.set_default_size(720, 480)
target.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                  Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.KEY_PRESS_MASK)

def record(_, event):
    before = seen.copy()
    if event.type == Gdk.EventType.KEY_PRESS and Gdk.keyval_name(event.keyval) == "A":
        seen.add("Shift+A")
    elif event.type == Gdk.EventType.SCROLL and event.direction == Gdk.ScrollDirection.UP:
        seen.add("wheel")
    elif event.type in (Gdk.EventType.BUTTON_PRESS, Gdk.EventType.BUTTON_RELEASE):
        if event.button == 3:
            seen.add("right-down" if event.type == Gdk.EventType.BUTTON_PRESS else "right-up")
            target.right_x = event.x_root
        if event.button == 1 and event.x_root > getattr(target, "right_x", 1000):
            seen.add("gamepad-move-click")
    if before != seen:
        print("HID input", sorted(seen - before), flush=True)
    return False

for signal in ("key-press-event", "scroll-event", "button-press-event", "button-release-event"):
    target.connect(signal, record)
ready = Path(os.environ["XDG_RUNTIME_DIR"]) / "test-window"
previous = None
def check():
    global previous
    if not ready.exists():
        current = settings.status.get_text()
        if current != previous:
            print("HID settings:", current, flush=True)
            previous = current
        if "Controller unavailable" not in settings.status.get_text():
            return True
        print("Z50-HID-BLUEZ-AGENT-PASS", flush=True)
        settings.hide()
        target.fullscreen()
        target.show_all()
        target.present()
        ready.touch()
    if len(seen) == 5:
        print("Z50-HID-SMOKE-PASS", sorted(seen), flush=True)
        return False
    return True

def timeout():
    print("Z50-WEB-FAIL", settings.status.get_text(), sorted(seen), flush=True)
    return False

GLib.timeout_add(500, check)
GLib.timeout_add_seconds(150, timeout)
Gtk.main()
