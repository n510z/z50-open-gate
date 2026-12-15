"""Offline bounds on AVC callback timing in S206 single-stream traces.

The local model in models/nikon-z50-h264.h schedules the first frame at
CMD(8000) + period and re-arms at now + period within z50_h264_sync_tick.
QEMU util/qemu-timer.c timer_expired_ns only fires expired timers. Assume a
monotonic virtual clock. The observer in prepare_z50.py logs AFTER dispatch.

Let B be the timestamp of the last transaction before CMD. For frame i >= 1,
B + iP <= callback[i] <= status_read[i]. With no timer replacement, each
callback interval is >= P. Consequently lateness relative to B + iP cannot
decrease: every later status read bounds all preceding callback delays.
This bounds, but does not directly measure, the time of each callback.
"""

import hashlib
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "emulator/reports"
KEYS = ("25-minute", "25-native", "25-again", "40-long", "40-fast")
BUILDS = {
    "4a4c1598cb04b2ea839ed59dee781e7aca010d7dc3d39e85eaaa94f506b14306",
    "ea068aadcc8f0dbafb63b9ed026f07d6a2e973df82edf6c3bf12aaed201e2214",
}
MMIO = re.compile(
    r"^Z50_CAPTURE_OBSERVE ([RW]) 0x2407([0-9a-f]{4}) size=4 value=0x([0-9a-f]+) "
    r"pc=0x[0-9a-f]+ lr=0x[0-9a-f]+ cpu=\d+ seq=(\d+) ns=(\d+) rejected=0$",
    re.MULTILINE,
)
START, STOP = ("W", 0xC00, 0x8000), ("W", 0xC00, 0x2000)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bounds(before, arm, period, reads):
    require(0 <= before <= arm and period > 0 and len(reads) >= 2, "Bad time origin or period")
    require(all(b > a for a, b in itertools.pairwise(reads)), "Non-monotonic status reads")
    # Use the previous transaction as the lower bound on the arm timestamp.
    # Treating the post-dispatch arm log as the exact timestamp risks understating jitter.
    upper = [r - before - i * period for i, r in enumerate(reads, 1)]
    require(min(upper) >= 0, "Read predates earliest possible completion")
    drift = upper.copy()
    for i in reversed(range(len(drift) - 1)):
        drift[i] = min(drift[i], drift[i + 1])
    outliers = []
    for i in range(1, len(reads)):
        error = upper[i] - upper[i - 1]
        if abs(error) * 100 > period:
            outliers.append(
                {
                    "frame": i + 1,
                    "read_interval_error_ns": error,
                    "callback_to_read_min_ns": upper[i] - drift[i],
                    "callback_to_read_max_ns": upper[i],
                }
            )
    return {
        "arm_range_ns": [before, arm],
        "period_ns": period,
        "frames": len(reads),
        "max_total_callback_slip_ns": drift[-1],
        "callback_interval_bounds_ns": [period, period + drift[-1]],
        "callback_intervals_proven_within_1pct": drift[-1] * 100 <= period,
        "read_intervals_within_1pct": not outliers,
        "read_outliers": outliers,
    }


def audit(log, fps, frames):
    require(fps in (25, 40) and frames > 1, "Unexpected mode")
    period = 10**9 // fps
    require(
        not any(s in log for s in ("Z50_H264_WAIT ", "Z50_CAPTURE_OBSERVER_TRUNCATED")),
        "Flow-control wait or observer truncation",
    )
    require(
        log.count("Z50_H264_STREAM ") == 1
        and f"Z50_H264_STREAM setup=0x02003003 period_ns={period} " in log,
        "Unexpected stream setup",
    )
    require(
        re.findall(r"^Z50_H264_STOP frames=(\d+) ", log, re.MULTILINE) == [str(frames)],
        "Incomplete STOP",
    )
    events = []
    for operation, offset, value, seq, stamp in MMIO.findall(log):
        require(int(seq) == len(events) + 1, "Gap in MMIO observer sequence")
        require(not events or int(stamp) >= events[-1][3], "Virtual time reversal")
        events.append((operation, int(offset, 16), int(value, 16), int(stamp)))
    require(
        events and len(events) == log.count("Z50_CAPTURE_OBSERVE "), "Missing or rejected observation"
    )
    starts = [i for i, e in enumerate(events) if e[:3] == START]
    require(len(starts) == 1 and starts[0] > 0, "Expected one bounded continuous arm")
    start = starts[0]
    setup = [i for i, e in enumerate(events) if e[:2] == ("W", 0x440)]
    require(
        len(setup) == 1 and setup[0] < start and events[setup[0]][2] == 0x02003003, "Wrong setup order"
    )
    clocks = [e[:3] for e in events[setup[0] + 1 :] if e[0] == "W" and e[1] in (0xC00, 0x454)]
    require(clocks == [START, STOP], "Unexpected timer command or handshake")
    reads = []
    for i, e in enumerate(events):
        if e[:2] != ("R", 0xC28) or not e[2] & 4096:
            continue
        require(
            i > start and i + 1 < len(events) and events[i + 1][:3] == ("W", 0xC30, e[2]),
            "Missing status ACK",
        )
        bank = (0, 0, 0x10000, 0, 0, 0x20000)[len(reads) % 6]
        require(e[2] == (0x1080 | bank), "Unexpected completion/bank order")
        reads.append(e[3])
    require(len(reads) == frames, "Missing frame statuses")
    return bounds(events[start - 1][3], events[start][3], period, reads)


def archived(key):
    folder = ROOT / "s206-evidence" / key / "qemu"
    raw = (folder / "devices.log").read_bytes()
    cycle = json.loads((folder / "cycle.json").read_bytes())
    require(cycle["qemu"] in BUILDS, "Model timing contract not checked for this build")
    result = audit(raw.decode(errors="replace").replace("\r\n", "\n"), cycle["fps"], cycle["frames"])
    require(
        [d["frame"] for d in result["read_outliers"]]
        == [d["frame"] for d in cycle["guest_reads"]["outliers"]],
        "Read outliers differ from S206",
    )
    return dict(
        result,
        qemu=cycle["qemu"],
        devices_sha256=hashlib.sha256(raw).hexdigest(),
        original_failures=cycle["failures"],
        original_input_verified=cycle["movie_and_input_verified"],
    )


if __name__ == "__main__":
    out = ROOT / "s207-evidence/timing"
    out.mkdir(parents=True, exist_ok=True)
    report = {
        "scope": "Offline conditional bounds for S206 virtual timer callbacks. No direct callback timestamps. No inference about physical AVC, TG, media or input integrity. Original S206 failures retained.",
        "assumptions": "Monotonic virtual ns. Post-dispatch MMIO. No early timer expiry. Callback re-arms from now plus the same period. Single uninterrupted continuous stream.",
        "sources": [
            "emulator/emulator/models/nikon-z50-h264.h z50_h264_sync_tick and z50_h264_mmio_access",
            "emulator/emulator/prepare_z50.py z50_capture_observe",
            "https://github.com/qemu/qemu/blob/v10.2.4/util/qemu-timer.c#L92-L95",
            "https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/expeed6_h264.c#L354-L375",
        ],
        "runs": {k: archived(k) for k in KEYS},
    }
    (out / "bounds.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    for key, r in report["runs"].items():
        print(key, r["callback_interval_bounds_ns"], r["read_outliers"])
