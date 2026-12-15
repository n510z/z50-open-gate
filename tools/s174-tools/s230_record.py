"""Bounded 4096t/guard telemetry. WT uses the same capture path but has a boot log.

S231: WV (SD-menu build on the same EG1630WO source) is accepted as well. It
differs from WT only at SD-menu hook sites and in the appended menu code, see
test_s230.test_wv_capture_path. Keep 3D LUT disabled for capture experiments.
"""
from contextlib import contextmanager
from functools import lru_cache
import json
import time

from s201_capacity import ROOT, BASE, require
from s190_uhd import checked
from s208_wi import lc, wi, pack, c2

WT = "966dd31db7cf4d93863477cdb3da2c784aa1e258298e9b797de8f08ed2a4d393"
WV = "a32200d50bb4201f164da28fdd436c4cd9ce2098017b7c9982fec2cd2d4003e8"
IMAGES = {"WT": ("open+lut/sd-menu-wt/out/EG1630WT.BIN", WT),
          "WV": ("open+lut/sd-menu-wv/out/EG1630WV.BIN", WV)}
# 12-byte live signatures. 0x100E1CE4..0x11E1DD00 are SD-menu hooks and tell
# WT and WV apart, the rest is shared.
SIGNATURES = (0x11387FF0, 0x100E1CE4, 0x103543C8, 0x1067CB30, 0x11E1C000,
              0x11E1DD00, 0x11E16714, 0x11E159E8, 0x11E18E00)
LOG = 0xD0388000
CAPACITY = 510
FIRST_SHARED = (lc.P - LOG - 128) // 64


def parse_events(data):
    # Nikon GetEventEx, compare libgphoto2 camlibs/ptp2/ptp-pack.c:2919.
    import struct
    require(len(data)>=2, "missing event count")
    count = int.from_bytes(data[:2],"little")
    events = []
    off = 4
    for _ in range(count):
        require(off+4 <= len(data), "short event header")
        code, n = struct.unpack_from("<HH",data,off)
        off += 4
        require(n <= 5 and off+4*n <= len(data), "short event data")
        args = list(struct.unpack_from(f"<{n}I",data,off))
        off += 4*n
        events.append(dict(code=hex(code),params=args))
    return events


def movie_events(c):
    data, resp = c.cam.read(0x941c)
    require(resp[0]==0x2001, "GetEventEx unavailable")
    return parse_events(data)


def resolve(c, outcome):
    """Classify WT's ambiguous start response before touching any live geometry."""
    trace = outcome["start_check"] = []
    outcome["abort"] = "REC returned 0xa004"
    for i in range(8):
        st = lc.preview_state(c)
        trace.append(st)
        if st["rec"] == 1:
            return "active"
        if st["rec"] == 2:
            return "closing"
        if i < 7:
            time.sleep(0.06)
    require(st["rec"] == 0 and not st["prep"] and st["mode"] == 25, "REC transition unresolved")
    return "idle"


def rate_test(pl):
    from s210_policy import probe
    rates = (48000000,40000000)
    result = probe(geometry=(4096,2560),wt=True,rates=rates)[-1]
    require(result["result"] == (4096,2560,25000,1000,0,1,12,*rates)
            and result["hits"] == 1, "unverified WT bitrate")
    ops = pl["profile"]["ops"]
    idx = [i for i,op in enumerate(ops) if op[:2] == ("prm",0xa00)]
    require(len(idx)==1 and ops[idx[0]][2] == pack(72000000,60000000,0), "unexpected PRM bitrate")
    ops[idx[0]] = ("prm",0xa00,pack(*rates,0),None)
    return result


def capture_ranges():
    # Include sensor latch and PRM1 operations. Do not infer compatibility
    # from FEE7: its version is shared by several different firmwares.
    return [(0x11E13000, 0x4978), (0x101271C4, 0x70), (0x100B2E3A, 64),
            (0x100B2F40, 76), (0x102939F0, 88), (0x10645A04, 28),
            (c2.GEO_LO, c2.GEO_HI-c2.GEO_LO), (c2.PYR_LO, c2.PYR_HI-c2.PYR_LO)]


@lru_cache(maxsize=None)
def firmware_image(name):
    path, sha = IMAGES[name]
    image = checked(ROOT / path, sha)
    for a, n in capture_ranges():
        require(image[a-BASE:a-BASE+n] == wi(a,n), f"{name} image mismatch {a:#x}")
    return image


def wt_image():
    return firmware_image("WT")


def identify(c):
    """Known capture firmware whose signatures the camera shows, else ValueError."""
    live = {a: c.read(a, 12) for a in SIGNATURES}
    for name in IMAGES:
        image = firmware_image(name)
        if all(live[a] == image[a-BASE:a-BASE+12] for a in SIGNATURES):
            return name
    image = wt_image()
    a = next(a for a in SIGNATURES if live[a] != image[a-BASE:a-BASE+12])
    raise ValueError(f"not WT or WV at {a:#x}")


def check_wt(c, *, paused=False, info=None):
    name = identify(c)
    if info is not None:
        info["firmware"] = name
    require(c.prop(0xD0A0) == 1 and c.prop(0xD1F0) == 0 and c.prop(0xD1A6) == 1
            and c.prop(0xD0A7) == 0 and c.prop(0xD1A2) == 0, "WT requires idle UHD25 MOV")
    lc.wait_preview(c)
    h = c.words(LOG, 6)
    require(h[0] == 0x35353153 and h[2] == CAPACITY and h[4:] == [64,2], "unknown boot recorder")
    require(h[1] >= CAPACITY if paused else 0 <= h[1] < FIRST_SHARED, "boot log overlaps PRM1")
    return h


@contextmanager
def reserve_scratch(c, save):
    # log156.c bumps HDR[1] but does not write records at indices >=510.
    # Keep all previously written entries. Calls while reserved are counted
    # as dropped by log156. Never roll back other counters or the whole header.
    info = {}
    h = check_wt(c, info=info)
    save("boot-log-before", h)
    if info:
        save("firmware", info)
    require(c.word(LOG+4) == h[1], "busy boot log")
    try:
        c.write(LOG+4, pack(CAPACITY))
        require(c.word(LOG+4) >= CAPACITY, "boot log reservation failed")
        yield
    finally:
        end = c.words(LOG, 6)
        require(end[0] == h[0] and end[2] == h[2] and end[4:] == h[4:], "logger changed")
        if end[1] >= CAPACITY:
            c.write(LOG+4, pack(h[1]))
        after = c.words(LOG, 6)
        save("boot-log-after", dict(reserved=end, restored=after))
        require(h[1] <= after[1] < FIRST_SHARED, "boot log cursor not restored")


def sample(c, start):
    # Never combine the sequential USB readings into a single time point.
    def read(a, n=1):
        val = c.words(a, n)
        stamps.append(round(time.monotonic()-start, 6))
        return val
    stamps = []
    rec, = read(0xC1816A40)
    error, = read(0xC24DFB0C)
    pending, = read(0xC18C0650)
    depth, = read(0xC233F2E8)
    avc = read(0xC180A808, 2)
    return [stamps[-1], dict(status=dict(rec=rec,error=error), pending=pending,
                            depth=depth, avc=avc, times=stamps)]


def verdict(rows):
    t, v = rows[-1]
    if v["status"]["error"] or v["status"]["rec"] == 2:
        return "recorder closing or error"
    if t < 1:
        return None
    if v["status"]["rec"] != 1:
        return "not recording"
    if not v["avc"][0] or (not v["avc"][1] and v["depth"] > 15):
        return "encoder unavailable"
    if max(v["pending"], v["depth"]) >= 11:
        return "backlog approaching DSC_0049"
    earlier = [p for stamp,p in rows if t-stamp >= 1]
    if earlier and earlier[-1]["avc"][0] == v["avc"][0]:
        return "no encoder progress"
    return None


def ring_snapshot(c, height, width=4096):
    # Read only the encoder inputs required by s229_planes.slots. Leave
    # scaler and command list dumps out of the timed recording interval.
    def read(ptr,n):
        require(c2.ok(ptr) and ptr % 4 == 0 and c2.ok(ptr+4*n-1), "invalid encoder pointer")
        return [hex(x) for x in c.words(ptr,n)]
    e = c.word(c2.REGIONS + 45*56 + 4)
    ptr, _, ctx = c.words(c2.ENC_PARAMS_PTR,3)
    require(c2.ok(ctx) and c2.ok(ptr), "encoder inactive")
    refs, data3, _, data5 = c.words(ctx+8,4)
    out = dict(regions_2d=[read(e,6)], refs=read(refs,4), input3=read(data3,22), input5=read(data5,22))
    # Same packed width/height lookup as c2.during, stop after the match.
    hw = []
    for off in range(0, 0x68, 4):
        hw.extend(x for v in c.words(ptr+4*off,4) for x in (v & 65535,v >> 16))
        if (width,height) in zip(hw,hw[1:]):
            out.update(coded=[width,height], size_probe_words=off+4)
            return out
    raise ValueError("expected encoder size absent")


def monitor(c, pl, hold, outcome, save, folder, gap=0.38):
    """S230 samples. gap = sleep after each sample (S231 E2: 1.9 s, one sample per ~2 s)."""
    from s229_width import observe, validate_runtime, stock
    from s229_planes import slots
    from s201_capacity import PADDED_DESCS
    start = time.monotonic()
    rows = []
    early = data = None
    outcome.update(hold=hold, telemetry="S230", order=["rec","error","pending","depth","avc"], gap=gap)
    try:
        time.sleep(0.14)
        early = dict(widths=observe(c))
        if pl["w"] == 3840:
            require(stock(early["widths"]), "guard requires stock movie widths")
        else:
            validate_runtime(early["widths"],pl["pitch"],pl["h"])
        while time.monotonic()-start < hold:
            rows.append(sample(c,start))
            reason = verdict(rows)
            if reason:
                outcome["abort"] = reason
                break
            t, v = rows[-1]
            if data is None and t >= 0.85 and v["avc"][1]:
                data = ring_snapshot(c,pl["h"],pl["w"])
                slots(pl,(PADDED_DESCS[45][4], PADDED_DESCS[45][1]),data)
            time.sleep(max(0,min(gap, hold-(time.monotonic()-start))))
        if data is None:
            outcome.setdefault("abort", "no input snapshot")
    finally:
        outcome.update(samples=len(rows), elapsed=time.monotonic()-start)
        # Flush after the paired stop. No shared-folder writes during REC.
        outcome["telemetry_data"] = dict(rows=rows,early=early,during=data)
    return data and dict(coded=data["coded"], refs=data["refs"])


def flush(folder, outcome, save):
    values = outcome.pop("telemetry_data", None)
    if values:
        with (folder/"record.jsonl").open("x") as fp:
            for row in values["rows"]:
                print(json.dumps(row), file=fp)
        for k in ("early","during"):
            if values[k] is not None:
                save(k, values[k])


@contextmanager
def noise_control(c, save):
    from s210_nr import NR, props
    check_wt(c)
    before = props(c)
    require(before[NR] == 2 and before[0xD314] == before[0xD0AF] == 0, "unexpected movie settings")
    save("nr-before", before)
    try:
        c.set_prop(NR,0)
        time.sleep(0.5)
        require(props(c) == {**before,NR:0}, "NR not isolated")
        yield
    finally:
        lc.wait_preview(c)
        if c.prop(NR) != before[NR]:
            c.set_prop(NR,before[NR])
        time.sleep(0.5)
        after = props(c)
        save("nr-after", after)
        require(after == before, "movie properties not restored")
