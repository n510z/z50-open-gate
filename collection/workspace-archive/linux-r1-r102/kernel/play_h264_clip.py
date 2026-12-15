"""Present the immutable eight-frame decoder diagnostic on the camera's LCD."""
from pathlib import Path
import json
import socket
import sys
import time

CLIP = Path("/sys/bus/platform/devices/24070000.video-codec/clip_nv16")
FRAME_BYTES = 384 * 256 * 2


def benchmark(lcd, frames):
    results = []
    for count, period_ns in ((32, 0), (80, 40_000_000)):
        start = time.monotonic_ns()
        late = 0
        costs = []
        for i in range(count):
            target = start + i * period_ns
            remaining = target - time.monotonic_ns()
            if remaining > 0:
                time.sleep(remaining / 1e9)
            sent = time.monotonic_ns()
            lcd.sendall(frames[i % len(frames)])
            if lcd.recv(1) != b"\x01":
                raise RuntimeError("LCD did not acknowledge frame")
            end = time.monotonic_ns()
            costs.append((end - sent) / 1e6)
            if period_ns and end > target + period_ns:
                late += 1
        costs.sort()
        results.append(dict(target_fps=25 if period_ns else None, acknowledged=count,
                            elapsed_s=(end-start)/1e9, late=late if period_ns else None,
                            median_ms=round((costs[count//2-1]+costs[count//2])/2, 3),
                            p95_ms=round(costs[(count*95+99)//100-1], 3),
                            max_ms=round(costs[-1], 3)))
    print(json.dumps(results))


def main(rate_test=False):
    clip = CLIP.read_bytes()
    if len(clip) != 8 * FRAME_BYTES:
        raise RuntimeError("Decoder clip is incomplete")
    frames = [memoryview(clip)[i:i+FRAME_BYTES] for i in range(0, len(clip), FRAME_BYTES)]
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as lcd:
        lcd.settimeout(5)
        lcd.connect("/run/z50-control/video")
        if rate_test:
            benchmark(lcd, frames)
            return
        # Slow diagnostic preview so each presentation frame is visible.
        for _ in range(3):
            for frame in frames:
                lcd.sendall(frame)
                if lcd.recv(1) != b"\x01":
                    raise RuntimeError("LCD did not acknowledge frame")
                time.sleep(0.125)
    print("LCD acknowledged all eight decoder frames in each of three passes")


if __name__ == "__main__":
    main(sys.argv[1:] == ["--rate-test"])
