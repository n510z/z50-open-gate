"""Read only the two objects from the current trial. Check every video frame locally."""

import argparse
import hashlib
import json
import struct
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

import av


def check(path, *, expected_size=(3840, 2160)):
    with av.open(str(path)) as mov:
        v = mov.streams.video[0]
        rate = v.average_rate
        duration = v.duration * v.time_base
        n = 0
        for frame in mov.decode(v):
            if frame.is_corrupt or frame.pts is None or frame.pts * frame.time_base != n / rate:
                raise ValueError(f"bad frame or PTS at {n}")
            n += 1
        if not (v.frames == n and duration == n / rate and (v.width, v.height) == expected_size):
            raise ValueError("Unexpected track")
        result = {
            "codec": v.codec_context.name,
            "rate": str(rate),
            "frames": n,
            "duration": float(duration),
            "size": [v.width, v.height],
            "decoded": True,
            "all_pts": True,
        }
    with av.open(str(path)) as mov:
        a = mov.streams.audio[0]
        samples = 0
        for f in mov.decode(a):
            if f.is_corrupt or f.pts * f.time_base != Fraction(samples, a.rate):
                raise ValueError("PCM discontinuity")
            samples += f.samples
        result.update(
            audio=a.codec_context.name,
            rate_hz=a.rate,
            channels=a.channels,
            samples=samples,
            delta=float(samples - duration * a.rate),
        )
    return result


def run(folder):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mv10/apps/live"))
    import livecore as lc

    items = json.loads((folder / "objects.json").read_bytes())
    if len(items) != 2:
        raise ValueError("Expected two objects")
    with tempfile.TemporaryDirectory(prefix="s206-camera-") as tmp:
        files = []
        with lc.WpdCamera(require_vid="vid_04b0&pid_0444") as cam:
            for i, entry in enumerate(items):
                handle = entry["handle"]
                data, resp = cam.read(0x1008, (handle,))
                if (
                    resp[0] != 0x2001
                    or struct.unpack_from("<I", data, 8)[0] != entry["size"]
                    or data[53 : 53 + data[52] * 2].decode("utf-16le").strip("\0") != entry["name"]
                ):
                    raise ValueError("Object changed")
                sha = hashlib.sha256()
                path = Path(tmp) / f"{i}.mov"
                files.append(path)
                with path.open("xb") as out:
                    while out.tell() < entry["size"]:
                        amount = min(8 * 1024 * 1024, entry["size"] - out.tell())
                        part, resp = cam.read(0x101B, (handle, out.tell(), amount))
                        if resp[0] != 0x2001 or not 0 < len(part) <= amount:
                            raise OSError(resp)
                        sha.update(part)
                        out.write(part)
                entry["sha256"] = sha.hexdigest()
                print("Read", entry["name"], flush=True)
        (folder / "transfer.json").write_text(json.dumps(items, indent=2))
        print("USB closed", flush=True)
        for entry, path in zip(items, files, strict=True):
            entry["video"] = check(path)
            (folder / "verification.json").write_text(json.dumps(items, indent=2))
            print(entry, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--read-trial", type=Path, required=True)
    run(p.parse_args().read_trial)
