"""Time the verified UHD sequence with one concurrent, bounded RAM copy worker."""
import argparse
import json
import re
import time
from pathlib import Path

from test_h264_power_usb import Console, ROOT, verify_sequence


WORKER = b"""import ctypes, os, time
size = 8 * 1024 * 1024
a = ctypes.create_string_buffer(size)
b = ctypes.create_string_buffer(size)
ctypes.memset(a, 37, size)
ctypes.memset(b, 99, size)
start = last = time.monotonic()
count = 0
with open('traffic', 'w', buffering=1) as log:
    while time.monotonic() - start < 45 and not os.path.exists('stop'):
        ctypes.memmove(a, b, size)
        ctypes.memmove(b, a, size)
        count += 16
        now = time.monotonic()
        if now - last >= 0.25:
            print(now, count, file=log)
            last = now
"""


def profile(output):
    dev = "/sys/bus/platform/devices/24070000.video-codec"
    reference = json.loads((ROOT/"out/h264-stock-trace/stock-run07/HC06TEST.JSON").read_text())
    with output.open("x", encoding="utf-8") as log:
        cam = Console()
        folder = None
        try:
            def run(cmd):
                return cam.run(cmd, 60).strip()

            def save(**data):
                log.write(json.dumps(data) + "\n")
                log.flush()

            boot_cmd = "cat /proc/sys/kernel/random/boot_id"
            boot = run(boot_cmd)
            if (not re.fullmatch(r"[0-9a-f-]{36}", boot) or "lcd-init PASS:" not in run("cat /run/lcd.log")
                    or run("cat /sys/module/z50_stages/parameters/ramfix") != "0"):
                raise RuntimeError("camera is outside the verified test configuration")
            folder = run("user mktemp -d /tmp/h264mem.XXXXXX")
            if not re.fullmatch(r"/tmp/h264mem\.[a-zA-Z0-9]+", folder):
                raise RuntimeError("no temporary directory")
            cam.upload_bytes(WORKER, "/run/z50-x/root" + folder + "/worker.py")
            save(boot=boot, buffer_mib=8)
            timed_runs = 0
            for mode in ("baseline", "copy", "baseline_repeat"):
                if mode == "copy":
                    run(f"user cd {folder} && (python3 worker.py >errors 2>&1 </dev/null &)")
                    for _ in range(15):
                        if run(f"user test -s {folder}/traffic && echo READY") == "READY":
                            break
                        time.sleep(0.2)
                    else:
                        raise RuntimeError("memory worker did not start")
                previous = set(run("dmesg 256").splitlines())
                pm = run("peek 0x04287000 7")
                if "00003110 00000000 00000001 0000003c" not in pm:
                    raise RuntimeError("codec domain not idle")
                reply = run(f"sh cat /proc/uptime; echo sequence-after-lcd > {dev}/test_core; "
                            "echo result=$?; cat /proc/uptime")
                msgs = [s for s in run("dmesg 256").splitlines() if "z50-h264" in s and s not in previous]
                save(mode=mode, response=reply, messages=msgs)
                if run(boot_cmd) != boot or run("peek 0x04287000 7") != pm:
                    raise RuntimeError(f"{mode}: decoder power state changed")
                if "result=0" not in reply:
                    if mode == "copy":
                        run(f"user touch {folder}/stop")
                        save(copy_log=run(f"user cat {folder}/traffic"))
                    if not any("first-frame patch failed: -110" in s for s in msgs):
                        raise RuntimeError(f"{mode}: unexpected decoder failure, see {output}")
                    print(mode, "table load timed out before picture submission", flush=True)
                    continue
                verify_sequence(run(f"cat {dev}/sequence_samples"), reference)
                waits = re.search(r"picture waits \(us\): ((?:\d+ ){7}\d+)", "\n".join(msgs))
                if not waits:
                    raise RuntimeError("decoder timing unavailable")
                result = dict(mode=mode, waits_us=list(map(int, waits[1].split())), verified_frames=8)
                if mode == "copy":
                    run(f"user touch {folder}/stop")
                    traffic = [tuple(map(float, line.split())) for line in run(f"user cat {folder}/traffic").splitlines()]
                    stamps = re.findall(r"^(\d+\.\d+) \d+\.\d+$", reply, re.M)
                    begin, end = map(float, stamps)
                    during = [(t,n) for t,n in traffic if begin <= t <= end]
                    if (len(during)<2 or during[0][0]-begin > 1 or end-during[-1][0] > 1
                            or max(b[0]-a[0] for a,b in zip(during,during[1:])) > 1):
                        raise RuntimeError("RAM copy sampling did not cover decoder run")
                    result["copy_samples"] = during
                    result["copy_mib_s"] = round((during[-1][1]-during[0][1])/(during[-1][0]-during[0][0]), 1)
                save(**result)
                timed_runs += 1
                print(mode, sum(result["waits_us"])/8000, "ms/picture", result.get("copy_mib_s",""), flush=True)
            if timed_runs != 3:
                raise RuntimeError("incomplete memory comparison; capture retained")
        finally:
            if folder and re.fullmatch(r"/tmp/h264mem\.[a-zA-Z0-9]+", folder):
                cam.run(f"user touch {folder}/stop")
            cam.port.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    profile(parser.parse_args().output)
