"""Offline Z50 TG timing bounds. No device access, no register writes or image assembly."""

import json
from fractions import Fraction
from pathlib import Path

REPORTS = Path(__file__).resolve().parents[2] / "emulator/reports"
CLOCK = 72_000_000
NTSC = Fraction(30000, 1001)
SRC = {
    "rec": "s208-evidence/tg1",
    "lv": "s208-evidence/lv40a",
    "windows": "s206-evidence/measurements.json",
    "irq": "s211-evidence/budget.json",
    "layout": "s208-evidence/budget.json",
    "level": "s213-evidence/codec.json",
    "bursts": "s213-evidence/analysis.json",
}


def read(key, name=None):
    p = REPORTS / SRC[key]
    return json.loads((p / name if name else p).read_bytes())


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def schedule(rate, ticks, rows):
    """Theoretical two-even-length schedule, not measured dither or a firmware recipe."""
    require(rate > 0 and ticks > 0 and rows > 0, "bad timing")
    rate = Fraction(rate)
    total = Fraction(CLOCK, ticks) / rate
    low = 2 * (total // 2)
    high_fraction = (total - low) / 2
    high = low + 2 * bool(high_fraction)
    spare = low - rows
    return {
        "period_ms": float(1000 / rate),
        "mean_total_lines": str(total),
        "even_total_lines": sorted({low, high}),
        "long_frames_per_cycle": high_fraction.numerator,
        "cycle_frames": high_fraction.denominator,
        "assumed_window_lines": rows,
        "short_frame_margin_lines": spare,
        "short_frame_margin_ms": spare * ticks * 1000 / CLOCK,
        "zero_blank_line_ceiling_us": float(1_000_000 / rate / rows),
        "window_fits_before_blanking": spare >= 0,
    }


def observations():
    clips = read("rec", "verification.json")
    captured = []
    periods = set()
    for i, rate in enumerate((NTSC, Fraction(25))):
        rec = read("rec", f"stock{i}.json")
        (clip,) = [x for x in clips if Fraction(x["video"]["rate"]) == rate]
        track = clip["video"]
        require(
            rec["mode"] == i
            and rec["start"] == rec["stop"] == 0x2001
            and track["decoded"]
            and track["all_pts"]
            and track["size"] == [3840, 2160]
            and track["delta"] == 0,
            "unverified stock recording",
        )
        rows = {snap["rows"] for snap in rec["rec_timing"]}
        require(rows == {3174}, "different stock window")
        pairs = [snap["pairs"]["0x20063000"] for snap in rec["rec_timing"]]
        periods.update((h & 65535) + 1 for h, _ in pairs)
        captured.append(
            {
                "clip": clip["name"],
                "rate": str(rate),
                "window": rows.pop(),
                "tg0_totals": sorted({v + 1 for _, v in pairs}),
            }
        )
    lv = read("lv", "result.json")
    require(
        not lv["recorded"] and lv["restored"] and lv["live_40"], "unexpected LV test"
    )
    raw = read("lv", "trial.json")
    periods.update((x[3] & 65535) + 1 for x in raw)
    require(len(periods) == 1, "different horizontal periods")
    ticks = periods.pop()
    lv_totals = sorted({x[4] + 1 for x in raw})
    # TG and RAM were polled sequentially, not latched together.
    require(lv_totals == lv["vtotals"] == sorted({x[5] for x in raw}), "LV mismatch")
    for item in captured:
        predicted = schedule(Fraction(item["rate"]), ticks, item["window"])
        require(
            set(item["tg0_totals"]) <= set(predicted["even_total_lines"]),
            "stock TG mismatch",
        )
    require(
        lv_totals == schedule(Fraction(40), ticks, 3174)["even_total_lines"],
        "LV model mismatch",
    )
    og = read("windows")["archived_open_gate"]
    require(
        og
        and all(
            x["coded"] == [3840, 2560]
            and x["tg_rows"] == 3780
            and x["frames"] == 25 * x["seconds"]
            for x in og
        ),
        "Open Gate reference",
    )
    return {
        "stock": captured,
        "horizontal_ticks": ticks,
        "live_view_only": {
            "tg0_totals": lv_totals,
            "sequence_hz": lv["trial"]["hz"],
            "recorded": False,
            "polls": len(raw),
            "sequential_tg_ram_differences": sum(x[4] + 1 != x[5] for x in raw),
        },
        "open_gate_25p": [
            {k: x[k] for k in ("name", "coded", "tg_rows", "frames", "seconds")}
            for x in og
        ],
        "bursts_input_only": read("bursts")["bursts"],
    }


def model():
    observed = observations()
    ticks = observed["horizontal_ticks"]
    irq = read("irq")
    rates = irq["rate_estimates"]
    require(len(rates) == 3 and min(rates) > 0, "invalid IRQ proxies")
    layouts = {(x["width"], x["height"]): x for x in read("layout")["modes"]}
    modes = read("level")["modes"]
    cases = []
    for w, h, rate in [
        (4176, 2784, Fraction(25)),
        (4176, 2784, NTSC),
        (3840, 2560, NTSC),
        (3744, 2496, NTSC),
        (3840, 2160, Fraction(40)),
        (4080, 2720, NTSC),
    ]:
        rows = 3174 if h == 2160 else 3780
        tg = schedule(rate, ticks, rows)
        blocks = w * h // 256
        require(w % 16 == h % 16 == 0, "unaligned")
        policy = [
            v
            for v in modes
            if v["size"] == [w, h] and abs(v["fps"] - float(rate)) < 1e-6
        ]
        require(
            sorted(v["level"] for v in policy) == [51, 52]
            and all(v["blocks"] == blocks for v in policy),
            "S213 coverage",
        )
        needed = blocks * float(rate)
        layout = layouts.get((w, h))
        cases.append(
            {
                "size": [w, h],
                "rate": str(rate),
                "tg_model": tg,
                "output_megapixels_s": w * h * float(rate) / 1e6,
                "visible_yuv420_one_pass_MB_s": w * h * 1.5 * float(rate) / 1e6,
                "s208_pitch_one_pass_MB_s": layout["input_bytes"] * float(rate) / 1e6
                if layout
                else None,
                "blocks": blocks,
                "blocks_s": needed,
                "s211_proxy_ms": [blocks * 1000 / r for r in (max(rates), min(rates))],
                "speedup_to_fit_proxy_pct": [
                    max(0, 100 * (needed / r - 1)) for r in (max(rates), min(rates))
                ],
                "s213_within_rate_and_frame_bounds": {
                    str(x["level"]): x["within_level_frame_size"] and x["within_rate"]
                    for x in policy
                },
            }
        )
    return {
        "sources": SRC,
        "external_model": "https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/expeed6_sif.c#L381-L395",
        "cross_camera_caution": "https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/projects/imx410-lab/notes/VMAX_SOURCE.md",
        "observed": observed,
        "archived_irq": irq["irq"],
        "assumed_tg_hz": CLOCK,
        "assumed_line_us": ticks * 1e6 / CLOCK,
        "cases": cases,
        "counterexample_full_height_at_40": schedule(Fraction(40), ticks, 3780),
        "limits": [
            "Model assumes TG line periods and the same S206 window rows. No physical sensor blanking or ADC minimum was measured.",
            "Even-total mixtures match archived extrema. Frame order and actual dither period are unknown.",
            "S211 IRQ proxy scales three 3840-wide 25p event-to-completion medians by block count. It is not throughput or confidence.",
            "For UHD40 compare also the observed 29.97p source in archived_irq, whose median exceeds 25 ms. The 25p proxy alone is optimistic here.",
            "Single-pass YUV payload excludes other consumers and memory overhead. No PLL or DDR settings inferred.",
            "S213 bounds concern level frame size and rate only. No physical recording of a new mode is certified.",
        ],
    }


if __name__ == "__main__":
    result = model()
    out = REPORTS / "s214-evidence/sensor.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", "utf8")
    for case in result["cases"]:
        print(
            case["size"],
            case["rate"],
            case["tg_model"]["short_frame_margin_lines"],
            case["s211_proxy_ms"],
        )
