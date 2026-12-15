# SPDX-License-Identifier: GPL-3.0-or-later
"""WI width controls, host x264 and MOV verification. No live device access."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import av
import numpy as np
from s198_refs import REPORTS, ROOT, WI, checked, run
from s200_avc import probe, require
from s215_planes import geometry, layout_check
from test_s189_x264 import HARNESS, MODELS, gcc_command

OUT = REPORTS / "s223-evidence"
CASES = [(3840, 2160), (4096, 2032), (4160, 2000), (4176, 1984), (4176, 2176)]
FRAMES = 9


def fixture(folder):
    (journal,) = (REPORTS / folder).glob("202*.json")
    return json.loads(journal.read_bytes())["during"]


def native(image, source, guard, w, h):
    g = geometry(w, h)
    pitch = g["pitch"]
    default = probe(image, guard, w, h, True)
    control = probe(image, guard, w, h, True, width_control=h < 2160)
    require(default["level"] == (51 if h >= 2160 else 41), "constructor level")
    require(control["level"] == 51 and control["regs"]["0xc84"] == "0x4ccc", "level override")
    require(control["difference"] == 0 and control["step"] == pitch
            and control["slot"] == g["slot"], "AVC geometry")
    orig, moved = [run(image, source, w, h, pitch, move) for move in (False, True)]
    require(min(moved["pitch_based_margin"]) > 0, "moved reference room")
    pools = json.loads((REPORTS / "s214-evidence/take25/expanded.json").read_bytes())["pools"]
    base, capacity = pools["45"][1:3]
    count = 34
    require(count * g["slot"] <= capacity, "ring overrun")
    for i in range(count):
        y = base + i * g["slot"] + 128
        require(layout_check(y, y + g["delta"], g, count) == i, "slot")
    return dict(layout=g, original=default, aligned=control, stock_refs=orig,
                moved_refs=moved, ring_margin=capacity-count*g["slot"], slots=count)


def verify(path, w, h):
    errors = [0, 0, 0]
    with av.open(str(path)) as src:
        v = src.streams.video[0]
        require((v.width, v.height, v.average_rate) == (w, h, 25), "MOV geometry/rate")
        level = v.codec_context.extradata[3]
        count = 0
        for i, frame in enumerate(src.decode(v)):
            require(frame.pts * frame.time_base * 25 == i, "MOV PTS")
            require((frame.width, frame.height, frame.format.name) == (w, h, "yuv420p"), "SPS")
            for k, plane in enumerate(frame.planes):
                a = np.frombuffer(plane, np.uint8).reshape(plane.height, plane.line_size)
                a = a[:, :plane.width].astype(np.int16)
                b = 8 if k else 16
                target = np.full_like(a, [32 + 16 * i, 88, 167][k])
                top, bottom, left, right = ([192, 64, 96, 224] if k == 0 else
                                            [168 if k == 1 else 80] * 4)
                target[:b], target[-b:] = top, bottom
                target[:, :b], target[:, -b:] = left, right
                err = int(np.abs(a - target).max())
                require(err <= 8, f"plane {k} frame {i} max deviation {err}")
                errors[k] = max(err, errors[k])
            count += 1
    require(count == FRAMES, "frame count")
    return dict(frames=count, max_error_yuv=errors, level=level, fps=25)


def main(ffmpeg):
    image = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    source, guard = fixture("s197-evidence/minute/w2"), fixture("s199-evidence/minute/guard")
    OUT.mkdir(exist_ok=True)
    results = []
    prefix = Path("C:/msys64/mingw64")
    env = dict(os.environ, Z50_H264_MODEL="1", Z50_H264_STREAM="1", Z50_H264_ENCODE="1",
               Z50_H264_X264="1", Z50_H264_FLOW="0", Z50_H264_ALL_INTRA="0",
               Z50_UHD25="1", Z50_UHD30="0", Z50_UHD40="0", Z50_H264_FPS="25")
    if sys.platform == "win32":
        env["PATH"] = str(prefix/"bin") + os.pathsep + env["PATH"]
        flags = ["-I"+str(prefix/"include/glib-2.0"), "-I"+str(prefix/"lib/glib-2.0/include"),
                 "-L"+str(prefix/"lib"), "-lglib-2.0", str(prefix/"lib/libx264.a"), "-lwinpthread"]
    else:
        flags = subprocess.check_output(["pkg-config", "--libs", "--cflags", "glib-2.0", "x264"],
                                        text=True).split()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        exe = root / "edges.exe"
        (root/"encoder.c").write_text(HARNESS)
        subprocess.run([*gcc_command(), "-std=gnu11", "-O2", "-DZ50_HAVE_X264", "-I",
                        str(MODELS), "encoder.c", *flags, "-lm", "-o", exe.name],
                       cwd=root, env=env, check=True, timeout=90)
        for w, h in CASES:
            row = native(image, source, guard, w, h)
            g = row["layout"]
            proc = subprocess.run([exe, str(w), str(h), str(FRAMES), "--test-edges"],
                                  cwd=root, env=env, stderr=subprocess.PIPE, text=True, timeout=60)
            (OUT / f"{w}x{h}.log").write_text(proc.stderr)
            proc.check_returncode()
            require(f"pitch={g['pitch']} offset=128 delta={g['delta']}" in proc.stderr
                    and f"coded={w}x{h} fps=25/1" in proc.stderr, "model layout/timing")
            with av.open(str(root / "movie.h264")) as raw:
                stream = raw.streams.video[0]
                next(raw.decode(stream))
                require(stream.codec_context.framerate == 25, f"elementary rate {stream.codec_context.framerate}")
            path = OUT / f"host-{w}x{h}.mov"
            subprocess.run([ffmpeg, "-v", "error", "-xerror", "-y", "-i", "movie.h264",
                            "-c:v", "copy", str(path)], cwd=root, check=True, timeout=30)
            row["host_movie"] = verify(path, w, h)
            print(w, h, row["host_movie"], flush=True)
            results.append(row)
    boundary = []
    for width in (3840, 4176):
        for height in (1984, 2144, 2160, 2176, 2784):
            r = probe(image, guard, width, height, True)
            require(r["level"] == (41 if height < 2160 else 51), "level boundary")
            boundary.append({key: r[key] for key in ("output", "level", "blocks", "difference", "regs")})
    data = dict(wi=WI, cases=results, boundary=boundary, scope="Separate WI runs with synthetic IRQs, model x264 from "
                "padded test NV12, host FFmpeg mux. No IIP, camera, live DMA, WI mux or timing proof.")
    (OUT/"width.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ffmpeg", default="ffmpeg")
    main(parser.parse_args().ffmpeg)
