"""Audit unmodified WI Guard MOV, including native time stamps and H.264 SPS."""

import argparse
import hashlib
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

from s190_uhd import GUARD_30, uhd_clock
from s202_chart import PERIOD, read_marker
from s202_ring import load, require, row_fields

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s204-evidence"
CLOCK = Fraction(*uhd_clock(GUARD_30)[1])


def parse_sps(text):
    def value(key):
        values = {int(n) for n in re.findall(rf"\b{key}\s+[01]+\s+=\s+(\d+)", text)}
        require(len(values) == 1, f"Missing or inconsistent {key}")
        return values.pop()

    require(
        value("timing_info_present_flag") == 1 and value("frame_mbs_only_flag") == 1,
        "Missing progressive timing",
    )
    return Fraction(value("time_scale"), 2 * value("num_units_in_tick"))


def sps(path, ffmpeg):
    result = subprocess.run(
        [
            str(ffmpeg),
            "-nostdin",
            "-v",
            "info",
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-i",
            str(path),
            "-map",
            "0:V:0",
            "-c",
            "copy",
            "-bsf:v",
            "trace_headers",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        errors="replace",
        check=True,
        timeout=60,
    )
    return parse_sps(result.stderr)


def expected_pcm(n):
    return (n * 48000 * CLOCK.denominator // (CLOCK.numerator * 8)) * 8


def check_pts(frame, index):
    require(
        not frame.is_corrupt and frame.pts is not None and frame.pts * frame.time_base * CLOCK == index,
        f"Native PTS at {index}",
    )


def audit(folder, ffmpeg):
    plan = load(OUT / "guard-30", "plan")
    trace = load(folder, "trace")
    report = load(folder, "movie")
    profile = trace["uhd25"]
    require(
        profile["profile"] == GUARD_30
        and all(profile[k] == plan[k] for k in ("lab_sha256", "prm_sha256", "source_sha256")),
        "Guest image mismatch",
    )
    path = folder / "fat-001.mov"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest == trace["fat"]["movies"][0]["sha256"], "MOV digest mismatch")
    log = (folder / "devices.log").read_text(errors="replace")
    dma = [row_fields(line) for line in log.splitlines() if line.startswith("Z50_IIP_VIDEO_DMA ")]
    vui = sps(path, ffmpeg)
    markers = []
    addresses = set()
    with av.open(str(path)) as mov:
        v = mov.streams.video[0]
        rate = v.average_rate
        require((v.width, v.height) == (3840, 2560) and rate == CLOCK, "Wrong MOV mode")
        for i, f in enumerate(mov.decode(v)):
            check_pts(f, i)
            p = f.planes[0]
            y = np.frombuffer(p, dtype=np.uint8).reshape(p.height, p.line_size)[:, : p.width]
            phase = read_marker(y)
            row = dma[i]
            require(
                phase == int(row["input"]) == int(row["order"]) % PERIOD
                and int(row["n"]) == i + 1
                and row["repeat"] == "0"
                and int(row["order"]) == i + int(dma[0]["order"]),
                f"Source order at {i}",
            )
            markers.append(phase)
            addresses.add(row["y"])
        require(
            len(dma) == len(markers) == v.frames and v.duration * v.time_base * rate == v.frames,
            "Video duration or frame count",
        )
    with av.open(str(path)) as mov:
        a = mov.streams.audio[0]
        require(a.rate == 48000 and len(a.layout.channels) == 2, "Audio format")
        count = 0
        for frame in mov.decode(a):
            require(frame.pts * frame.time_base * 48000 == count, "PCM discontinuity")
            count += frame.samples
    failures = list(report["cycle"]["failures"])
    if vui != CLOCK or "Z50_H264_TIMING coded=3840x2560 fps=30000/1001" not in log:
        failures.append("h264_clock")
    if "Z50_AUDIO_UHD30_PACE " not in log or count != expected_pcm(len(markers)):
        failures.append("pcm_clock")
    result = {
        "lab": plan["lab_sha256"],
        "qemu": trace["provenance"]["qemu"]["sha256"],
        "mov": digest,
        "frames": len(markers),
        "seconds": float(len(markers) / CLOCK),
        "mov_rate": str(rate),
        "sps_rate": str(vui),
        "pcm": count,
        "expected_pcm": expected_pcm(len(markers)),
        "buffers": len(addresses),
        "decoded_markers": markers,
        "failures": failures,
        "scope": "QEMU, synthetic input and silent audio. File time base only. Not a sensor speed test.",
    }
    (folder / "clock.json").write_text(json.dumps(result, indent=2))
    print(result)
    require(not failures, "Guard 30 clock or recording failure")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--ffmpeg", required=True)
    args = parser.parse_args()
    audit(args.folder, args.ffmpeg)
