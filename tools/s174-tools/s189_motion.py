# SPDX-License-Identifier: GPL-2.0-or-later
"""Identify pictures in S189's WI MOV by their image content, independent of DMA logs.

Uses the 60-frame testsrc2 reference at 1400x932. Bounds are from OG1
calibration, not an estimate of physical sensor coverage. No PTS validation.
"""
import argparse
import json
import mmap
import os
from pathlib import Path
import shutil
import struct
import subprocess
import numpy as np
from s186_date import atoms


def wi_order(data, count):
    """Read WI's actual movie timeline. Assumes one v0 edit and constant FHD rate."""
    for kind, start, end in atoms(data, 0, len(data)):
        if kind != b'moov/trak':
            continue
        boxes = {name: (s, e) for name, s, e in atoms(data, start, end, b'moov/trak/')}
        mdia = b'moov/trak/mdia/'
        h, stop = boxes[mdia+b'hdlr']
        if stop-h < 12 or data[h+8:h+12] != b'vide':
            continue
        m, stop = boxes[mdia+b'mdhd']
        if stop-m < 24 or data[m] or struct.unpack_from('>II', data, m+12) != (60000, 1001*count):
            raise ValueError('Unexpected video timescale or duration')
        def children(name):
            return {k: data[x:y] if y-x <= 16384 else b'' for k, x, y in atoms(data, *boxes[name])}
        edit = children(b'moov/trak/edts')[b'elst']
        if len(edit) != 20 or edit[:8] != struct.pack('>II', 0, 1):
            raise ValueError('Expected a single WI edit')
        offset = struct.unpack_from('>i', edit, 12)[0]
        table = next((s, e) for k, s, e in atoms(data, *boxes[mdia+b'minf']) if k == b'stbl')
        boxes[b'table'] = table
        stbl = children(b'table')
        if stbl[b'stts'] != struct.pack('>IIII', 0, 1, count, 1001):
            raise ValueError('Unexpected video sample times')
        ctts = stbl[b'ctts']
        if len(ctts) < 8 or struct.unpack_from('>II', ctts) != (0, (len(ctts)-8)//8):
            raise ValueError('Invalid composition time table')
        order = []
        for n, delta in struct.iter_unpack('>II', ctts[8:]):
            ticks = delta - offset
            if ticks % 1001 or not n or n > count - len(order):
                raise ValueError('Invalid composition offset or count')
            order.extend(range(len(order)+ticks//1001, len(order)+ticks//1001+n))
        if sorted(order) != list(range(count)):
            raise ValueError('Missing or repeated presentation time')
        return order
    raise ValueError('No WI video track')


def pictures(ffmpeg, path, crop, limit):
    filt = (crop + ',' if crop else '') + 'scale=160:90:flags=area,format=gray,setpts=N/(FRAME_RATE*TB)'
    raw = subprocess.check_output([
        ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file',
        '-i', str(path), '-map', '0:V:0', '-an', '-sn', '-dn', '-vf', filt,
        '-frames:v', str(limit), '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], timeout=180)
    return np.frombuffer(raw, np.uint8).reshape((-1, 160*90)).astype(np.float32)


def match(source, output, order):
    if len(source) < 3 or len(output) < len(source):
        raise ValueError('Need at least one full reference period')
    # Suppress static areas and colour matrix differences. Do not use
    # timestamps, IIP serial numbers or an assumed phase for classification.
    a, b = (x - x.mean(axis=0) for x in (source, output))
    norms = np.outer(np.linalg.norm(b, axis=1), np.linalg.norm(a, axis=1))
    correlation = (b @ a.T) / np.maximum(1e-6, norms)
    nearest = correlation.argmax(axis=1)
    confidence = correlation.max(axis=1)
    expected = np.asarray(order) % len(source)
    wrong = np.flatnonzero(nearest != expected)
    return dict(source_frames=len(source), decoded=len(output),
                matches=len(output)-len(wrong), mismatch_indices=wrong.tolist(),
                first_cycle=nearest[:len(source)].tolist(),
                min_correlation=round(float(confidence.min()), 5),
                mean_correlation=round(float(confidence.mean()), 5),
                scope='Decoded luma motion vs source at WI sample-table times. No player or optical quality test.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    p.add_argument('reference', type=Path)
    p.add_argument('--ffmpeg', default=os.getenv('TEST_FFMPEG') or shutil.which('ffmpeg'))
    args = p.parse_args()
    if not args.ffmpeg:
        p.error('FFmpeg required')
    trace = json.loads((args.run / 'trace.json').read_text(encoding='utf8'))
    grid = trace['provenance']['device_options'].get('Z50_IIP_GRID') == '1'
    crop = 'crop=1393:782:3:72:exact=1' if grid else 'crop=1400:794:0:69:exact=1'
    src = pictures(args.ffmpeg, args.reference, crop, 61)
    if len(src) != 60:
        p.error('Expected the S189 reference with 60 frames')
    path = args.run / 'fat-001.mov'
    video = pictures(args.ffmpeg, path, '', 1001)
    if len(video) > 1000:
        p.error('Test is limited to 1000 decoded frames')
    with path.open('rb') as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        order = wi_order(data, len(video))
    result = match(src, video, order)
    print(json.dumps(dict(result, grid=grid, crop=crop, first_composition_indices=order[:12]), indent=2))
    return int(result['matches'] != result['decoded'] or result['min_correlation'] < .8)


if __name__ == '__main__':
    raise SystemExit(main())
