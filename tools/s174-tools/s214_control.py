"""Stock WI 4K30, timed read-only observation after STOP acknowledgement."""

import argparse
import json
import time
from pathlib import Path

from s213_camera import record


def observe(c, folder):
    t = time.perf_counter()
    with (folder / "stop-trace.jsonl").open("x", buffering=1) as f:
        for i in range(75):
            row = {}
            for k, addr, count in [
                ("request", 0xC1890864, 4),
                ("active", 0xC1890930, 2),
                ("lists", 0xC233F2A8, 17),
                ("capture", 0xC18C05F8, 24),
                ("workers", 0xC1816A18, 16),
                ("avc", 0xC180A808, 2),
                ("out", 0xC1D77508, 2),
                ("partial", 0xC1D82CD0, 1),
                ("mov", 0xC1F77890, 3),
                ("iip", 0xC1D87900, 2),
                ("event_id", 0xC2333228, 1),
            ]:
                a = time.perf_counter() - t
                vals = c.words(addr, count)
                row[k] = [a, time.perf_counter() - t, *vals]
            f.write(json.dumps(row) + "\n")
            if time.perf_counter() - t > 5 or (
                i >= 4 and row["workers"][12] == 0 and not row["request"][4]
            ):
                break


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera", type=Path, required=True)
    record(p.parse_args().camera, stop_observer=observe)
