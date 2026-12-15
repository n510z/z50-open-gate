"""Match repeated IIP delays to the WI queue samples and verified QEMU MOVs."""

import json
import sys
from pathlib import Path

from s207_repeat import boundaries
from s215_trace import require
from s218_schedule import fields, recovery
from s221_check import compare_levels, inspect

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s222-evidence"


def windows(log, events, bursts=3):
    recovery(log, "late", bursts)
    late = list(fields(log, "Z50_IIP_RECOVER"))
    origin = int(late[0]["fe"]) - 15
    for i, r in enumerate(late):
        require(int(r["fe"]) == origin + 15 + 60 * (i // 15) + 2 * (i % 15), "FE time")
        mask = int(r["pending"], 16)
        require(
            0 < mask <= 3
            and int(r["events"], 16) & 12 == mask << 2
            and int(r["out"], 16),
            "missing channel completion",
        )
    samples = []
    for e in events:
        if e.get("grid_job", {}).get("stage") != "use" or e["prep"] != 3:
            continue
        n = e["iip_frame"] - origin
        depth = e["wi_iip_queues"][2]
        samples.append([n, depth, e["stop_count"] - depth])
    result = []
    for i in range(bursts * 2):
        start = 15 + i * 30
        rows = [r for r in samples if start <= r[0] < start + 30]
        require(rows, "empty window")
        ticks, q, delta = zip(*rows)
        result.append(
            {
                "first_tick": start,
                "late": i % 2 == 0,
                "uses": len(rows),
                "distinct_fe": len(set(ticks)),
                "iip_depth": [min(q), max(q)],
                "pending_minus_iip": [min(delta), max(delta)],
            }
        )
    return result


def audit(folder, fps):
    log = (folder / "devices.log").read_text(errors="replace")
    tr, mov = [
        json.loads((folder / name).read_bytes())
        for name in ("trace.json", "movie.json")
    ]
    split, cut = boundaries(tr, mov, log)
    report = {"qemu_only": True, "windows": windows(log[:cut], tr["events"][:split])}
    require("Z50_IIP_REC_LIMIT " not in log[cut:], "rearmed at second take")
    report.update(inspect(folder, fps, True, True, bursts=3))
    report["levels"] = compare_levels(folder, report)
    for c in report["clips"]:
        g = c["grid"]
        require(
            not g["released_by_finish"]
            and g["blocks"] == 20
            and all(
                not g[phase][k]
                for phase in ("3", "4")
                for k in ("early", "bad", "changed_block", "changed_prefix")
            ),
            "grid lifetime",
        )
    (folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    for name in sys.argv[1:] or ("fix25", "retry40"):
        result = audit(OUT / name, int(name[-2:]))
        print(name, result["original_failures"], [r["frames"] for r in result["clips"]])
