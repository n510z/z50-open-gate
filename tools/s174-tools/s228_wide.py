"""S228/S229 WI 148. Guard ISP with bounded, reversible movie-list changes.

The resizer, IMP, RAW, pyramid and sensor window stay exactly as in the
camera-verified Guard (T1/T2 7/5 -> 4000 columns, IMP crop 3988x2656).
Camera fact S93 (emulator/docs/AGENTS.md, S125 report): any T2 +0x1a
(0x20069e7c) other than 4000 stops ISP frame-end bit 6, msg 0x4190008 is
never sent and C18C0650 grows faster than the IIP queue. S214 set T2 to 4200
with an uncalibrated b, one candidate for its +28 gap and STOP hang.
S229 keeps the Guard front end while changing the final resampling and WI frame.

S229: historical steps are retained for dry replay only after hardware
failures. Live captures require a checked mesh and 25p container row.

Steps:
  4096s  4096x2304, x=128, 34x19, pitch 4240. Diagnostic, 16:9.
  4096t  4096x2560, x=128, 34x21, pitch 4240. 16:10.
  4096m  4096x2688, x=128, 34x22. Reboot after 9 completions. Offline only.
  4224m  4224x2816, 35 x 23 mesh, pitch 4368, half width 2184, x=128.
         Camera cancelled. Invalid AVC from MB 256,0. Offline only.
  4224g  Negative control with unmodified 32-column template. Offline only.
  3968c  Rebooted despite pitch 3984. Offline only.
  s4320  3840x2560, back-end stride 4320 / 34-slot ring only (control).
         Camera 2026-12-15: IIP third queue 15, frames in flight 17 at
         +0.16 s, AVC 0 frames, camera rebooted after STOP.
  guard  3840x2560 Guard back end (ring 40, slot 15 418 368) with the S228
         telemetry: the baseline for queue depths in the first second.
  3984p  3984x2656 on the Guard back end: stock pitch 3984, offset_x 0
         (0x10127218 80 21 -> 00 21), plane 2672, slot 15 992 832, ring 39.
         The ring count is a literal (0x100AE42E): stock 60 x 13 028 352
         fills the stock pool 2D exactly, so there is no clamp to rely on.
  3968p  3968x2640, pitch 3984, offset 0: 3984p with the width cut to
         31 FRECT cells of 128 (camera 3984p: SL4/5 HSIZE 0..3983 with
         PHSZ 128/128 while FRECT ran 32 cells, IIP queue +24/s).
  4096p  4096x2736 (3988x2656 IMP upscaled 1.027/1.030), pitch 4096,
         offset 0, plane 2752, slot 16 932 864, ring 36. Every size stays
         at or below 4096: pitch, WI D08 width byte (0xFF) and 4096-wide RB maps.
         M10V also has a 3840 map. This is not a WI hardware limit.
  3984   3984x2656 with the S214 back end (stride 4320, offset 128, 34 slots)

S231 discriminating takes (WT or WV, 3D LUT disabled, see report 23):
  E1  guard --lean --wt25 --hold 10           S230 telemetry on the Guard geometry
                                              (S199: 60 s on the camera, unpolled).
  E2  4096t --lean --wt25 --hold 10 --gap 1.9 one S230 sample every ~2 s.
  4176   4176x2784, scaler step 0.955 (isotropic upscale, same field)

Abort rule (S228 revision). The camera S214 take already had IIP queue 20
and 28 frames pending at +0.14 s while AVC encoded, so queue depth in the
first second is not a fault. No STOP is sent before 1.0 s unless the
recorder reports an error. After that: REC != 1 or error, no encoder
attempt by 1.0 s or for 1 s, or pending > 60.
"""

import argparse
import json
import struct
import time
from pathlib import Path

import s201_capacity as capacity
from s190_uhd import BASE, checked
from s208_gate import inspect, trial
from s208_open import ActiveMode, guard, scratch_snapshot, tables
from s208_wi import Journal, c2, download, handles, lc, pack, require, wait_idle, wi
from s214_stop import sample
from s228_iipunits import movie_units

OUT = capacity.REPORTS / "s228-evidence"
S214_BACK = dict(pitch=4320, offset=128, ring=34)
STEPS = {
    "guard": dict(w=3840, h=2560, pitch=3984, offset=128, ring=40),
    # S229: reboot after STOP even with 3984 x 2564 SL. Offline replay only.
    "3968c": dict(w=3968, h=2560, pitch=3984, offset=0, ring=40),
    "4096s": dict(w=4096, h=2304, pitch=4240, offset=128, ring=36),
    "4096t": dict(w=4096, h=2560, pitch=4240, offset=128, ring=36),
    "4096m": dict(w=4096, h=2688, pitch=4240, offset=128, ring=36),
    "4224m": dict(w=4224, h=2816, pitch=4368, offset=128, ring=33),
    "4224g": dict(w=4224, h=2816, pitch=4368, offset=128, ring=33),
    "s4320": dict(w=3840, h=2560, **S214_BACK),
    "3984p": dict(w=3984, h=2656, pitch=3984, offset=0, ring=39),
    "3968p": dict(w=3968, h=2640, pitch=3984, offset=0, ring=39),
    "4096p": dict(w=4096, h=2736, pitch=4096, offset=0, ring=36),
    "3984": dict(w=3984, h=2656, **S214_BACK),
    "4176": dict(w=4176, h=2784, **S214_BACK),
}
OFFSET_SITE = 0x10127218  # movs r1, #0x80 -> descriptor +0x26 (x origin)
PLANE_PAIRS = (0x113694EC, 0x113694F0)
STRIDE_SITE = 0x1012721C
SRC = 0x100B2F54
SRC_WI = "09d0b1f5f06f02d0b1f5706f01d00470"
SRC_LAB_4176 = "09d041f25006b142264602d000bf0470"
REF_BASE, REF1 = 0xF5553400, 0xF236B000
REF1_END = 0xF4575C00


def min_battery():
    """Battery floor for experimental takes. Z50_MIN_BATTERY, default 40, never below 30."""
    import os
    return max(30, int(os.environ.get("Z50_MIN_BATTERY", "40")))


def movw(rd, imm):
    require(0 <= imm < 0x10000 and 0 <= rd < 13, "movw operand")
    hw1 = 0xF240 | ((imm >> 11) & 1) << 10 | imm >> 12
    hw2 = ((imm >> 8) & 7) << 12 | rd << 8 | (imm & 0xFF)
    return struct.pack("<2H", hw1, hw2)


def frame(w, h, pitch, offset):
    plane = h + 16
    require(w % 16 == 0 and h % 16 == 0 and 3840 <= w <= 4224 and plane >> 11 == 1, "size")
    require(offset + w <= pitch and pitch % 16 == 0 and offset % 2 == 0, "row overflow")
    hw2 = ((plane >> 8) & 7) << 12 | 2 << 8 | (plane & 0xFF)
    # Native layout (S227 replay of 0x101271c4): Y rows h+20, UV at 256, slot at 1 KiB.
    y = pitch * (h + 20)
    uv = (y + 255) & ~255
    slot = (uv + y // 2 + 1023) & ~1023
    return dict(plane=plane, desc=(c2.DESC_STOCK & 0xFFFF0000) | hw2, slot=slot, y=y, uv=uv)


def cmp_r1(imm):
    """cmp.w r1, #imm (T2) when imm is a rotated 8-bit modified immediate, else None."""
    for rot in range(8, 32):
        v = ((imm << rot) | (imm >> (32 - rot))) & 0xFFFFFFFF  # undo ROR rot
        if 0x80 <= v <= 0xFF:
            i, imm3, a = rot >> 4, (rot >> 1) & 7, rot & 1
            return struct.pack("<2H", 0xF1B1 | i << 10, imm3 << 12 | 0xF00 | a << 7 | (v & 0x7F))
    return None


def src_bytes(w):
    """Class 2 (4K buffers) for width w at 0x100B2F54.

    Stock: 1280 -> class 0, 3840 -> class 2, anything else -> class 1. The
    1920 compare is redundant (its branch and the fall-through both store
    class 1), so when w is encodable it is replaced by w -> class 2 and the
    3840 compare and r6 stay intact. Otherwise use the S214 lab template.
    """
    if w == 3840:
        return None
    cmp = cmp_r1(w)
    if cmp:
        stock = bytearray.fromhex(SRC_WI)
        require(bytes(stock[2:6]) == cmp_r1(0x780) and stock[6:8] == bytes([2, 0xD0])
                and bytes(stock[8:12]) == cmp_r1(0xF00), "stock class layout")
        stock[2:6] = cmp
        stock[6:8] = bytes([4, 0xD0])  # beq 0x100B2F66 (movs r1, #2)
        return bytes(stock)
    lab = bytearray.fromhex(SRC_LAB_4176)
    require(bytes(lab[2:6]) == movw(6, 4176), "lab class template")
    lab[2:6] = movw(6, w)
    return bytes(lab)


def plan(step):
    st = STEPS[step]
    w, h, pitch, offset = st["w"], st["h"], st["pitch"], st["offset"]
    f = frame(w, h, pitch, offset)
    total = capacity.PADDED_DESCS[45][1]
    ring = st["ring"]
    require(ring and ring * f["slot"] <= total, "explicit ring inside pool 2D")
    p = guard(lower_rate=step in ("guard", "3968c", "4224g", "4224m", "4096m", "4096s", "4096t"))
    name = p["name"]
    require(lc.PREVIEW_BY_PROFILE[name] == lc.WIDE_WORDS, "Guard preset")
    size = struct.pack("<2H", w, h)
    seen = set()
    ops = []
    for op in p["ops"]:
        if op[0] == "prm" and op[1] in (lc.PRM["size1"], lc.PRM["size2"]):
            require(op[2] == struct.pack("<2H", 3840, 2560) and op[3] == "size", "Guard size op")
            ops.append(("prm", op[1], size, "size"))
            seen.add(op[1])
        elif op[0] == "prm" and op[1] == lc.PRM["enc_w"]:
            require(op[2] == struct.pack("<2I", 3840, 2560), "Guard encoder op")
            ops.append(("prm", op[1], struct.pack("<2I", w, h), None))
            seen.add(op[1])
        else:
            ops.append(op)
    require(seen == {lc.PRM["size1"], lc.PRM["size2"], lc.PRM["enc_w"]}, "Guard PRM layout")
    p = dict(p, name=f"c2b-2688-2656-{w}x{h}-s26-i2-p670-x3-s228", ops=ops)
    require(
        tuple(op[1] for op in ops if op[0] != "prm") == lc.WIDE_WORDS + lc.MOVIE_WORDS, "split order"
    )
    geo, pyr = tables()
    geo = bytearray(geo)
    for a in PLANE_PAIRS:
        off = a - c2.GEO_LO
        require(struct.unpack_from("<2H", geo, off) == (c2.ENC_STRIDE, 2576), "Guard plane pair")
        struct.pack_into("<2H", geo, off, pitch, f["plane"])
    require(
        wi(c2.RING_SITE, 4) == pack(0x213CB929)
        and wi(STRIDE_SITE, 4) == movw(0, c2.ENC_STRIDE)
        and wi(OFFSET_SITE, 2) == bytes([0x80, 0x21])
        and wi(c2.DESC_SITE, 4) == pack(c2.DESC_STOCK)
        and wi(c2.SLOT_LIT, 4) == pack(c2.SLOT_STOCK)
        and wi(SRC, 16).hex() == SRC_WI,
        "WI back-end sites",
    )
    code = [(c2.RING_SITE, wi(c2.RING_SITE, 4), pack(0x2100B929 | ring << 16))]
    if pitch != c2.ENC_STRIDE:
        code.append((STRIDE_SITE, wi(STRIDE_SITE, 4), movw(0, pitch)))
    if offset != 128:
        # 4-byte journal word: movs r1, #offset; strh r1, [r4, #0x26]
        site = wi(OFFSET_SITE, 4)
        code.append((OFFSET_SITE, site, bytes([offset, 0x21]) + site[2:]))
    code += [
        (c2.DESC_SITE, wi(c2.DESC_SITE, 4), pack(f["desc"])),
        (c2.SLOT_LIT, wi(c2.SLOT_LIT, 4), pack(f["slot"])),
    ]
    if src_bytes(w):
        code.append((SRC, wi(SRC, 16), src_bytes(w)))
    require(all(a % 4 == 0 and len(n) == len(o) and len(n) % 4 == 0 for a, o, n in code), "journal words")
    if step == "4176":
        lab = checked(capacity.RESERVE_LAB / "uhd25.lab", capacity.RESERVE_SHA)
        for a, _, new in code:
            require(bytes(lab[a - BASE : a - BASE + len(new)]) == new, f"4176 lab {a:#x}")
        for a in PLANE_PAIRS:
            require(lab[a - BASE : a - BASE + 4] == geo[a - c2.GEO_LO : a - c2.GEO_LO + 4], "lab plane")
    ref = max(pitch, w + 144) * h * 3 // 2
    require(ref <= c2.REF_REGION and REF1 + ref <= REF1_END, "references")
    require(ring * f["slot"] <= total, "ring")
    return dict(w=w, h=h, pitch=pitch, offset=offset, ring=ring, frame=f, profile=p,
                geo=bytes(geo), pyr=pyr, code=code, ref=ref)


def bounds(state, pl):
    pools = state["pools"]
    capacity.check_pools(pools, capacity.PADDED_DESCS)
    capacity.check_child(state["child"], 3, True)
    f, w, h = pl["frame"], pl["w"], pl["h"]
    pitch, offset = pl["pitch"], pl["offset"]
    margins = {
        "imp": pools[27][3] - 4000 * 2660 * 2,
        "pyramid": state["child"]["slot"] - (4512 * 670 + 1504 * 335),
        "ring": pools[45][2] - pl["ring"] * f["slot"],
        "luma": f["uv"] - (offset + (h - 1) * pitch + w),
        "chroma": f["slot"] - (offset + f["uv"] + (h // 2 - 1) * pitch + w),
        "row": pitch - offset - w,
        # A producer that kept a stale +128 origin would still stay inside the plane.
        "luma_stale128": f["uv"] - (128 + (h - 1) * pitch + w),
        "secondary": pools[46][3] - 2 * f["y"],
        "ref0": c2.REF_REGION - pl["ref"],
        "ref1": REF1_END - REF1 - pl["ref"],
    }
    require(min(margins.values()) >= 0, f"out of bounds {margins}")
    return margins


def staged(c, state, baseline, pl, save):
    from s229_mesh import assess
    save("margins", {**bounds(state, pl), "mesh": assess(pl)})
    require(c.prop(0xD0A0) == 1 and c.prop(0xD0A7) == 0 and c.prop(0x5001) >= min_battery(), "not 4K25 MOV")
    require(c.words(0xC18FA850, 8) == list(capacity.ROW5) and c.word(lc.P) == state["prm"] != lc.P_MAGIC,
            "ISP busy")
    for a, n in [(0x101271C4, 0x70), (0x100B2E3A, 64), (0x100B2F40, 76), (0x102939F0, 88),
                 (c2.RING_SITE, 4), (c2.SLOT_LIT, 4)]:
        require(c.read(a, n) == wi(a, n), f"WI mismatch {a:#x}")
    for kind, a, new, old, *_ in pl["profile"]["ops"]:
        if kind != "prm":
            require(c.word(a) == c.word(lc.alias(a)) == old, f"changed {a:#x}")
    j = Journal(c, save)
    if any(op[0] == "prm" and op[1] == 0xA00 for op in pl["profile"]["ops"]):
        for a, n in ((0x11E159E8, 94), (0x11E15E88, 84), (0x11E13096, 54)):
            require(c.read(a, n) == wi(a, n), "WI 25p policy")
        require(c.words(0x10645A04, 7) == [0x08700C90, 25000, 1000, 0, 0xC0001, 180000000, 150000000],
                "WI 25p row")
        j.add(0x10645A04, pack(0x08700C90), pack(0x08700F00))
    for a, b in [(c2.GEO_RAM, pl["geo"]), (c2.PYR_RAM, pl["pyr"]), (lc.P, bytes(lc.P_SIZE))]:
        require(c.read(a, len(b)) == baseline[a], "scratch changed")
        j.add(a, baseline[a], b)
    for a, old, new in pl["code"]:
        j.add(a, old, new, True)
    require(all(j.matches(a, b, old) for a, b, old, _, _ in j.rows), "journal mismatch")
    return j


def fast_telemetry(c):
    # Avoid dozens of per-word EVF queries during an experimental take.
    return dict(status=lc.preview_state(c), avc=c.words(0xC180A808,2),
                lists=[c.word(0xC233F2A8+i*32) for i in range(3)],
                pending=c.word(0xC18C0650),mov=c.words(0xC1F77890,3))


def telemetry(c):
    v = sample(c.words)
    v["lists"] = c.words(0xC233F2A8, 17)[::8]
    v["status"] = lc.preview_state(c)
    v["avc"] = c.words(0xC180A808, 2)
    v["rings"] = c.words(0xC1D774BC, 2) + c.words(0xC1D77508, 2)
    v["pending"] = c.word(0xC18C0650)
    v["mov"] = c.words(0xC1F77890, 3)
    v["balances"] = c.words(0xc18908c8,4)[::3]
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


def verdict(rows):
    """Fault on the sampled rows (revised in S228). Returns a reason or None."""
    t, last = rows[-1]
    st = last["status"]
    if st["error"]:
        return f"recorder error {st}"
    if t < 1.0:
        return None
    if st["rec"] != 1:
        return f"recorder state {st}"
    if last["lists"][-1] > 15 and not last["avc"][1]:
        return "IIP backlog without a completed picture"
    if last["avc"][0] == 0:
        return "no encoder attempt by 1 s"
    if last["pending"] > 60:
        return f"pending {last['pending']} lists {last['lists']}"
    older = [r for r in rows if t - r[0] >= 1.0]
    if older and older[-1][1]["avc"][0] == last["avc"][0]:
        return "no encoder attempts for 1 s"
    return None


def check_args(step, hold, *, lean=False, wt25=False, nr_off=False, rate40=False, gap=0.38, long=False):
    """Argument rules only, no device access (S231 adds guard lean and --gap)."""
    require(not nr_off or wt25, "NR test requires WT25")
    require(step in ("guard","4096s","4096t"), "retired hardware profile, use --dry only")
    require(not (lean or wt25) or (step in ("guard","4096s","4096t") and lean), "S230 requires lean")
    require(not rate40 or (step=="4096t" and not nr_off), "rate40 requires 4096t alone")
    require(not nr_off or step=="4096t" or (step=="4096s" and lean and gap>=1.9), "NR test needs sparse 4096s or 4096t")
    # S239: allow temporary NR off on WT/WV only. Keep S234 limits and queue checks.
    require(not long or (step=="4096s" and lean and not rate40 and gap >= 1.9 and 12 < hold <= 60), "--long: 4096s --lean --gap>=1.9, 13..60 s")
    require(long or not lean or 1 <= hold <= 12, "lean take must be 1..12 s")
    require(gap == 0.38 or (lean and 0.38 < gap <= 2.0), "--gap requires --lean, 0.38..2.0 s")


def capture(folder, step, hold, *, lean=False, wt25=False, nr_off=False, rate40=False, gap=0.38, long=False):
    check_args(step, hold, lean=lean, wt25=wt25, nr_off=nr_off, rate40=rate40, gap=gap, long=long)
    from s229_width import MovieWidths, observe, producer, stock, validate_runtime
    pl = plan(step)
    if rate40:
        from s230_record import rate_test
        require(wt25 and not nr_off, "40 Mbps experiment requires WT without NR change")
        rate_check = rate_test(pl)
    wide = step != "guard"
    if wide:
        from s229_short import preflight
        require(1 <= hold <= (60 if long else 12), "diagnostic take too long")
        audit = preflight(step)
    from s229_mesh import assess
    assess(pl)
    lc.PREVIEW_BY_PROFILE[pl["profile"]["name"]] = lc.WIDE_WORDS
    baseline = {}
    prev = set()
    outcome = {}

    def save(name, v):
        with (folder / (name + ".json")).open("x") as f:
            json.dump(v, f, indent=2)
        print(name, flush=True)

    def before(c):
        baseline.update(scratch_snapshot(c))
        if wt25:
            from s230_record import movie_events
            save("events-before", movie_events(c))
        if rate40:
            save("rate-check",rate_check)
        if wide:
            save("preflight",audit)
            require(stock(observe(c)), "previous movie widths still present")

    def take(c, state):
        save("preview", inspect(c, state))
        prev.update(handles(c.cam))
        save("previous-handles", sorted(prev))
        j = staged(c, state, baseline, pl, save)
        widths = MovieWidths(c,save,pl["pitch"]) if wide else None
        p = pl["profile"]
        with (folder / "stop.jsonl").open("x", buffering=1) as fp:
            mode = ActiveMode(c)
            mode.cam = StopMonitor(c, fp)

            def during(_):
                if lean:
                    from s230_record import monitor
                    duration = min(2.0, hold) if "start_check" in outcome else hold
                    return monitor(c, pl, duration, outcome, save, folder, gap=gap)
                # at=() calls this immediately after REC acknowledgement.
                start = time.monotonic()
                rows = []
                data = None
                errors = 0
                with (folder / "record.jsonl").open("x", buffering=1) as f:
                    while time.monotonic() - start < hold:
                        if "short" not in outcome and time.monotonic() - start >= 0.12:
                            from s229_mesh import quick
                            shot = quick(c)
                            shot["producer"] = producer(c)
                            if wide:
                                from s229_frect import FIELDS
                                shot["movie_words"] = [c.words(a,2) for a,*_ in FIELDS]
                                shot["widths"] = [v[0] for v in shot["movie_words"]]
                                shot["states"] = [c.word(0x20100800+32*i) for i in (8,16,14,22,17,15)]
                                shot["status_raw"] = c.words(0x20100018,3)
                            outcome["short"] = round(time.monotonic()-start,3)
                            save("early", shot)
                            if wide:
                                try:
                                    validate_runtime(shot["widths"],pl["pitch"],pl["h"])
                                except ValueError as ex:
                                    outcome["abort"] = str(ex)
                                    break
                        try:
                            v = fast_telemetry(c) if wide else telemetry(c)
                        except ValueError as ex:  # stale RTOS event slot between two reads
                            errors += 1
                            f.write(json.dumps({"error": str(ex)}) + "\n")
                            if errors > 3:
                                outcome["abort"] = f"telemetry {ex}"
                                break
                            continue
                        rows.append([time.monotonic() - start, v])
                        f.write(json.dumps(rows[-1]) + "\n")
                        reason = verdict(rows)
                        if reason:
                            outcome["abort"] = reason
                            print("ABORT", reason, flush=True)
                            try:
                                save("iip-abort", movie_units(c.words))
                            except (OSError, RuntimeError, ValueError, lc.Fail) as ex:
                                outcome["iip_abort_error"] = str(ex)
                            break
                        t_measured = time.monotonic() - start
                        if "iip" not in outcome and v["status"]["prep"] == 3 and (not wide or t_measured >= 1.1):
                            outcome["iip"] = round(time.monotonic() - start, 3)
                            try:
                                save("iip-rec", movie_units(c.words))
                            except (OSError, RuntimeError, ValueError, lc.Fail) as ex:
                                outcome["iip_error"] = str(ex)
                        if data is None and time.monotonic() - start > (1.55 if wide else 0.8) and v["avc"][1] and v["lists"][-1] < 12:
                            data = c2.during(c)
                            data["producer"] = producer(c)
                            data.update(isp=c.words(0xC18FA850, 8), tg=c.word(0x2006123C))
                            save("during", data)
                        time.sleep(0.12)
                outcome["samples"] = len(rows)
                return data and {k: data.get(k) for k in ("coded", "refs")}

            try:
                if wt25 and nr_off and step=="4096s":
                    from s230_record import movie_events
                    # Let pending mode/settings changes drain before arming the recording geometry.
                    time.sleep(1)
                    save("events-settled",movie_events(c))
                    settled=lc.wait_preview(c)
                    prohibit=c.prop(0xd0a4)
                    save("ready",dict(preview=settled,prohibit=prohibit))
                    require(prohibit==0 and c.prop(0xd1f0)==1, "movie recording prohibited")
                j.apply()
                if wide:
                    widths.apply()
                require(c.prop(0x5001) >= min_battery() and not c.word(0xC24DFB0C) and c.word(0x2006123C) == 3780,
                        "not ready")
                from s230_record import resolve
                res = lc.record(mode, p, seconds=0, at=(), d0a0=1, during=during,
                                label=f"s228-{step}", adjacent_stop=True, split_stop=True,
                                resolve_start=(lambda c: resolve(c,outcome)) if wt25 else None)
                outcome["steps"] = res["steps"]
                # A rejected STOP still leaves a useful MOV. Verify rollback
                # and preserve that file before failing the acceptance gate.
                if wt25 and "start_check" in outcome:
                    require(res["steps"]["start"] == "0xa004", "unexpected REC status")
                elif lean and res["steps"]["start"] == "0x2001" and res["steps"]["stop"] == "0xa004":
                    outcome["abort"] = outcome.get("abort") or "STOP invalid state"
                else:
                    require(res["steps"]["start"] == res["steps"]["stop"] == "0x2001", "REC/STOP")
                return res
            finally:
                save("outcome", outcome)
                wait_idle(c)
                save("idle", lc.wait_preview(c, 12))
                if lc.load_state()["applied"]:
                    lc.revert(c)
                for kind, a, new, old, *_ in reversed(p["ops"]):
                    if kind != "prm" and c.word(a) == new:
                        c.write(lc.alias(a), pack(old))
                require(all(c.word(a) == old for kind, a, _, old, *_ in p["ops"] if kind != "prm"),
                        "profile restore")
                try:
                    if wide:
                        widths.restore()
                finally:
                    j.restore()
                time.sleep(0.3)
                if wt25:
                    from s230_record import movie_events
                    save("events-after",movie_events(c))

    try:
        trial(folder, take, padded=True, before_probe=before, wt25=wt25, nr_off=nr_off)
    finally:
        if lean:
            from s230_record import flush
            flush(folder, outcome, save)
    from s206_verify import check
    from s212_mov import dimensions

    require(outcome.get("steps",{}).get("start_observed") not in ("idle","closing"),
            "start was rejected, no active take")
    path = download(folder, prev, save)
    geometry = dimensions(path)
    save("geometry", geometry)
    require(geometry["geometry_equal"], "MOV tkhd/avc1 and decoded AVC disagree")
    result = check(path, expected_size=(pl["w"], pl["h"]))
    if lean:
        save("decoded", result)
    require(result["rate"] == "25/1" and abs(result["delta"]) <= 1, "timing")
    require(not outcome.get("abort") and result["frames"] >= int(hold * 25) - 2, "short or aborted")
    require(result["channels"] == 2 and result["rate_hz"] == 48000, "audio")
    if wide:
        from s229_planes import slots
        ring = json.loads((folder/"expanded.json").read_bytes())["pools"]["45"][1:3]
        save("slots",slots(pl,ring,json.loads((folder/"during.json").read_bytes())))
    save("verified", result)
    return result


def dry(step):
    pl = plan(step)
    out = dict(
        step=step,
        size=[pl["w"], pl["h"]],
        frame={k: (hex(v) if k == "desc" else v) for k, v in pl["frame"].items()},
        ref=pl["ref"],
        profile=pl["profile"]["name"],
        prm={hex(op[1]): op[2].hex() for op in pl["profile"]["ops"] if op[0] == "prm"
             and op[1] in (lc.PRM["size1"], lc.PRM["size2"], lc.PRM["enc_w"])},
        code=[dict(addr=hex(a), old=o.hex(), new=n.hex()) for a, o, n in pl["code"]],
        geo_pairs={hex(a): struct.unpack_from("<2H", pl["geo"], a - c2.GEO_LO) for a in PLANE_PAIRS},
        pitch=pl["pitch"],
        offset=pl["offset"],
        ring=dict(slots=pl["ring"], bytes=pl["ring"] * pl["frame"]["slot"],
                  pool45=capacity.PADDED_DESCS[45][1]),
    )
    try:
        import capstone

        md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
        for row in out["code"]:
            a = int(row["addr"], 16)
            if a not in (c2.SLOT_LIT,):
                for k in ("old", "new"):
                    row[k + "_asm"] = "; ".join(
                        f"{i.mnemonic} {i.op_str}" for i in md.disasm(bytes.fromhex(row[k]), a))
    except ImportError:
        pass
    if step in ("4096s","4096t","4096m","4224m"):
        from s229_frect import fields
        out['movie_fields'] = [dict(address=hex(a),mask=hex(m),value=hex(v)) for a,_,m,v in fields(pl["pitch"])]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=list(STEPS))
    ap.add_argument("--camera", type=Path, help="new evidence folder; omit for --dry")
    ap.add_argument("--hold", type=float, default=6.0, help="seconds of REC when healthy")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--lean", action="store_true", help="S230 bounded polling (4096s, 4096t, guard)")
    ap.add_argument("--wt25", action="store_true", help="S230 verified WT or WV on 4K25, requires --lean")
    ap.add_argument("--gap", type=float, default=0.38, help="lean: sleep after each sample, s (E2: 1.9)")
    ap.add_argument("--nr-off", action="store_true", help="WT25 experiment, temporarily disable high ISO NR")
    ap.add_argument("--rate40", action="store_true", help="WT25 diagnostic with 48/40 Mbps limits")
    ap.add_argument("--long", action="store_true", help="S234: 4096s only, 13..60 s, needs --lean --gap 1.9")
    ap.add_argument("--min-battery", type=int, default=40, help="battery floor for this take (30..100)")
    a = ap.parse_args()
    require(30 <= a.min_battery <= 100, "--min-battery 30..100")
    import os
    os.environ["Z50_MIN_BATTERY"] = str(a.min_battery)
    if a.dry:
        print(json.dumps(dry(a.step), indent=1))
    else:
        require(a.camera is not None and 1.0 <= a.hold <= (60.0 if a.long else 12.0), "--camera and 1..12 s hold (--long: 13..60)")
        capture(a.camera, a.step, a.hold, lean=a.lean, wt25=a.wt25, nr_off=a.nr_off,rate40=a.rate40,gap=a.gap,long=a.long)
