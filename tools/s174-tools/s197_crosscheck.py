"""Local intensity registration in output pixels, independent of s191 phase matching.

Measure a stationary, nearly aligned 3:2 movie against a 3:2 still. A positive
edge denotes a loss relative to the still. This cannot establish sensor limits.

For comparison, OpenCV uses bilinear patch sampling in its optical flow tracker
https://github.com/opencv/opencv/blob/6d24c76749657d234964e39dd9a0bee852177e31/modules/video/src/lkpyramid.cpp#L164-L189
Here both images stay at output resolution. Patch gradients are projected off
the local intensity and constant components to allow for exposure differences.
"""

import argparse
import json
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageFilter


def smooth(image, radius):
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)


def patch(image, x, y, r, step=3):
    """Bilinear intensities, centred using the same even-sized window in both views."""
    i, j = int(x), int(y)
    a, b = x - i, y - j

    def pixels(dx, dy):
        return image[j - r + dy : j + r + dy : step, i - r + dx : i + r + dx : step]

    return (
        (1 - a) * (1 - b) * pixels(0, 0)
        + a * (1 - b) * pixels(1, 0)
        + (1 - a) * b * pixels(0, 1)
        + a * b * pixels(1, 1)
    ).ravel()


def track(pair, x, y, r):
    # Inverse compositional translation with per-window gain and offset.
    d = np.zeros(2)
    for still, movie in pair:
        v = patch(movie, x, y, r)
        v -= v.mean()
        if v.std() < 5:
            return
        norm2 = v @ v
        g = np.stack(
            [
                (patch(movie, x + i, y + j, r) - patch(movie, x - i, y - j, r)) * 0.5
                for i, j in [(1, 0), (0, 1)]
            ]
        )
        g -= g.mean(1, keepdims=True)
        g -= np.outer(g @ v / norm2, v)
        h = g @ g.T
        lo, hi = np.linalg.eigvalsh(h)
        if lo < max(len(v) * 0.02, hi / 60):
            return
        inv = np.linalg.inv(h) @ g
        for _ in range(10):
            u = patch(still, x + d[0], y + d[1], r)
            u -= u.mean()
            gain = (u @ v) / norm2
            if not 0.4 < gain < 2.5:
                return
            delta = inv @ (v - u / gain)
            d += delta
            if np.max(np.abs(d)) > 12:
                return
            if np.max(np.abs(delta)) < 0.01:
                break
        if (u @ v) ** 2 < 0.97**2 * norm2 * (u @ u):
            return
    if np.max(np.abs(delta)) < 0.08:
        return d


def edges(fit):
    # Coordinates use the normalised movie rectangle [-0.5,+0.5] in each axis.
    return np.array(
        [
            fit[2, 0] - fit[0, 0] / 2,
            -fit[2, 0] - fit[0, 0] / 2,
            fit[2, 1] - fit[1, 1] / 2,
            -fit[2, 1] - fit[1, 1] / 2,
        ]
    )


def worst_endpoints(fit):
    """Evaluate the larger loss across the two ends of each affine edge."""
    tilt = np.abs([fit[1, 0], fit[1, 0], fit[0, 1], fit[0, 1]]) * 0.5
    return edges(fit) + tilt


def polygon_percent(fit, w=3840, h=2560):
    """Clip all four transformed video edges to the still, including tilt."""
    rect = np.array([[0.0, 0.0], [w, 0.0], [w, h], [0.0, h]])
    poly = list(rect + np.c_[rect / [w, h] - 0.5, np.ones(4)] @ fit)
    for axis, bound, sign in ((0, 0, 1), (0, w, -1), (1, 0, 1), (1, h, -1)):
        clipped = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = (a[axis] - bound) * sign, (b[axis] - bound) * sign
            if (da >= 0) != (db >= 0):
                clipped.append(a + (b - a) * da / (da - db))
            if db >= 0:
                clipped.append(b)
        poly = clipped
    area = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(poly, poly[1:] + poly[:1]))
    return round(float(abs(area) * 50 / (w * h)), 7)


def measure(still, movie, r=84):
    w, h = movie.size
    pair = [(smooth(still, radius), smooth(movie, radius)) for radius in (3.0, 1.25)]
    rows = []
    for y in np.linspace(r + 14, h - r - 14, 16).round().astype(int):
        for x in np.linspace(r + 14, w - r - 14, 24).round().astype(int):
            delta = track(pair, x, y, r)
            if delta is not None:
                rows.append([x / w - 0.5, y / h - 0.5, 1, *delta])
    if len(rows) < 25:
        raise ValueError("Too few reliable local translations")
    data = np.asarray(rows)
    x, y = data[:, :3], data[:, 3:]
    use = np.ones(len(rows), dtype=bool)
    # Slowly shrinking inlier sets took 15 iterations on DSC_0313.
    for _ in range(48):
        fit, _, rank, _ = np.linalg.lstsq(x[use], y[use], rcond=None)
        residual = np.linalg.norm(x @ fit - y, axis=1)
        if rank < 3 or use.sum() < 22:
            raise ValueError("Poor spatial support")
        keep = residual < max(0.30, 3 * np.median(residual[use]))
        if np.array_equal(use, keep):
            break
        use = keep
    else:
        raise ValueError("Spatial fit did not converge")
    rng = np.random.default_rng(197)
    groups = ((x[use, :2] + 0.5) * [6, 4]).astype(int) @ [1, 6]
    cells = np.unique(groups)
    samples = []
    endpoints = []
    for _ in range(500):
        counts = np.bincount(rng.choice(cells, size=len(cells)), minlength=24)
        weights = np.sqrt(counts[groups, None])
        trial, _, rank, _ = np.linalg.lstsq(x[use] * weights, y[use] * weights, rcond=None)
        if rank == 3:
            samples.append(edges(trial))
            endpoints.append(worst_endpoints(trial))
    loss = edges(fit)
    overlap = np.prod(1 - np.maximum(loss, 0).reshape(2, 2).sum(1) / [w, h])
    box = x[use, :2] + 0.5
    support = [
        int((box[:, 0] < 0.2).sum()),
        int((box[:, 0] > 0.8).sum()),
        int((box[:, 1] < 0.2).sum()),
        int((box[:, 1] > 0.8).sum()),
    ]
    return dict(
        matches=len(rows),
        inliers=int(use.sum()),
        cells=len(cells),
        support=[box.min(0).round(4).tolist(), box.max(0).round(4).tolist()],
        support_per_edge=support,
        extrapolated=[name for name, n in zip(("left", "right", "top", "bottom"), support) if not n],
        rms=float(np.sqrt(np.mean(residual[use] ** 2))),
        displacement_affine=fit.round(4).tolist(),
        loss=loss.round(3).tolist(),
        worst_endpoint_loss=worst_endpoints(fit).round(3).tolist(),
        endpoint_bootstrap_2p5_97p5=np.percentile(endpoints, [2.5, 97.5], axis=0).round(3).tolist(),
        overlap_percent=round(float(100 * overlap), 4),
        polygon_percent=polygon_percent(fit, w, h),
        spatial_bootstrap_2p5_97p5=np.percentile(samples, [2.5, 97.5], axis=0).round(3).tolist(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    parser.add_argument("movie", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", type=int, nargs="+", default=[30, 76, 149])
    opts = parser.parse_args()
    with Image.open(opts.photo) as src:
        if src.size != (5568, 3712):
            raise ValueError("Unexpected still size")
        still = src.convert("L").resize((3840, 2560), Image.Resampling.LANCZOS)
    result = dict(
        photo=opts.photo.name,
        movie=opts.movie.name,
        units="output pixels, positive means missing",
        order=["left", "right", "top", "bottom"],
        sensor_verified=False,
        warning="Spatial bootstrap measures sampling sensitivity under affine model only. "
        "Defocus, lens distortion, differences in viewpoint and weak support may bias edges.",
        measurements=[],
    )
    if not opts.frames or min(opts.frames) < 0 or sorted(set(opts.frames)) != opts.frames:
        parser.error("Supply increasing, unique, nonnegative frame indices")
    with av.open(str(opts.movie)) as src:
        (video,) = src.streams.video
        video.thread_type = "AUTO"
        for i in opts.frames:
            src.seek(int(i / (25 * video.time_base)), stream=video)
            for frame in src.decode(video):
                if frame.pts * frame.time_base * 25 < i:
                    continue
                if (frame.width, frame.height) != (3840, 2560) or frame.pts * frame.time_base * 25 != i:
                    raise ValueError("Unexpected video size or timestamp")
                movie = Image.fromarray(frame.to_ndarray(format="gray"))
                fit = dict(frame=i, **measure(still, movie))
                print(fit, flush=True)
                result["measurements"].append(fit)
                break
    if len(opts.frames) != len(result["measurements"]):
        raise ValueError("Missing video frames")
    opts.output.parent.mkdir(parents=True, exist_ok=True)
    opts.output.write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
