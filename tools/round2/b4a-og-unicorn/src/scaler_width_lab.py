#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scaler_width_lab.py - функция коэффициентов финального скейлера 0x10127C8E на Unicorn
для кандидатов B4a: 4096 и 4224 (и соседи) как ширины приёмника.

Копия идеи apps/live/analysis/scaler_cases.py (раунд B4a, оригинал не изменён):
те же args (sw, sh, sw, sh, x0, y0, dw, dh, dw, dh, aspect, RAM), те же слова.
Печатает: начало источника (q16), шаги, последнюю строку источника, переполнения
начала (бит 31) и extent (14-битные поля w/h в слове 6 - предел 16383).

Запуск: python -I -B scaler_width_lab.py --image <eg.bi> --out <json>
"""
import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, r'Z:\proshivka\emulator\tools')
import s125_scaler_probe as sp

CASES = [
    # (sw, sh, dw, dh, aspect, x0, y0, метка)
    ((3976, 2236), (3840, 2160), 1, 12, 16, 'сток 4K [К работает]'),
    ((3976, 2652), (3840, 2560), 1, 12, 16, 'рабочий 3840x2560 [К работает]'),
    ((3976, 2656), (4096, 2736), 1, 12, 16, 'K3 4096x2736 (апскейл 1.0302)'),
    ((3976, 2651), (4224, 2816), 1, 12, 16, 'K4 4224x2816 (апскейл 1.0624)'),
    ((3976, 2651), (4800, 3200), 1, 12, 16, 'K5 4800x3200 (апскейл 1.2073)'),
    ((3976, 2651), (5376, 3584), 1, 12, 16, 'K6 5376x3584 (апскейл 1.3521)'),
    ((3976, 2651), (5568, 3712), 1, 12, 16, 'K7 5568x3712 (апскейл 1.4004)'),
    ((3976, 2688), (3840, 2880), 1, 12, 16, 'K2 3840x2880 изотропно (T2 2982 - недостижимо)'),
    ((3976, 2688), (3840, 2880), 0, 12, 16, 'K2 3840x2880 анизотропно (aspect=0)'),
    ((3976, 2652), (3968, 2560), 1, 12, 16, 'контроль отказа: ширина 3968 (переполнение, док 12 §12.4)'),
    ((3976, 2656), (3968, 2656), 1, 12, 16, 'контроль отказа: 3968x2656 (коэффициенты в норме, док 12)'),
    ((3976, 2652), (3856, 2560), 1, 12, 16, '3856 - камерный отказ 16 пикселей (док 12 §12.6)'),
    ((3976, 2652), (3848, 2560), 1, 12, 16, '3848 - чуть выше 3840'),
]


def run(image):
    rows = []
    for (sw, sh), (dw, dh), aspect, x0, y0, note in CASES:
        c, ev = sp.base_context(image)
        args = (sw, sh, sw, sh, x0, y0, dw, dh, dw, dh, aspect, sp.RAM)
        rec = dict(source=f'{sw}x{sh}', dest=f'{dw}x{dh}', aspect=aspect, origin=(x0, y0), note=note)
        try:
            c.call(sp.GENERIC, args)
            w = struct.unpack('<8I', c.u.mem_read(sp.RAM, 32))
            ox, oy = w[0], w[1]
            sx, sy = (w[2] & 0xffffff) / 65536, (w[5] & 0xffffff) / 65536
            ex, ey = w[6] & 0x3fff, (w[6] >> 16) & 0x3fff
            bad_origin = oy >= 0x40000000 or ox >= 0x40000000
            last = (oy / 65536 + sy * dh) if not bad_origin else float('nan')
            lastx = (ox / 65536 + sx * dw) if not bad_origin else float('nan')
            rec.update(origin_q16=[ox, oy], step=[round(sx, 6), round(sy, 6)],
                       last_src_x=round(lastx, 2), last_src_y=round(last, 2),
                       extent=[ex, ey], wrapped=bad_origin,
                       reads_past_src=bool(last > y0 + sh + 0.01 or lastx > x0 + sw + 0.01),
                       extent_ok=(ex >= dw) and (ey >= dh))
            status = ('ORIGIN_WRAPPED' if bad_origin else
                      ('READS_PAST_SRC' if rec['reads_past_src'] else 'ok'))
            rec['status'] = status
            print('%-11s -> %-11s aspect %d origin (%d,%d): шаг %.5f/%.5f посл.строка y %.2f/%d x %.2f/%d '
                  'extent %dx%d %s [%s]' % (rec['source'], rec['dest'], aspect, x0, y0, sx, sy,
                                            last, y0 + sh, lastx, x0 + sw, ex, ey, status, note))
        except Exception as e:
            rec.update(status='error', error=repr(e))
            print(rec['source'], rec['dest'], aspect, 'error', e)
        rows.append(rec)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--image', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args()
    image = a.image.read_bytes()
    rows = run(image)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding='utf-8')
    print('saved', a.out)


if __name__ == '__main__':
    main()
