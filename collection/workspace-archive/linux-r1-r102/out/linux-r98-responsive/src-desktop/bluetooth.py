"""Bluetooth input settings for the camera's local X desktop."""
import json
import re
import socket
import threading

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk

BLUEZ = "org.bluez"
ADAPTER = BLUEZ + ".Adapter1"
DEVICE = BLUEZ + ".Device1"
AGENT = "/camera/input_agent"
MANAGER = BLUEZ + ".AgentManager1"
OBJECTS = "org.freedesktop.DBus.ObjectManager"
PROPERTIES = "org.freedesktop.DBus.Properties"
METHODS = {
    "Release": ("", ""), "Cancel": ("", ""),
    "RequestPinCode": ("o", "s"), "DisplayPinCode": ("os", ""),
    "RequestPasskey": ("o", "u"), "DisplayPasskey": ("ouq", ""),
    "RequestConfirmation": ("ou", ""), "RequestAuthorization": ("o", ""),
    "AuthorizeService": ("os", ""),
}


def device_name(properties):
    for key in ("Alias", "Name"):
        value = properties.get(key, "").strip()
        if value and not re.fullmatch(r"(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}", value, re.I):
            return value
    kind = {"input-gaming": "Gamepad", "input-keyboard": "Keyboard",
            "input-mouse": "Mouse"}.get(properties.get("Icon"), "Unnamed device")
    suffix = properties.get("Address", "")[-5:]
    return f"{kind} ({suffix})" if suffix else kind


def agent_interface():
    methods = []
    for name, (inputs, outputs) in METHODS.items():
        args = "".join(f'<arg type="{t}" direction="{d}"/>' for d, types in
                       [("in", inputs), ("out", outputs)] for t in types)
        methods.append(f'<method name="{name}">{args}</method>')
    xml = '<node><interface name="org.bluez.Agent1">' + "".join(methods) + '</interface></node>'
    return Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]


class Settings(Gtk.Window):
    def __init__(self):
        super().__init__(title="Bluetooth input")
        self.set_default_size(645, 350)
        self.bus = self.adapter = self.requested = self.dialog = None
        self.discovery = self.refreshing = self.closed = False
        self.devices = {}
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(8)
        self.add(box)
        self.rows = Gtk.ListStore(str, str, str)
        table = Gtk.TreeView(model=self.rows)
        for idx, title in enumerate(("Device", "State")):
            cell = Gtk.CellRendererText()
            cell.set_property("height", 46)
            table.append_column(Gtk.TreeViewColumn(title, cell, text=idx + 1))
        self.selection = table.get_selection()
        scroll = Gtk.ScrolledWindow()
        scroll.add(table)
        box.pack_start(scroll, True, True, 0)
        actions = Gtk.Box(spacing=4)
        self.status = Gtk.Label(xalign=0)
        self.status.set_line_wrap(True)
        self.scan = Gtk.Button(label="Scan")
        self.scan.set_size_request(90, 48)
        self.scan.connect("clicked", lambda *_: self.start())
        actions.pack_start(self.scan, False, False, 0)
        for name, action in [("Pair / Connect", self.pair), ("Disconnect", self.disconnect)]:
            button = Gtk.Button(label=name)
            button.set_size_request(130, 48)
            button.connect("clicked", lambda _, fn=action: fn())
            actions.pack_start(button, False, False, 0)
        box.pack_start(actions, False, False, 0)
        box.pack_start(self.status, False, False, 0)
        self.connect("destroy", self.close)
        self.show_all()
        self.start()

    def message(self, text):
        if not self.closed:
            self.status.set_text(text)
        return False

    def call(self, path, iface, method, args=None, done=None, failed=None, timeout=30000):
        def finish(bus, result):
            try:
                values = bus.call_finish(result).unpack()
            except GLib.Error as err:
                (failed or self.message)(err.message)
                return
            if done and not self.closed:
                done(*values)
        self.bus.call(BLUEZ, path, iface, method, args, None, Gio.DBusCallFlags.NONE, timeout, None, finish)

    def start(self):
        if self.bus:
            self.refresh(scan=True)
            return
        self.scan.set_sensitive(False)
        self.message("Starting the Bluetooth controller…")

        def worker():
            try:
                with socket.socket(socket.AF_UNIX) as conn:
                    conn.settimeout(100)
                    conn.connect("/run/z50-control/socket")
                    conn.sendall(b'{"action":"bluetooth"}\n')
                    reply = json.loads(conn.makefile("rb").readline(4096))
                    if reply.get("error"):
                        raise RuntimeError(reply["error"])
                bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
                GLib.idle_add(self.ready, bus)
            except (OSError, ValueError, RuntimeError, GLib.Error) as err:
                GLib.idle_add(self.retry, str(err))
        threading.Thread(target=worker, daemon=True).start()

    def retry(self, text):
        self.scan.set_sensitive(True)
        return self.message(text)

    def ready(self, bus):
        if self.closed:
            return False
        self.bus = bus
        # Only the bluetoothd owner can request a passkey or approve a device.
        self.owner = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                                   "org.freedesktop.DBus", "GetNameOwner", GLib.Variant("(s)", (BLUEZ,)),
                                   None, Gio.DBusCallFlags.NONE, 5000, None).unpack()[0]
        self.agent_id = bus.register_object(AGENT, agent_interface(), self.agent, None, None)
        def registered():
            self.scan.set_sensitive(True)
            self.refresh(scan=True)
            GLib.timeout_add_seconds(3, self.refresh)
        self.call("/org/bluez", MANAGER, "RegisterAgent", GLib.Variant("(os)", (AGENT, "KeyboardDisplay")),
                  done=registered, failed=self.retry)
        return False

    def selected(self):
        model, row = self.selection.get_selected()
        return model[row][0] if row is not None else None

    def refresh(self, scan=False):
        if self.closed:
            return False
        if self.refreshing:
            return True
        self.refreshing = True

        def loaded(objects):
            self.refreshing = False
            self.adapter = next((p for p, types in objects.items() if ADAPTER in types), None)
            self.devices = {p: types[DEVICE] for p, types in objects.items() if DEVICE in types}
            chosen = self.selected()
            values = [(p, device_name(v),
                       "Connected" if v.get("Connected") else "Paired" if v.get("Paired") else "Available")
                      for p, v in sorted(self.devices.items(), key=lambda item: (device_name(item[1]).casefold(), item[0]))]
            if values != [tuple(row) for row in self.rows]:
                self.rows.clear()
                for v in values:
                    row = self.rows.append(v)
                    if v[0] == chosen:
                        self.selection.select_iter(row)
            if scan:
                if not self.adapter:
                    self.message("Controller unavailable. Tap Scan to retry.")
                elif self.discovery:
                    self.message("Scanning. Put the device in pairing mode.")
                else:
                    self.call(self.adapter, PROPERTIES, "Set", GLib.Variant("(ssv)", (
                        ADAPTER, "Powered", GLib.Variant("b", True))), done=self.discover)

        def failed(err):
            self.refreshing = False
            self.message(err)
        self.call("/", OBJECTS, "GetManagedObjects", done=loaded, failed=failed)
        return True

    def discover(self):
        def started():
            self.discovery = True
            self.message("Scanning. Select a mouse, keyboard or gamepad, then Pair / Connect.")
        self.call(self.adapter, ADAPTER, "StartDiscovery", done=started)

    def end_pair(self, text):
        self.requested = None
        self.message(text)
        self.refresh()

    def pair(self):
        path = self.selected()
        if self.requested:
            return
        if path not in self.devices:
            self.message("Select a device first.")
            return
        self.requested = path
        self.message("Connecting to " + device_name(self.devices[path]))

        def connect():
            self.call(path, DEVICE, "Connect", done=lambda: self.end_pair("Connected"),
                      failed=self.end_pair, timeout=60000)

        def paired():
            self.call(path, PROPERTIES, "Set", GLib.Variant("(ssv)", (
                DEVICE, "Trusted", GLib.Variant("b", True))), done=connect, failed=self.end_pair)
        if self.devices[path].get("Connected") and self.devices[path].get("Paired"):
            self.end_pair("Already connected")
        elif self.devices[path].get("Paired"):
            paired()
        else:
            self.call(path, DEVICE, "Pair", done=paired, failed=self.end_pair, timeout=120000)

    def disconnect(self):
        path = self.selected()
        if path and not self.requested:
            self.call(path, DEVICE, "Disconnect", done=lambda: self.end_pair("Disconnected"))

    def agent(self, bus, sender, path, interface, method, params, invocation):
        args = params.unpack()
        if sender != self.owner:
            invocation.return_dbus_error("org.bluez.Error.Rejected", "Unknown sender")
            return
        if method in ("Release", "Cancel"):
            if self.dialog:
                self.dialog.response(Gtk.ResponseType.CANCEL)
            invocation.return_value(None)
            return
        if not args or args[0] != self.requested:
            invocation.return_dbus_error("org.bluez.Error.Rejected", "Select the device first")
            return
        if method in ("DisplayPinCode", "DisplayPasskey"):
            code = f"{args[1]:06d}" if method == "DisplayPasskey" else args[1]
            self.message(f"Type {code} on the Bluetooth keyboard and press Enter.")
            invocation.return_value(None)
            return
        if method == "AuthorizeService":
            invocation.return_value(None)
            return
        prompt = {"RequestPinCode":"Enter the device PIN", "RequestPasskey":"Enter the six-digit passkey",
                  "RequestAuthorization":"Pair this device?", "RequestConfirmation":"Confirm matching code"}
        text = prompt[method] + (f"  {args[1]:06d}" if method == "RequestConfirmation" else "")
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, text=text,
                                   buttons=Gtk.ButtonsType.OK_CANCEL)
        entry = Gtk.Entry()
        if method in ("RequestPinCode", "RequestPasskey"):
            dialog.get_content_area().add(entry)
            entry.show()
        self.dialog = dialog
        accepted = dialog.run() == Gtk.ResponseType.OK
        value = entry.get_text()
        dialog.destroy()
        self.dialog = None
        reply = None
        if method == "RequestPasskey":
            accepted = accepted and value.isascii() and value.isdigit() and len(value) <= 6
            if accepted:
                reply = GLib.Variant("(u)", (int(value),))
        if method == "RequestPinCode":
            accepted = accepted and 1 <= len(value) <= 16
            if accepted:
                reply = GLib.Variant("(s)", (value,))
        if accepted:
            invocation.return_value(reply)
        else:
            invocation.return_dbus_error("org.bluez.Error.Rejected", "Canceled")

    def close(self, *_):
        self.closed = True
        if self.discovery and self.adapter:
            self.call(self.adapter, ADAPTER, "StopDiscovery")
        Gtk.main_quit()


if __name__ == "__main__":
    window = Settings()
    Gtk.main()
