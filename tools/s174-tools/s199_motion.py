"""Check 25p WI output against every frame of the offline 60-image testsrc2 sequence."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from s189_motion import pictures
from s199_guard import DEST, table


def identify(src, movie, first=0):
    if not 3 <= len(movie) <= len(src):
        raise ValueError("Expected a partial or single source period")
    a, b = (x - x.mean(axis=0) for x in (src, movie))
    corr = (b @ a.T) / np.maximum(1e-6, np.outer(np.linalg.norm(b, axis=1), np.linalg.norm(a, axis=1)))
    best = corr.argmax(axis=1)
    confidence = corr.max(axis=1)
    return dict(
        nearest=best.tolist(),
        minimum=float(confidence.min()),
        average=float(confidence.mean()),
        mismatch=np.flatnonzero(best != (first + np.arange(len(b))) % len(src)).tolist(),
    )


def verify(folder, reference, ffmpeg):
    movie = folder / "fat-001.mov"
    result = json.loads((folder / "movie.json").read_bytes())
    path = result["input_path"]
    trace = json.loads((folder / "trace.json").read_bytes())
    plan = json.loads((DEST / "plans.json").read_bytes())["guard"]
    if (
        trace["uhd25"]["lab_sha256"] != plan["lab_sha256"]
        or result["cycle"]["failures"]
        or path["repeated_buffers"]
        or path["errors"]
        or not path["wi_order"]
    ):
        raise ValueError("Invalid recording")
    with av.open(str(reference)) as s:
        v = s.streams.video[0]
        if (v.width, v.height, v.frames) != (1400, 932, 60):
            raise ValueError("Expected 1400x932 testsrc2 with 60 frames")
    with av.open(str(movie)) as s:
        v = s.streams.video[0]
        if (v.width, v.height, v.average_rate) != (3840, 2560, 25) or v.frames != path["transfers"]:
            raise ValueError("Unexpected MOV")
        count = v.frames
        samples = {0, count // 2, count - 2, count - 1}
        canvas = Image.new("RGB", (1000, 800), "#101927")
        draw = ImageDraw.Draw(canvas)
        title = ImageFont.truetype("segoeuib.ttf", 24)
        text = ImageFont.truetype("segoeui.ttf", 19)
        draw.text(
            (20, 12),
            "QEMU   /   Guard    •    3840 × 2560    /    25p    •    Тест движения",
            font=title,
            fill="white",
        )
        n = 0
        for i, f in enumerate(s.decode(v)):
            if f.is_corrupt or f.pts * f.time_base * 25 != i:
                raise ValueError("Invalid video timestamp or data")
            if i in samples:
                x, y = 20 + (n % 2) * 490, 53 + (n // 2) * 370
                canvas.paste(f.to_image().resize((468, 312), Image.Resampling.LANCZOS), (x, y))
                draw.text(
                    (x, y + 316),
                    f"Кадр {i + 1} из {count}     •     {i * 40} мс",
                    font=text,
                    fill="#ceefff",
                )
                n += 1
        if n != 4 or i + 1 != count:
            raise ValueError("Truncated MOV")
    # Sensor coordinates are quarter scale. Use the inner 1396 by 929
    # full source pixels, not a centred 16:9 extraction.
    src = pictures(ffmpeg, reference, "crop=1396:929:2:0:exact=1", 61)
    decoded = pictures(ffmpeg, movie, "", 61)
    if len(decoded) != count or len(src) != 60:
        raise ValueError("Incomplete independent decode")
    ids = [
        int(n)
        for n in re.findall(
            r"^Z50_IIP_VIDEO_DMA .*?input=(\d+) ",
            (folder / "devices.log").read_text(errors="replace"),
            re.M,
        )
    ]
    # WI may start on any of four preloaded bank slots. Require the
    # native descriptor/row validation above, then check the pixels
    # against all 60 candidates independently of the submission IDs.
    if len(ids) != count or ids[0] not in range(4):
        raise ValueError("Missing transfers or invalid starting slot")
    result = identify(src, decoded, first=ids[0])
    afn = [
        dict(
            caller=e["afn"]["caller"],
            mode=e["mode"],
            prep=e["prep"],
            args=e["afn"]["stack"][:7],
            **table(e["afn"]["table"]),
        )
        for e in trace["events"]
        if "afn" in e
    ]
    result.update(
        transfers=ids,
        afn=afn,
        record_size_calls=sum(a["output"] == plan["output"] for a in afn),
        source_sha256=sha256(reference.read_bytes()).hexdigest(),
        mov_sha256=sha256(movie.read_bytes()).hexdigest(),
    )
    (DEST / "motion.json").write_text(json.dumps(result, indent=2))
    canvas.save(DEST / "motion.png")
    print(result["nearest"], result["minimum"], len(afn), result["record_size_calls"])
    expected = [(ids[0] + i) % len(src) for i in range(count)]
    if result["mismatch"] or ids != expected or result["minimum"] < 0.75:
        raise ValueError("Motion or transfer order unconfirmed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("--ffmpeg", default="ffmpeg")
    opt = p.parse_args()
    verify(DEST / "qemu-motion", opt.reference, opt.ffmpeg)
