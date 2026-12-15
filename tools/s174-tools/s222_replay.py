"""Diagnose the failed S222 4176 restart without certifying the pair."""

import hashlib
import json

from s206_cycle import correlate
from s207_repeat import decode, picture_clock
from s215_trace import require
from s218_schedule import fields
from s222_bursts import OUT, windows


def diagnose(folder):
    tr = json.loads((folder / "trace.json").read_bytes())
    result = json.loads((folder / "movie.json").read_bytes())
    log = (folder / "devices.log").read_text(errors="replace")
    first, second, _ = log.split("Z50_H264_STOP ")
    count, failed = result["encoder_stops"]
    require(count > 0 and failed == 0 and tr["early_stop"], "not a failed restart")
    first_mov = folder / "fat-001.mov"
    digest = hashlib.sha256(first_mov.read_bytes()).hexdigest()
    require(digest == tr["fat"]["movies"][0]["sha256"], "first MOV changed")
    markers, pcm = decode(first_mov, 25, count)
    dma = correlate(first, markers)
    require(not dma["anomalies"], "first MOV input mismatch")
    active = second.rsplit("Z50_PPC_FRAME_START ", 1)[1]
    (miss,) = fields(active, "Z50_IIP_VIDEO_MISS")
    y, uv = (int(miss[k], 16) for k in ("y", "uv"))
    limit = tr["lv_returns"][0]["event_count"]
    pushes = [e["wi_push"] for e in tr["events"][limit:] if "wi_push" in e]
    require(
        pushes[0] == [4176, 2784, y, 4320, uv, 4320], "not the first WI destination"
    )
    (slot,) = [
        x
        for x in fields(active, "Z50_IIP_VIDEO_SLOT")
        if x["slot"] == "1" and int(x["y"], 16) + 128 == y
    ]
    require(y + int(slot["delta"], 16) == uv, "different UV")
    scans = [
        int(x["seq"])
        for x in fields(active, "Z50_IIP_VIDEO_ROW")
        if x["ch"] == "0"
        and x["row"] == slot["row"]
        and int(x["slots"].split("/")[1], 16) + 128 == y
    ]
    require(scans and 0 <= scans[0] - int(slot["seq"]) < 8, "missing first scan")
    return {
        "pair_verified": False,
        "failures": result["cycle"]["failures"],
        "first": {
            "sha256": digest,
            "frames": count,
            "clock": picture_clock(first, 25, count),
            "pcm_pairs": pcm,
            "dma": dma,
            "windows": windows(first, tr["events"][:limit]),
        },
        "second": {
            "frames": failed,
            "miss": miss,
            "slot": slot,
            "scan_seq": scans,
            "slot_before_first_imp_control": active.index("Z50_IIP_VIDEO_SLOT ")
            < active.index("Z50_IMP_CTRL "),
        },
    }


if __name__ == "__main__":
    folder = OUT / "pair25"
    result = diagnose(folder)
    (folder / "incident.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["second"])
