"""Z50 USBW 148 physical timing survey using the stock UHD modes and original MOVs."""

import argparse
import json
from fractions import Fraction
from pathlib import Path
from statistics import median

import numpy as np
import s206_camera
import s206_verify
from s206_camera import require
from s206_sensor import estimate

MODES = {0: Fraction(30000, 1001), 1: Fraction(25)}
CHANNELS = (0x20063000, 0x20063040, 0x20063080)


def snapshot(c):
    # FEE2 reads only. Compare Z50 raw counters against the candidate TG0
    # timing in abaeyens/qemu-expeed 2a29e30 expeed6_sif.c lines 380-405.
    pairs = {hex(addr): list(c.words(addr, 2)) for addr in CHANNELS}
    require(all(len(v) == 2 for v in pairs.values()), "Short TG reply")
    desc = c.words(0xC296E99C, 11)
    require(len(desc) == 11, "Short TG descriptor")
    packed = [((desc[0] & 65535) << 16) | (desc[2] >> 16), desc[5]]
    return {
        "pairs": pairs,
        "rows": c.word(0x2006123C),
        "seq": c.word(0xC1890980),
        "descriptor": desc,
        "packed": packed,
        "matches_ram": packed == pairs[hex(CHANNELS[0])],
    }


def correlate(pairs, rates):
    require(len(pairs) == len(rates) >= 2 and len(set(rates)) >= 2, "Independent rates required")
    h = [(a & 0xFFFF) + 1 for a, _ in pairs]
    v = [b + 1 for _, b in pairs]
    clocks = [float(rate) * a * b for rate, a, b in zip(rates, h, v, strict=True)]
    fixed72 = all(abs(freq / 72000000 - 1) < 0.001 for freq in clocks)
    same = max(clocks) / min(clocks) < 1.001
    valid = same and min(h) > 1 and min(v) > 1 and len(set(zip(h, v, strict=True))) >= 2
    return {
        "h_period": h,
        "v_period": v,
        "implied_clock_hz": clocks,
        "consistent": valid,
        "matches_72mhz": fixed72 and valid,
        "required_period_40_in_clock_ticks": median(clocks) / 40 if valid else None,
    }


def fit_series(series, rates):
    # Observed on WI: two neighbouring even line totals per rate, offset
    # by two lines. Preserve the extremes instead of silently averaging.
    require(len(series) == len(rates) and all(len(rows) >= 2 for rows in series), "Short TG series")
    if len({a for rows in series for a, _ in rows}) != 1:
        return {"consistent": False, "reason": "varying horizontal timing"}
    bounds = [sorted({tuple(pair) for pair in rows}) for rows in series]
    if any(len(b) > 2 or b[-1][1] - b[0][1] not in (0, 2) for b in bounds):
        return {"consistent": False, "reason": "unstable vertical timing"}
    low, high = [correlate([b[i] for b in bounds], rates) for i in (0, -1)]
    fit = all(v["consistent"] and v["matches_72mhz"] for v in (low, high))
    h = low["h_period"][0]
    return {
        "consistent": fit,
        "min": low,
        "max": high,
        "conditional_40_lines": 72000000 / (h * 40) if fit else None,
        "conditional_40_spare_over_3174": 72000000 / (h * 40) - 3174 if fit else None,
    }


def analyze(folder):
    def read(name):
        return json.loads((folder / (name + ".json")).read_bytes())

    before, after = read("before"), read("after")
    require(
        all(before[k] == after[k] for k in ("identity", "size", "app", "selector", "tg", "gate", "prm")),
        "Camera settings did not recover",
    )
    movies = read("verification")
    require(len(movies) == 2, "Two original movies expected")
    recordings = []
    series = {hex(a): [] for a in CHANNELS}
    for mode, rate in MODES.items():
        rec = read(f"stock{mode}")
        require(rec["start"] == rec["stop"] == 0x2001 and rec["mode"] == mode, "Incomplete REC")
        clips = [m for m in movies if Fraction(m["video"]["rate"]) == rate]
        require(len(clips) == 1, "Unexpected MOV mode")
        clip = clips[0]
        track = clip["video"]
        require(
            track["decoded"]
            and track["all_pts"]
            and track["size"] == [3840, 2160]
            and track["codec"] == "h264",
            "Invalid stock MOV",
        )
        rows = rec["rec_timing"]
        for key, values in series.items():
            values.append([s["pairs"][key] for s in rows])
        require(
            len(rows) >= 2 and all(s["rows"] == rec["tg"] == 3174 for s in rows),
            "Unexpected sensor mode",
        )
        measured = estimate(np.asarray(rec["samples"]), 0, 2, 1)
        require(abs(measured["hz"] - float(rate)) < 0.2, "Measured sequence differs from MOV")
        recordings.append(
            {
                "file": clip["name"],
                "rate": str(rate),
                "sequence": measured,
                "snapshots": len(rows),
                "pairs": rows[0]["pairs"],
                "changed": [
                    hex(a)
                    for a in CHANNELS
                    if any(row["pairs"][hex(a)] != rows[0]["pairs"][hex(a)] for row in rows)
                ],
            }
        )
    results = {}
    for addr in CHANNELS:
        key = hex(addr)
        results[key] = fit_series(series[key], list(MODES.values()))
    report = {
        "stock_only": True,
        "physical_40p_verified": False,
        "restored": True,
        "takes": recordings,
        "channels": results,
    }
    (folder / "timing.json").write_text(json.dumps(report, indent=2))
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--camera", type=Path)
    g.add_argument("--analyze", type=Path)
    args = p.parse_args()
    if args.camera:
        s206_camera.main(args.camera, timing_probe=snapshot)
        s206_verify.run(args.camera)
    print(json.dumps(analyze(args.camera or args.analyze), indent=2))


if __name__ == "__main__":
    main()
