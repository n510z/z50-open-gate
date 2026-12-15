"""S214 WI 148 preflight. REC retired after an observed physical STOP failure."""

import argparse
import json
import struct
import time
from hashlib import sha256
from pathlib import Path

from s190_uhd import BASE, EXACT, ROW5, STOCK, checked
from s198_isp import candidate
from s206_verify import check
from s208_open import ActiveMode, capacity, guard, inspect, scratch_snapshot, trial
from s208_wi import Journal, c2, download, handles, lc, pack, require, wi
from s214_stop import sample

OUT = capacity.REPORTS / "s214-evidence"
NAME = "c2b-s214-4176x2784-25"
SIZE = (4176, 2784)
PITCH = 4320
SLOT = 18170880
RAW = 6304 * 2816
ROW = 0xC18FA850
SRC = 0x100B2F54


def layout():
    # Use the checked S203 records only as a local reference for the individual tables.
    lab = checked(capacity.RESERVE_LAB / "uhd25.lab", capacity.RESERVE_SHA)

    def extract(a, n):
        return bytes(lab[a - BASE : a - BASE + n])

    page = candidate(
        checked(capacity.ROOT / "emulator/firmware/extracted/z50-eg-stock.bin", STOCK)
    )
    struct.pack_into("<3H", page, 8, 6304, 4200, 2816)
    struct.pack_into("<4H", page, 0x400, *SIZE, *SIZE)
    struct.pack_into("<2I", page, 0xBE0, *SIZE)
    require(
        sha256(page).hexdigest()
        == "ab14ece9889ce2ea30397df5a7bdf142851ff658119a2c1b1c8aca07966e2465",
        "S214 PRM mismatch",
    )
    p = guard(lower_rate=True)
    ops = []
    for op in p["ops"]:
        kind, a, new, old, *tail = op
        if kind == "prm":
            if a == 0xA00:
                struct.pack_into("<3I", page, a, 72000000, 60000000, 0)
            ops.append((kind, a, bytes(page[a : a + len(new)]), old))
        elif kind == "ram":
            ops.append((kind, a, EXACT[(a - ROW) // 4], old, *tail))
        elif a == 0x101247AC:
            ops.append((kind, a, RAW, old, *tail))
        else:
            ops.append(op)
    ops.insert(
        len(lc.WIDE_WORDS) + 3, ("ram", ROW, EXACT[0], ROW5[0], "ISP input width")
    )
    p = dict(p, name=NAME, ops=ops)
    require(
        tuple(op[1] for op in ops if op[0] != "prm") == lc.FULL_WORDS + lc.MOVIE_WORDS,
        "split order",
    )
    require(lc.prm_page(p)[0][4:] == page[4:], "PRM reconstruction")
    geo = extract(c2.GEO_LO, c2.GEO_HI - c2.GEO_LO)
    pyr = extract(c2.PYR_LO, c2.PYR_HI - c2.PYR_LO)
    require(
        struct.unpack_from("<HH", geo, c2.GEO_4K - c2.GEO_LO + 0xD0) == (PITCH, 2800),
        "plane",
    )
    # Input selector only. The copy and the AVC group release remain stock on the camera.
    changes = {
        a: extract(a, n)
        for a, n in [
            (c2.RING_SITE, 4),
            (0x1012721C, 4),
            (c2.DESC_SITE, 4),
            (c2.SLOT_LIT, 4),
            (SRC, 16),
        ]
    }
    require(
        changes[SRC].hex() == "09d041f25006b142264602d000bf0470"
        and changes[c2.SLOT_LIT] == pack(SLOT),
        "layout identity",
    )
    require(
        changes[c2.RING_SITE] == pack(0x2122B929)
        and extract(0x101247AC, 4) == pack(RAW),
        "slots",
    )
    return p, geo, pyr, changes


def bounds(state):
    pools = state["pools"]
    capacity.check_pools(pools, capacity.PADDED_DESCS)
    capacity.check_child(state["child"], 3, True)
    w, h = SIZE
    y = PITCH * (h + 20)
    uv = (y + 255) & ~255
    margins = {
        "raw": 0x11A8000 - RAW,
        "imp": pools[27][3] - 4192 * 2796 * 2,
        "pyramid": state["child"]["slot"] - capacity.CHILD[2],
        "ring": pools[45][2] - 34 * SLOT,
        "luma": uv - (128 + (h - 1) * PITCH + w),
        "chroma": SLOT - (128 + uv + (h // 2 - 1) * PITCH + w),
        "secondary": pools[46][3] - 2 * y,
        "ref_estimate": c2.REF_REGION - 2 * y,
        "ref1_gap": 0xF4575C00 - 0xF236B000 - 2 * y,
    }
    require(
        min(margins.values()) >= 0 and (uv + y // 2 + 1023) & ~1023 == SLOT,
        "out of bounds",
    )
    return margins


def staged(c, state, baseline, plan, save):
    p, geo, pyr, changes = plan
    save("margins", bounds(state))
    require(
        c.prop(0xD0A0) == 1
        and c.prop(0xD0A7) == 0
        and c.prop(0xD0AF) == 0
        and c.prop(0x5001) >= 40,
        "not 4K25 MOV",
    )
    require(
        c.words(0x10645A04, 7)
        == [0x08700C90, 25000, 1000, 0, 0xC0001, 180000000, 150000000],
        "row",
    )
    require(
        c.words(ROW, 8) == list(ROW5) and c.word(lc.P) == state["prm"] != lc.P_MAGIC,
        "ISP busy",
    )
    require(
        c.words(0x1136A304, 6) == [104, 0x46A0000, 0x11A8000, 4, 0x82800000, 0x701],
        "RAW allocation",
    )
    for a, n in [
        (0x100B2E3A, 64),
        (0x100B2F40, 76),
        (0x11E159E8, 94),
        (0x11E15E88, 84),
        (0x11E13096, 54),
        (0x102939F0, 88),
    ]:
        require(c.read(a, n) == wi(a, n), f"WI mismatch {a:#x}")
    for kind, a, new, old, *_ in p["ops"]:
        if kind != "prm":
            require(c.word(a) == c.word(lc.alias(a)) == old, f"changed {a:#x}")
    j = Journal(c, save)
    j.add(0x10645A04, pack(0x08700C90), pack(0x08700F00))
    for a, b in [(c2.GEO_RAM, geo), (c2.PYR_RAM, pyr), (lc.P, bytes(lc.P_SIZE))]:
        require(c.read(a, len(b)) == baseline[a], "scratch changed")
        j.add(a, baseline[a], b)
    for a, b in changes.items():
        j.add(a, wi(a, len(b)), b, True)
    require(all(j.matches(a, b, old) for a, b, old, _, _ in j.rows), "journal mismatch")
    return j


def telemetry(c):
    v = sample(c.words)
    v["lists"] = c.words(0xC233F2A8, 17)[::8]
    v["status"] = lc.preview_state(c)
    v["avc"] = c.words(0xC180A808, 2)
    v["rings"] = c.words(0xC1D774BC, 2) + c.words(0xC1D77508, 2)
    v["partial"] = c.word(0xC1D82CD0)
    v["pending"] = c.word(0xC18C0650)
    v["mov"] = c.words(0xC1F77890, 3)
    v["workers"] = c.words(0xC1816A18, 16)
    v["pipe"] = {i: c.words(0xC23530B4 + i * 0x1E0, 10) for i in (5, 9, 10)}
    return v


class StopMonitor:
    def __init__(self, c, fp):
        self.c = c
        self.fp = fp

    def send(self, cmd):
        ret = self.c.cam.send(cmd)
        if cmd == 0x920B:
            t = time.monotonic()
            while time.monotonic() - t < 12:
                try:
                    v = telemetry(self.c)
                    self.fp.write(json.dumps([time.monotonic() - t, v]) + "\n")
                    if v["status"]["rec"] == 0 and not v["status"]["prep"]:
                        break
                    time.sleep(0.05 if time.monotonic() - t < 1 else 0.35)
                except (OSError, RuntimeError, ValueError, lc.Fail) as ex:
                    self.fp.write(json.dumps({"error": str(ex)}) + "\n")
                    break
        return ret


def capture(folder, rec):
    require(
        not rec,
        "S214 REC disabled: pink band, rising IIP backlog and USB loss after STOP on the physical Z50",
    )
    plan = layout()
    baseline = {}
    prev = set()

    def save(name, v):
        with (folder / (name + ".json")).open("x") as f:
            json.dump(v, f, indent=2)
        print(name, flush=True)

    def before(c):
        baseline.update(scratch_snapshot(c))
        require(c.prop(0xD0AF) == 0 and c.prop(0x5001) >= 40, "MOV and battery")

    def take(c, state):
        save("preview", inspect(c, state))
        save("evf", sample(c.words))
        j = staged(c, state, baseline, plan, save)
        if not rec:
            return {"preflight": True}
        prev.update(handles(c.cam))
        p = plan[0]
        with (folder / "stop.jsonl").open("x", buffering=1) as fp:
            mode = ActiveMode(c)
            mode.cam = StopMonitor(c, fp)

            def during(_):
                start = time.monotonic()
                with (folder / "record.jsonl").open("x", buffering=1) as f:
                    while True:
                        v = telemetry(c)
                        f.write(json.dumps([time.monotonic() - start, v]) + "\n")
                        if (
                            v["status"]["rec"] != 1
                            or v["status"]["error"]
                            or max(v["pending"], *v["lists"]) > 10
                        ):
                            return "early stop"
                        if time.monotonic() - start > 1.3:
                            break
                data = c2.during(c)
                save("during", data)
                return data.get("coded")

            try:
                j.apply()
                require(
                    c.prop(0x5001) >= 40
                    and c.word(0x2006123C) == 3780
                    and not c.word(0xC24DFB0C),
                    "not ready",
                )
                res = lc.record(
                    mode,
                    p,
                    seconds=0,
                    at=(0.65,),
                    d0a0=1,
                    during=during,
                    label="s214-og25",
                    adjacent_stop=True,
                    split_stop=True,
                )
                require(
                    res["steps"]["start"] == res["steps"]["stop"] == "0x2001",
                    "REC/STOP",
                )
                return res
            finally:
                wait = lc.wait_preview(c, 12)
                save("idle", wait)
                if lc.load_state()["applied"]:
                    lc.revert(c)
                for kind, a, new, old, *_ in reversed(p["ops"]):
                    if kind != "prm" and c.word(a) == new:
                        c.write(lc.alias(a), pack(old))
                require(
                    all(
                        c.word(a) == old
                        for kind, a, _, old, *_ in p["ops"]
                        if kind != "prm"
                    ),
                    "profile restore",
                )
                j.restore()

    trial(folder, take, padded=True, before_probe=before)
    if rec:
        from s212_mov import dimensions

        path = download(folder, prev, save)
        save("geometry", dimensions(path))
        result = check(path, expected_size=SIZE)
        save("verified", result)
        require(result["rate"] == "25/1" and abs(result["delta"]) <= 1, "timing")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--camera", type=Path, required=True)
    ap.add_argument(
        "--record", action="store_true", help="disabled after the S214 STOP failure"
    )
    a = ap.parse_args()
    capture(a.camera, a.record)
