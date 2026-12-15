"""Measure temporal differences near the lower edge in static Z50 clips.

Do not interpret subject motion, flicker or compression as sensor noise.
No camera access. Extract luma directly from the 8-bit decoded video.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np


def measure(path, ffmpeg, limit=32):
    cmd = [ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-i', str(path), '-map', '0:v:0',
           '-frames:v', str(limit), '-vf', 'extractplanes=y', '-pix_fmt', 'gray',
           '-fps_mode', 'passthrough', '-f', 'image2pipe', '-vcodec', 'pgm', '-']
    previous, differences, outliers = None, [], []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while magic := proc.stdout.readline():
            if magic != b'P5\n':
                raise ValueError('Expected PGM output')
            width, height = map(int, proc.stdout.readline().split())
            if proc.stdout.readline() != b'255\n' or width < 16 or height < 128:
                raise ValueError('Unsupported plane')
            raw = proc.stdout.read(width*height)
            frame = np.frombuffer(raw, np.uint8).reshape(height, width)
            # In dark scenes a few very bright pixels stand out even when
            # the median frame difference barely moves. Compare with
            # horizontal neighbours, preserving the exact row coordinate.
            strip = frame[height*3//4:].astype(np.int16)
            contrast = 2*strip[:, 4:-4] - strip[:, :-8] - strip[:, 8:]
            outliers.append((contrast > 2*40).mean(axis=1))
            # Reduce work and omit the left and right edges.
            plane = frame[:, width//8:width-width//8:4].astype(np.int16)
            if previous is not None:
                differences.append(np.abs(plane-previous).mean(axis=1))
            previous = plane
        if proc.wait() or len(differences) < 2:
            raise ValueError(f'Incomplete decode for {path}')
    rate = np.mean(outliers, axis=0) * 1e6
    regions = {'reference': (1920, 2150), 'band': (2200, 2520), 'last12': (2548, 2560)}
    stats = {}
    if height == 2560:
        stats = {name:round(float(rate[lo-1920:hi-1920].mean()), 2)
                 for name,(lo,hi) in regions.items()}
    return dict(file=path.name, width=width, height=height, frames=len(differences)+1,
                bright_per_million=stats, bright_edge=bright_edge(rate, height),
                bright_rows_per_million=np.round(rate, 2).tolist(),
                **band(np.median(differences, axis=0)))


def bright_edge(rate, height):
    # Connected to the lower edge. Isolated edges higher in the scene
    # should not affect the size. Tolerate three quiet rows per eight.
    ref = np.mean(rate[:len(rate)//4])
    threshold = max(100., ref*3)
    high = rate > threshold
    start = None
    for i in range(len(rate)-8, -1, -1):
        if high[i:i+8].sum() < 5:
            break
        if high[i]:
            start = i
    size = len(rate)-start if start is not None else None
    return dict(threshold_per_million=round(float(threshold), 2),
                first_row=height-size if size else None, bottom_rows=size)


def band(profile):
    """Report a sustained step only if the bottom differs from a local reference."""
    n = len(profile)
    ref = float(np.median(profile[n*3//4:n*4//5]))
    tail = float(np.median(profile[-8:]))
    edge = None
    if tail >= max(1., 2*ref):
        above = profile >= (ref+tail)/2
        # Scan upwards from the bottom, tolerating two isolated quiet rows.
        for i in range(n-8, n*4//5-1, -1):
            if above[i:i+8].sum() < 6:
                break
            if above[i]:
                edge = i
    return dict(reference_mad=round(ref, 3), bottom_mad=round(tail, 3),
                first_row=edge, bottom_rows=n-edge if edge is not None else None)


def plot(camera, emulator, dest):
    """Overlay the two pyramid settings for each of two different sources."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new('RGB', (1080, 680), '#101b2b')
    draw = ImageDraw.Draw(img)
    white, muted, amber, mint = '#f3f6ff', '#bfccdc', '#ffb461', '#47ddbb'

    def label(x, y, s, size=18, color=white, bold=False, anchor='la'):
        face = ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', size)
        draw.text((x, y), s, fill=color, font=face, anchor=anchor)

    label(30, 20, 'Яркие точки в нижней части кадра', 30, bold=True)
    label(32, 64, 'На миллион пикселей    /    среднее по 8 строкам', 19, muted)
    label(710, 64, '●  567 / 284', 20, amber, True)
    label(895, 64, '●  660 / 330', 20, mint, True)
    panels = [('Z50   •   тёмная сцена', camera), ('QEMU   •   ровный тёмный фон', emulator)]
    series = [[np.array(m['bright_rows_per_million']).reshape(80, 8).mean(axis=1)
               for m in pair] for _, pair in panels]
    ymax = max(1000, int(np.ceil(np.max(series)/500))*500)
    for i, (title, pair) in enumerate(panels):
        y = 114 + 253*i
        label(32, y, title, 21, bold=True)
        label(1040, y, f"{pair[0]['frames']} и {pair[1]['frames']} кадров", 18, muted, anchor='ra')
        for step in range(3):
            baseline = y+204-step*80
            draw.line((87, baseline, 1040, baseline), '#34465c')
            label(75, baseline, str(step*ymax//2), 16, muted, anchor='rm')
        for x in (1920, 2048, 2188, 2304, 2432, 2560):
            px = 87+(x-1920)*953/640
            draw.line((px, y+44, px, y+204), '#34465c')
            label(px, y+212, str(x), 17, muted, anchor='ma')
        for values, color in zip(series[i], [amber, mint]):
            draw.line([(87+(k+.5)*953/80, y+204-160*v/ymax)
                       for k, v in enumerate(values)], color, 3)
    label(32, 631, 'По горизонтали — номер строки. Модель настроена на этой паре роликов Z50.', 19, muted)
    img.save(dest)


def paired_luma(paths, ffmpeg, frames=6):
    """Absolute row indices. Only for aligned C2 takes without scene motion."""
    if len(paths) != 2:
        raise ValueError('Expected the 567 and 660 takes, in order')
    def plane(path):
        raw = subprocess.check_output([ffmpeg, '-nostdin', '-v', 'error', '-xerror',
            '-i', str(path), '-map', '0:v:0', '-frames:v', str(frames),
            '-vf', 'extractplanes=y,crop=3840:640:0:1920', '-pix_fmt', 'gray',
            '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'])
        return np.frombuffer(raw, np.uint8).reshape(frames, 640, 3840).mean(axis=0)
    a, b = map(plane, paths)
    diff = a-b
    rows = np.median(diff, axis=1)
    reference = np.median(rows[:230])
    plateau = np.median(rows[280:600])
    threshold = (plateau+reference)/2
    crossing = np.flatnonzero((rows-threshold)*np.sign(plateau-reference)>0)
    bins = {}
    for value in range(0, 250, 10):
        in_bin = (b[280:600] >= value) & (b[280:600] < value+10)
        if in_bin.sum() >= 5000:
            bins[value] = round(float(np.median(diff[280:600][in_bin])), 2)
    bounds = ([1920+int(crossing[0]), 1921+int(crossing[-1])]
              if len(crossing) and abs(plateau-reference)>2 else None)
    return dict(files=[p.name for p in paths], frames=frames,
                reference_delta=round(float(reference), 2), band_delta=round(float(plateau), 2),
                half_height_interval=bounds, delta_by_lower_bin=bins,
                delta_by_row_from_1920=np.round(rows, 2).tolist())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='+')
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--frames', type=int, default=32)
    parser.add_argument('--paired-luma', action='store_true',
                        help='Compare first six frames of two aligned 3840x2560 C2 clips')
    parser.add_argument('--camera-json', type=Path, help='Measured pair 567, 660 for comparison')
    parser.add_argument('--plot', type=Path, help='Supply two emulator clips in the same order')
    args = parser.parse_args()
    if args.paired_luma:
        print(json.dumps(paired_luma(args.files, args.ffmpeg), indent=2))
        raise SystemExit(0)
    reports = [measure(p, args.ffmpeg, args.frames) for p in args.files]
    if args.plot:
        if not args.camera_json or len(reports) != 2:
            parser.error('--plot requires --camera-json and two clips')
        plot(json.loads(args.camera_json.read_text(encoding='utf8')), reports, args.plot)
    print(json.dumps(reports, indent=2))
