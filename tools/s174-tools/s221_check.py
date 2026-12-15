"""Re-decode S221 virtual MOVs and match every frame to WI, DMA and grid lifetimes."""

import hashlib
import json
from pathlib import Path

from s205_check import check
from s206_cycle import check_writes, correlate
from s207_repeat import boundaries, check_second_inputs, evaluate_pair, picture_clock
from s215_trace import limits, require
from s218_schedule import fields, programmed_inputs, recovery, transfers
from s220_grid import lifetime

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s221-evidence"


def address(row):
    return row["y"] + "/" + row["uv"]


def retirement(part, count, first_count):
    """After STOP1 only. Ignore the independent return to preview after STOP2."""
    part = part.split("Z50_H264_STOP ", 1)[0]
    before, stream = part.split("Z50_H264_TIMING ", 1)
    require("Z50_IIP_RETIRE " not in stream and "Z50_IIP_NEW_CAPTURE " not in stream, "late retirement")
    fresh = check_second_inputs(part, count)
    rows = list(fields(before, "Z50_IIP_RETIRE"))
    starts = list(fields(before, "Z50_IIP_NEW_CAPTURE"))
    ppc = [int(x["seq"]) for x in fields(before, "Z50_PPC_FRAME_START")]
    require(starts and rows and [int(x["seq"]) for x in starts] == ppc, "capture boundary")
    require(all(int(x["copied"]) == first_count for x in starts), "DMA count changed")
    for old in rows:
        require(
            int(old["old"]) <= int(old["seq"]) <= fresh["start_seq"]
            and int(old["seq"]) in ppc
            and int(old["order"]) < fresh["first_order"],
            "retired current picture",
        )
    retired = {address(x) for x in rows}
    reused = {address(x) for x in fields(stream, "Z50_IIP_VIDEO_DMA")} & retired
    return dict(
        fresh,
        retired_entries=len(rows),
        old_addresses=sorted(retired),
        reused_addresses=sorted(reused),
        preview_overwrites=len(
            list(fields(before.rsplit("Z50_PPC_FRAME_START ", 1)[0], "Z50_IIP_OVERWRITE"))
        ),
    )


def inspect(folder, fps, paired, guard, bursts=1):
    tr, mov = [json.loads((folder / (n + ".json")).read_bytes()) for n in ("trace", "movie")]
    log = (folder / "devices.log").read_text(errors="replace")
    require((tr["provenance"]["device_options"].get("Z50_IIP_EPOCH") == "1") == guard, "wrong guard")
    failures = mov["cycle"]["failures"]
    require(
        tr["provenance"]["device_options"].get("Z50_IIP_REC_BURSTS", "1") == str(bursts)
        and mov.get("iip_bursts", 1) == bursts, "wrong burst count"
    )
    test = limits(log, bursts)
    stress = test["divisor"] == 2
    require(
        test["complete"]
        and (test["divisor"] == 1 or stress)
        and ("diagnostic_fault_injection" in failures) == stress,
        "wrong stress fixture",
    )
    if not stress:
        require(
            not test["skipped"] and "Z50_IIP_RECOVER " not in log and mov["iip_schedule"] == "baseline",
            "unexpected recovery",
        )
    out = {
        "qemu_only": True,
        "fps": fps,
        "original_failures": failures,
        "clips": [],
        "schedule": test,
        "recovery": recovery(log, "late", bursts) if stress else None,
    }
    if paired:
        split, cut = boundaries(tr, mov, log)
        pair = evaluate_pair(folder, tr, mov)
        require(pair["delivery_verified"], str(pair["failures"]))
        out["reevaluated_pair_failures"] = pair["failures"]
        decoded = pair["clips"]
        parts = [(log[:cut], tr["events"][:split]), (log[cut:], tr["events"][split:])]
        require("Z50_IIP_RECOVER " not in parts[1][0], "unexpected second stress")
        if guard:
            require("Z50_IIP_NEW_CAPTURE " not in parts[0][0], "premature reset")
            out["restart"] = retirement(
                parts[1][0], len(decoded[1]["markers"]), len(decoded[0]["markers"])
            )
            out["restart"]["proof"] = decoded[1].get("slot_proof")
            if fps == 25:
                out["restart"]["stop"] = decoded[1]["stop"]
    else:
        decoded = [check(folder)]
        require(
            decoded[0]["failures"] == (["diagnostic_fault_injection"] if stress else [])
            and decoded[0]["native_config"]
            and tr["record_return_s"] == tr["events"][-1]["t"],
            "single MOV, clock or return",
        )
        # Keep polling jitter separate from the actual callback check below.
        out["guest_reads"] = decoded[0]["irq"]
        out["guest_within_1pct"] = decoded[0]["native_within_1pct"]
        parts = [(log, tr["events"])]
    offset = 0
    for i, ((part, events), c, n) in enumerate(zip(parts, decoded, mov["encoder_stops"], strict=True)):
        path = folder / tr["fat"]["movies"][i]["file"]
        require(
            hashlib.sha256(path.read_bytes()).hexdigest() == tr["fat"]["movies"][i]["sha256"],
            "changed MOV",
        )
        dma = correlate(part, c["markers"], dma_offset=offset)
        writes = check_writes(part, n)
        fifo = transfers(
            events, programmed_inputs(part), [3840, 2160, 3984] if fps == 40 else [4176, tr["uhd25"].get("width_control", 2784), 4320]
        )
        require(fifo["taken"] == len(fifo["rows"]), "cached WI input")
        writes.update(
            pushes=fifo["attempts"],
            fresh=fifo["taken"],
            max_delay_ticks=max(x["delay"] for x in fifo["rows"]),
        )
        clock = picture_clock(part, fps, n)
        require(
            len(c["markers"]) == n and not writes["duplicates"] and not clock["outside_1pct"], "delivery"
        )
        rows = list(fields(part, "Z50_IIP_VIDEO_DMA"))
        pre = []
        if i:
            second = check_second_inputs(part, n)
            pre = second["replaced_before_first_order"]
            out["warnings"] = [address(rows[k - 1]) for k in pre]
        require([x["frame"] for x in dma["anomalies"]] == pre, "unexplained input anomaly")
        height = tr["uhd25"].get("width_control", 2784)
        shape = (32, 18) if fps == 40 else (35, {2784: 23, 2176: 18, 1984: 17}[height])
        grid = lifetime(events, 20, shape=shape)
        del grid["rows"]
        out["clips"].append(
            {
                "frames": n,
                "seconds": n / fps,
                "pcm_pairs": c["pcm_pairs"],
                "clock": clock,
                "ordered_inputs": [int(rows[0]["order"]), int(rows[-1]["order"])],
                "pre_roll": pre,
                "preload": dma["unused_preloads"],
                "grid": grid,
                "wi": writes,
            }
        )
        offset += n
    return out


def compare_levels(folder, run):
    """Check only MaxFS and MaxMBPS, not full Annex A conformance."""
    import av

    from s213_guest import setup
    from s221_chroma import sps

    # FFmpeg libavcodec/h264_levels.c, H.264 table A-1.
    limits_by_id = {51: (36864, 983040), 52: (36864, 2073600), 60: (139264, 4177920)}

    def fits(code, mb, fps):
        max_fs, max_rate = limits_by_id[code]
        return mb <= max_fs and mb * fps <= max_rate

    actual = setup((folder / "devices.log").read_text(errors="replace"))
    result = []
    movies = sorted(folder.glob("fat-*.mov"))
    for path, guest, mb, fps, clip in zip(
        movies, actual["e34"], actual["c80"], actual["e0c"], run["clips"], strict=True
    ):
        with av.open(str(path)) as inp:
            v = inp.streams.video[0]
            profile, level, fmt, y, c = sps(v.codec_context.extradata)
            require(
                (profile, fmt, y, c) == (100, 1, 8, 8) and level == v.codec_context.extradata[3],
                "MOV SPS",
            )
            require(
                (v.width + 15) // 16 * ((v.height + 15) // 16) == mb
                and fps == v.average_rate == run["fps"]
                and clip["frames"] == v.frames,
                "AVC and MOV geometry",
            )

            result.append(
                {
                    "wi_level": guest,
                    "sps_level": level,
                    "macroblocks": mb,
                    "wi_size_rate_fit": fits(guest, mb, fps),
                    "stream_size_rate_fit": fits(level, mb, fps),
                }
            )
    return result


def summarize(runs):
    for control, test in [("wide", "guard25"), ("pair", "guard40")]:
        prior = set(runs[control]["warnings"])
        retired = set(runs[test]["restart"]["old_addresses"])
        runs[test]["previous_warning_addresses_retired"] = len(prior & retired)
        runs[test]["previous_warning_addresses_not_seen"] = sorted(prior - retired)
    for name, run in runs.items():
        run["avc_levels"] = compare_levels(OUT / name, run)
    (OUT / "validation.json").write_text(json.dumps(runs, indent=2) + "\n")


def main():
    runs = {}
    for fps, control, test, single in [
        (25, "wide", "guard25", "length25"),
        (40, "pair", "guard40", "long"),
    ]:
        for name in [control, test, single, f"base{fps}"]:
            run = inspect(OUT / name, fps, name != single, name not in (single, control))
            runs[name] = run
            (OUT / name / "audit.json").write_text(json.dumps(run, indent=2) + "\n")
            print(name, run["original_failures"], [c["frames"] for c in run["clips"]], flush=True)
    summarize(runs)


if __name__ == "__main__":
    main()
