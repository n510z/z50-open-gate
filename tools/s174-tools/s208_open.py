"""WI 148. Use the measured 3840x2560 Guard geometry on S203's larger pools."""

import argparse
import struct
import time
from pathlib import Path

import s201_capacity as capacity
from s190_uhd import GUARD, ROW5
from s208_gate import inspect, trial
from s208_wi import Journal, c2, download, handles, lc, pack, require, wait_idle, wi


def guard(*, lower_rate=False):
    p = c2.profile_b(2688, 2656, 2560, True, 0xF236B000)
    p["name"] += "-s26-i2-p670"
    p["ops"] += [
        (
            "prm",
            0x904,
            b"".join(
                struct.pack("<4H", 0, 13 + i, v, 0) for i, v in enumerate(struct.pack("<HH", 26, 3780))
            ),
            None,
        ),
        ("prm", 0x900, pack(4), None),
    ]
    p["ops"] += [("lit", a, c2.PYR_RAM, c2.PYR_LO, "Guard pyramid") for a in c2.PYR_LITS]
    c2.widen(p)
    if lower_rate:
        # WI 11e159e8 consumes this pair after the menu bitrate policy.
        p["ops"].append(("prm", 0xA00, pack(72000000, 60000000, 0), None))
    require(lc.PREVIEW_BY_PROFILE[p["name"]] == lc.WIDE_WORDS, "Unknown preset")
    return p


def tables():
    geo = c2.geometry(2656, 2576, 2, wide=True, q=670)
    require(
        c2.IMG[c2.GEO_LO - c2.BASE : c2.GEO_HI - c2.BASE] == wi(c2.GEO_LO, len(geo)), "Geometry source"
    )
    pyr = bytearray(wi(c2.PYR_LO, c2.PYR_HI - c2.PYR_LO))
    for a, w, h, v in [(c2.PYR_Q4K, 1000, 567, 670), (c2.PYR_E4K, 500, 284, 335)]:
        off = a - c2.PYR_LO
        require(pyr[off : off + 20] == struct.pack("<HH", w, h) * 5, "Pyramid source")
        pyr[off : off + 20] = struct.pack("<HH", w, v) * 5
    return geo, bytes(pyr)


def scratch_snapshot(c):
    pages = {}
    for address, length in (
        (c2.GEO_RAM, c2.GEO_HI - c2.GEO_LO),
        (c2.PYR_RAM, c2.PYR_HI - c2.PYR_LO),
        (lc.P, lc.P_SIZE),
    ):
        data = c.read(address, length)
        require(
            len(data) == length and (address != lc.P or data[:4] != pack(lc.P_MAGIC)), "Active scratch"
        )
        # C2 permits ten bits different from 0x55 per word. Check each
        # subrange independently and compare snapshots across mode changes.
        for i in range(0, length, 128):
            chunk = data[i : i + 128]
            require(sum((x ^ 85).bit_count() for x in chunk) <= 10 * (len(chunk) // 4), "Scratch in use")
        pages[address] = data
    return pages


def prepare(c, state, save, *, padded=False, baseline=None, lower_rate=False):
    capacity.check_pools(state["pools"], capacity.PADDED_DESCS if padded else capacity.RESERVE_DESCS)
    capacity.check_child(state["child"], 3, True)
    require(
        state["child"]["slot"] >= 4512 * 670 + 1504 * 335 and state["pools"][27][3] >= 4000 * 2660 * 2,
        "Insufficient ISP memory",
    )
    frame = c2.frame_plan(2560)
    require(
        40 * frame["slot"] <= state["pools"][45][2] and state["pools"][46][3] >= 3840 * 2560 * 2,
        "Insufficient output memory",
    )
    require(
        tuple(c.words(0xC18FA850, 8)) == ROW5 and c.word(lc.P) == state["prm"] != lc.P_MAGIC,
        "Unexpected ISP",
    )
    if lower_rate:
        require(padded and c.prop(0xD0A0) == 1 and c.prop(0xD0A7) == 0, "Expected S209 UHD25")
        for addr, n in [(0x11E159E8, 94), (0x11E15E88, 84), (0x11E13096, 54)]:
            require(c.read(addr, n) == wi(addr, n), "Different WI policy")
    p = guard(lower_rate=lower_rate)
    for kind, a, new, old, *_ in p["ops"]:
        if kind != "prm":
            require(c.word(a) == c.word(lc.alias(a)) == old, f"Unexpected live value {a:#x}")
    j = Journal(c, save)
    geo, pyr = tables()
    changes = [
        (c2.RING_SITE, 0x213CB929, 0x2128B929),
        (c2.DESC_SITE, c2.DESC_STOCK, frame["word"]),
        (c2.SLOT_LIT, c2.SLOT_STOCK, frame["slot"]),
    ]
    if lower_rate:
        # WI checks this width before applying both the encoder override and
        # the 2560-row preset. Keep the original framerate, GOP and step.
        require(
            c.words(0x10645A04, 7) == [0x08700C90, 25000, 1000, 0, 0xC0001, 180000000, 150000000],
            "Not the expected 25p row",
        )
        j.add(0x10645A04, pack(0x08700C90), pack(0x08700F00))
    for a, b in [(c2.GEO_RAM, geo), (c2.PYR_RAM, pyr), (lc.P, bytes(lc.P_SIZE))]:
        old = c.read(a, len(b))
        if baseline is None:
            require(sum((x ^ 85).bit_count() for x in old) < len(old) // 4, "Scratch in use")
        else:
            require(old == baseline[a], "Scratch changed since 4K30")
        j.add(a, old, b)
    for addr, old, new in changes:
        j.add(addr, pack(old), pack(new), True)
    return p, j


class ActiveMode:
    """Do not reselect the same size after validating the live allocation."""

    def __init__(self, c):
        self.c = c

    def __getattr__(self, k):
        return getattr(self.c, k)

    def set_prop(self, key, val):
        require(key in (capacity.APP, capacity.SIZE) and val == self.c.prop(key) == 1, "Mode changed")


def capture(folder, *, intermediate=False, padded=False, lower_rate=False, mid_size=False):
    require(not mid_size, "3936 disabled after STOP failed to return to Live View")
    require(not intermediate, "4080 disabled after stalled recording and USB disconnect")
    import json

    def save(k, v):
        with (folder / (k + ".json")).open("x") as f:
            json.dump(v, f, indent=2)
        print(k, flush=True)

    prev = set()
    baseline = {}

    def take(c, state):
        save("preview", inspect(c, state))
        prev.update(handles(c.cam))
        profile, j = prepare(
            c, state, save, padded=padded, baseline=baseline if padded else None, lower_rate=lower_rate
        )
        size = (3840, 2560)
        marker = "s209-guard" if padded else "s208-guard"
        if lower_rate:
            marker = "s210-guard-rate"

        def during(c):
            first = {
                "active": c.word(0xC1816A40),
                "error": c.word(0xC24DFB0C),
                "pending": c.word(0xC18C0650),
                "depth": c.word(0xC233F2E8),
                "mov": c.words(0xC1F77890, 3),
            }
            save("first", first)
            save(
                "rate",
                {
                    "avc": c.words(0xC1D77218, 5),
                    "override": c.words(lc.P + 0xA00, 3),
                    "row25": c.words(0x10645A04, 7),
                },
            )
            require(
                first["active"] == 1
                and not first["error"]
                and max(first["pending"], first["depth"]) <= 10,
                "Recorder not ready",
            )
            rec = c2.during(c)
            rec.update(
                isp=c.words(0xC18FA850, 8),
                tg=c.word(0x2006123C),
                counts=c.words(0xC18C0648, 4),
                depth=c.word(0xC233F2E8),
            )
            save("during", rec)
            require(
                tuple(rec["isp"]) == GUARD and rec["tg"] == 3780 and tuple(rec["coded"]) == size,
                "Guard geometry changed",
            )
            require(
                [int(x, 16) for x in rec["refs"]]
                == [0xF5553400, 0xF236B000, 0, (size[0] + 144) * size[1] * 3 // 2],
                "AVC metadata mismatch",
            )
            return rec

        try:
            j.apply()
            require(
                c.prop(0x5001) >= 40 and not c.word(0xC24DFB0C) and c.word(0x2006123C) == 3780, "No REC"
            )
            result = lc.record(
                ActiveMode(c),
                profile,
                seconds=6,
                at=(1.4,),
                d0a0=1,
                during=during,
                label=marker,
                adjacent_stop=True,
                split_stop=True,
            )
            require(result["steps"]["start"] == result["steps"]["stop"] == "0x2001", "Recorder response")
            return result
        finally:
            wait_idle(c)
            lc.wait_preview(c, 12)
            if lc.load_state()["applied"]:
                lc.revert(c)
            for kind, a, new, old, *_ in reversed(profile["ops"]):
                if kind != "prm" and c.word(a) == new:
                    c.write(lc.alias(a), pack(old))
            require(
                all(c.word(a) == old for kind, a, _, old, *_ in profile["ops"] if kind != "prm"),
                "Profile restore",
            )
            j.restore()
            time.sleep(0.3)

    def before(c):
        baseline.update(scratch_snapshot(c))

    trial(folder, take, padded=padded, before_probe=before if padded else None)
    path = download(folder, prev, save)
    from s206_verify import check

    result = check(path, expected_size=(3840, 2560))
    save("verified", result)
    require(result["rate"] == "25/1" and abs(result["delta"]) <= 1, "Timing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guard-25", type=Path, required=True)
    parser.add_argument("--padded-2e", action="store_true", help="S209: two 24 MiB secondary buffers")
    parser.add_argument(
        "--rate-72", action="store_true", help="S210: padded Guard with 72/60 Mbps limits"
    )
    args = parser.parse_args()
    capture(args.guard_25, padded=args.padded_2e or args.rate_72, lower_rate=args.rate_72)
