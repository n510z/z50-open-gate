"""Scan a stationary, evenly lit Z50 3840x2560 take for changes near STOP.

Keep all 2560 rows. Horizontal averaging reduces noise. The thresholds
serve the three S191 tripod takes only. Motion, lighting changes or a
textured bottom edge can also trigger these diagnostics.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np


def decode(path, ffmpeg):
    cmd = [ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file',
           '-f', 'mov', '-noautorotate', '-i', str(path), '-map', '0:V:0',
           '-vf', 'scale=384:2560:flags=area', '-fps_mode', 'passthrough',
           '-pix_fmt', 'gray', '-f', 'rawvideo', '-']
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            while True:
                buf = proc.stdout.read(384*2560)
                if not buf:
                    break
                yield np.frombuffer(buf, np.uint8).reshape(2560, 384)
            if proc.wait():
                raise subprocess.CalledProcessError(proc.returncode, cmd)
        finally:
            if proc.poll() is None:
                proc.kill()


def scan(frames):
    from itertools import chain, islice
    frames = iter(frames)
    initial = list(islice(frames, 12))
    if len(initial) < 12:
        raise ValueError('Need 12 frames to establish the reference')
    ref = np.median(initial[4:12], axis=0).astype('f4')
    if ref.ndim != 2 or ref.shape[0] != 2560:
        raise ValueError('Expected 2560 luma rows')
    scores, jumps, bands = [], [], []
    for n, image in enumerate(chain(initial, frames)):
        if image.shape != ref.shape:
            raise ValueError('Inconsistent frame geometry')
        diff = np.mean(np.abs(image-ref), axis=1)
        changed = int(np.count_nonzero(diff > 15))
        scores.append(changed)
        if changed > len(diff)//10:
            jumps.append(n)
        elif np.count_nonzero(diff[-32:] > 15) >= 6:
            bands.append(n)
    cut = len(scores)
    while cut and scores[cut-1] > len(ref)//10:
        cut -= 1
    return dict(frames=len(scores), reference_indices=[4, 11], changed_rows=scores,
                tail_start=cut if cut < len(scores) else None,
                tail_frames=len(scores)-cut, earlier_jumps=[n for n in jumps if n < cut],
                bottom_variation_frames=bands,
                bottom_mean_gray=np.round(ref.mean(1)[-32:].astype(float), 2).tolist())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    print(json.dumps(dict(movie=args.movie.name, **scan(decode(args.movie, args.ffmpeg))), indent=2))
