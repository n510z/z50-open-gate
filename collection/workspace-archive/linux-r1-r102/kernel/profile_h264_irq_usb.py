"""Observe the GIC level of the Z50 decoder during a verified eight-picture job."""
import argparse
import json
import re
import time
from pathlib import Path
from decimal import Decimal

from test_h264_power_usb import Console, ROOT, verify_sequence


# Run on the second core. Read only the always-on distributor, even if the
# decoder powers off before we are rescheduled. Never acknowledge an interrupt.
OBSERVER = b"""import ctypes, json, os, sys, time
from pathlib import Path
work = Path(__file__).parent
lib = ctypes.CDLL(None, use_errno=True)
lib.mmap.restype = ctypes.c_void_p
base = lib.mmap(None, 4096, 1, 1, 3, 0x04301000)
if base == ctypes.c_void_p(-1).value:
    raise OSError(ctypes.get_errno(), 'read-only GIC mmap')
pending = ctypes.c_uint32.from_address(base + 0x20c)
mask = 1 << 14  # SPI 78 -> interrupt ID 110
if pending.value & mask:
    raise RuntimeError('decoder interrupt already pending')
os.sched_setaffinity(0, {1})
clock = time.monotonic_ns
start = prev = clock()
def stamp(tag):
    before = clock()
    os.write(4, ('h264-observer-' + work.name + '-' + tag).encode())
    return [(before-start)//1000, (clock()-start)//1000]
marker_start = stamp('start')
status_fd = os.open('/proc/' + sys.argv[1] + '/status', os.O_RDONLY)
samples = []
next_stat = start
level = 0
edges = []
largest_gap = 0
batch = 0
(work / 'ready').touch()
while True:
    val = bool(pending.value & mask)
    now = clock()
    gap = now - prev
    largest_gap = max(largest_gap, gap)
    if val != level:
        edges.append([int(val), (prev-start)//1000, (now-start)//1000])
        level = val
    prev = now
    batch += 1
    if batch == 32:
        batch = 0
        if now >= next_stat:
            stat = os.pread(status_fd, 8192, 0)
            count = int(stat.split(b'\\nvoluntary_ctxt_switches:')[1].split(b'\\n', 1)[0])
            samples.append([(now-start)//1000, (clock()-start)//1000, count])
            next_stat = now + 2_000_000
        if (work / 'done').exists():
            break
        if now-start > 30_000_000_000:
            raise RuntimeError('decoder observation deadline expired')
        os.sched_yield()
marker_end = stamp('end')
(work / 'switches').write_text(json.dumps(samples, separators=(',', ':')))
print(json.dumps(dict(edges=edges, max_sample_gap_us=largest_gap//1000, marker_start=marker_start,
                      marker_end=marker_end, observation_us=(now-start)//1000)))
"""


def timing_bounds(data):
    """Bracket the final poll without interpreting a slot ACK as FRAME_READY."""
    logs = "\n".join(data["decoder_log"])

    def timestamp(pattern):
        m = re.search(r"\[\s*([\d.]+)\][^\n]*" + pattern, logs)
        if not m:
            raise ValueError("Missing kernel time marker: " + pattern)
        return int(Decimal(m[1]) * 1000000)

    offsets = []
    for name in ("start", "end"):
        stamp = timestamp("h264-observer-[^\n]+-" + name)
        lo, hi = data["marker_" + name]
        offsets.append((stamp - hi, stamp - lo))
    if max(lo for lo, _ in offsets) > min(hi for _, hi in offsets) + 500:
        raise ValueError("Kernel and observer clocks do not line up")
    low_offset = min(lo for lo, _ in offsets) - 100
    high_offset = max(hi for _, hi in offsets) + 100
    waits = list(map(int, re.search(r"picture waits \(us\): ((?:\d+ ){7}\d+)", logs)[1].split()))
    elapsed = data["verified_output_us"]
    # Sequence timing starts after the table message. The eighth recorded
    # output precedes the drain message. Both bracket the driver's time origin.
    origin_lo = timestamp("codec table setup:") - high_offset
    origin_hi = timestamp("output drain:") - low_offset - elapsed[-1] + 2
    if origin_lo > origin_hi:
        raise ValueError("Inconsistent sequence time origin")
    rows = []
    samples = data["writer_switch_samples"]
    for i, duration in enumerate(waits):
        # Wait durations are disjoint, excluding slot management. Frame 1 is
        # buffered; its handler must precede recording frame 2 minus wait 2.
        end_lo = origin_lo + sum(waits[:i+1]) - 8
        end_hi = origin_hi + (elapsed[i-1] if i else elapsed[0]-waits[1]) + 8
        if not 0 <= end_hi - end_lo < 30000:
            raise ValueError("Unresolved driver completion window")
        inside = [s for s in samples if end_hi-duration+2000 < s[0] and s[1] < end_lo]
        if not inside:
            raise ValueError("No scheduler samples in frame")
        # Two voluntary switch-outs of the synchronous sysfs writer during
        # WAIT_FRAME bracket a fresh status read between two polling sleeps.
        latest = next((s for s in reversed(inside) if inside[-1][2]-s[2] >= 2), None)
        if not latest:
            raise ValueError("No observed polling progress before completion")
        rows.append(dict(frame=i+1, submit_to_detection_us=duration,
                         detection_window_us=[end_lo, end_hi],
                         max_poll_delay_estimate_us=end_hi-latest[0]))
    return rows


def capture(output):
    ref = json.loads((ROOT / "out/h264-stock-trace/stock-run07/HC06TEST.JSON").read_text())
    cam = Console()
    try:
        def run(cmd):
            return cam.run(cmd, 70).strip()
        boot_cmd = "cat /proc/sys/kernel/random/boot_id"
        boot = run(boot_cmd)
        pm_cmd = "peek 0x04287000 7"
        pm = run(pm_cmd)
        if (output.exists() or not re.fullmatch(r"[0-9a-f-]{36}", boot)
                or "00003110 00000000 00000001 0000003c" not in pm
                or run("cat /sys/module/z50_stages/parameters/ramfix") != "0"
                or "lcd-init PASS:" not in run("cat /run/lcd.log")):
            raise RuntimeError("Output exists or test configuration is unavailable")
        work = run("sh mktemp -d /run/z50-x/root/tmp/h264irq.XXXXXX")
        if not re.fullmatch(r"/run/z50-x/root/tmp/h264irq\.[A-Za-z0-9]+", work):
            raise RuntimeError("Cannot create observer directory")
        cam.upload_bytes(OBSERVER, work + "/observer.py")
        before = set(run("dmesg 256").splitlines())
        inner = work.removeprefix("/run/z50-x/root")
        # The USB shell stops foreground commands after ten seconds. Keep the
        # writer alive until the observer finishes sampling its /proc status.
        job = f"""cd {work} || exit 1
chroot /run/z50-x/root /usr/bin/python3 {inner}/observer.py $$ 3</dev/mem 4>/dev/kmsg >capture 2>&1 &
p=$!
for i in $(seq 1 250); do
    test -f ready && break
    kill -0 $p 2>/dev/null || break
    sleep 0.1
done
rc=1
if test -f ready; then
    echo sequence-after-lcd > /sys/bus/platform/devices/24070000.video-codec/test_core
    rc=$?
fi
touch done
wait $p || rc=1
echo $rc > result.tmp && mv result.tmp result
"""
        cam.upload_bytes(job.encode(), work + "/run.sh")
        run(f"sh sh {work}/run.sh </dev/null >/dev/null 2>&1 &")
        deadline = time.monotonic() + 75
        while time.monotonic() < deadline:
            status = run(f"sh if test -f {work}/result; then cat {work}/result; fi")
            if status:
                break
            time.sleep(0.5)
        else:
            raise RuntimeError(f"Observer did not finish; see {work}/capture")
        reply = run(f"cat {work}/capture")
        if status != "0" or not reply.startswith("{"):
            raise RuntimeError(f"Observer status {status}: {reply}")
        data = json.loads(reply)
        logs = [s for s in run("dmesg 256").splitlines()
                if ("z50-h264" in s or Path(work).name in s) and s not in before]
        times = verify_sequence(run("cat /sys/bus/platform/devices/24070000.video-codec/sequence_samples"), ref)
        if run(boot_cmd) != boot or run(pm_cmd) != pm:
            raise RuntimeError("Camera state changed")
        count = int(run(f"sh wc -c < {work}/switches"))
        if not 0 < count < 250000:
            raise RuntimeError("Unexpected observer sample length")
        parts = [run(f"sh dd if={work}/switches bs=2048 skip={i} count=1 2>/dev/null")
                 for i in range((count+2047)//2048)]
        switches = json.loads("".join(parts))
        data.update(boot=boot, decoder_log=logs, verified_output_us=times, writer_switch_samples=switches)
        with output.open("x", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        rows = timing_bounds(data)
        print("Upper polling delay estimates (us):", [r["max_poll_delay_estimate_us"] for r in rows])
        print(f"{len(data['edges'])} GIC level transitions, 8 verified pictures; {output}")
    finally:
        cam.port.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    capture(parser.parse_args().output)
