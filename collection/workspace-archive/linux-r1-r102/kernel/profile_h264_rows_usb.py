"""Time the arrival of four known luma samples in each UHD output bank."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

from test_h264_power_usb import Console, ROOT, verify_sequence

ROWS = [16, 640, 1080, 2128]
COLUMN = 1920


def luma_reference(source, ref, rows=ROWS, column=COLUMN):
    import av

    if hashlib.sha256(source.read_bytes()).hexdigest() != ref["sha256"]:
        raise ValueError("Unexpected input fixture")
    expected = []
    with av.open(str(source)) as container:
        for frame in container.decode(video=0):
            if ((frame.width, frame.height) != (ref.get("width", 3840), ref.get("height", 2160))
                    or frame.format.name not in ("yuv420p", "yuvj420p")):
                raise ValueError("Unexpected software decoder output")
            plane = frame.planes[0]
            pixels = memoryview(plane)
            expected.append([pixels[y*plane.line_size+column:y*plane.line_size+column+16].hex()
                             for y in rows])
    if len(expected) != 8 or any(len(set(column)) != 8 or "00"*16 in column for column in zip(*expected)):
        raise ValueError("Expected distinct nonzero reference pixels at each row")
    return expected


# Observe ordinary RAM in the dedicated decoder pool. Map only the pages
# containing our samples, read-only and synchronous. Never access codec MMIO.
OBSERVER = b"""import json, mmap, os, time
from pathlib import Path
work = Path(__file__).parent
config = json.loads((work / 'config').read_text())
fd = os.open('/proc/self/fd/3', os.O_RDONLY | os.O_SYNC)
samples = []
for bank, pixels in enumerate(config['expected']):
    for y, sample in zip(config['rows'], pixels):
        addr = config['base'] + bank * 12441600 + config['pitch']*y + config['column']
        page, offset = divmod(addr, mmap.PAGESIZE)
        region = mmap.mmap(fd, mmap.PAGESIZE, flags=mmap.MAP_SHARED,
                           prot=mmap.PROT_READ, offset=page*mmap.PAGESIZE)
        expected = bytes.fromhex(sample)
        if expected == bytes(16): raise ValueError('ambiguous reference')
        samples.append((region, offset, expected))
os.close(fd)
cleared = set()
hits = [None] * len(samples)
clock = time.monotonic_ns
start = previous = clock()
(work / 'ready').touch()
while None in hits:
    begin = clock()
    if begin-start > 30_000_000_000: break
    for i,(region, offset, expected) in enumerate(samples):
        if hits[i] is not None: continue
        value = region[offset:offset+16]
        if value == bytes(16): cleared.add(i)
        elif i in cleared and value == expected:
            hits[i] = [(previous-start)//1000, (clock()-start)//1000]
    previous = begin
    time.sleep(0.002)
print(json.dumps({'cleared':len(cleared),'hits_us':hits}))
"""


def capture(output, mode="stock"):
    if mode == "stock":
        fixture = ROOT / "out/h264-stock-trace/stock-run07/HC06TEST.264"
        command = "sequence-after-lcd"
    else:
        fixture = ROOT / "out/r110-h264-resolution/H264TEST" / ("BENCH" + mode.upper() + ".264")
        command = f"sequence-{mode}-after-lcd"
    ref = json.loads(fixture.with_suffix(".JSON").read_text())
    scale = 2 if mode == "hd" else 1
    rows = [y // scale for y in ROWS]
    column = COLUMN // scale
    samples = luma_reference(fixture, ref, rows, column)
    cam = Console()
    try:
        def run(cmd):
            return cam.run(cmd, 35).strip()
        bootcmd = "cat /proc/sys/kernel/random/boot_id"
        boot = run(bootcmd)
        dev = "/sys/bus/platform/devices/24070000.video-codec"
        pmcmd = "peek 0x04287000 7"
        pm = run(pmcmd)
        if (output.exists() or not re.fullmatch(r"[a-f0-9-]{36}", boot)
                or "00003110 00000000 00000001 0000003c" not in pm
                or "lcd-init PASS:" not in run("cat /run/lcd.log")
                or run("cat /sys/module/z50_stages/parameters/ramfix") != "0"):
            raise RuntimeError("Camera configuration or output path unavailable")
        pool = run(f"cat {dev}/dma_probe")
        if "pool=0xa9000000 size=0x14000000" not in pool:
            raise RuntimeError("Unknown decoder pool")
        def sequence():
            status = run(f"write {dev}/test_core {command}")
            if status != "ok":
                raise RuntimeError("Sequence failed: " + status)
            pixels = run(f"cat {dev}/sequence_samples")
            times = verify_sequence(pixels, ref)
            rows = [line.split() for line in pixels.splitlines()[1:]]
            if [int(r[1]) for r in rows] != list(range(8)):
                raise RuntimeError("Unexpected DMA bank order")
            logs = run("dmesg 128")
            matches = re.findall(r"codec layout: alternate=0 input=0x[a-f0-9]+ pictures=(0x[a-f0-9]+)", logs)
            if not matches:
                raise RuntimeError("Missing DMA layout")
            return int(matches[-1], 16), [r[3] for r in rows], times
        base, expected, baseline = sequence()
        if base < 0xa9000000 or base + 8*12441600 > 0xbd000000 or base % 4096:
            raise RuntimeError("Picture pages outside reserved decoder memory")
        work = run("sh mktemp -d /run/z50-x/root/tmp/h264rows.XXXXXX")
        if not re.fullmatch(r"/run/z50-x/root/tmp/h264rows\.[A-Za-z0-9]+", work):
            raise RuntimeError("Temporary directory unavailable")
        cam.upload_bytes(OBSERVER, work + "/observe.py")
        config = dict(base=base, rows=rows, column=column, pitch=3840//scale, expected=samples)
        cam.upload_bytes(json.dumps(config).encode(), work + "/config")
        inner = work.removeprefix("/run/z50-x/root")
        run(f"sh (chroot /run/z50-x/root /usr/bin/python3 {inner}/observe.py 3</dev/mem >{work}/out 2>&1; echo $? >{work}/rc) </dev/null >/dev/null 2>&1 &")

        def wait_for(name):
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                state = run(f"sh if test -s {work}/rc; then echo ended; "
                            f"elif test -f {work}/{name}; then echo ready; else echo waiting; fi")
                if state in ("ready", "ended"):
                    return
                if state != "waiting":
                    raise RuntimeError("Unexpected observer status: " + state)
                time.sleep(0.25)
            raise RuntimeError("Observer timed out")
        wait_for("ready")
        if run(f"sh test -f {work}/ready && echo ready") != "ready":
            raise RuntimeError(run(f"cat {work}/out"))
        base2, expected2, observed = sequence()
        wait_for("rc")
        reply = run(f"cat {work}/out")
        if (run(f"cat {work}/rc") != "0" or (base2, expected2) != (base, expected)
                or run(pmcmd) != pm or run(bootcmd) != boot):
            raise RuntimeError("Observer or camera configuration changed: " + reply)
        result = json.loads(reply)
        result.update(boot=boot, base=hex(base), rows=rows, column=column, mode=mode, fixture_sha256=ref["sha256"],
                      baseline_us=baseline, observed_us=observed)
        with output.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(sum(h is not None for h in result["hits_us"]), "of 32 pixel transitions observed")
    finally:
        cam.port.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("stock", "uhd", "hd"), default="stock")
    args = parser.parse_args()
    capture(args.output, args.mode)
