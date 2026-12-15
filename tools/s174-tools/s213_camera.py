"""One stock WI 4K30 MOV. Standard movie controls, fixed RAM reads, no RAM writes."""

import argparse
import json
import time
from pathlib import Path

from s206_verify import check
from s208_lv40 import state, stock
from s208_wi import (
    camera,
    download,
    handles,
    identify,
    lc,
    reporter,
    require,
    wait_idle,
    wi,
)
from s210_nr import APP, props

FIELDS = {
    "capture": (0xC18C0648, 4),
    "jobs": (0xC189097C, 2),
    "iip": (0xC233F2E8, 1),
    "in_ring": (0xC1D774BC, 2),
    "attempt_done": (0xC180A808, 2),
    "out_ring": (0xC1D77508, 2),
    "partial": (0xC1D82CD0, 1),
    "mov": (0xC1F77890, 3),
}


def sample(c, start, fields=FIELDS):
    t = time.perf_counter() - start
    row = {}
    for k, (addr, count) in fields.items():
        values = c.words(addr, count)
        end = time.perf_counter() - start
        row[k] = [t, end, *values]
        t = end
    return row


def flags(c):
    return {hex(a): c.read(a, 1)[0] for a in [0xC20B04E8, 0xC20B04E9, 0xC20B0625]}


def record(folder, *, stop_observer=None, fields=FIELDS, burst_seconds=0.0):
    require(0 <= burst_seconds <= 0.2, "Too long between safety samples")
    save = reporter(folder)
    with camera() as cam, (folder / "timeline.jsonl").open("x", buffering=1) as f:
        c = identify(cam, stock_recording=True)
        before = state(c, lc)
        stock(before, lc.P_MAGIC)
        save("before", before)
        save("flags_preview", flags(c))
        original = props(c)
        save("props", original)
        require(
            original[0xD0AF] == 0 and c.word(0xC1816A40) == c.word(0xC24DFB0C) == 0,
            "Need MOV and idle",
        )
        for addr in [
            0x10292DFE,
            0x102939A8,
            0x10293552,
            0x102932C2,
            0x1020CC66,
            0x10149632,
            0x1014900A,
        ]:
            require(c.read(addr, 16) == wi(addr, 16), "Wrong code")
        prev = handles(cam)
        try:
            c.set_prop(APP, 1)
            time.sleep(0.75)
            require(c.prop(APP) == 1 and props(c) == original, "Movie properties")
            require(cam.send(0x920A)[0] == 0x2001, "REC denied")
            try:
                start = time.perf_counter()
                print("REC", flush=True)
                time.sleep(0.9)
                n = 0
                while time.perf_counter() - start < (4.2 if stop_observer else 9.5):
                    r = sample(c, start, fields)
                    backlog = max(r["capture"][4], r["iip"][2])
                    if burst_seconds and backlog <= 10:
                        end = min(time.perf_counter() + burst_seconds, start + (4.2 if stop_observer else 9.5))
                        r["burst"] = []
                        while time.perf_counter() < end:
                            a = time.perf_counter() - start
                            counts = c.words(*FIELDS["attempt_done"])
                            b = time.perf_counter() - start
                            r["burst"].append([a, b, *counts])
                            if not 0 <= counts[0] - counts[1] <= 15:
                                f.write(json.dumps(r) + "\n")
                                raise RuntimeError("WI backlog")
                            time.sleep(0.002)
                    f.write(json.dumps(r) + "\n")
                    require(backlog <= 10, "Unexpected capture backlog")
                    n += 1
                    if n == 8:
                        save("flags_rec", flags(c))
                    if n % 6 == 1:
                        require(
                            c.word(0xC1816A40) == 1 and not c.word(0xC24DFB0C),
                            "Recording interrupted",
                        )
                    time.sleep(0.018)
            finally:
                stop = cam.send(0x920B)[0]
                print("STOP", hex(stop), flush=True)
                require(stop == 0x2001, "STOP denied")
            if stop_observer:
                stop_observer(c,folder)
            save("stop", lc.wait_preview(c, 15))
        finally:
            wait_idle(c)
            if c.prop(APP) == 1:
                c.set_prop(APP, 0)
            time.sleep(0.55)
            require(props(c) == original, "Changed props")
            after = state(c, lc)
            stock(after, lc.P_MAGIC)
            save("after", after)
            save("flags_after", flags(c))
    path = download(folder, prev, save)
    mov = check(path)
    save("verified", mov)
    print(mov)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=Path, required=True)
    record(parser.parse_args().camera)
