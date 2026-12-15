"""Cross-check the unmodified FAT movie against WI descriptors and IIP DMA."""

import hashlib
import json
import re
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
import s205_sensor
from s202_chart import PERIOD, read_marker
from s204_40 import check_mov


def check(folder):
    folder = Path(folder)
    report = json.loads((folder / "movie.json").read_bytes())
    tr = json.loads((folder / "trace.json").read_bytes())
    log = (folder / "devices.log").read_text(errors="replace")
    path = folder / "fat-001.mov"
    info = tr["uhd25"]
    fps = {"lab-shadow-4176": 25, "lab-uhd-40": 40}[info["profile"]]
    size = (3840, 2160) if fps == 40 else (4176, 2784)
    failures = report["cycle"]["failures"].copy()

    def verify(ok, name):
        if not ok:
            failures.append(name)

    dma = [
        tuple(map(int, r))
        for r in re.findall(
            r"^Z50_IIP_VIDEO_DMA n=(\d+) .*?input=(\d+) .*?order=(\d+) .*?repeat=(\d+)",
            log,
            re.MULTILINE,
        )
    ]
    count = len(dma)
    verify(
        report["encoder_stops"] == [count] and report["encoder_timing"]["frame_irqs"] == count,
        "encoder_count",
    )
    verify(
        all(
            n == i + 1 and src == order % PERIOD and order == dma[0][2] + i and not repeated
            for i, (n, src, order, repeated) in enumerate(dma)
        ),
        "input_sequence",
    )
    markers = []
    with av.open(str(path)) as f:
        v = f.streams.video[0]
        if info.get("avc40"):
            verify(v.codec_context.extradata[3] == 52, "avcc_level52")
        verify(
            (v.width, v.height) == size
            and v.average_rate == fps
            and v.duration * v.time_base == Fraction(count, fps),
            "video_format",
        )
        for i, frame in enumerate(f.decode(v)):
            verify(
                not frame.is_corrupt and frame.pts * frame.time_base == Fraction(i, fps),
                f"video_clock_{i}",
            )
            p = frame.planes[0]
            y = np.frombuffer(p, dtype=np.uint8, count=p.line_size * frame.height).reshape(
                frame.height, p.line_size
            )
            markers.append(read_marker(y[:, : frame.width], uhd=fps == 40))
    verify(markers == [r[1] for r in dma], "decoded_counter_vs_dma")
    verify(len(markers) == count, "all_frames_saved")
    if info.get("mov_4176"):
        from s212_mov import dimensions

        geometry = dimensions(path)
        verify(
            fps == 25
            and geometry["geometry_equal"]
            and tuple(geometry["avc_decoded"]) == size
            and geometry["previews"]["NCVW"] == [3840, 2160],
            "mov_header_or_preview",
        )
    samples = 0
    with av.open(str(path)) as f:
        a = f.streams.audio[0]
        verify(
            a.rate == 48000 and a.channels == 2 and a.codec_context.name.startswith("pcm_"),
            "audio_format",
        )
        for frame in f.decode(a):
            verify(frame.pts * frame.time_base == Fraction(samples, 48000), "pcm_discontinuity")
            samples += frame.samples
    verify(samples * fps == len(markers) * 48000, "pcm_length")
    if fps == 40:
        verify(
            report["movies"][0]["sps_rate"] == "40"
            and "Z50_H264_TIMING coded=3840x2160 fps=40/1" in log,
            "avc_rate",
        )
        verify("0x24070e10 size=4 value=0x00000014" in log, "gop_20")
        verify(check_mov(path)["decoded_frames"] == len(markers), "clocks")
    irq = s205_sensor.cadence(log, count, fps)
    if fps == 40:
        from s213_guest import consistent, setup

        fields = setup(log)
        aligned = consistent(fields, len(info.get("avc_setups", [])))
        if info.get("avc40"):
            verify(aligned, "wi_avc40_setup")
    opt = tr["provenance"]["device_options"]
    native = int(opt["Z50_PPC_STREAM_PERIOD_NS"]) * fps == 10**9 and int(opt["Z50_H264_FPS"]) == fps
    result = {
        "profile": info["profile"],
        "guest": info["lab_sha256"],
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "frames": len(markers),
        "fps": fps,
        "pcm_pairs": samples,
        "markers": markers,
        "dma": count,
        "repeated": [r[0] for r in dma if r[3]],
        "native_config": native,
        "irq": irq,
        "native_within_1pct": native and irq[f"cadence_{fps}p_within_1pct"],
        "failures": failures,
        "movie_and_input_verified": not failures and report["cycle"]["passed"],
    }
    if fps == 40:
        result.update(wi_avc_registers=fields, wi_avc40_verified=aligned)
    if fps == 25:
        sensor = json.loads((s205_sensor.OUT / "timing.json").read_bytes())
        result["window"] = s205_sensor.trace(folder, sensor["prm_sha256"])
    (folder / "decoded.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import sys

    failed = False
    for arg in sys.argv[1:]:
        result = check(arg)
        print(
            arg, {k: v for k, v in result.items() if k not in ("markers", "window", "sha256", "guest")}
        )
        failed |= not result["movie_and_input_verified"]
    sys.exit(int(failed))
