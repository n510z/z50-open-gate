"""Relate sampled stock clock-stop states to UHD frame progress on the Z50."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

from h264_trace import unpack


def intervals(header):
    report = json.loads(header.with_name("report.json").read_text(encoding="utf-8"))
    signatures = report["matching_frames"]
    version, done, rows = unpack(header.read_bytes())
    if version not in (9, 10) or done:
        raise ValueError("Expected a multipart HC09/HC10 capture header")
    parts = sorted(header.parent.glob(f"H{header.stem[2:]}P[0-9][0-9][0-9][0-9].BIN"))
    spans = []
    current = None
    for index, p in enumerate([header, *parts], start=-1):
        v, completion, rows = unpack(p.read_bytes())
        if v != version or done or (index >= 0 and int(p.stem[-4:]) != index):
            raise ValueError(f"Invalid capture part {p}")
        done = completion
        for row in rows:
            timestamp, active = row[0], row[294]
            frames = []
            if active in (1, 2) and active == row[139] and row[6] & 2:
                signature = hashlib.sha256(struct.pack("<32I", *row[140:172])).hexdigest()
                frames = signatures.get(signature, [])
            if len(frames) != 1:
                current = None
                continue
            frame = frames[0]
            pair = [hex(x) for x in row[291:293]]
            if (current is None or pair != current["gate_words"]
                    or not 0 < timestamp-current["last_ms"] <= 500
                    or frame <= current["last_frame"]):
                current = dict(gate_words=pair, first_ms=timestamp, first_frame=frame, samples=0)
                spans.append(current)
            current.update(last_ms=timestamp, last_frame=frame, samples=current["samples"]+1)
            dt = timestamp-current["first_ms"]
            if dt:
                current["frame_progress_per_second"] = 1000*(frame-current["first_frame"])/dt
    if not parts or not spans:
        raise ValueError("No capture with uniquely verified UHD frames")
    return dict(capture=header.name, completion=done, movie=report["source_movie"], intervals=spans)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("headers", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = [intervals(header) for header in args.headers]
    with args.out.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
