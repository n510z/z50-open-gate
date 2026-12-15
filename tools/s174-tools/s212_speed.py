"""Bounded service-time replay. Neither a camera clock writer nor a hardware throughput test."""

import itertools
import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "emulator/reports"
OUT = R / "s212-evidence"
CASES = [
    ("s208-evidence/burst2", "32"),
    ("s208-evidence/burst1", "35"),
    ("s209-evidence/burst40", "40"),
]
FACTORS = [1, 1.02, 1.05, 1.10, 93 / 74.4]


def durations():
    raw = json.loads(
        (ROOT / "mv10/apps/enctest2/reports/20261115-021403-d0a0-0.json").read_bytes()
    )
    if raw["size"]["w"] != 3840 or raw["size"]["h"] != 2160:
        raise ValueError("Wrong baseline")
    data = [
        (b[0] - a[0]) / 48000
        for a, b in itertools.pairwise(raw["b"])
        if a[1] in (0x10000, 0x20000) and b[1] == 0x1000
    ]
    if len(data) != 31 or not 25.15 < min(data) < max(data) < 25.38:
        raise ValueError("Check the IRQ capture")
    return data


def simulate(ms, fps, gain, frames):
    if min(ms) <= 0 or min(fps, gain, frames) <= 0:
        raise ValueError("Invalid timing")
    # One serial engine. At the end of the last arrival period, count
    # unfinished frames, including an in-flight frame, without dropping.
    t = 0.0
    remaining = 0
    deadline = frames * 1000 / fps
    for i in range(frames):
        t = max(t, i * 1000 / fps) + ms[i % len(ms)] / gain
        remaining += int(t > deadline + 1e-8)
    return {"uncompleted": remaining, "drain_ms": max(0, t - deadline)}


def recheck(path, tag, ms):
    rows = [
        v
        for k, v in map(
            json.loads, (R / path / "timeline.jsonl").read_text().splitlines()
        )
        if k == tag
    ]
    t = [(r[0] + r[2]) / 2 for r in rows]
    n = rows[-1][1] - rows[0][1]
    span = t[-1] - t[0]
    # Endpoints only. Arrival times within each interval are not measured.
    if n <= 0 or any(b <= a for a, b in itertools.pairwise(t)):
        raise ValueError("Bad sequence")
    return {
        "tag": tag,
        "seconds": span,
        "count": n,
        "max_poll_gap_s": max(b - a for a, b in itertools.pairwise(t)),
        "pending_first_last": [rows[0][5], rows[-1][5]],
        "depth_first_last": [rows[0][13], rows[-1][13]] if len(rows[0]) > 13 else None,
        "periodic_estimate_at_requested_rate": simulate(ms, int(tag), 1, n),
        "work_ms_at_max_sample": n * max(ms),
        "elapsed_ms": 1000 * span,
    }


def chart(report):
    pic = Image.new("RGB", (1020, 476), "#0f1b2a")
    d = ImageDraw.Draw(pic)

    def text(x, y, s, sz=20, bold=False, fill="#eff5fc"):
        d.text(
            (x, y),
            s,
            font=ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", sz),
            fill=fill,
        )

    text(32, 21, "Z50   /   Сколько времени остаётся на кадр", 32, True)
    text(
        32,
        71,
        "Модель 4K40 по 31 интервалу IRQ в штатном 4K30. Период кадра равен 25 мс.",
        21,
    )
    x0 = 214
    for i, row in enumerate(report["trials"]):
        y = 137 + 52 * i
        g = row["gain"]
        text(
            33,
            y - 5,
            "Исходно" if g == 1 else f"Быстрее на {round((g - 1) * 100)}%",
            19,
            True,
        )
        d.rounded_rectangle(
            (x0, y, x0 + round(row["median_ms"] * 25), y + 17),
            6,
            fill="#ffad74" if row["median_ms"] > 25 else "#48ceb8",
        )
        text(874, y - 6, f"{row['median_ms']:.2f} мс".replace(".", ","), 21, True)
    d.line((x0 + 625, 114, x0 + 625, 378), fill="#ffffff", width=2)
    text(
        32,
        396,
        "Изменена только расчётная скорость обработки H.264. Частота на камере не менялась.",
        19,
        False,
        "#b8cde5",
    )
    text(
        32,
        429,
        "Сенсор, ISP, память и синхронизация звука в эту оценку не входят.",
        19,
        False,
        "#b8cde5",
    )
    pic.save(OUT / "speed.png")


def main():
    ms = durations()
    result = {
        "assumption": "Uniform arrivals, single serial server, repeated 4K30 delays. No clock writes.",
        "min_median_max": [min(ms), median(ms), max(ms)],
        "gain_for_10pct_frame_headroom_at_max": max(ms) / 22.5,
        "bursts": [recheck(p, k, ms) for p, k in CASES],
        "trials": [
            {
                "gain": g,
                "median_ms": median(ms) / g,
                "longest_ms": max(ms) / g,
                "simulated_60s_40fps": simulate(ms, 40, g, 2400),
            }
            for g in FACTORS
        ],
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "speed.json").write_text(json.dumps(result, indent=2), "utf8")
    chart(result)
    print(result["bursts"], result["trials"])


if __name__ == "__main__":
    main()
