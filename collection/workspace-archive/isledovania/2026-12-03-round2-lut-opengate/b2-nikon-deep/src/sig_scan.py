#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sig_scan.py — перенос адресов Z fc / Z30 / Z5 / Z7II на наш образ EG1630 (Z50 C2.60).

Только чтение. Запуск:  python -I sig_scan.py <образ.bin> [--out отчёт.json]
База образа: 0x10020000 (код/данные), oффсет = VA - 0x10020000.

Что ищет:
 1. Литералы-ссылки (u32) на известные структуры: таблица режимов 0x106459CC,
    шаблон сетки 0x106627B8, ISP-таблицы 0x2038xxxx (карта с Z30).
 2. Строки: PICCON / B:\\NIKON\\CUSTOMPC / NP3 / NCP (сканер NP3 с карты, как у Z30).
 3. PTP-опкоды 0x90CC/0x90CD/0x90CE/0x90D0 (запись/чтение Picture Control, RAM-peek).
 4. Структурный поиск таблицы режимов (h<<16|w, tb, dur, ..., max_bps, avg_bps) —
    все места, где лежат записи вида (1920x1080, 60000/1001) и т.п.
 5. Константы 1 799 000 мс (лимит 29:59, 84 шт. на Z5/Z fc).
 6. Числа нашего живого OG-рецепта (26 старт, 2640 колонок, 3976/2652, 2560, 4000)
    как u32-литералы в коде — кандидаты для «вшивания» в прошивку.
"""
import argparse, json, struct, sys
from collections import defaultdict

BASE = 0x10020000

def va_of(off): return BASE + off

def find_u32(data, value):
    pat = struct.pack('<I', value)
    out, i = [], data.find(pat)
    while i != -1:
        out.append(i)
        i = data.find(pat, i + 1)
    return out

def find_u16(data, value):
    pat = struct.pack('<H', value)
    out, i = [], data.find(pat)
    while i != -1:
        out.append(i)
        i = data.find(pat, i + 1)
    return out

def find_str(data, s):
    pat = s.encode('ascii')
    out, i = [], data.find(pat)
    while i != -1:
        out.append(i)
        i = data.find(pat, i + 1)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    data = open(a.image, 'rb').read()
    rep = {'image': a.image, 'size': len(data), 'base': BASE}
    code_lo, code_hi = 0x10020000, 0x10A00000  # примерный диапазон кода EG

    # --- 1. литеральные ссылки на структуры
    lit_targets = {
        'mode_table_0x106459CC': 0x106459CC,
        'grid_template_0x106627B8': 0x106627B8,
    }
    for name, v in lit_targets.items():
        hits = find_u32(data, v)
        rep[name] = [hex(va_of(o)) for o in hits]

    # --- ISP-таблицы 0x2038xxxx (карта Z30 -> наш EG: литералы в коде)
    isp = {}
    for v in (0x20380018, 0x203800fc, 0x20380b00, 0x20382400, 0x20382890,
              0x20382a94, 0x20383900, 0x203842c0, 0x203844c8, 0x20384a74,
              0x20384c8c, 0x20384d14, 0x20384e1c, 0x20385134, 0x2038533c,
              0x20385544, 0x2038574c, 0x20385954, 0x20385c00, 0x20381f90,
              0x20380310):
        hits = find_u32(data, v)
        if hits:
            isp[hex(v)] = [hex(va_of(o)) for o in hits]
    rep['isp_literals_0x2038xxxx'] = isp

    # общий гистограммный проход: все u32 в диапазоне 0x20380000..0x20387000
    region = {}
    for off in range(0, len(data) - 3, 4):
        v = struct.unpack_from('<I', data, off)[0]
        if 0x20380000 <= v < 0x20387000:
            region[hex(va_of(off))] = hex(v)
    rep['isp_literal_words_all'] = dict(list(region.items())[:400])
    rep['isp_literal_words_all_count'] = len(region)

    # --- 2. строки NP3/PICCON
    for s in ('PICCON', 'B:\\NIKON\\CUSTOMPC\\', 'NP3', 'NCP', 'CUSTOMPC'):
        hits = find_str(data, s)
        rep['str_' + s.replace('\\', '_').strip('_')] = [hex(va_of(o)) for o in hits[:12]]

    # --- 3. PTP-опкоды (u16, ищем в коде; фильтруем плотные области)
    ptp = {}
    for v in (0x90CC, 0x90CD, 0x90CE, 0x90D0, 0x9FF0):
        hits = [o for o in find_u16(data, v)]
        ptp[hex(v)] = [hex(va_of(o)) for o in hits[:24]] + (['...%d' % len(hits)] if len(hits) > 24 else [])
        ptp[hex(v) + '_count'] = len(hits)
    rep['ptp_opcodes_u16'] = ptp

    # --- 4. структурный поиск таблицы режимов
    # запись 0x1C: +0 u32 (h<<16|w), +4 tb, +8 dur, +0xC 0, +0x10 код/маска,
    # +0x14 max_bps, +0x18 avg_bps
    known = [(3840, 2160, 30000, 1001), (3840, 2160, 25000, 1000),
             (3840, 2160, 24000, 1001), (1920, 1080, 60000, 1001),
             (1920, 1080, 59963, 1001), (1280, 720, 60000, 1001)]
    hits_total = defaultdict(list)
    for (w, h, tb, dur) in known:
        pat = struct.pack('<IIII', (h << 16) | w, tb, dur, 0)
        i = data.find(pat)
        while i != -1:
            if i % 4 == 0:
                hits_total[hex(va_of(i))].append('%dx%d %d/%d' % (w, h, tb, dur))
            i = data.find(pat, i + 1)
    rep['mode_record_hits'] = {k: v[0] for k, v in sorted(hits_total.items())}
    rep['mode_record_hits_count'] = len(hits_total)

    # --- 5. лимит 29:59: константа 1 799 000
    c1799 = find_u32(data, 1799000)
    rep['const_1799000'] = [hex(va_of(o)) for o in c1799]
    rep['const_1799000_count'] = len(c1799)

    # --- 6. числа OG-рецепта как u32 в области кода
    og = {}
    for v in (26, 2640, 3976, 2652, 2560, 4000, 3840):
        hits = [o for o in find_u32(data, v) if code_lo <= va_of(o) < code_hi]
        og[str(v)] = {'count': len(hits), 'sample': [hex(va_of(o)) for o in hits[:10]]}
    rep['og_values_u32_in_code'] = og
    # адреса регистров сенсора/ISP из живого рецепта
    for name, v in (('OGT1_0xD0395EC0', 0xD0395EC0), ('buf_0xF236B000', 0xF236B000),
                    ('D0A0', 0xD0395D0A0 if False else 0xD0395D0A)):
        hits = find_u32(data, v)
        rep[name] = [hex(va_of(o)) for o in hits[:12]]

    out = a.out or 'sig_scan_report.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    # краткая печать
    for k in ('mode_table_0x106459CC', 'grid_template_0x106627B8'):
        print(k, '->', rep[k])
    print('isp literals (уникальных адресов):', rep['isp_literal_words_all_count'])
    for k, v in list(isp.items())[:12]:
        print(' isp', k, '->', v[:4])
    print('mode_record_hits:', rep['mode_record_hits_count'], list(rep['mode_record_hits'].items())[:10])
    print('const_1799000:', rep['const_1799000_count'], rep['const_1799000'][:10])
    for k, v in rep.items():
        if k.startswith('str_') and v:
            print(k, '->', v[:6])
    print('ptp:', {k: v2 for k, v2 in ptp.items() if k.endswith('_count')})

if __name__ == '__main__':
    main()
