"""Read-only WI frequency inventory and 40p timing gate. No USB or firmware output."""

import argparse
import json
import struct
from fractions import Fraction
from pathlib import Path

from s190_uhd import BASE, WI, checked
from s203_rates import ROOT, blocks, measurement

OUT = ROOT / "emulator/reports/s204-evidence/40p"
RATES = (60000, 1001, 50000, 1000, 30000, 1001, 25000, 1000, 24000, 1001, 120000, 1001, 100000, 1000)
UHD = ((30000, 1001, 15), (25000, 1000, 12), (24000, 1001, 12))


def inventory(image):
    """Check both quality records per UHD rate and an independent list of rates."""
    rates = struct.unpack_from("<14I", image, 0x11382F54 - BASE)
    if rates != RATES:
        raise ValueError("WI rate list changed")
    rows = []
    for i, (num, den, n) in enumerate(UHD):
        for q, pair in enumerate(((180, 150), (72, 60))):
            addr = 0x106459D0 + 28 * (2 * i + q)
            row = struct.unpack_from("<IIIHHII", image, addr - BASE)
            if row != (num, den, 0, 1, n, pair[0] * 1000000, pair[1] * 1000000):
                raise ValueError(f"WI rate or GOP mismatch at {addr:#x}")
            rows.append({"address": hex(addr), "rate": [num, den], "M": 1, "N": n, "bps": row[-2:]})
    return {
        "rate_list_address": "0x11382f54",
        "pairs": list(zip(rates[::2], rates[1::2], strict=True)),
        "uhd_entries": rows,
        "has_40p_in_list": any(a == b * 40 for a, b in zip(rates[::2], rates[1::2], strict=True)),
    }


def timing(frame_count, pcm_samples, timestamps):
    """Validate a continuous presentation timeline from zero, exactly 40 Hz."""
    if frame_count <= 0 or pcm_samples != frame_count * 1200 or len(timestamps) != frame_count:
        raise ValueError("PCM length or frame count")
    if any(t != Fraction(i, 40) for i, t in enumerate(timestamps)):
        raise ValueError("Non-40p presentation timestamps")


def check_mov(path):
    import av

    with av.open(str(path)) as mov:
        v = mov.streams.video[0]
        if (v.width, v.height, v.average_rate) != (3840, 2160, 40):
            raise ValueError("Expected UHD 40p")
        times = []
        for frame in mov.decode(v):
            if frame.is_corrupt or frame.pts is None:
                raise ValueError("Invalid video frame")
            times.append(frame.pts * frame.time_base)
        if v.frames != len(times) or v.duration * v.time_base != Fraction(len(times), 40):
            raise ValueError("Video duration mismatch")
    with av.open(str(path)) as mov:
        a = mov.streams.audio[0]
        if a.rate != 48000 or a.channels != 2 or not a.codec_context.name.startswith("pcm_"):
            raise ValueError("Expected stereo PCM at 48000 Hz")
        samples = 0
        for frame in mov.decode(a):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(samples, 48000):
                raise ValueError("Audio discontinuity")
            samples += frame.samples
    timing(len(times), samples, times)
    return {"decoded_frames": len(times), "pcm_samples": samples, "scope": "MOV clocks only"}


def report():
    image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    tables = inventory(image)
    anchor = measurement("calib-4k25", 2160)
    budget = 1000 / 40
    if anchor["irq_overrun_count"] or not anchor["samples"]:
        raise ValueError("Invalid baseline")
    return {
        "WI": WI,
        "tables": tables,
        "observed_at_25p": anchor,
        "projection_40p": {
            "period_ms": budget,
            "blocks_per_second": blocks(3840, 2160) * 40,
            "median_slack_us": round(1000 * (budget - anchor["median_ms"]), 3),
            "worst_observed_slack_us": round(1000 * (budget - anchor["max_ms"]), 3),
            "pcm_stereo_samples_per_frame": 1200,
            "PCM_difference_after_60s_if_40000_over_1001_for_2400_frames": 2880,
            "gop_N_if_half_second": 20,
            "candidate_rate": [40000, 1000],
            "tested_in_qemu": False,
            "tested_on_camera": False,
        },
        "scope": "25p IRQ timing extrapolated to 40p. Sensor, ISP, clock selection, MOV and sustained AVC performance unverified.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-mov", type=Path)
    args = parser.parse_args()
    if args.check_mov:
        print(check_mov(args.check_mov))
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "timing.json").write_text(json.dumps(report(), indent=2))
