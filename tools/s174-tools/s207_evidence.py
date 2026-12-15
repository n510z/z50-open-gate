"""Recheck the original FAT MOV even when a later REC has failed."""

import json

from s185_movie import check
from s186_date import analyze, event_dates, native_dates_match
from s205_release import photo_exit, require
from s206_cycle import check_writes, correlate
from s207_repeat import decode, evaluate_pair, picture_clock, stalled


def run(folder, ffmpeg):
    tr = json.loads((folder / "trace.json").read_bytes())
    report = check(folder, ffmpeg)
    log = (folder / "devices.log").read_text(errors="replace")
    events = tr["events"]
    keys = [e for e in events if e.get("key_request", {}).get("key") == "rec"]
    require(tr.get("repeat_rec") and tr.get("sd_copy"), "Disposable pair only")
    summary = report["cycle"] = evaluate_pair(folder, tr, report)
    report["qemu"] = tr["provenance"]["qemu"]["sha256"]
    report["lab"] = tr["uhd25"]["lab_sha256"]
    report["lv_returns"] = tr.get("lv_returns", [])
    report["pending_on_keys"] = [r["stop_count"] for r in keys]
    if tr["uhd25"]["profile"] == "lab-shadow-4176":
        report["photo_exit"] = photo_exit(tr)
        if not report["photo_exit"]["confirmed"] or not tr["uhd25"].get("restored_inputs"):
            summary["passed"] = False
            summary["failures"].append("photo_memory_not_restored")
    if tr.get("selector_cycle"):
        report["selector_observed"] = tr.get("selector_observed", [])
    if tr.get("ready_timed_out"):
        report["ready_timed_out"] = True
    if len(keys) == 3 and len(tr.get("lv_returns", [])) == 1 and len(report["movies"]) == 1:
        samples = [e for e in events if e["name"] == "sample" and e["t"] > keys[2]["t"]]
        report["second_attempt"] = {
            "stalled": stalled(samples),
            "samples": len(samples),
            "watchdog": tr.get("second_start_stall_s"),
            "pending_at_end": events[-1]["stop_count"],
            "last_state": events[-1]["svc15"][2:4],
            "last_queue": events[-1]["queue"],
            "last_prep": events[-1]["prep"],
            "submitted": events[-1]["submitted"],
            "allocated": events[-1]["allocated"],
        }
    if len(keys) in (2, 3) and len(tr.get("lv_returns", [])) == 1 and len(report["movies"]) == 1:
        first = events[: tr["lv_returns"][0]["event_count"]]
        fat = tr["fat"]["movies"][0]
        path = folder / fat["file"]
        m = report["movies"][0]
        count = m["decoded_frames"]
        fps = 40 if tr["uhd25"]["profile"] == "lab-uhd-40" else 25
        markers, samples = decode(path, fps, count)
        dates = event_dates(fat, first)
        dates.update(analyze(path))
        end = log.index("Z50_H264_STOP frames=")
        first_log = log[:end]
        dma = first_log.count("Z50_IIP_VIDEO_DMA ")
        before = first_log.split("Z50_CAPTURE_OBSERVE W 0x24070c00 size=4 value=0x00002000")[0].count(
            "Z50_IIP_VIDEO_DMA "
        )
        programmed = check_writes(first_log, dma)
        prefix = [r for r in first_log.splitlines() if r.startswith("Z50_IIP_VIDEO_DMA ")][:count]
        audit = correlate(first_log if count == dma else "\n".join(prefix), markers)
        report["first_clip"] = {
            "frames": count,
            "fps": fps,
            "pcm_pairs": samples,
            "dma": dma,
            "before_stop": before,
            "markers": markers,
            "audit": audit,
            "writes": programmed,
            "dates": native_dates_match(dates),
            "all_encoded_saved": count == dma,
        }
        if "Z50_H264_PICTURE " in first_log:
            report["first_clip"]["clock"] = picture_clock(first_log, fps, dma)
    (folder / "verified.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    cycle = run(args.folder, args.ffmpeg)["cycle"]
    print(json.dumps(cycle, indent=2))
    raise SystemExit(0 if cycle["passed"] else 1)
