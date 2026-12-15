"""Z50 GTK browser. All navigation and script execution happen in WebKit."""
import json
import socket
import subprocess
import threading
from urllib.parse import urlsplit

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

HOME = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width">
<style>body{font:20px sans-serif;margin:30px;color:#203045}button,a{font:inherit;padding:8px}button{margin-right:12px}</style>
<title>Z50 Browser</title><h2>Z50 Browser</h2><p>Enter a web address above.</p>
<button id=test>Test JavaScript</button><output id=result>Ready</output>
<script>let clicks=0;document.getElementById('test').addEventListener('click',()=>{document.getElementById('result').textContent='JavaScript OK · '+(++clicks)})</script>
<p><a href="https://m.youtube.com/">YouTube</a> <a href="https://example.org/">Open example.org</a></p></html>"""


def button(box, label, action):
    widget = Gtk.Button(label=label)
    widget.set_size_request(54, 48)
    widget.connect("clicked", lambda *_: action())
    box.pack_start(widget, False, False, 0)
    return widget


class Browser(Gtk.Window):
    def __init__(self, deferred=False):
        super().__init__(title="Browser")
        self.set_default_size(700, 360)
        self.view = None
        self.pending_uri = None
        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.container = container
        self.add(container)
        bar = Gtk.Box(spacing=4)
        container.pack_start(bar, False, False, 0)
        self.back = button(bar, "‹", lambda: self.view.go_back())
        self.forward = button(bar, "›", lambda: self.view.go_forward())
        self.address = Gtk.Entry()
        self.address.set_width_chars(16)
        self.address.set_placeholder_text("https://")
        self.address.connect("activate", self.navigate)
        bar.pack_start(self.address, True, True, 0)
        button(bar, "Go", lambda: self.navigate(self.address))
        self.reload = button(bar, "↻", lambda: self.view.reload())
        button(bar, "Keys", lambda: subprocess.Popen(["/usr/bin/matchbox-keyboard"]))
        self.status = Gtk.Label(xalign=0)
        self.status.set_ellipsize(3)
        container.pack_end(self.status, False, False, 0)
        self.status.set_text("Starting browser engine…")
        self.connect("destroy", Gtk.main_quit)
        for control in (self.back, self.forward, self.reload):
            control.set_sensitive(False)
        if deferred:
            self.connect("map", lambda *_: GLib.idle_add(self.start_engine))
        else:
            self.start_engine()

    def start_engine(self):
        if self.view is not None:
            return False
        gi.require_version("WebKit2", "4.1")
        from gi.repository import WebKit2
        context = WebKit2.WebContext.get_default()
        context.set_sandbox_enabled(True)
        self.view = WebKit2.WebView.new_with_context(context)
        settings = self.view.get_settings()
        settings.set_enable_javascript(True)
        settings.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)
        self.container.pack_start(self.view, True, True, 0)
        self.view.connect("notify::uri", self.uri_changed)
        self.view.connect("load-failed", self.failed)
        self.view.connect("load-failed-with-tls-errors", self.tls_failed)
        self.view.connect("web-process-terminated", lambda _, why: self.status.set_text("Page process stopped. Reload to retry."))
        self.view.connect("load-changed", self.loaded)
        self.view.show()
        for control in (self.back, self.forward, self.reload):
            control.set_sensitive(True)
        if self.pending_uri is None:
            self.view.load_html(HOME, "about:blank")
        else:
            self.view.load_uri(self.pending_uri)
            self.pending_uri = None
        return False

    def navigate(self, entry):
        value = entry.get_text().strip()
        if not value:
            return
        if "://" not in value:
            value = "https://" + value
        try:
            parts = urlsplit(value)
            if parts.scheme not in ("https", "http") or not parts.hostname:
                raise ValueError()
        except ValueError:
            self.status.set_text("Enter an HTTP or HTTPS address.")
            return
        self.status.set_text("Loading…")
        if self.view is None:
            self.pending_uri = value
        else:
            self.view.load_uri(value)

    def uri_changed(self, *_):
        uri = self.view.get_uri() or ""
        self.address.set_text("" if uri == "about:blank" else uri)

    def loaded(self, view, stage):
        from gi.repository import WebKit2
        if stage == WebKit2.LoadEvent.STARTED:
            self.load_error = False
            self.status.set_text("Loading…")
        elif stage == WebKit2.LoadEvent.FINISHED and not self.load_error:
            self.status.set_text(view.get_title() or "Ready")

    def failed(self, view, stage, uri, error):
        self.load_error = True
        self.status.set_text(error.message)
        return False

    def tls_failed(self, *_):
        self.load_error = True
        self.status.set_text("Certificate verification failed. Check the camera clock and network.")
        return True


def wifi():
    window = Gtk.Window(title="Wi-Fi")
    window.set_default_size(590, 295)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
    box.set_border_width(8)
    window.add(box)
    networks = Gtk.ComboBoxText.new_with_entry()
    networks.set_size_request(-1, 48)
    networks.get_child().set_placeholder_text("Network name (SSID)")
    box.pack_start(networks, False, False, 0)
    password = Gtk.Entry()
    password.set_size_request(-1, 48)
    password.set_placeholder_text("WPA2 password")
    password.set_visibility(False)
    box.pack_start(password, False, False, 0)
    status = Gtk.Label(xalign=0)
    status.set_line_wrap(True)
    bar = Gtk.Box(spacing=5)
    box.pack_start(bar, False, False, 0)
    box.pack_start(status, True, True, 0)

    def request(action):
        args = {"action": action}
        if action == "join":
            args.update(ssid=networks.get_child().get_text(), password=password.get_text())
            if networks.get_active() >= 0 and networks.get_model()[networks.get_active()][0] == args["ssid"]:
                args["networkid"] = networks.get_active_id()
            password.set_text("")
        bar.set_sensitive(False)
        status.set_text("Scanning…" if action == "scan" else "Connecting…")

        def done(reply):
            bar.set_sensitive(True)
            if "networks" in reply:
                current = networks.get_child().get_text()
                networks.remove_all()
                for key, ssid in zip(reply.get("ids") or [], reply["networks"]):
                    networks.append(key, ssid)
                if current:
                    networks.get_child().set_text(current)
                elif reply["networks"]:
                    networks.set_active(0)
            status.set_text(reply.get("message", ""))
            return False

        def worker():
            try:
                with socket.socket(socket.AF_UNIX) as conn:
                    conn.settimeout(100)
                    conn.connect("/run/z50-control/socket")
                    conn.sendall(json.dumps(args).encode() + b"\n")
                    reply = json.loads(conn.makefile("rb").readline(32768))
            except (OSError, ValueError) as exc:
                reply = {"message": str(exc)}
            GLib.idle_add(done, reply)

        threading.Thread(target=worker, daemon=True).start()

    button(bar, "Scan", lambda: request("scan"))
    button(bar, "Connect", lambda: request("join"))
    button(bar, "Keys", lambda: subprocess.Popen(["/usr/bin/matchbox-keyboard"]))
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    request("scan")
    return window


if __name__ == "__main__":
    import sys
    if "--wifi" in sys.argv:
        window = wifi()
    else:
        window = Browser(deferred=True)
        window.show_all()
        window.maximize()
    Gtk.main()
