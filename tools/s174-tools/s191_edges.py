"""Check three decoded OG1 frames. Keep photo-window assumptions separate."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

from s190_field import pyramid_budget


def axis_edges(axis, source, full, photo):
    # Compare actual intervals, not just lengths. A displaced tall crop
    # can lose one edge of a smaller centred reference.
    start, stop = (v * full / source for v in axis['source_edges_px'])
    margin = (full - photo) / 2
    lost = [max(0, start-margin), max(0, full-margin-stop)]
    return dict(scene_missing=[round(start, 2), round(full-stop, 2)],
                tolerance=round(axis['edge_tolerance_px'] * full / source, 2),
                centred_photo_missing=[round(v, 2) for v in lost],
                centred_photo_percent=round(100*(1-sum(lost)/photo), 4))


def inspect(folder, ffmpeg):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'emulator/emulator'))
    try:
        from og_coverage import measure
    finally:
        sys.path.pop(0)
    report = json.loads((folder/'movie.json').read_text(encoding='utf8'))
    trace = json.loads((folder/'trace.json').read_text(encoding='utf8'))
    movie, = report['movies']
    count = movie['decoded_frames']
    if count < 3 or movie['chart']['chart'] != 'OG1':
        raise ValueError('Expected a decoded OG1 clip with at least 3 frames')
    w, h = map(int, movie['dimensions'].split('x'))
    indexes = [0, count//2, count-1]
    select = '+'.join(f'eq(n\\,{n})' for n in indexes)
    data = subprocess.check_output([str(ffmpeg), '-nostdin', '-v', 'error', '-xerror',
        '-protocol_whitelist', 'file', '-f', 'mov', '-noautorotate', '-i', str(folder/'fat-001.mov'),
        '-map', '0:V:0', '-vf', 'select='+select, '-fps_mode', 'passthrough',
        '-pix_fmt', 'yuv420p', '-f', 'rawvideo', '-'], timeout=120)
    frames = []
    for n, raw in zip(indexes, np.frombuffer(data, np.uint8).reshape(3, 3*w*h//2)):
        chart = measure(Image.fromarray(raw[:w*h].reshape(h, w)))
        sw, sh = chart['source_size']
        uv = raw[w*h:].reshape(2, h//2, w//2).astype(np.int16) - 128
        frames.append(dict(index=n, x=axis_edges(chart['x'], sw, 5600, 5568),
                           y=axis_edges(chart['y'], sh, 3728, 3712),
                           area=chart['visible_area_percent'], area_range=chart['area_range_percent'],
                           width=chart['x']['visible_percent'], height=chart['y']['visible_percent'],
                           max_chroma_bias_by_row=float(np.abs(uv.mean(axis=2)).max())))
    active = [e for e in trace['events'] if e['mode'] == 16 and e['prep'] == 3]
    if trace['uhd25'].get('split_stop'):
        from s190_uhd import ROW5
        boundary = trace['uhd25']['disarmed']['t']
        # The key event is sampled immediately before disarm. The guest
        # may stay in prep 3 briefly after the preview row is restored.
        if any(tuple(e['row5']) != ROW5 for e in active if e['prm_magic'] == 0):
            raise ValueError('Unexpected row after split STOP')
        active = [e for e in active if e['prm_magic'] == 0x314d5250 and e['t'] <= boundary]
    rows = {tuple(e['row5']) for e in active}
    row, = rows
    return dict(run=folder.name, profile=trace['uhd25']['profile'], frames=frames,
                isp_margins_xy=[[2*row[i+2], row[i]-2*row[i+2]-row[i+4]] for i in (0, 1)],
                full_pyramid=pyramid_budget(trace['uhd25'], row[5]), cycle_failures=report['cycle']['failures'],
                physical_sensor_verified=False,
                reference='OG1 on 5600x3728. Centred 5568x3712 still is a hypothesis only.')


def plot(rows, path):
    """Four independent magnified margins. One unit is a scene pixel."""
    from PIL import ImageDraw, ImageFont
    image = Image.new('RGB', (1024, 192+len(rows)*136), '#111e2f')
    draw = ImageDraw.Draw(image)
    def label(x, y, value, size=19, color='#f4f7ff', bold=False):
        font = ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', size)
        draw.text((x, y), value, font=font, fill=color)
    label(30, 20, 'Nikon Z50   /   Границы кадра Open Gate', 30, bold=True)
    label(31, 66, 'QEMU   •   Сцена OG1 5600 × 3728   •   Сколько пикселей остаётся за кадром', 20)
    columns = [230, 424, 618, 812]
    for x, side in zip(columns, ['Слева', 'Справа', 'Сверху', 'Снизу']):
        label(x, 109, side, 19, '#c3d1e7')
    limit = max(20, max(max(f['x']['scene_missing']+f['y']['scene_missing'])
                        for row in rows for f in row['frames']))
    for i, row in enumerate(rows):
        y = 146+136*i
        frame = row['frames'][0]
        color = {'c2': '#48d6b4', 'c2-y4': '#ffc16a'}.get(row['profile'], '#77bcff')
        label(31, y, row['profile'].upper(), 19 if len(row['profile']) > 10 else 22, color, True)
        label(31, y+34, ('%.2f %% площади' % frame['area']).replace('.', ','), 18)
        for x, value, ref in zip(columns, frame['x']['scene_missing']+frame['y']['scene_missing'],
                                 [16, 16, 8, 8]):
            label(x, y, ('%.1f' % value).replace('.', ','), 24, color, True)
            draw.rectangle((x, y+40, x+160, y+55), fill='#405269')
            draw.rectangle((x, y+40, x+round(max(0, value)*160/limit), y+55), fill=color)
            pos = x+round(ref*160/limit)
            draw.line((pos, y+33, pos, y+62), fill='white', width=3)
        label(230, y+78, ('По ширине %.2f %%     По высоте %.2f %%     Погрешность края около 4 пикселей'
              % (frame['width'], frame['height'])).replace('.', ','), 17, '#c3d1e7')
    label(31, image.height-45, 'Белые метки — предполагаемые границы фото 5568 × 3712 по центру. На камере не проверено.',
          18, '#c3d1e7')
    image.save(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--plot', type=Path)
    args = parser.parse_args()
    rows = [inspect(run, args.ffmpeg) for run in args.runs]
    args.output.write_text(json.dumps(rows, indent=2)+'\n', encoding='utf8')
    if args.plot:
        plot(rows, args.plot)
