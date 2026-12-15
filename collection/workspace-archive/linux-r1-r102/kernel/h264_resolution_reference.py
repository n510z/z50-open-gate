"""Generate matched HD and UHD H.264 streams and independent sample hashes."""
import argparse
import hashlib
import json
import zlib
from fractions import Fraction
from pathlib import Path

import av


def generate(source, directory):
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    if source_hash != json.loads(source.with_suffix(".JSON").read_text())["sha256"]:
        raise ValueError("Source fixture changed")
    directory.mkdir(parents=True, exist_ok=True)
    for name, scale in (("BENCHUHD", 1), ("BENCHHD", 2)):
        path = directory / (name + ".264")
        width, height = 3840 // scale, 2160 // scale
        with av.open(str(source)) as src, av.open(str(path), "w", format="h264") as dst:
            stream = dst.add_stream("libx264", rate=30)
            stream.width, stream.height, stream.pix_fmt = width, height, "yuv420p"
            stream.options = {"preset": "veryfast", "qp": "32", "x264-params":
                              "keyint=30:min-keyint=30:scenecut=0:bframes=0:ref=1:threads=1:repeat-headers=1"}
            for n, frame in enumerate(src.decode(video=0)):
                picture = frame.reformat(width=width, height=height, format="yuv420p")
                # A small luma tag at each observation site distinguishes consecutive
                # pictures even when quantization preserves an unchanged background.
                plane = picture.planes[0]
                data = bytearray(plane)
                for row in (16, 640, 1080, 2128):
                    for dy in range(8):
                        pos = (row // scale + dy) * plane.line_size + 1920 // scale
                        data[pos:pos+32] = bytes([32 + 24*n]) * 32
                plane.update(data)
                picture.pts, picture.time_base, picture.pict_type = n, Fraction(1, 30), 0
                for packet in stream.encode(picture):
                    dst.mux(packet)
            for packet in stream.encode():
                dst.mux(packet)
        points = [(x // scale, y // scale) for x, y in ((256,256), (960,640), (1920,1080), (3072,1600))]
        frames = []
        with av.open(str(path)) as src:
            for n, frame in enumerate(src.decode(video=0), 1):
                if (frame.width, frame.height, frame.pict_type) != (width, height, 1 if n == 1 else 2):
                    raise ValueError("Unexpected geometry or picture type")
                luma, cb, cr = frame.planes
                def read(plane, x, y, count):
                    start = y * plane.line_size + x
                    return memoryview(plane)[start:start + count]
                pixels = bytearray()
                for x, y in points:
                    pixels.extend(read(luma, x, y, 16))
                for x, y in points:
                    uv = bytearray(16)
                    uv[::2], uv[1::2] = read(cb, x//2, y//2, 8), read(cr, x//2, y//2, 8)
                    pixels.extend(uv)
                frames.append(dict(output_ordinal=n, sample_sha256=hashlib.sha256(pixels).hexdigest()))
        if len(frames) != 8 or len({f["sample_sha256"] for f in frames}) != 8:
            raise ValueError("The eight reference pictures must be distinguishable")
        data = path.read_bytes()
        manifest = dict(source=source.name, source_sha256=source_hash, sha256=hashlib.sha256(data).hexdigest(),
                        width=width, height=height, qp=32, output_frames=frames)
        path.with_suffix(".JSON").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(name, len(data), hex(zlib.crc32(data)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    generate(args.source, args.directory)
