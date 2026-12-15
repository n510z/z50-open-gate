"""Compare two physical recordings from one scene. No USB and no movie edits."""

import argparse
import json
from pathlib import Path
import numpy as np
from s190_uhd import FIELD, GUARD
from s198_camera import geometry, integrity, scan, read, summarize
from s199_row import measure


def scan_edges(folder):
    """Collect edge profiles during full verification, before any RGB conversion."""
    levels = []

    def collect(f):
        if (
            (f.width, f.height) != (3840, 2560)
            or f.format.name not in ("yuv420p", "yuvj420p")
            or f.color_range != 2
        ):
            raise ValueError("Unexpected Z50 frame")
        p = f.planes[0]
        y = np.frombuffer(p, dtype=np.uint8).reshape(p.height, p.line_size)[:, : p.width]
        levels.append([y[:8].mean(axis=1), y[-8:].mean(axis=1)])

    data = integrity(folder, observe=collect)
    vals = np.array(levels)
    bottom = vals[:, 1, -1] - vals[:, 1, -2]
    top = vals[:, 0, 0] - vals[:, 0, 1]
    # A smooth gradient can also produce a nonzero last-row difference.
    residual = bottom - (vals[:, 1, -3] - vals[:, 1, -7]) / 4

    def stats(x):
        return dict(
            min=float(x.min()),
            mean=float(x.mean()),
            max=float(x.max()),
            phases=[float(x[i::3].mean()) for i in range(3)],
        )

    edges = dict(
        name=data["name"],
        frames=len(levels),
        top=stats(top),
        bottom=stats(bottom),
        bottom_minus_local_gradient=stats(residual),
        mean_rows=vals.mean(axis=0).tolist(),
        bottom_per_frame=bottom.round(5).tolist(),
    )
    (folder / "all-edges.json").write_text(json.dumps(edges, indent=2, allow_nan=False))
    print(data["name"], data["decoded"], edges["bottom"], flush=True)
    return data


def inspect(folder, photo, expected, ffmpeg=None):
    (journal,) = folder.glob("*-c2b-*.json")
    log = json.loads(journal.read_bytes())
    row = tuple(int(v, 16) for v in log["snaps"]["rec_1.5s"]["isp_row5"])
    rect = log["during"]["rectangles"]
    recheck = read(folder.parent, "recheck")
    if (
        row != expected
        or log["during"]["coded"] != [3840, 2560]
        or len(rect) != 2
        or any((a[0], a[3]) != ((2 << 16) | (row[5] + 4), (3992 << 16) | 4) for a in rect)
        or not recheck["undo_verified"]
        or recheck["prm"] != 0
    ):
        raise ValueError("Unexpected active profile, IMP rectangles or rollback")
    if ffmpeg:
        scan_edges(folder)
        scan(folder, ffmpeg)
        geometry(folder, photo, read(folder, "integrity")["decoded"])
    data = summarize(folder)
    if data["reference"] != photo.name:
        raise ValueError("Reference mismatch")
    stats, _ = measure(folder.name, folder)
    return dict(data, row=stats["Y"], isp=row)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("photo", type=Path)
    p.add_argument("field", type=Path)
    p.add_argument("guard", type=Path)
    p.add_argument("--ffmpeg", default="ffmpeg")
    p.add_argument("--cached", action="store_true")
    opt = p.parse_args()
    a, b = [
        inspect(f.resolve(), opt.photo, r, None if opt.cached else opt.ffmpeg)
        for f, r in [(opt.field, FIELD), (opt.guard, GUARD)]
    ]
    result = dict(
        field=a,
        guard=b,
        change_y=b["row"]["delta"] - a["row"]["delta"],
        note="Fixed scene, camera position and focus required. Photo overlap is not sensor coverage.",
    )
    (opt.guard / "comparison.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    for data in (a, b):
        print(
            data["name"],
            data["min_overlap"],
            data["min_margin_lrtb"],
            data["row"]["delta"],
            data["tail"],
        )
