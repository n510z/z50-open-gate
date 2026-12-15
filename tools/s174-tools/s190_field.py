"""Compare measured OG1 heights with the WI crop and pyramid budget offline."""
import argparse
import json
from pathlib import Path

SCENE = 3728
SLOT = 0x351A00  # S149 pool 34, see mv10/apps/live/c2.py


def budget(crop, slot=SLOT):
    # Capacity for the whole crop. No assumption that firmware actually
    # requests this much or that an allocation guarantees noise correction.
    quarter, eighth = (crop+3)//4, (crop+7)//8
    needed = quarter * 4512 + eighth * 1504
    return dict(crop=crop, quarter=quarter, eighth=eighth, needed=needed,
                slot=slot, free=slot-needed)


def pyramid_budget(info, crop):
    """Separate minimum coverage, programmed geometry and reserved bytes."""
    alloc = info.get('allocator')
    if 'pool34' in info:
        plan = info['pool34']
        if not alloc or not alloc.get('region') or not alloc.get('tag'):
            raise ValueError('Cannot confirm runtime pool 34')
        slot = plan['slot']
        values = [plan['base'], 4*slot, slot]
        if (list(alloc['runtime'][1:4]) != values or
                list(alloc['region'][:5]) != [alloc['tag'], *values, 4]):
            raise ValueError('Pool 34 does not match region')
    else:
        slot = SLOT
    result = budget(crop, slot)
    if 'pyramid' in info:
        q, e = info['pyramid']
        rounded = sum((x+1023)&~1023 for x in (q*4512,e*1504))
        result.update(programmed=[q,e], aligned_bytes=rounded,
                      aligned_free=slot-rounded, measured_slot=bool(alloc))
    return result


def measure(folder):
    trace = json.loads((folder/'trace.json').read_text(encoding='utf8'))
    result = json.loads((folder/'movie.json').read_text(encoding='utf8'))
    movie, = result['movies']
    top, height = result['input_path']['sensor_spans'][0]
    chart = movie['chart']['y']
    if not (movie['decoded_frames'] > 1 and movie['chart']['chart'] == 'OG1'
            and result['input_path']['sensor_spans'] == [[top, height]]):
        raise ValueError(f'Missing or changing OG1 geometry in {folder}')
    rows = {tuple(e['row5']) for e in trace['events'] if e.get('mode') == 16 and e.get('prep') == 3}
    row, = rows
    return dict(profile=trace['uhd25']['profile'], file=movie['dimensions'],
                frames=movie['decoded_frames'], row5=row, top=top, height=height,
                bottom=SCENE-top-height, measured_percent=chart['visible_percent'],
                estimated_percent=round(100*height/SCENE, 4),
                failures=result['cycle']['failures'])


def plot(data, output):
    from PIL import Image, ImageDraw, ImageFont
    # Plot measured fractions and modeled row bounds separately. The second
    # scale magnifies how much is outside the picture on each side.
    font = lambda n, bold=False: ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', n)
    im = Image.new('RGB', (1024, 186+94*len(data)), '#111e2f')
    draw = ImageDraw.Draw(im)
    def caption(x, y, text, size=20, bold=False, color='#f3f6ff'):
        draw.text((x, y), text, font=font(size, bold), fill=color)
    caption(30, 23, 'Nikon Z50   /   Высота сцены в MOV', 30, True)
    caption(31, 70, 'QEMU  •  таблица OG1  •  по вертикали 3728 строк  •  один и тот же масштаб', 20)
    for i, item in enumerate(data):
        y = 122 + i*94
        name, color = {'control': ('4K', '#73b3fa'), 'c2': ('C2', '#48d6b4'),
                       'c2-i8': ('C2  I8', '#abcddd'),
                       'c2-i4': ('C2  I4', '#87ceef'),
                       'c2-i4-p666': ('I4  666', '#d7abff'),
                       'c2-wide-p666': ('W 666', '#fda175'),
                       'c2-w4-p666': ('W4 666', '#77ddcc'),
                       'c2-wide': ('C2 wide', '#c2a5ff'),
                       'c2-y4': ('C2  Y4', '#ffc16a')}[item['profile']]
        caption(30, y, name, 23, True, color)
        caption(142, y, item['file'].replace('x', ' × '))
        caption(353, y, 'За кадром сверху / снизу    %s / %s строк' % (item['top'], item['bottom']))
        caption(855, y, f"{item['measured_percent']:.2f} %".replace('.', ','), 23, True, color)
        draw.rectangle((31, y+40, 990, y+61), fill='#425269')
        draw.rectangle((31+round(item['top']*960/SCENE), y+40,
                        990-round(item['bottom']*960/SCENE), y+61), fill=color)
    caption(30, im.height-50, 'Проценты измерены на декодированном кадре. Число строк рассчитано по модели ISP.',
            19, color='#bbcde0')
    im.save(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path, nargs='+')
    parser.add_argument('--plot', type=Path)
    args = parser.parse_args()
    data = [measure(folder) for folder in args.runs]
    if args.plot:
        plot(data, args.plot)
    print(json.dumps(dict(scene_rows=SCENE, physical_sensor_verified=False, runs=data,
                          full_pyramid=[budget(c) for c in (2640, 2644, 2652, 2660, 2664)]), indent=2))
