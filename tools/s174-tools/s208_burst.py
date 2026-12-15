"""Physical Z50, single-literal timing test inside stock recording. No format changes."""

import argparse
import json
import struct
import time
from pathlib import Path

import numpy as np
from s206_verify import check
from s208_lv40 import CLOCK, ORIGINAL, state, stock
from s208_wi import (
    c2,
    camera,
    download,
    handles,
    identify,
    lc,
    reporter,
    require,
    wait_idle,
)


def profile(c):
    return {
        "tg": c.words(0x20063000, 2),
        "vo": c.words(0xC18FAEA8, 5),
        "config": c.words(0xC1D7722C, 12),
        "profile": c.words(0xC18FAE0C, 42),
        "reference": c.words(0xC1D7724C, 4),
    }


def stock_ring(c):
    region = c.words(c2.REGIONS + 0x2D * 56, 14)
    active = [c.words(p, 6) for p in region[1:11] if c2.ok(p)]
    require(
        len(active) == 1 and active[0][1:5] == [0x8AF00000, 0x2E97D000, 0xC6CC00, 60],
        "Stock 60-slot allocation required",
    )
    return active[0]


def run(folder):
    save = reporter(folder)
    data = {}
    with camera() as cam, (folder / "timeline.jsonl").open("x", buffering=1) as fp:
        c = identify(cam)
        orig = state(c, lc)
        stock(orig, lc.P_MAGIC)
        require(c.word(0x10120838) == ORIGINAL and c.words(0x106459D0, 2) == [30000, 1001], "Not stock")
        save("before", orig)
        prev = handles(cam)

        def log(k, value):
            fp.write(json.dumps([k, value]) + "\n")

        def sample(k, seconds):
            t = time.perf_counter()
            rows = data[k] = []
            while time.perf_counter() - t < seconds:
                a = time.perf_counter() - t
                n = c.word(0xC1890980)
                b = time.perf_counter() - t
                pending = c.words(0xC18C0648, 4)
                rec = c.words(0xC1F77890, 3)
                end = time.perf_counter() - t
                tg = c.words(0x20063000, 2)
                depth = c.word(0xC233F2E8)
                row = [a, n, b, *pending, *rec, end, *tg, depth, time.perf_counter()]
                rows.append(row)
                log(k, row)
                require(not c.word(0xC24DFB0C) and c.word(0xC1816A40) == 1, "Busy or stopped")
                if max(pending[2], depth) >= 9:
                    log("limit", k)
                    return False
                require(tg[0] == 32047593 and 3671 <= tg[1] <= 4903, "Timing out of bounds")
                if len(rows) > 4:
                    require(n > rows[-5][1], "Stalled sequence")
                time.sleep(0.022)
            print(k, len(rows), rows[-1][1] - rows[0][1], max(v[5] for v in rows), flush=True)
            return True

        def write(value):
            a = lc.alias(CLOCK)
            c.write(a, struct.pack("<I", value))
            require(c.word(a) == c.word(CLOCK) == value, "Timing write mismatch")

        started = False
        try:
            c.set_prop(0xD1F0, 1)
            time.sleep(0.6)
            require(cam.send(0x920A)[0] == 0x2001, "Stock REC rejected")
            started = True
            log("start", time.perf_counter())
            time.sleep(1.3)
            log("stock", profile(c))
            save("ring", stock_ring(c))
            require(sample("base", 2.4), "Baseline already busy")
            require(c.word(CLOCK) == ORIGINAL, "Clock changed")
            try:
                write(29970 * 22500)
                time.sleep(0.1)
                sample("32", 5)
            finally:
                try:
                    write(ORIGINAL)
                except (OSError, lc.Fail, RuntimeError):
                    write(ORIGINAL)
                log("clock restored", c.word(CLOCK))
            time.sleep(0.25)
            sample("normal", 2.5)
        finally:
            if started:
                stop = cam.send(0x920B)[0]
                log("stop", stop)
                require(stop == 0x2001, "STOP failed")
            wait_idle(c)
            if c.prop(0xD1F0) == 1:
                c.set_prop(0xD1F0, 0)
            after = state(c, lc)
            save("after", after)
            stock(after, lc.P_MAGIC)
            require(after["prm"] == orig["prm"] and after["gate"] == orig["gate"], "Unexpected gate")
    report = {}
    for name, rows in data.items():
        x = np.array(rows)
        t = (x[:, 0] + x[:, 2]) / 2
        report[name] = {
            "measured_hz": float(np.polyfit(t, x[:, 1], 1)[0]) if len(t) > 2 else None,
            "allocated_hz": float(np.polyfit(t, x[:, 3], 1)[0]) if len(t) > 2 else None,
            "pending_max": max(v[5] for v in rows),
            "depth_max": max(v[13] for v in rows),
            "tg": sorted({v[12] + 1 for v in rows}),
            "samples": len(rows),
        }
    save("summary", report)
    print(report, flush=True)
    p = download(folder, prev, save)
    mov = check(p)
    save("stock_header", mov)
    print(mov)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera", type=Path, required=True)
    run(p.parse_args().camera)
