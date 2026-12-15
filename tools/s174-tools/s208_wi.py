"""One physical Z50 WI recording with checked, session-local RAM settings."""

import hashlib
import json
import struct
import sys
import time

from s190_uhd import BASE, WI, checked
from s206_camera import ROOT, handles, require

IMAGE = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
sys.path.insert(0, str(ROOT / "mv10/apps/live"))
import c2
import livecore as lc
from s181_storage import storage


def pack(*values):
    return struct.pack(f"<{len(values)}I", *values)


def wi(a, size):
    require(BASE <= a <= BASE + len(IMAGE) - size, "WI bounds")
    return IMAGE[a - BASE : a - BASE + size]


class Journal:
    def __init__(self, c, save):
        self.c = c
        self.save = save
        self.rows = []
        self.dirty = []

    def add(self, a, old, new, code=False):
        dest = lc.alias(a)
        require(len(old) == len(new) and len(old) > 0 and dest % 4 == len(old) % 4 == 0, "Write size")
        require(lc.WRITE_LO <= dest and dest + len(old) <= lc.WRITE_HI, "Outside USBW RAM")
        if dest != a:
            require(old == wi(a, len(old)), "Wrong original instruction or data")
        else:
            require(0xD038C000 <= a and a + len(old) <= 0xD038EB00, "Not in reserved scratch")
        for _, ptr, original, _, _ in self.rows:
            require(dest + len(old) <= ptr or ptr + len(original) <= dest, "RAM ranges overlap")
        self.rows.append((a, dest, old, new, code))

    def matches(self, a, dest, data):
        return self.c.read(dest, len(data)) == data and (a == dest or self.c.read(a, len(data)) == data)

    def apply(self):
        require(not self.dirty and self.rows, "Bad journal")
        require(all(self.matches(a, b, old) for a, b, old, _, _ in self.rows), "RAM differs from WI")
        self.save(
            "undo-ram",
            [
                {"address": hex(a), "alias": hex(b), "old": old.hex(), "new": new.hex()}
                for a, b, old, new, _ in self.rows
            ],
        )
        for row in self.rows:
            a, b, old, new, code = row
            require(self.matches(a, b, old), "Changed before staging")
            self.dirty.append(row)
            self.c.write(b, new)
            require(self.matches(a, b, new), f"Readback {a:#x}")
            if code:
                c2.evict(self.c, a & ~63)

    def restore(self):
        for row in reversed(self.dirty.copy()):
            a, b, old, _new, code = row
            for attempt in range(2):
                try:
                    self.c.write(b, old)
                    require(self.matches(a, b, old), f"Restore {a:#x}")
                    if code:
                        c2.evict(self.c, a & ~63)
                    break
                except (RuntimeError, OSError, lc.Fail):
                    if attempt:
                        raise
            self.dirty.remove(row)
        require(all(self.matches(a, b, old) for a, b, old, _, _ in self.rows), "RAM restore mismatch")


def camera():
    return lc.WpdCamera(require_vid="vid_04b0&pid_0444")


def identify(cam, *, stock_recording=False):
    info = cam.device_info()
    require(info["model"].strip() == "Z 50" and info["version"] == "V2.60", "Wrong device")
    c = lc.Cam(cam)
    require(
        c.identity() == {"version": 148, "movie_gate": 1}
        and c.word(0x11387FF0) == 0x11E18609
        and not c2.HOLD.exists()
        and not lc.load_state()["applied"],
        "Not idle WI",
    )
    require(
        c.prop(0xD1A6) == 1
        and c.prop(0xD1A2) == 0
        and c.prop(0x5001) >= (30 if stock_recording else 40)
        and storage(cam)[0]["free"] > 4000000000,
        "Selector, card or battery",
    )
    return c


def wait_idle(c):
    for _ in range(60):
        if c.word(0xC1816A40) == 0 and not c.word(0xC18C0608) & 0xFF00:
            return
        time.sleep(0.15)
    raise RuntimeError("Camera busy after STOP. Keep session log")


def download(folder, prev, save):
    with camera() as cam:
        require(cam.device_info()["model"].strip() == "Z 50", "Wrong device")
        added = handles(cam) - prev
        require(len(added) == 1, f"Expected exactly one recording, got {len(added)}")
        handle = next(iter(added))
        info, r = cam.read(0x1008, (handle,))
        require(r[0] == 0x2001, "Object info")
        n = struct.unpack_from("<I", info, 8)[0]
        name = info[53 : 53 + 2 * info[52]].decode("utf-16le").strip("\0")
        require(name.upper().endswith(".MOV") and 0 < n < 1250000000, "Not a short MOV")
        path = folder / "camera.mov"
        h = hashlib.sha256()
        with path.open("xb") as f:
            while f.tell() < n:
                amount = min(8 * 1024**2, n - f.tell())
                data, r = cam.read(0x101B, (handle, f.tell(), amount))
                require(r[0] == 0x2001 and 0 < len(data) <= amount, "Incomplete transfer")
                h.update(data)
                f.write(data)
    save("transfer", {"name": name, "handle": handle, "size": n, "sha256": h.hexdigest()})
    print(name, n, flush=True)
    return path


def reporter(folder):
    folder.mkdir(parents=True, exist_ok=False)

    def save(name, data):
        with (folder / (name + ".json")).open("x") as out:
            json.dump(data, out, indent=2)
        print(name, flush=True)

    return save
