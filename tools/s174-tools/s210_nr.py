"""Z50 WI 148. Compare high ISO noise reduction using stock 4K30 and standard PTP settings."""

import argparse
import json
import struct
import time
from pathlib import Path

import av
import numpy as np
from s206_verify import check
from s208_burst import stock_ring
from s208_lv40 import state, stock
from s208_wi import (
    Journal,
    camera,
    download,
    handles,
    identify,
    lc,
    pack,
    reporter,
    require,
    wait_idle,
    wi,
)

NR = 0xD236
APP = 0xD1F0
KEYS = (NR, 0xD0A0, 0xD0A7, 0xD0AF, 0xD314, 0xD0BC, 0xD1F9, 0xD23B, 0xD23E, 0xD23F)


def props(c):
    return {k: c.prop(k) for k in KEYS}


def restore(c, original):
    wait_idle(c)
    if c.prop(APP) == 1:
        c.set_prop(APP, 0)
    if c.prop(NR) != original[NR]:
        c.set_prop(NR, original[NR])
    time.sleep(0.45)
    require(props(c) == original, "Movie settings changed")
    stock(state(c, lc), lc.P_MAGIC)


def observe(c, fp):
    t = time.perf_counter()
    rows = []
    while time.perf_counter() - t < 5.5:
        a = time.perf_counter() - t
        seq = c.word(0xC1890980)
        b = time.perf_counter() - t
        pending = c.word(0xC18C0650)
        depth = c.word(0xC233F2E8)
        mov = c.words(0xC1F77890, 3)
        row = [a, seq, b, pending, depth, *mov]
        rows.append(row)
        fp.write(json.dumps(row) + "\n")
        require(
            max(pending, depth) <= 10 and not c.word(0xC24DFB0C) and c.word(0xC1816A40) == 1,
            "Queue or REC error",
        )
        if len(rows) > 5:
            require(seq > rows[-6][1], "No advance")
        time.sleep(0.021)
    return rows


UHD30 = 0x106459D0


def limits(c, save):
    original = wi(UHD30, 56)
    require(c.read(UHD30, 56) == c.read(lc.alias(UHD30), 56) == original, "Non-stock UHD30 table")
    high, low = struct.iter_unpack("<IIIHHIII", original)
    require(
        high[:5] == low[:5] == (30000, 1001, 0, 1, 15)
        and high[-1] == low[-1] == 141560976
        and high[5:7] == (180000000, 150000000)
        and low[5:7] == (72000000, 60000000),
        "Unknown pair",
    )
    j = Journal(c, save)
    j.add(UHD30 + 16, original[16:24], original[44:52])
    return j


def policy(c, save):
    from s208_open import scratch_snapshot

    limits(c, save)
    for a, n in [
        (0x103543C4, 8),
        (0x11E16A80, 54),
        (0x11E15E88, 84),
        (0x11E159E8, 94),
        (0x11E13038, 214),
    ]:
        require(c.read(a, n) == wi(a, n), "Different WI handler")
    old = scratch_snapshot(c)[lc.P]
    page = bytearray(len(old))
    struct.pack_into("<II", page, 0xA00, 72000000, 60000000)
    j = Journal(c, save)
    j.add(lc.P + 4, old[4:], bytes(page[4:]))
    j.add(UHD30 - 4, pack(0x08700C90), pack(0x08700F00))
    j.add(lc.P, old[:4], pack(lc.P_MAGIC))
    return j


def take(folder, value, *, reduced=False, override=False):
    save = reporter(folder)
    with camera() as cam, (folder / "timeline.jsonl").open("x", buffering=1) as fp:
        c = identify(cam)
        stock(state(c, lc), lc.P_MAGIC)
        original = props(c)
        require(
            original[NR] == 2 and original[0xD0AF] == 0 and original[0xD314] == 0 and value in (0, 2),
            "Expected NR normal, MOV, no E-VR",
        )
        save("before", original)
        prev = handles(cam)
        require(not (override and reduced), "Separate raw table and policy trials")
        if reduced or override:
            require(value == original[NR] and original[0xD0A7] == 0, "Only one variable per take")
        journal = policy(c, save) if override else limits(c, save) if reduced else None
        try:
            if original[NR] != value:
                c.set_prop(NR, value)
            time.sleep(0.6)
            c.set_prop(APP, 1)
            time.sleep(0.8)
            live = props(c)
            require(live == {**original, NR: value}, "Changed setting")
            save("active", live)
            if journal:
                journal.apply()
                require(
                    c.word(0xC1816A40) == c.word(0xC24DFB0C) == 0 and c.word(0x2006123C) == 3174,
                    "Not ready",
                )
            require(cam.send(0x920A)[0] == 0x2001, "REC denied")
            try:
                time.sleep(1.25)
                if override:
                    save(
                        "hits", {"override": c.words(lc.P + 0xA00, 3), "config": c.words(0xC1D77218, 5)}
                    )
                save(
                    "pipeline",
                    {
                        "ring": stock_ring(c),
                        "config": c.words(0xC1D77218, 5),
                        "table": c.words(UHD30 + 16, 2),
                        "snapshot": c.snap(("imp", "encoder", "resizer")),
                        "nr": c.prop(NR),
                        "tg": c.words(0x20063000, 2),
                    },
                )
                observe(c, fp)
            finally:
                try:
                    if override:
                        c.write(lc.P, bytes(4))
                finally:
                    stop = cam.send(0x920B)[0]
                require(stop == 0x2001, "STOP denied")
                save("stop", lc.wait_preview(c, 15))
        finally:
            if journal and journal.dirty:
                wait_idle(c)
                journal.restore()
            restore(c, original)
            save("restored", props(c))
    if reduced or override:
        with camera() as cam:
            c = identify(cam)
            limits(c, save)
            require(
                c.word(UHD30 - 4) == 0x08700C90 and c.word(lc.P) != lc.P_MAGIC, "Width or PRM changed"
            )
            require(props(c) == original, "Restore check")
            save("reopened", state(c, lc))
    return download(folder, prev, save)


def analyze(folder):
    path = folder / "camera.mov"
    mov = check(path)
    require(mov["rate"] == "30000/1001" and abs(mov["delta"]) < 16, "Unexpected stream")
    rows = np.array([json.loads(s) for s in (folder / "timeline.jsonl").read_text().splitlines()])
    t = (rows[:, 0] + rows[:, 2]) / 2
    with av.open(str(path)) as m:
        v = m.streams.video[0]
        packets = [(p.size, p.is_keyframe) for p in m.demux(v) if p.size]
    keys = [i for i, (_, key) in enumerate(packets) if key]
    require(len(packets) == mov["frames"] and len(keys) >= 2, "Packet count or GOP")
    mov.update(
        input_hz=round(float(np.polyfit(t, rows[:, 1], 1)[0]), 3),
        samples_usb=len(rows),
        depth=[float(f(rows[:, 4])) for f in (np.min, np.mean, np.max)],
        delta_pending=int(rows[-1, 3] - rows[0, 3]),
        key_intervals=np.diff(keys).tolist(),
        video_mbps=sum(p[0] for p in packets) * 8e-6 / mov["duration"],
    )
    (folder / "verified.json").write_text(json.dumps(mov, indent=2))
    return mov


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera", type=Path, required=True)
    p.add_argument(
        "--rate-72", action="store_true", help="One 4K30 take using the verified 72/60 Mbps override"
    )
    args = p.parse_args()
    if args.rate_72:
        take(args.camera, 2, override=True)
        print(analyze(args.camera), flush=True)
        raise SystemExit(0)
    args.camera.mkdir(parents=True, exist_ok=False)
    for name, nr in [("normal", 2), ("off", 0)]:
        dest = args.camera / name
        take(dest, nr)
        print(analyze(dest), flush=True)
