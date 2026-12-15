"""Offline 1080p chroma probe for Z50 MOVs and synthetic x264 controls."""

import json
from pathlib import Path

import av
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "emulator/reports/s221-evidence"


def sps(data):
    if len(data) < 10 or data[0] != 1 or data[5] & 31 != 1:
        raise ValueError("Expected one SPS in avcC")
    size = int.from_bytes(data[6:8], "big")
    nal = data[8 : 8 + size]
    if len(nal) != size or size < 5 or nal[0] & 31 != 7:
        raise ValueError("Invalid SPS")
    payload = nal[1:].replace(b"\x00\x00\x03", b"\x00\x00")
    profile, _, level = payload[:3]
    bits = "".join(format(b, "08b") for b in payload[3:])
    pos = 0

    def ue():
        nonlocal pos
        start = bits.index("1", pos)
        end = start + 1 + start - pos
        if end > len(bits) or start - pos > 31:
            raise ValueError("Invalid Exp-Golomb")
        pos = end
        return int(bits[start:end], 2) - 1

    ue()
    if profile in (66, 77, 88):
        return profile, level, 1, 8, 8
    if profile not in (100, 110, 122, 244):
        raise ValueError("Unsupported profile")
    fmt = ue()
    if fmt == 3:
        pos += 1
    if fmt > 3:
        raise ValueError("Bad chroma field")
    return profile, level, fmt, 8 + ue(), 8 + ue()


def probe(path, pattern=False):
    with av.open(str(path)) as inp:
        stream = inp.streams.video[0]
        cc = stream.codec_context
        if cc.name != "h264":
            raise ValueError("AVC expected")
        profile, level, fmt, ybits, cbits = sps(cc.extradata)
        heights = {1: stream.height // 2, 2: stream.height}
        if fmt not in heights:
            raise ValueError("Expected 420 or 422")
        n = 0
        contrast = []
        for f in inp.decode(stream):
            if f.is_corrupt or f.planes[1].height != heights[fmt] or f.planes[1].width * 2 != f.width:
                raise ValueError("SPS / decoded plane mismatch")
            if pattern:
                p = f.planes[1]
                u = np.frombuffer(p, np.uint8, count=p.height * p.line_size).reshape(
                    p.height, p.line_size
                )[:, : p.width]
                if fmt == 1:
                    u = np.repeat(u, 2, axis=0)
                contrast.append(float(abs(u[::2].mean() - u[1::2].mean())))
            n += 1
        if n == 0 or n != stream.frames:
            raise ValueError("Incomplete track")
        return {
            "name": path.name,
            "size": [stream.width, stream.height],
            "rate": str(stream.average_rate),
            "profile_idc": profile,
            "level_idc": level,
            "chroma_format_idc": fmt,
            "depth": [ybits, cbits],
            "chroma_plane": [stream.width // 2, heights[fmt]],
            "decoded": n,
            "min_row_contrast": min(contrast) if contrast else None,
        }


def control(fmt):
    path = OUT / ("pc-" + fmt + ".mov")
    with av.open(str(path), "w") as out:
        v = out.add_stream("libx264", rate=30)
        v.width = 1920
        v.height = 1080
        v.pix_fmt = fmt
        v.thread_count = 2
        v.options = {"preset": "ultrafast", "qp": "12", "g": "15"}
        for i in range(30):
            f = av.VideoFrame(1920, 1080, fmt)
            for idx, p in enumerate(f.planes):
                a = np.frombuffer(p, np.uint8).reshape(-1, p.line_size)
                a[:] = 128
                if idx == 0:
                    a[:, i * 48 : i * 48 + 72] = 190
                elif fmt == "yuv422p":
                    # Cb and Cr are complementary, the 420 control is the
                    # exact vertical pair average of the same source.
                    a[::2] = 64 if idx == 1 else 192
                    a[1::2] = 192 if idx == 1 else 64
            f.pts = i
            for pkt in v.encode(f):
                out.mux(pkt)
        for pkt in v.encode():
            out.mux(pkt)
    return probe(path, True)


def main():
    fhd = OUT.parent / "s125-research/source-clips/DSC_0139.MOV"
    if b"Z 50" not in fhd.read_bytes():
        raise ValueError("Wrong reference")
    result = {
        "fhd": probe(fhd),
        "uhd": probe(OUT.parent / "s219-evidence/stock30/camera.mov"),
        "pc420": control("yuv420p"),
        "pc422": control("yuv422p"),
    }
    if result["pc422"]["min_row_contrast"] < 110 or result["pc420"]["min_row_contrast"] > 1:
        raise ValueError("Bad synthetic controls")
    (OUT / "chroma.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    main()
