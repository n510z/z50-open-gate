"""Offline QEMU WI 4176x2784 30000/1001 audit. Never opens the USB device."""

import hashlib
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
from s190_uhd import SHADOW_MODE, WI
from s202_chart import read_marker
from s204_guard import CLOCK, expected_pcm
from s204_shadow import verified_stages
from s205_release import photo_exit, stopped
from s205_sensor import cadence
from s206_cycle import check_writes, correlate
from s206_stop import inspect_stop
from s212_mov import dimensions
from s213_guest import setup
from s214_stop import HASH

SIZE = (4176, 2784)
EXPECTED = {
    "e0c": [29],
    "e10": [15],
    "e14": [15],
    "e34": [52],
    "c80": [45414],
    "c84": [34594],
    "c88": [0],
}
PERIOD_NS = 10**9 / CLOCK


def native(options):
    fps = Fraction(options["Z50_H264_FPS"])
    return (
        fps > 0
        and abs(10**9 / fps - PERIOD_NS) < 1
        and abs(int(options["Z50_PPC_STREAM_PERIOD_NS"]) - PERIOD_NS) < 1
        and options["Z50_UHD30"] == "1"
    )


def validate(folder):
    def load(name):
        return json.loads((folder / name).read_bytes())

    movie = load("movie.json")
    tr = load("trace.json")
    info = tr["uhd25"]
    opts = tr["provenance"]["device_options"]
    log = (folder / "devices.log").read_text(errors="replace")
    path = folder / "fat-001.mov"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    failures = movie["cycle"]["failures"].copy()
    out = {"failures": failures, "guest": info["lab_sha256"], "sha256": digest}

    def verify(ok, name):
        if not ok and name not in failures:
            failures.append(name)

    verify(
        info["profile"] == SHADOW_MODE
        and info["source_sha256"] == WI
        and info["lab_sha256"] == HASH[True]
        and all(
            info.get(k) for k in ("shadow30", "mov_4176", "split_stop", "keep_tail")
        ),
        "fixture",
    )
    verify(tr["fat"]["movies"][0]["sha256"] == digest, "mov_hash")
    verify(movie["cycle"]["passed"], "record_cycle")
    verify(verified_stages(info), "pool_layout")
    geometry = dimensions(path)
    out["geometry"] = geometry
    verify(
        geometry["geometry_equal"]
        and tuple(geometry["avc_decoded"]) == SIZE
        and geometry["previews"]["NCVW"] == [3840, 2160],
        "mov_geometry",
    )
    verify(
        movie["movies"][0].get("sps_rate") == str(CLOCK)
        and "Z50_H264_TIMING coded=4176x2784 fps=30000/1001" in log,
        "sps_clock",
    )
    fields = setup(log)
    out["wi_avc_registers"] = fields
    verify(fields == EXPECTED, "wi_avc_registers")
    # WI's 5.2 rate budget covers this throughput, but MaxFS does not
    # cover 45414 macroblocks. Report x264's signalled level separately.
    out["wi_level52_within_maxfs"] = False
    out["stream_level_matches_wi"] = geometry["level"] == 52
    out["scope"] = (
        "QEMU guest, generated counter, software AVC. No hardware compatibility verdict."
    )
    markers = []
    with av.open(str(path)) as f:
        video = f.streams.video[0]
        verify(
            video.average_rate == CLOCK
            and video.duration * video.time_base * CLOCK == video.frames
            and (video.width, video.height) == SIZE,
            "video_format",
        )
        for i, frame in enumerate(f.decode(video)):
            verify(
                not frame.is_corrupt
                and frame.pts is not None
                and frame.pts * frame.time_base * CLOCK == i,
                "video_clock",
            )
            plane = frame.planes[0]
            y = np.frombuffer(
                plane, dtype=np.uint8, count=plane.line_size * frame.height
            )
            markers.append(
                read_marker(y.reshape(frame.height, plane.line_size)[:, : frame.width])
            )
        verify(video.frames == len(markers) > 0, "video_count")
    n = len(markers)
    out.update(markers=markers, frames=n, fps=str(CLOCK), seconds=float(n / CLOCK))
    samples = 0
    with av.open(str(path)) as f:
        audio = f.streams.audio[0]
        verify(
            audio.rate == 48000
            and audio.channels == 2
            and audio.codec_context.name.startswith("pcm_"),
            "audio_format",
        )
        for frame in f.decode(audio):
            verify(
                not frame.is_corrupt
                and frame.pts is not None
                and frame.pts * frame.time_base * 48000 == samples,
                "pcm_discontinuity",
            )
            samples += frame.samples
    out.update(
        pcm_pairs=samples,
        expected_pcm=expected_pcm(n),
        pcm_delta=float(samples - n * 48000 / CLOCK),
    )
    verify(samples == expected_pcm(n) and "Z50_AUDIO_UHD30_PACE " in log, "pcm_clock")
    rows = [line for line in log.splitlines() if line.startswith("Z50_IIP_VIDEO_DMA ")]
    count = len(rows)
    out["dma"] = count
    verify(
        movie["encoder_stops"] == [count]
        and movie["encoder_timing"]["frame_irqs"] == count == n,
        "encoder_count",
    )
    verify(
        count
        and all(
            "size=4176x2784 pitch=4320 top=2 rows=3723 sensor=3780 " in line
            for line in rows
        ),
        "dma_layout",
    )
    crop = "Z50_IIP_CROP sensor=26+3780 T2=4/3 in=3780 out=2816 ISP=4200/2816/8/2792 valid=1 T1=5600/4200 cycle=16 offX=3 width=4188"
    out["valid_crop"] = log.count(crop)
    verify(out["valid_crop"], "active_crop")
    try:
        out["wi_inputs"] = check_writes(log, count)
        verify(not out["wi_inputs"]["duplicates"], "duplicate_inputs")
        out["sequence"] = correlate(log, markers)
        verify(not out["sequence"]["anomalies"], "dma_order")
    except ValueError as exc:
        failures.append(str(exc))
    try:
        stop = inspect_stop(tr)
        out["stop"] = stop
        verify(
            stop["outcome"] == "lv_return"
            and not any(
                stop[k] for k in ("reset_pending", "first_encoder_gap", "drain_gap")
            ),
            "stop_accounting",
        )
        stopped(tr, movie, log)
    except ValueError as exc:
        failures.append(str(exc))
    out["released"] = photo_exit(tr)["confirmed"]
    verify(out["released"] and info.get("restored_inputs"), "memory_release")
    verify(
        re.search(
            rf"^Z50_PPC_CPU old_shift=5 requested={opts['Z50_LV_CPU_SHIFT']} applied=1$",
            log,
            re.MULTILINE,
        ),
        "cpu_transition",
    )
    out["movie_and_input_verified"] = not failures
    out["native_config"] = native(opts)
    verify(out["native_config"], "virtual_timer")
    try:
        irq = cadence(log, count, CLOCK)
        out["irq"] = irq
        verify(irq["intervals_outside_1pct"] == 0, "virtual_interval")
    except ValueError as exc:
        failures.append(str(exc))
    out["passed"] = not failures
    return out


def main(folder):
    try:
        result = validate(folder)
    except (
        ValueError,
        OSError,
        KeyError,
        IndexError,
        TypeError,
        ArithmeticError,
        AssertionError,
    ) as exc:
        result = {"passed": False, "failures": [f"{type(exc).__name__}: {exc}"]}
    (folder / "validate30.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8"
    )
    print({k: v for k, v in result.items() if k not in ("markers", "sequence")})
    return int(not result["passed"])


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
