"""Inspect a sustained QEMU run, preserving failures as well as timing windows."""

import json
import sys
from collections import Counter
from pathlib import Path

from s205_check import check
from s206_cycle import check_writes, correlate, read_jitter
from s207_repeat import picture_clock
from s215_trace import limits, require
from s218_schedule import fields, programmed_inputs, transfers
from s220_grid import lifetime
from s221_check import compare_levels


def ranges(values, fps):
    """Five-second windows including the partial STOP tail."""
    result = []
    for offset in range(0, len(values), 5 * fps):
        window = values[offset : offset + 5 * fps]
        result.append(
            {
                "first": offset + 1,
                "count": len(window),
                "min": min(window),
                "max": max(window),
                "mean": round(sum(window) / len(window), 3),
            }
        )
    return result


def inspect_run(folder):
    result = check(folder)
    fps = result["fps"]
    count = result["frames"]
    log = (folder / "devices.log").read_text(errors="replace")
    tr = json.loads((folder / "trace.json").read_bytes())
    mov = json.loads((folder / "movie.json").read_bytes())
    require(
        mov["iip_schedule"] == "baseline"
        and limits(log)["divisor"] == 1
        and limits(log)["complete"]
        and not limits(log)["skipped"]
        and "Z50_IIP_RECOVER " not in log,
        "not a baseline",
    )
    require(
        len(tr["fat"]["movies"]) == 1 and result["sha256"] == tr["fat"]["movies"][0]["sha256"],
        "MOV checksum",
    )
    dma = correlate(log, result["markers"])
    writes = check_writes(log, count)
    clock = picture_clock(log, fps, count)
    jitter = read_jitter(log, fps, count)
    pushes = transfers(
        tr["events"], programmed_inputs(log), [3840, 2160, 3984] if fps == 40 else [4176, 2784, 4320]
    )
    grid = lifetime(tr["events"], 20, shape=(32, 18) if fps == 40 else (35, 23))
    del grid["rows"]
    ages = [int(x["age"]) for x in fields(log, "Z50_IIP_VIDEO_DMA")]
    waits = pushes["rows"][:count]
    errors = result["failures"].copy()
    for ok, reason in [
        (count >= fps * 60, "short"),
        (result["movie_and_input_verified"] and result["native_config"], "MOV or cadence"),
        (not dma["anomalies"] and not writes["duplicates"], "input discontinuity"),
        (not any(x["cached"] for x in waits), "cached frame"),
        (not clock["outside_1pct"], "callback interval"),
        (tr.get("record_return_s") and mov["cycle"].get("idle_frame_advance"), "no LV return"),
        (
            not grid["released_by_finish"]
            and all(
                not r[k]
                for r in (grid["3"], grid["4"])
                for k in ("bad", "early", "changed_prefix", "changed_block")
            ),
            "grid reuse",
        ),
    ]:
        if not ok:
            errors.append(reason)
    out = {
        "qemu_only": True,
        "sha256": result["sha256"],
        "frames": count,
        "fps": fps,
        "seconds": count / fps,
        "pcm_pairs": result["pcm_pairs"],
        "clock": clock,
        "guest_status_reads": jitter,
        "dma": dma,
        "writes": writes,
        "grid": grid,
        "age_ticks": ranges(ages, fps),
        "choice_delay": dict(Counter(r.get("delay", "cached") for r in waits)),
        "cached": [x["index"] for x in waits if x["cached"]],
        "errors": errors,
        "levels": compare_levels(folder, {"clips": [result], "fps": fps}),
    }
    if fps == 25:
        from s205_release import audit
        from s206_stop import inspect_stop

        out["photo_memory_restored"] = mov["photo_exit"]["confirmed"]
        try:
            out["stop"] = inspect_stop(tr)
            out["released"] = audit(folder, folder / "release")["guest_released"]
            if out["stop"]["drain_gap"] or not out["released"] or not out["photo_memory_restored"]:
                errors.append("incomplete teardown")
        except ValueError as exc:
            errors.append(str(exc))
    (folder / "duration.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


if __name__ == "__main__":
    failed = False
    for path in sys.argv[1:]:
        data = inspect_run(Path(path))
        print(path, data["frames"], data["errors"], len(data["guest_status_reads"]["outliers"]))
        failed |= bool(data["errors"])
    sys.exit(int(failed))
