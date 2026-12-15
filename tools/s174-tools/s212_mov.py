"""Cross-check MOV display geometry, samples, raw decoding and Nikon thumbnails. Read only."""

import json
import mmap
import struct
import sys
from pathlib import Path

import av
from s186_date import atoms, inspect

REPORTS = Path(__file__).resolve().parents[2] / "emulator/reports"
OUT = REPORTS / "s212-evidence"
CASES = {
    "camera_32_input": "s208-evidence/burst2/camera.mov",
    "camera_Guard": "s199-evidence/minute/guard/video/DSC_0026.MOV",
    "camera_Guard_low": "s210-evidence/guard72/camera.mov",
    "qemu_4176": "s206-evidence/25-native/qemu/fat-001.mov",
    "qemu_4176_corrected": "s212-evidence/qemu/fat-001.mov",
    "qemu_40": "s206-evidence/40-fast/qemu/fat-001.mov",
}


def dimensions(path, *, decode_previews=True):
    with (
        path.open("rb") as f,
        mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data,
    ):
        previews = inspect(data)["previews"] if decode_previews else None
        boxes = list(atoms(data, 0, len(data)))
        tracks = [(a, z) for k, a, z in boxes if k == b"moov/trak"]
        ((lo, hi),) = [
            (a, z)
            for a, z in tracks
            if any(
                k.endswith(b"/hdlr") and a <= i < z and data[i + 8 : i + 12] == b"vide"
                for k, i, _ in boxes
            )
        ]

        def child(lo, hi, key):
            (hit,) = [
                (a, z) for k, a, z in atoms(data, lo, hi, b"x/") if k == b"x/" + key
            ]
            return hit

        _, end = child(lo, hi, b"tkhd")
        display = [v / 65536 for v in struct.unpack_from(">II", data, end - 8)]
        for key in (b"mdia", b"minf", b"stbl", b"stsd"):
            lo, hi = child(lo, hi, key)
        a, z = child(lo + 8, hi, b"avc1")
        sample = list(struct.unpack_from(">HH", data, a + 24))
        extra = {k[2:]: data[i:j] for k, i, j in atoms(data, a + 78, z, b"x/")}
        pixel = list(struct.unpack(">II", extra[b"pasp"])) if b"pasp" in extra else None
        config = extra[b"avcC"]
    # Decode a packet using the AVC configuration only, without track dimensions.
    raw = av.CodecContext.create("h264", "r")
    raw.extradata = config
    raw.thread_count = 1
    decoded = None
    with av.open(str(path)) as mov:
        track = mov.streams.video[0]
        for packet in mov.demux(track):
            frames = raw.decode(av.Packet(bytes(packet)))
            if frames:
                first = frames[0]
                if first.is_corrupt:
                    raise ValueError("Corrupt first frame")
                decoded = [first.width, first.height]
                break
        if not decoded:
            raise ValueError("No AVC frame")
        return {
            "file": path.relative_to(REPORTS).as_posix()
            if path.is_relative_to(REPORTS)
            else path.name,
            "tkhd": display,
            "avc1": sample,
            "avc_decoded": decoded,
            "pasp": pixel,
            "rate": str(track.average_rate),
            "previews": previews,
            "geometry_equal": display == sample == decoded,
            "level": config[3],
        }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            print(dimensions(Path(arg)))
    else:
        result = {name: dimensions(REPORTS / path) for name, path in CASES.items()}
        OUT.mkdir(exist_ok=True)
        (OUT / "mov.json").write_text(json.dumps(result, indent=2), "utf8")
        print(result)
