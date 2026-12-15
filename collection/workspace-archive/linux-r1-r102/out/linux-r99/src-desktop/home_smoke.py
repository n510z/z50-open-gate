"""Exercise the production home screen through the camera input FIFO."""
import os
import re
from pathlib import Path
import subprocess
import time

import gi
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf

runtime = Path(os.environ["XDG_RUNTIME_DIR"])

def click(x, y):
    with (runtime / "pointer").open("w") as stream:
        stream.write(f"click {x} {y}\n")

def window(title):
    result = subprocess.run(["xdotool", "search", "--onlyvisible", "--name", title], capture_output=True, text=True)
    return result.stdout.splitlines()

def wait_for(check, label):
    for i in range(160):
        if check():
            print("HOME", label, flush=True)
            return
        if i in (20, 100):
            tree = subprocess.run(["xwininfo","-root","-tree"], capture_output=True, text=True)
            print(label, tree.stdout[-3200:], flush=True)
            print("locks:", sorted(f.name for f in runtime.glob("*.lock")),
                  "pointer:", subprocess.getoutput("xdotool getmouselocation"), flush=True)
        time.sleep(.5)
    raise RuntimeError(label)

wait_for(lambda: (runtime / "wm-ready").exists(), "window manager ready")
root = Gdk.get_default_root_window()
photo = GdkPixbuf.Pixbuf.new_from_file("/opt/z50/wallpaper.jpg")
assert (photo.get_width(), photo.get_height()) == (720, 480)

def wallpaper_matches():
    actual = Gdk.pixbuf_get_from_window(root, 0, 0, 720, 480)
    def rgb(pix, x, y):
        offset = y * pix.get_rowstride() + x * pix.get_n_channels()
        return pix.get_pixels()[offset:offset+3]
    return all(max(abs(a-b) for a, b in zip(rgb(actual,x,y),rgb(photo,x,y))) < 8
               for x,y in [(10,10),(173,112),(350,64),(600,290),(705,315)])

wait_for(lambda: (runtime / "input-ready").exists(), "input acknowledged through X11")
wait_for(lambda: (runtime / "damage").stat().st_size == 4 if (runtime / "damage").exists() else False, "XDamage observer ready")
wait_for(wallpaper_matches, "wallpaper matches source across screen")
assert not window("^Browser$")
before_damage = (runtime / "damage").read_bytes()
# Cold launch receives a burst before its first window can possibly appear.
for _ in range(5):
    click(590, 365)
wait_for(lambda: window("^Settings$"), "Settings opened from its tile")
wait_for(lambda: (runtime / "damage").read_bytes() != before_damage, "window painted after XDamage")
time.sleep(1)
assert len(window("^Settings$")) == 1, "repeated taps created duplicate Settings windows"
client = window("^Settings$")[0]
tree = subprocess.check_output(["xwininfo", "-id", client, "-tree"], text=True)
frame = re.search(r"Parent window id: (0x[0-9a-fA-F]+)", tree).group(1)
geometry = subprocess.check_output(["xwininfo", "-id", frame], text=True)
left = int(re.search(r"Absolute upper-left X:\s*(-?\d+)", geometry).group(1))
top = int(re.search(r"Absolute upper-left Y:\s*(-?\d+)", geometry).group(1))
width = int(re.search(r"Width:\s*(\d+)", geometry).group(1))
click(left + width - 17, top + 20)
wait_for(lambda: not window("^Settings$"), "Settings closed")
click(350, 365)
wait_for(lambda: subprocess.run(["xdotool", "search", "--onlyvisible", "--class", "^Thunar$"], capture_output=True).returncode == 0, "Files opened from its tile")
assert any(" /home/desktop ext4 " in line for line in Path("/proc/mounts").read_text().splitlines())
path = Path.home() / ".z50-home-smoke"
path.write_text("saved")
assert path.read_text() == "saved"
path.unlink()
print("Z50-HOME-SMOKE-PASS", flush=True)
