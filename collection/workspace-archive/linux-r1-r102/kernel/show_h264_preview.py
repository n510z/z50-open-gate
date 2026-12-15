"""Display the camera's first verified hardware frame for eight seconds."""
import ctypes as C
import hashlib
from pathlib import Path
import subprocess

PROBE = Path("/sys/bus/platform/devices/24070000.video-codec/preview_nv12")
Y_BYTES = 3840 * 2160
# First presentation frame in stock-run07/HC06TEST.JSON.
REFERENCE = ("e9d0c82274614f306d26088d14e1b7fd25bcc2597dc2e36e168ce15a536c3ba7",
             "2a2b219f5bd048c91beaa8c91964e2411940d23ffdad22ee407fe99963dc6160")


def scale(frame, width, height):
    av = C.CDLL("libavutil.so.57")
    sw = C.CDLL("libswscale.so.6")
    av.av_get_pix_fmt.argtypes = [C.c_char_p]
    byte_p = C.POINTER(C.c_ubyte)
    ip = C.POINTER(C.c_int)
    sw.sws_getContext.argtypes = [C.c_int]*7 + [C.c_void_p]*3
    sw.sws_getContext.restype = C.c_void_p
    sw.sws_getCoefficients.argtypes = [C.c_int]
    sw.sws_getCoefficients.restype = ip
    sw.sws_setColorspaceDetails.argtypes = [C.c_void_p, ip, C.c_int, ip] + [C.c_int]*4
    sw.sws_scale.argtypes = [C.c_void_p, C.POINTER(byte_p), ip, C.c_int, C.c_int,
                             C.POINTER(byte_p), ip]
    sw.sws_freeContext.argtypes = [C.c_void_p]
    context = sw.sws_getContext(3840, 2160, av.av_get_pix_fmt(b"nv12"), width, height,
                                av.av_get_pix_fmt(b"rgb24"), 2, None, None, None)
    if not context:
        raise RuntimeError("NV12 conversion unavailable")
    try:
        # The capture's H.264 VUI specifies full-range BT.709.
        coeff = sw.sws_getCoefficients(1)
        if sw.sws_setColorspaceDetails(context, coeff, 1, coeff, 1, 0, 65536, 65536) < 0:
            raise RuntimeError("Cannot configure BT.709")
        src = (C.c_ubyte * len(frame)).from_buffer(frame)
        out = (C.c_ubyte * (width*height*3 + 64))()
        sources = (byte_p*4)(C.cast(src, byte_p), C.cast(C.byref(src, Y_BYTES), byte_p), None, None)
        targets = (byte_p*4)(C.cast(out, byte_p), None, None, None)
        if sw.sws_scale(context, sources, (C.c_int*4)(3840,3840,0,0), 0,2160,
                        targets, (C.c_int*4)(width*3,0,0,0)) != height:
            raise RuntimeError("Incomplete preview")
        return bytes(out)[:width*height*3]
    finally:
        sw.sws_freeContext(context)


def show(rgb, width, height):
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GdkPixbuf, GLib, Gtk
    previous = subprocess.run(["xdotool", "getactivewindow"], capture_output=True, text=True)
    pix = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(rgb), GdkPixbuf.Colorspace.RGB,
                                          False, 8, width, height, width*3)
    window = Gtk.Window(title="Nikon H.264")
    window.set_decorated(False)
    window.fullscreen()
    window.add(Gtk.Image.new_from_pixbuf(pix))
    window.connect("destroy", lambda *_: Gtk.main_quit())
    window.show_all()
    verified = False

    def check():
        nonlocal verified
        root = Gdk.get_default_root_window()
        x, y = (root.get_width()-width)//2, (root.get_height()-height)//2
        if x < 0 or y < 0:
            return False
        # Odd top/bottom margins can differ by one pixel between themes.
        for top in {y, y+1}:
            grab = Gdk.pixbuf_get_from_window(root, x, top, width, height)
            if grab is None or grab.get_n_channels() != 3:
                continue
            pixels, stride = grab.get_pixels(), grab.get_rowstride()
            if all(pixels[r*stride:r*stride+width*3] == rgb[r*width*3:(r+1)*width*3]
                   for r in range(height)):
                verified = True
                return False
        return True

    GLib.timeout_add(500, check)
    def close():
        window.destroy()
        return False

    GLib.timeout_add_seconds(8, close)
    Gtk.main()
    if previous.returncode == 0 and previous.stdout.strip().isdigit():
        subprocess.run(["xdotool", "windowactivate", previous.stdout.strip()], check=False)
    if not verified:
        raise RuntimeError("X11 pixel readback did not match")
    print(f"X11 verified {width}x{height} RGB")


if __name__ == "__main__":
    frame = bytearray(PROBE.read_bytes())
    if len(frame) != Y_BYTES*3//2:
        raise RuntimeError("Incomplete 4K frame")
    actual = tuple(hashlib.sha256(p).hexdigest() for p in
                   (memoryview(frame)[:Y_BYTES], memoryview(frame)[Y_BYTES:]))
    if actual != REFERENCE:
        raise RuntimeError(f"Full-plane hashes differ from frame 1: {actual}")
    print("Verified both full 4K planes", *actual, flush=True)
    show(scale(frame, 720, 405), 720, 405)
