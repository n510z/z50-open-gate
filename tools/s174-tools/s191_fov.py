"""Measure relative framing of two nearly aligned 3:2 captures.

Use a fixed camera, the same focus and focal length, and a static textured
target. A matched pair cannot by itself identify the silicon boundary.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageOps


def frame(path, ffmpeg, number):
    if path.suffix.lower() in ('.mov', '.mp4'):
        from io import BytesIO
        data = subprocess.check_output([ffmpeg, '-nostdin', '-v', 'error', '-xerror',
            '-protocol_whitelist', 'file', '-f', 'mov', '-noautorotate', '-i', str(path),
            '-map', '0:V:0', '-vf', f'select=eq(n\\,{number})', '-frames:v', '1',
            '-pix_fmt', 'gray', '-f', 'image2pipe', '-c:v', 'png', '-'], timeout=90)
        path = BytesIO(data)
    with Image.open(path) as src:
        im = ImageOps.exif_transpose(src).convert('L')
        if abs(im.width/im.height-1.5) > .002:
            raise ValueError('Both captures must be landscape 3:2 without padding')
        return np.asarray(im.resize((1536, 1024), Image.Resampling.LANCZOS), dtype=float)


def match(a, b):
    # Phase correlation in a local window. We need a unique textured
    # match, not a large response from one long horizontal edge.
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    if min(a.std(), b.std()) < 4:
        return None
    def spectrum(z):
        return np.fft.fft2((z-z.mean())*win)
    cross = spectrum(a)*np.conj(spectrum(b))
    score = np.fft.fftshift(np.fft.ifft2(cross / (np.abs(cross)+1e-7)).real)
    y, x = np.unravel_index(score.argmax(), score.shape)
    dy, dx = y-a.shape[0]//2, x-a.shape[1]//2
    peak = score[y, x]
    if max(abs(dx), abs(dy)) > 32 or peak < .075:
        return None
    def offset(lo, hi):
        return .5*(hi-lo)/(2*peak-lo-hi) if lo+hi < 2*peak else 0.
    pos = (dx+offset(score[y,x-1], score[y,x+1]), dy+offset(score[y-1,x], score[y+1,x]))
    score[y-3:y+4, x-3:x+4] = 0
    return pos if peak > 1.6*score.max() else None


def overlap_percent(x_edges, y_edges):
    """Approximate rectangular overlap. Extra field cannot repay a lost edge."""
    def axis(losses):
        return max(0., 100. - sum(max(0., v) for v in losses))
    return round(axis(x_edges)*axis(y_edges)/100, 4)


def compare(reference, video, *, allow_partial=False):
    if reference.shape != video.shape or reference.ndim != 2 or min(reference.shape) < 640:
        raise ValueError('Expected two equally sampled grayscale frames')
    h, w = reference.shape
    rows = []
    for y in np.linspace(80, h-80, 8).round().astype(int):
        for x in np.linspace(80, w-80, 12).round().astype(int):
            crop = np.s_[y-80:y+80, x-80:x+80]
            delta = match(reference[crop], video[crop])
            if delta is not None:
                rows.append([x, y, 1, *delta])
    if len(rows) < 20:
        raise ValueError(f'Only {len(rows)} unambiguous matches')
    data = np.array(rows)
    use = np.ones(len(rows), dtype=bool)
    for limit in (4., 1.5, .8, None):
        points = data[use]
        if len(points) < max(20, len(rows)*.65) or any(
                np.ptp(points[:,i]) < size*.42 for i, size in enumerate((w,h))):
            raise ValueError('Too few consistent matches or too little spatial coverage')
        fit, _, rank, _ = np.linalg.lstsq(points[:,:3], points[:,3:], rcond=None)
        residual = np.linalg.norm(data[:,:3]@fit-data[:,3:], axis=1)
        if rank != 3:
            raise ValueError('Degenerate feature positions')
        if limit is not None:
            use = residual <= limit
    unsupported = []
    for i, (size, first, last) in enumerate(((w,'left','right'), (h,'top','bottom'))):
        if np.min(points[:,i]) > size*.23:
            unsupported.append(first)
        if np.max(points[:,i]) < size*.77:
            unsupported.append(last)
    if unsupported and not allow_partial:
        raise ValueError('No reliable matches near '+', '.join(unsupported))
    if max(abs(fit[1,0]), abs(fit[0,1])) > .0025:
        raise ValueError('Excessive rotation or shear')
    # A positive value denotes a lost edge, a negative value extra field.
    # Return the untrimmed values so overhang cannot hide an opposite loss.
    out = dict(matches=len(rows), inliers=len(points),
               rms_px=round(float(np.sqrt(np.mean(residual[use]**2))), 3),
               sampling=[w,h], physical_sensor_verified=False,
               extrapolated_edges=unsupported,
               matched_centres_xy=[points[:,:2].min(axis=0).tolist(),points[:,:2].max(axis=0).tolist()])
    for axis, length, other, i in [('x', w, h, 0), ('y', h, w, 1)]:
        left = fit[2,i]+fit[1-i,i]*other/2
        right = -left-fit[i,i]*length
        out[axis] = dict(relative_span_percent=round(float(100*(1+fit[i,i])), 4),
                         edge_loss_percent=[round(float(100*v/length), 4) for v in (left,right)])
    # Centre-line extents ignore small shear and cannot measure usable
    # image quality at the border. Reject unsupported edges for overlap.
    out['rectangular_overlap_percent'] = None if unsupported else overlap_percent(
        out['x']['edge_loss_percent'], out['y']['edge_loss_percent'])
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference', type=Path)
    p.add_argument('movie', type=Path)
    p.add_argument('--ffmpeg', default='ffmpeg')
    p.add_argument('--frame', type=int, default=0)
    p.add_argument('--allow-partial', action='store_true', help='Report extrapolation when a border lacks matches')
    args = p.parse_args()
    print(json.dumps(compare(frame(args.reference, args.ffmpeg, args.frame),
                             frame(args.movie, args.ffmpeg, args.frame),
                             allow_partial=args.allow_partial), indent=2))
