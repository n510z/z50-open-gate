"""Encoder-only estimates from saved Z50 interrupt traces. No USB access."""

import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "mv10/apps/enctest2/reports"
OUTPUT = ROOT / "emulator/reports/s203-evidence/rates.json"


def blocks(w, h):
    return ((w + 15) // 16) * ((h + 15) // 16)


def measurement(name, height):
    (source,) = INPUT.glob(f"*-{name}.json")
    data = json.loads(source.read_bytes())
    if (data["size"]["w"], data["size"]["h"]) != (3840, height):
        raise ValueError("Unexpected calibration dimensions")
    irq = data["b"]
    # Same fallback and event pairing as z50_enctest2.analyze.
    hz = data["frq"] or 48_000_000
    done = [t for t, status, _ in irq if status & 0x1000]
    spans = [
        (next(d for d in done if d > t) - t) * 1000 / hz
        for t, status, _ in irq
        if status & 0x30000 and t < done[-1]
    ]
    return {
        "source": source.name,
        "samples": len(spans),
        "median_ms": median(spans),
        "max_ms": max(spans),
        "irq_overrun_count": sum(bool(s & 0x100000) for _, s, _ in irq),
        "blocks_s": round(blocks(3840, height) * 1000 / median(spans)),
    }


def report():
    anchors = {
        h: measurement(name, h)
        for h, name in [
            (2160, "calib-4k25"),
            (2560, "h2560-4k25"),
            (3200, "h3200-og25"),
            (3520, "h3520-og25"),
        ]
    }
    if (
        any(anchors[h]["irq_overrun_count"] for h in (2160, 2560, 3200))
        or not anchors[3520]["irq_overrun_count"]
    ):
        raise ValueError("Unexpected baseline overload")
    speed = anchors[3200]["blocks_s"]
    rows = []
    for w, h in [(3840, 2160), (3840, 2560), (4032, 2688), (4096, 2736), (4176, 2784), (4224, 2816)]:
        measured = w == 3840
        n = blocks(w, h)
        ms = anchors[h]["median_ms"] if measured else n * 1000 / speed
        for fps in [30000 / 1001, 36, 40, 50] if h == 2160 else [25, 30000 / 1001]:
            rows.append(
                {
                    "width": w,
                    "height": h,
                    "fps": round(fps, 4),
                    "blocks_s": round(n * fps),
                    "timing_source": "25p median" if measured else "scaled from 3840x3200",
                    "frame_ms": round(ms, 4),
                    "budget_ms": round(1000 / fps, 4),
                    "slack_ms": round(1000 / fps - ms, 4),
                }
            )
    return {
        "scope": "IRQ timing model only. Sensor, ISP, memory, codec compatibility and file output untested at projected rates.",
        "calibration": anchors,
        "projections": rows,
    }


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(report(), indent=2))
