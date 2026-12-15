"""Verify decoded equivalence of a remuxed W2 MOV with its original."""

import hashlib
import json
import sys
from pathlib import Path

import av


def inspect(path):
    audio = hashlib.sha256()
    pictures = hashlib.sha256()
    n = samples = 0
    with av.open(str(path)) as src:
        (video,) = src.streams.video
        (pcm,) = src.streams.audio
        video.thread_type = "AUTO"
        config = video.codec_context.extradata
        if config[:3] != bytes.fromhex("016400") or config[8:12] != b"\x67" + config[1:4]:
            raise ValueError("Unexpected High Profile avcC or SPS")
        if pcm.codec_context.name != "pcm_s16le" or pcm.rate != 48000 or pcm.channels != 2:
            raise ValueError("Unexpected PCM track")
        for f in src.decode(video=0, audio=0):
            if f.is_corrupt:
                raise ValueError("Corrupt frame")
            if isinstance(f, av.AudioFrame):
                if f.pts * f.time_base * 48000 != samples:
                    raise ValueError("Audio timestamp discontinuity")
                audio.update(f.to_ndarray().tobytes())
                samples += f.samples
                continue
            if f.pts * f.time_base * 25 != n or (f.width, f.height) != (3840, 2560):
                raise ValueError("Unexpected frame size or timestamp")
            digest = hashlib.blake2b(digest_size=16)
            for plane in f.planes:
                if plane.width != plane.line_size:
                    raise ValueError("Unexpected pitch")
                digest.update(memoryview(plane)[: plane.height * plane.width])
            pictures.update(digest.digest())
            n += 1
        if n == 0 or n != video.frames or samples != 1920 * n:
            raise ValueError("Incomplete media")
        return dict(
            name=path.name,
            level_idc=config[3],
            frames=n,
            samples=samples,
            video_sha256_of_blake2b128=pictures.hexdigest(),
            pcm_sha256=audio.hexdigest(),
        )


if __name__ == "__main__":
    original, copy, report = map(Path, sys.argv[1:])
    a, b = inspect(original), inspect(copy)
    if (a["level_idc"], b["level_idc"]) != (51, 60) or any(
        a[k] != b[k] for k in a if k not in ("name", "level_idc")
    ):
        raise ValueError("Unexpected levels or media changed")
    report.write_text(json.dumps([a, b], indent=2))
    print(a, b)
