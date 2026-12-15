"""Open a red/blue H.264 clip through the desktop MIME association and inspect X pixels."""
import subprocess
import time
from pathlib import Path
import gi
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio

clip = Path("/media/Card/DCIM/TEST.MP4")
assert clip.stat().st_size > 512
app = Gio.AppInfo.get_default_for_type("video/mp4", False)
assert app and app.get_id() == "z50-vlc.desktop", app
assert app.launch([Gio.File.new_for_path(str(clip))], None)
root = Gdk.get_default_root_window()
colors = set()
for _ in range(900):
    active = subprocess.run(["xdotool", "getactivewindow", "getwindowname"], capture_output=True, text=True).stdout
    if "VLC" in active:
        # Sample a grid and require a solid patch, rather than a colored icon.
        pix = Gdk.pixbuf_get_from_window(root, 0, 0, 720, 480)
        data = pix.get_pixels()
        for y in range(40, 400, 24):
            for x in range(20, 660, 32):
                patch = []
                for dx, dy in [(0,0),(20,0),(0,16),(20,16)]:
                    i=(y+dy)*pix.get_rowstride()+(x+dx)*pix.get_n_channels()
                    patch.append(data[i:i+3])
                for channel in (0,2):
                    if all(p[channel] > 220 and p[1] < 32 and p[2-channel] < 32 for p in patch):
                        if channel not in colors:
                            print("VLC H264 displayed", ("red" if channel == 0 else "blue"), flush=True)
                        colors.add(channel)
        if colors == {0, 2}:
            print("Z50-VLC-PASS", flush=True)
            break
    time.sleep(.12)
else:
    raise RuntimeError(f"VLC colors observed {colors}, window {active!r}")
