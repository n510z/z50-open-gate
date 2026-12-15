"""Stationary S194 Z50 MOV measurements. No device access."""
import argparse
import json
from pathlib import Path

import s192_static as st
import s193_band as b
import s191_fov as f


def scan(folder, photo, ff, ref):
    movie, = (folder/'video').glob('*.MOV')
    r = st.scan(st.decode(movie, ff))
    r['movie'] = movie.name
    b.write(folder/'static.json', r)
    n = r['frames']
    clean = r['tail_start'] or n
    if clean < 18 or r['earlier_jumps']:
        raise ValueError('Insufficient static interval')
    rep = b.report(b.patches(b.decode(movie, ff, clean)), movie.name)
    b.write(folder/'band.json', rep)
    fits = []
    for k in [0, n//2, n-1]:
        try:
            a = f.compare(ref, f.frame(movie, ff, k), allow_partial=True)
        except ValueError as ex:
            a = {'error':str(ex)}
        fits.append(dict(frame=k, **a))
    b.write(folder/'fit.json', dict(video=movie.name, reference=photo.name, frames=n, measurements=fits))
    print(movie.name, n, r['tail_frames'], rep['y']['first_supported_row'],
          rep['y']['peak_rms'], fits[1].get('rectangular_overlap_percent'), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('photo', type=Path)
    p.add_argument('folders', nargs='+', type=Path)
    p.add_argument('--ffmpeg', default='ffmpeg')
    args = p.parse_args()
    ref = f.frame(args.photo, args.ffmpeg, 0)
    for folder in args.folders:
        scan(folder, args.photo, args.ffmpeg, ref)


if __name__ == '__main__':
    main()
