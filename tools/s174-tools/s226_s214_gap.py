"""S226. Offline forensic verification of the S214 +28 counter gap and 0x24070D08 width wrap.

Executes real Nikon Z50 C2.60 WI (EG1630WI.BIN) code paths in Unicorn without USB or
camera writes, and cross-checks against the archived physical S214 telemetry
(record.jsonl, stop.jsonl).
"""

import json
import sys
from pathlib import Path
from statistics import linear_regression

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1

from s198_refs import RAM, REPORTS, ROOT, WI, Context, checked
from s213_queue import MSG, PENDING, Q, require

OUT = REPORTS / "s227-evidence"
S214_DIR = REPORTS / "s214-evidence/take25"


def load_s214_samples():
    rec_rows = [
        json.loads(ln)
        for ln in (S214_DIR / "record.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    stop_rows = [
        json.loads(ln)
        for ln in (S214_DIR / "stop.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    require(len(rec_rows) == 1 and isinstance(rec_rows[0], list), "expected 1 REC row")
    require(isinstance(stop_rows[-1], dict) and "error" in stop_rows[-1], "expected USB error end")
    return rec_rows[0], stop_rows[:-1], stop_rows[-1]["error"]


def analyze_s214_telemetry():
    rec, stops, usb_error = load_s214_samples()
    all_rows = [("REC", rec[0], rec[1])] + [("STOP", t, d) for t, d in stops]

    # State snapshots are not a trace of task execution or callback delivery.
    workers_0 = rec[1]["workers"]
    req_0 = rec[1]["request"]
    frozen_workers = all(d["workers"] == workers_0 for _, _, d in all_rows)
    frozen_request = all(d["request"] == req_0 for _, _, d in all_rows)

    # A small difference cannot identify individual counter writes between polls.
    p_minus_s = [d["pending"] - d["status"]["sequence"] for _, _, d in all_rows]
    # Check live IIP dequeue events (d_iip < 0 while d_pending == 0)
    live_dequeues = []
    for i in range(1, len(stops)):
        t0, d0 = stops[i - 1]
        t1, d1 = stops[i]
        if d1["lists"][2] < d0["lists"][2] and d1["pending"] == d0["pending"]:
            live_dequeues.append(
                {
                    "t0": round(t0, 3),
                    "t1": round(t1, 3),
                    "seq": [d0["status"]["sequence"], d1["status"]["sequence"]],
                    "pending": [d0["pending"], d1["pending"]],
                    "iip": [d0["lists"][2], d1["lists"][2]],
                    "gap": [d0["pending"] - d0["lists"][2], d1["pending"] - d1["lists"][2]],
                }
            )

    # Check poll-order inversion artifacts (d_iip > d_pending because lists is read before pending)
    poll_inversions = []
    for i in range(1, len(stops)):
        t0, d0 = stops[i - 1]
        t1, d1 = stops[i]
        dp = d1["pending"] - d0["pending"]
        di = d1["lists"][2] - d0["lists"][2]
        if di > dp:
            poll_inversions.append(
                {
                    "t0": round(t0, 3),
                    "t1": round(t1, 3),
                    "d_pending": dp,
                    "d_iip": di,
                    "gap": [d0["pending"] - d0["lists"][2], d1["pending"] - d1["lists"][2]],
                }
            )

    # OLS slopes over post-STOP window
    ts = [t for t, _ in stops]
    slopes = {}
    for name, fn in [
        ("sequence", lambda d: d["status"]["sequence"]),
        ("pending", lambda d: d["pending"]),
        ("iip", lambda d: d["lists"][2]),
        ("pending_minus_iip", lambda d: d["pending"] - d["lists"][2]),
        ("attempt", lambda d: d["avc"][0]),
        ("output_notification", lambda d: d["avc"][1]),
        ("mov_frames", lambda d: d["mov"][0]),
    ]:
        slopes[name] = round(linear_regression(ts, [fn(d) for _, d in stops]).slope, 6)

    # Check exact MOV audio samples per frame (48000 / 25 = 1920)
    mov_ratios = [
        d["mov"][1] / d["mov"][0] for _, d in stops if d["mov"][0] > 0
    ]

    # Check IIP eventflag bit-30 oscillation (0x65600000 vs 0x25600000)
    iip_patterns = sorted({hex(d["events"]["iip"]["pattern"]) for _, _, d in all_rows})

    return {
        "samples_total": len(all_rows),
        "frozen_workers_all_26": frozen_workers,
        "frozen_request_all_26": frozen_request,
        "pending_minus_sequence_values": sorted(set(p_minus_s)),
        "pending_minus_sequence_hist": {
            str(k): p_minus_s.count(k) for k in sorted(set(p_minus_s))
        },
        "zero_pending_decrements_consistent": set(p_minus_s) <= {3, 4},
        "queue_drops_with_unchanged_sampled_pending": live_dequeues,
        "sequential_usb_poll_inversions": poll_inversions,
        "ols_rates_hz": slopes,
        "inverse_gap_slope_s_per_count": round(1.0 / slopes["pending_minus_iip"], 4),
        "decrement_count_observed": None,
        "mov_audio_stereo_pairs_per_frame": sorted(set(mov_ratios)),
        "iip_eventflag_patterns": iip_patterns,
        "final_pending_before_usb_loss": stops[-1][1]["pending"],
        "usb_error": usb_error,
    }


def _make_wi_queue_harness(c, pool_cap=160):
    """Reset native WI list/counter state on an existing Unicorn Context."""
    for addr in [Q, PENDING, 0xC1890930, 0xD038C000]:
        c.map(addr, 4096)
    c.word(0xD038C000, 0)
    c.word(PENDING, 0)
    c.word(0xC1890930, 0x1E0200)
    c.word(0xC1890940, 0x10142343)

    notifications = []
    freed = []

    if not getattr(c, "_s226_hooked", False):
        c._s226_notifications = notifications
        c._s226_freed = freed

        def service(u, pc, size, unused):
            a = u.reg_read(UC_ARM_REG_R0)
            if pc == 0x10142342:
                c._s226_notifications.append((a, u.reg_read(UC_ARM_REG_R1)))
            if pc == 0x1017235A:
                c._s226_freed.append(a)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

        for pc in (0x10172F44, 0x10172F5A, 0x10172F3E, 0x1017235A, 0x10142342):
            c.u.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
        c._s226_hooked = True
    else:
        c._s226_notifications.clear()
        c._s226_freed.clear()
        notifications = c._s226_notifications
        freed = c._s226_freed

    c.call(0x10171FA8, (Q,))
    pool = RAM + 0x10000
    c.word(Q + 12, pool_cap)
    c.word(Q + 16, pool)
    for i in range(pool_cap):
        node = pool + 12 * i
        c.call(0x100DAC24, (node,))
        c.call(0x100DAC7E, (Q + 20, node))

    def refs(i):
        base = RAM + 0x18000 + i * 0x100
        return base, base + 0x20, base + 0xA0

    def alloc_and_submit(i):
        job, obj, rec = refs(i)
        c.word(job, obj)
        c.word(obj + 12, rec)
        c.word(obj + 0x6C, 4)
        c.word(rec, i + 1)
        c.word(rec + 12, 0)
        c.call(0x10149632)  # INC C18C0650
        c.call(0x10149754, (rec, 1))  # SET bit 1 (FrontEndService)
        c.call(0x10149754, (rec, 2))  # SET bit 2 (IIP)
        require(c.call(0x101720C6, (Q, job)) != 0, "IIP enqueue failed")

    def iip_finish(i, *, defer_callback=False):
        job, obj, rec = refs(i)
        before = len(notifications)
        c.call(0x1020CC66, (0, job), limit=4000)
        require(notifications[before:] == [(MSG, rec)], "missing 0x41a0040")
        if defer_callback:
            return rec
        remain = c.call(0x1014903A, (rec, 2))  # CLEAR bit 2
        if remain == 0:
            c.call(0x1014900A)  # DEC C18C0650
        return remain

    def fe_finish(i):
        _, _, rec = refs(i)
        remain = c.call(0x1014903A, (rec, 1))  # CLEAR bit 1
        if remain == 0:
            c.call(0x1014900A)  # DEC C18C0650
        return remain

    def counts():
        p = c.read_word(PENDING)
        q = c.read_word(Q + 8)
        return {"pending": p, "iip": q, "gap": p - q}

    return c, alloc_and_submit, iip_finish, fe_finish, counts


def simulate_models_in_unicorn(image):
    """Run Models A, B, and C natively on EG1630WI.BIN and compare against S214."""
    ctx = Context(image)
    # Model A: Slow IIP only (4.87 Hz alloc, 1.0 Hz IIP finish, bit 1 releases normally)
    _, alloc_a, iip_a, fe_a, cnt_a = _make_wi_queue_harness(ctx)
    iip_done_a = 0
    for seq in range(1, 127):
        alloc_a(seq - 1)
        fe_a(seq - 1)  # FrontEndService releases bit 1 promptly
        if seq % 5 == 0 and iip_done_a < seq:
            iip_a(iip_done_a)
            iip_done_a += 1
    res_a = cnt_a()

    # Model B: Bit 1 (FrontEndService) stalled/leaked; IIP dequeues ~1/5 of jobs (1.0 Hz)
    # Seed 3 pre-existing descriptors (matching S214 pending - sequence == 3)
    _, alloc_b, iip_b, fe_b, cnt_b = _make_wi_queue_harness(ctx)
    for pre in range(3):
        alloc_b(pre)
    # Match exact S214 milestones: seq=25 (8 dequeued), seq=74 (18 dequeued), seq=123 (28 dequeued)
    # Total allocated = 3 + 123 = 126; total dequeued by IIP = 28 (with bit 1 still set!)
    iip_done_b = 0
    milestones = {}
    target_dequeues = {25: 8, 74: 18, 123: 28}
    for seq in range(1, 124):
        alloc_b(2 + seq)
        # Dequeue smoothly to hit S214 observed schedule (~1 per 5 jobs after initial 8)
        want = 8 + ((seq - 25) * 10 // 49) if seq >= 25 else (seq * 8 // 25)
        while iip_done_b < want:
            remain = iip_b(iip_done_b)
            require(remain == 1, "bit 1 must remain set in Model B")
            iip_done_b += 1
        if seq in target_dequeues:
            snap = cnt_b()
            snap["sequence"] = seq
            snap["pending_minus_sequence"] = snap["pending"] - seq
            milestones[f"seq_{seq}"] = snap
    res_b = cnt_b()
    require(milestones["seq_25"] == {"pending": 28, "iip": 20, "gap": 8, "sequence": 25, "pending_minus_sequence": 3}, "Model B seq 25 mismatch")
    require(milestones["seq_74"] == {"pending": 77, "iip": 59, "gap": 18, "sequence": 74, "pending_minus_sequence": 3}, "Model B seq 74 mismatch")
    require(milestones["seq_123"] == {"pending": 126, "iip": 98, "gap": 28, "sequence": 123, "pending_minus_sequence": 3}, "Model B seq 123 mismatch")

    # Model C: Bounded bit-1 delay (lags by 5 jobs behind IIP finish, then releases)
    _, alloc_c, iip_c, fe_c, cnt_c = _make_wi_queue_harness(ctx)
    iip_done_c = 0
    fe_done_c = 0
    max_gap_c = 0
    for seq in range(1, 124):
        alloc_c(seq - 1)
        if seq % 5 == 0:
            iip_c(iip_done_c)
            iip_done_c += 1
        while fe_done_c + 5 < iip_done_c:
            fe_c(fe_done_c)
            fe_done_c += 1
        max_gap_c = max(max_gap_c, cnt_c()["gap"])
    res_c = dict(cnt_c(), max_gap=max_gap_c)

    return {
        "model_A_slow_iip_only": {
            "final": res_a,
            "matches_s214_gap_28": res_a["gap"] == 28,
            "verdict": "This specific immediate-release schedule produces no gap.",
        },
        "model_B_stalled_bit1_plus_1hz_iip_dequeue": {
            "milestones": milestones,
            "final": res_b,
            "fitted_milestones": True,
            "verdict": "Three target gaps fixed by construction. No observed owner masks or proof of causation.",
        },
        "model_C_bounded_bit1_delay": {
            "final": res_c,
            "matches_s214_gap_28": res_c["gap"] == 28,
            "verdict": "This schedule holds at most five owners. Longer finite delays are untested here.",
        },
    }


def check_d08_width_bitfield():
    """Assess the 8-bit interpretation only. Hardware input width is unmeasured."""
    # From Ghidra 104d5842_FUN_104d5842.c:74-81 & 104d5af8_FUN_104d5af8.c:46-54:
    #   local_48 = ((d08 & 0xffff) >> 8) + 1;
    #   size = (local_48 * ((d08 & 0xff) + 1) * 0x300) / 2;
    # And nikon-z50-h264.h:180:
    #   d08 = ((w_mb - 1) & 0xff) | (((h_mb - 1) & 0xff) << 8)
    rows = []
    for name, w, h in [
        ("UHD 4K (stock)", 3840, 2160),
        ("Guard Open Gate", 3840, 2560),
        ("S208 width1", 4080, 2720),
        ("Alt Open Gate 4096x2720", 4096, 2720),
        ("Alt Open Gate 4096x2736", 4096, 2736),
        ("S225 width probe 4176x1984", 4176, 1984),
        ("S225 width probe 4176x2176", 4176, 2176),
        ("S214 Open Gate 4176x2784", 4176, 2784),
    ]:
        w_mb = (w + 15) // 16
        h_mb = (h + 15) // 16
        true_yuv420 = w_mb * h_mb * 0x300 // 2
        d08_8bit = ((w_mb - 1) & 0xFF) | (((h_mb - 1) & 0xFF) << 8)
        decoded_w_mb = (d08_8bit & 0xFF) + 1
        decoded_h_mb = ((d08_8bit >> 8) & 0xFF) + 1
        computed_size = (decoded_h_mb * decoded_w_mb * 0x300) // 2
        rows.append(
            {
                "mode": name,
                "size": [w, h],
                "w_mb": w_mb,
                "h_mb": h_mb,
                "w_mb_minus_1_hex": hex(w_mb - 1),
                "overflows_8bit_w_mb": (w_mb - 1) > 0xFF,
                "d08_reg_8bit": hex(d08_8bit),
                "decoded_w_mb": decoded_w_mb,
                "true_yuv420_bytes": true_yuv420,
                "fun_104d5842_computed_bytes": computed_size,
                "size_match": computed_size == true_yuv420,
            }
        )
    return rows


def run_all(wi_path=None, *, out_dir=OUT):
    image = bytes(checked(wi_path or (ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"), WI))
    result = {
        "wi_sha256": WI,
        "scope": "Offline WI fragments, synthetic schedules, mocked services and conditional D08 arithmetic only.",
        "s214_physical_forensics": analyze_s214_telemetry(),
        "unicorn_models": simulate_models_in_unicorn(image),
        "avc_d08_8bit_width_check": check_d08_width_bitfield(),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "s214_gap_and_d08.json"
    out_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result, out_file


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    res, path = run_all(p)
    print("Saved:", path)
    print("S214 forensics:", json.dumps(res["s214_physical_forensics"], indent=2))
    print("Unicorn verdicts:")
    for k, v in res["unicorn_models"].items():
        print(" ", k, "->", v["verdict"])
    print("0x24070D08 width check:")
    for r in res["avc_d08_8bit_width_check"]:
        print(
            f"  {r['mode']:28s} w_mb={r['w_mb']:3d} ({r['w_mb_minus_1_hex']:>5s}) "
            f"overflow={str(r['overflows_8bit_w_mb']):5s} "
            f"computed={r['fun_104d5842_computed_bytes']:10d} vs true={r['true_yuv420_bytes']:10d}"
        )
