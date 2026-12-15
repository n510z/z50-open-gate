"""Recompute H.264 frame timing from archived Z50 IRQ logs. No USB."""

import itertools
import json
from pathlib import Path
from statistics import median

import av
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "emulator/reports"
OUT = REPORTS / "s211-evidence"
LOGS = ROOT / "mv10/apps/enctest2/reports"
CLOCK = 48_000_000  # CNTPCT, ENCTEST2. The JSON frq field is unset.
MODES = [
    (3840, 2160, 32),
    (4176, 2784, 24),
    (4176, 2784, 25),
    (3840, 2560, 30),
    (3840, 2160, 35),
    (3840, 2160, 40),
    (4176, 2784, 30),
]


def blocks(w, h):
    return ((w + 15) // 16) * ((h + 15) // 16)


def measure(file):
    raw = json.loads(file.read_bytes())
    w, h = (raw["size"][k] for k in ("w", "h"))
    events = raw["b"]
    # Accept only a standalone source IRQ followed directly by completion.
    # At overload both flags may coalesce. Use completion spacing separately.
    times = [
        (b[0] - a[0]) * 1000 / CLOCK
        for a, b in itertools.pairwise(events)
        if a[1] in (0x10000, 0x20000) and b[1] == 0x1000
    ]
    done = [t for t, s, _ in events if s & 0x1000]
    return {
        "log": file.name,
        "width": w,
        "height": h,
        "pairs": len(times),
        "median_ms": median(times) if times else None,
        "range_ms": [min(times), max(times)] if times else None,
        "completion_spacing_ms": median(
            (b - a) * 1000 / CLOCK for a, b in itertools.pairwise(done)
        ),
        "overload_flags": sum(bool(s & 0x100000) for _, s, _ in events),
    }


def mov(n):
    file = REPORTS / f"enctest2-camera-20261115/DSC_{n:04}.MOV"
    with av.open(str(file)) as container:
        v = container.streams.video[0]
        pts = [f.pts for f in container.decode(v)]
        if not all(a < b for a, b in itertools.pairwise(pts)):
            raise ValueError(file)
        return {
            "name": file.name,
            "width": v.width,
            "height": v.height,
            "decoded": len(pts),
            "time_base": str(v.time_base),
            "pts_steps": sorted({b - a for a, b in itertools.pairwise(pts)}),
        }


def draw(cases):
    im = Image.new("RGB", (990, 190 + len(cases) * 57), "#101b2b")
    d = ImageDraw.Draw(im)

    def label(x, y, s, size=20, color="#e2ecf7", bold=False):
        font = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
        d.text((x, y), s, font=font, fill=color)

    label(32, 20, "Nikon Z50   /   Нагрузка на H.264", 32, bold=True)
    label(
        32,
        68,
        "Расчёт по журналам ENCTEST 2.  За 100 % взят ориентир 1,28 млн макроблоков/с.",
        20,
    )
    x0, scale = 300, 480
    for i, case in enumerate(cases):
        y = 127 + i * 57
        ratio = case["blocks_s"] / 1280000
        label(32, y - 6, case["mode"], 20, bold=True)
        d.rounded_rectangle(
            (x0, y, x0 + int(scale * ratio), y + 15),
            6,
            fill="#64d9c2" if ratio <= 1 else "#ffae66",
        )
        label(880, y - 6, f"{100 * ratio:.1f} %".replace(".", ","), 19)
    d.line((x0 + scale, 104, x0 + scale, y + 30), fill="#eef5ff", width=2)
    label(
        32,
        y + 55,
        "Оценка только кодировщика. Работа сенсора, ISP и завершение MOV проверяются отдельно.",
        18,
        "#bed1e6",
    )
    im.save(OUT / "budget.png")


def main():
    OUT.mkdir(exist_ok=True)
    stats = [
        measure(f)
        for f in sorted(LOGS.glob("*.json"))
        if "d0a0" not in f.name or "021403" in f.name
    ]
    for row in stats:
        print(row, flush=True)
    samples = [
        r for r in stats if r["height"] in (2160, 2560, 3200) and "d0a0" not in r["log"]
    ]
    if len(samples) != 3 or not all(
        r["pairs"] >= 10 and not r["overload_flags"] for r in samples
    ):
        raise ValueError("Check input captures")
    rates = [blocks(r["width"], r["height"]) * 1000 / r["median_ms"] for r in samples]
    cases = []
    for w, h, fps in MODES:
        n = blocks(w, h)
        cases.append(
            {
                "mode": f"{w}×{h}  {fps}p",
                "blocks": n,
                "blocks_s": n * fps,
                "period_ms": 1000 / fps,
                "projected_ms": [n * 1000 / max(rates), n * 1000 / min(rates)],
            }
        )
    clips = [mov(n) for n in (223, 224, 232, 233)]
    if [c["decoded"] for c in clips] != [78, 102, 102, 72]:
        raise ValueError(clips)
    data = {
        "clock_hz": CLOCK,
        "irq": stats,
        "clips": clips,
        "rate_estimates": rates,
        "projections": cases,
    }
    (OUT / "budget.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False), "utf8"
    )
    draw(cases)


if __name__ == "__main__":
    main()
