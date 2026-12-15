"""Present H.264 MP4 video on the Z50 LCD main layer."""
import ctypes as c
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.parse import urlsplit

SOCKET = "/run/z50-control/video"
FRAME_BYTES = 384 * 256 * 2


def http_video(path):
    value = os.fspath(path)
    if not value.lower().startswith(("http://", "https://")):
        return False
    parts = urlsplit(value)
    return bool(parts.hostname)


def frames(path, *, compressed=False):
    """Yield NV16 for the LCD, or complete Annex B access units in decode order."""
    gst = c.CDLL("libgstreamer-1.0.so.0")
    app = c.CDLL("libgstapp-1.0.so.0")
    obj = c.CDLL("libgobject-2.0.so.0")
    ptr = c.c_void_p

    def bind(lib, name, result, *args):
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, result
        return fn

    bind(gst, "gst_init", None, ptr, ptr)(None, None)
    parse = bind(gst, "gst_parse_launch", ptr, c.c_char_p, ptr)
    element = bind(gst, "gst_bin_get_by_name", ptr, ptr, c.c_char_p)
    set_state = bind(gst, "gst_element_set_state", c.c_int, ptr, c.c_int)
    pull = bind(app, "gst_app_sink_try_pull_sample", ptr, ptr, c.c_uint64)
    eos = bind(app, "gst_app_sink_is_eos", c.c_int, ptr)
    buffer = bind(gst, "gst_sample_get_buffer", ptr, ptr)
    size = bind(gst, "gst_buffer_get_size", c.c_size_t, ptr)
    extract = bind(gst, "gst_buffer_extract", c.c_size_t, ptr, c.c_size_t, ptr, c.c_size_t)
    unref = bind(gst, "gst_object_unref", None, ptr)
    unsample = bind(gst, "gst_sample_unref", None, ptr)
    error = ptr()
    # Nearest-neighbour resizing keeps the scalar ARM video converter light.
    # No RGB or X11 video surface is created. Multiples of 32 avoid row padding.
    source_type = b"souphttpsrc" if http_video(path) else b"filesrc"
    chain = source_type + b" name=file ! qtdemux ! video/x-h264 ! h264parse ! "
    if compressed:
        # Dropping a compressed picture can invalidate later reference frames.
        chain += (b"video/x-h264,stream-format=byte-stream,alignment=au "
                  b"! appsink name=out sync=false max-buffers=2 drop=false")
    else:
        chain += (b"avdec_h264 max-threads=2 ! videoscale method=0 add-borders=true ! videoconvert "
                  b"! video/x-raw,format=NV16,width=384,height=256,pixel-aspect-ratio=1/1,colorimetry=bt601 "
                  b"! appsink name=out sync=true max-buffers=1 drop=true")
    pipeline = parse(chain, c.byref(error))
    if error.value or not pipeline:
        if pipeline:
            unref(pipeline)
        if error.value:
            bind(c.CDLL("libglib-2.0.so.0"), "g_error_free", None, ptr)(error)
        raise RuntimeError("Cannot create the H.264 video pipeline")
    source, sink = element(pipeline, b"file"), element(pipeline, b"out")
    bus = bind(gst, "gst_element_get_bus", ptr, ptr)(pipeline)
    pop_error = bind(gst, "gst_bus_timed_pop_filtered", ptr, ptr, c.c_uint64, c.c_uint)
    result = None if compressed else c.create_string_buffer(FRAME_BYTES)
    try:
        bind(obj, "g_object_set", None, ptr, c.c_char_p)(source, b"location", c.c_char_p(os.fsencode(path)), ptr())
        if set_state(pipeline, 4) == 0:
            raise RuntimeError("Video decoder could not start")
        while True:
            sample = pull(sink, 20_000_000_000)
            if not sample:
                msg = pop_error(bus, 0, 2)
                if msg:
                    bind(gst, "gst_message_unref", None, ptr)(msg)
                    raise RuntimeError("GStreamer could not read the H.264 video")
                if eos(sink):
                    break
                raise RuntimeError("Timed out waiting for a decoded frame")
            try:
                raw = buffer(sample)
                length = size(raw)
                if compressed:
                    if not 0 < length <= 64 << 20:
                        raise RuntimeError("Access unit exceeds the codec input bank")
                    result = c.create_string_buffer(length)
                elif length != FRAME_BYTES:
                    raise RuntimeError("Unexpected NV16 frame layout")
                if extract(raw, 0, result, length) != length:
                    raise RuntimeError("Incomplete video sample")
                yield memoryview(result).cast("B")
            finally:
                unsample(sample)
    finally:
        set_state(pipeline, 1)
        for ref in (bus, source, sink, pipeline):
            if ref:
                unref(ref)


def stream(path):
    count = 0
    start = time.monotonic()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(5)
        for frame in frames(path):
            if count == 0:
                conn.connect(SOCKET)
            conn.sendall(frame)
            if conn.recv(1) != b"\x01":
                raise RuntimeError("LCD output is unavailable")
            count += 1
    if not count:
        raise RuntimeError("No video frames")
    print(f"LCD output accepted {count} frames in {time.monotonic()-start:.2f} s", flush=True)


def player(path):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import GLib, Gtk
    if not path:
        chooser = Gtk.FileChooserDialog(title="Open H.264 video", action=Gtk.FileChooserAction.OPEN)
        chooser.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Open", Gtk.ResponseType.OK)
        chooser.set_current_folder("/media/Card")
        path = chooser.get_filename() if chooser.run() == Gtk.ResponseType.OK else None
        chooser.destroy()
        if not path:
            return
    win = Gtk.Window(title="LCD video")
    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    win.add(layout)
    status = Gtk.Label(label="Opening video…")
    layout.pack_start(status, False, False, 10)
    close = Gtk.Button(label="Close")
    close.set_size_request(-1, 54)
    close.connect("clicked", lambda *_: win.destroy())
    layout.pack_end(close, False, False, 0)
    proc = None
    def stop():
        nonlocal proc
        if proc and proc.poll() is None:
            proc.terminate()
            proc.wait()
        proc = None
    def active(*_):
        nonlocal proc
        if win.is_active() and proc is None:
            proc = subprocess.Popen([sys.executable, __file__, "--stream", path], stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)
            status.set_text(urlsplit(path).hostname if http_video(path) else Path(path).name)
        elif not win.is_active() and proc is not None:
            win.destroy()
    def poll():
        if proc is not None and proc.poll() is not None:
            text = proc.stdout.read().strip().splitlines()
            status.set_text(text[-1][:110] if text else "Playback finished")
            return False
        return True
    win.connect("notify::is-active", active)
    win.connect("destroy", lambda *_: Gtk.main_quit())
    win.fullscreen()
    win.show_all()
    GLib.timeout_add(250, poll)
    try:
        Gtk.main()
    finally:
        stop()


if __name__ == "__main__":
    if sys.argv[1:2] in (["--stream"], ["--annex-b"]):
        try:
            value = sys.argv[2]
            source = value if http_video(value) else Path(value).resolve(strict=True)
            if sys.argv[1] == "--annex-b":
                for unit in frames(source, compressed=True):
                    sys.stdout.buffer.write(unit)
            else:
                stream(source)
        except Exception as exc:
            sys.exit(str(exc))
    else:
        player(sys.argv[1] if len(sys.argv) > 1 else None)
