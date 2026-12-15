"""Publish the diagnostic hardware frame and verify it through the camera's X11 desktop."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import time

from test_h264_power_usb import Console, test


def preview(out):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    d = "/sys/bus/platform/devices/24070000.video-codec"
    c = Console()
    try:
        boot = c.run("cat /proc/sys/kernel/random/boot_id").strip()
        if not re.fullmatch(r"[0-9a-f-]{36}", boot) or "preview_nv12" not in c.run("ls "+d).split():
            raise RuntimeError("Snapshot kernel has not booted")
        geom = c.run("user xdotool getdisplaygeometry", 30).strip()
        if geom != "720 480":
            raise RuntimeError("Camera desktop is not ready")
        present = c.run(f"sh head -c 1 {d}/preview_nv12 | wc -c").splitlines()
    finally:
        c.port.close()
    if not present or present[-1].strip() != "1":
        test(out/f"preview-{boot}-{stamp}.txt", preview=True)
    c = Console()
    try:
        if c.run("cat /proc/sys/kernel/random/boot_id").strip() != boot:
            raise RuntimeError("Camera rebooted")
        # The camera's 'user' command has a 20-second foreground limit. The
        # unprivileged viewer writes its final status after restoring focus.
        work = c.run("user mktemp -d /tmp/nikon-preview-XXXXXX").strip()
        if not re.fullmatch(r"/tmp/nikon-preview-[A-Za-z0-9]{6}", work):
            raise RuntimeError(f"Cannot create runtime directory: {work}")
        host = "/run/z50-x/root"+work
        c.upload_bytes(Path(__file__).with_name("show_h264_preview.py").read_bytes(), host+"/view.py")
        script = f"""#!/bin/sh
export NO_AT_BRIDGE=1
(python3 {work}/view.py >{work}/preview.log 2>&1; echo $? >{work}/status) </dev/null >/dev/null 2>&1 &
"""
        c.upload_bytes(script.encode(), host+"/run.sh")
        c.run("user sh "+work+"/run.sh")
        for _ in range(60):
            status = c.run("sh test -f "+host+"/status && cat "+host+"/status").strip()
            if status.isdigit():
                break
            time.sleep(1)
        else:
            raise RuntimeError("Viewer did not finish")
        log = c.run("cat "+host+"/preview.log").strip()
        if c.run("cat /proc/sys/kernel/random/boot_id").strip() != boot:
            raise RuntimeError("Camera rebooted during preview")
        result = {"boot": boot, "status": status, "viewer": log,
                  "desktop_after": c.run("user xdotool getdisplaygeometry").strip()}
        (out/f"screen-{boot}-{stamp}.json").write_text(json.dumps(result, indent=2))
        if status != "0" or "X11 verified 720x405 RGB" not in log:
            raise RuntimeError(log)
        print(log)
    finally:
        c.port.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    preview(parser.parse_args().output)
