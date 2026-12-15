"""Generate one baseline IDR and check the visible bytes of a Z50 decoder dump."""
import argparse
import hashlib
import json
from pathlib import Path

SIZE = 64


def visible(data, pitch, width, height):
    if pitch < width or len(data) < (height - 1) * pitch + width:
        raise ValueError("plane is too short for its visible rectangle and pitch")
    return b"".join(data[y*pitch:y*pitch+width] for y in range(height))


def generate(directory):
    import av
    import numpy as np

    directory.mkdir(parents=True, exist_ok=False)
    stream_path = directory / "one-idr.264"
    image = np.empty((SIZE, SIZE, 3), dtype=np.uint8)
    for y in range(SIZE):
        for x in range(SIZE):
            image[y, x] = ((4*x + y) % 256, (2*x + 3*y) % 256, (255 - 3*x + y) % 256)
    with av.open(str(stream_path), "w", format="h264") as mux:
        enc = mux.add_stream("libx264", rate=1)
        enc.width = enc.height = SIZE
        enc.pix_fmt = "yuv420p"
        enc.options = {"profile": "baseline", "x264-params": "keyint=1:bframes=0:ref=1:repeat-headers=1:threads=1"}
        for packet in enc.encode(av.VideoFrame.from_ndarray(image, format="rgb24")) + enc.encode():
            mux.mux(packet)
    with av.open(str(stream_path), format="h264") as demux:
        frames = list(demux.decode(video=0))
    if len(frames) != 1 or not frames[0].key_frame or frames[0].format.name != "yuv420p":
        raise ValueError("expected a single 8-bit reference frame")
    planes = frames[0].planes
    y = visible(bytes(planes[0]), planes[0].line_size, SIZE, SIZE)
    u, v = (visible(bytes(p), p.line_size, SIZE//2, SIZE//2) for p in planes[1:])
    uv = bytearray(len(u) + len(v))
    uv[0::2], uv[1::2] = u, v
    reference = {key: hashlib.sha256(buf).hexdigest() for key, buf in
                 (("annexb", stream_path.read_bytes()), ("Y", y), ("CbCr", uv))}
    (directory / "sha256.json").write_text(json.dumps(reference, indent=2) + "\n")
    (directory / "reference.y").write_bytes(y)
    (directory / "reference.cbcr").write_bytes(uv)


def check(directory, luma, chroma, y_pitch, c_pitch):
    expected = json.loads((directory / "sha256.json").read_text())
    if hashlib.sha256((directory / "one-idr.264").read_bytes()).hexdigest() != expected["annexb"]:
        raise ValueError("reference bitstream checksum mismatch")
    for name, data, pitch, rows in (("Y", luma.read_bytes(), y_pitch, SIZE),
                                     ("CbCr", chroma.read_bytes(), c_pitch, SIZE//2)):
        if hashlib.sha256(visible(data, pitch, SIZE, rows)).hexdigest() != expected[name]:
            raise ValueError(name + " visible samples differ from the software decode")


def sequence(source, manifest, limit):
    """Hash decoded frames in presentation order, excluding decoder stride padding."""
    import av

    if limit < 1:
        raise ValueError("frame limit must be positive")
    frames = []
    with av.open(str(source)) as demux:
        stream = demux.streams.video[0]
        if stream.codec_context.name != "h264":
            raise ValueError("expected H.264")
        for f in demux.decode(stream):
            if f.format.name not in ("yuv420p", "yuvj420p"):
                raise ValueError("expected 8-bit planar 4:2:0 software output")
            y, u, v = [visible(bytes(p), p.line_size, p.width, p.height) for p in f.planes]
            uv = bytearray(2*len(u))
            uv[::2], uv[1::2] = u, v
            frames.append(dict(width=f.width, height=f.height, pts=f.pts,
                               picture=av.video.frame.PictureType(f.pict_type).name,
                               Y=hashlib.sha256(y).hexdigest(), CbCr=hashlib.sha256(uv).hexdigest()))
            if len(frames) == limit:
                break
    if not frames:
        raise ValueError("stream produced no frames")
    with source.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    manifest.write_text(json.dumps(dict(source_sha256=digest, frames=frames), indent=2)+"\n")
    return frames


def generate_uhd(directory):
    import av
    import numpy as np

    directory.mkdir(parents=True, exist_ok=False)
    video = directory / "uhd-ipb.mp4"
    width, height = 3840, 2160
    y, x = np.ogrid[:height, :width]
    # Modest spatial detail, distinct chroma and motion. No repeated frames.
    base = (16 + 9*((x//96 + y//80) % 24)).astype(np.uint8)
    with av.open(str(video), "w") as mux:
        stream = mux.add_stream("libx264", rate=30)
        stream.width, stream.height, stream.pix_fmt = width, height, "yuv420p"
        stream.options = {"preset": "veryfast", "x264-params":
                          "keyint=30:min-keyint=30:scenecut=0:b-adapt=0:bframes=2:ref=2:threads=2"}
        for i in range(12):
            f = av.VideoFrame(width, height, "yuv420p")
            luma = base.copy()
            luma[400:960, 160+i*112:800+i*112] = 230
            for plane, data in zip(f.planes, (luma, np.full((height//2,width//2), 64+4*i, np.uint8),
                                              np.full((height//2,width//2), 192-3*i, np.uint8))):
                padded = np.zeros((plane.height, plane.line_size), dtype=np.uint8)
                padded[:, :plane.width] = data
                plane.update(padded)
            for packet in stream.encode(f):
                mux.mux(packet)
        for packet in stream.encode():
            mux.mux(packet)
    frames = sequence(video, directory/"sha256.json", 12)
    if (len(frames) != 12 or {f["picture"] for f in frames} != {"I","P","B"}
            or len({f["Y"] for f in frames}) != 12):
        raise ValueError("UHD fixture lacks expected frame ordering or motion")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("generate").add_argument("directory", type=Path)
    modes.add_parser("generate-uhd").add_argument("directory", type=Path)
    seq = modes.add_parser("sequence")
    seq.add_argument("source", type=Path)
    seq.add_argument("manifest", type=Path)
    seq.add_argument("--frames", type=int, default=30)
    verify = modes.add_parser("check")
    for arg in ("directory", "luma", "chroma"):
        verify.add_argument(arg, type=Path)
    verify.add_argument("--y-pitch", type=int, required=True)
    verify.add_argument("--c-pitch", type=int, required=True)
    args = parser.parse_args()
    if args.mode == "generate":
        generate(args.directory)
    elif args.mode == "generate-uhd":
        generate_uhd(args.directory)
    elif args.mode == "sequence":
        sequence(args.source, args.manifest, args.frames)
    else:
        check(args.directory, args.luma, args.chroma, args.y_pitch, args.c_pitch)
        print("Both visible planes match")
