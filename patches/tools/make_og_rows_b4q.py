#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_og_rows_b4q.py — копия make_og_rows.py (a2b-opengate) с параметризованной геометрией.

ЧТО ИЗМЕНЕНО ОТНОСИТЕЛЬНО ОРИГИНАЛА (это ответ на «чего не хватило»):
  оригинал жёстко зашивает в строках 20-23 геометрию (3840, 2560), частоты (24000/1001 и
  25000/1000) и GOP-поле ((12<<16)|1); ключ --size-code выбирает ТОЛЬКО код размера в правке
  селектора (cmp r4,#N). Поэтому K1 (3840x2560 @ 29,97), K2 (3840x2880 @ 25), K3 (4096x2736 @ 25)
  без правки скрипта не собирались. Здесь добавлены: --w --h --fps-hi TB/DUR (строки 20/21),
  --fps-lo TB/DUR (строки 22/23), --gop-hi --gop-lo. Правки кода селектора/обработчика и
  CRC-механика — без изменений (HANDLER_EDIT, code_edits, crc_hqx-остаток 0).

  GOP: у оригинала N=12 для обеих пар. Для K1 при 29,97 ставлю N=15 (README-RU.md:344:
  «GOP 15 (30p)»); K2/K3 при 25p — N=12, как у оригинала.

  Ограничение остаётся: строки 20-23 не цитируются меню Z50 (в стоке это 720p60/50p, которых
  в меню нет) — патч меняет ТАБЛИЦУ, а не список меню.

Запуск (python -I):
  python -I make_og_rows_b4q.py --source z50-eg-stock.bin --out-dir DIR --name K1.bi ^
      --w 3840 --h 2560 --fps-hi 30000/1001 --gop-hi 15 --fps-lo 25000/1000 --gop-lo 12 --size-code 3
"""
import argparse
import binascii
import hashlib
import json
import struct
import sys
from pathlib import Path

BASE = 0x10020000
TABLE = 0x106459CC
REC = 0x1C
SOURCE_SIZE = 31_404_090
SOURCE_SHA256 = '57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1'

HANDLER_EDIT = (
    0x103543A6, bytes.fromhex('13B1012B05D006E0'), bytes.fromhex('032B06D0042B06D1'),
    'обработчик: cmp r3,#3; beq (25p); cmp r4,#N; bne default (hi-freq) — как в оригинале')


def code_edits(size_code):
    if not 3 <= size_code <= 255:
        raise ValueError('Код размера должен быть 3..255')
    return (
        (0x103542EC, bytes([0x02, 0x2C]), bytes([size_code, 0x2C]),
         'селектор: cmp r4,#2 -> cmp r4,#%d (код размера %d заходит в обработчик строк 20-23)'
         % (size_code, size_code)),
        HANDLER_EDIT,
    )


def row_offset(n):
    return TABLE - BASE + n * REC


def decode(buf, n):
    o = row_offset(n)
    w, h = struct.unpack_from('<2H', buf, o)
    tb, dur, zero, gop, mx, avg = struct.unpack_from('<6I', buf, o + 4)
    fps = tb / dur if dur else 0.0
    return (w, h, tb, dur, zero, gop & 0xFFFF, gop >> 16, mx, avg, fps)


def fmt_row(buf, n):
    w, h, tb, dur, zero, m, nn, mx, avg, fps = decode(buf, n)
    return '%4dx%-4d tb=%-6d dur=%-4d M=%d N=%-3d max=%6.0f avg=%6.0f Мбит/с (%.2f к/с)' % (
        w, h, tb, dur, m, nn, mx / 1e6, avg / 1e6, fps)


def parse_fps(s):
    tb, dur = s.split('/')
    tb, dur = int(tb), int(dur)
    if not 0 < dur <= tb <= 0xFFFF or tb / dur > 200:
        raise ValueError('FPS: жду TB/DUR, например 30000/1001')
    return tb, dur


def build(source, w, h, fps_hi, gop_hi, fps_lo, gop_lo, max_mbps, avg_mbps, size_code):
    if len(source) != SOURCE_SIZE:
        raise ValueError('Неожиданный размер входа: %d байт; ожидалось %d' % (len(source), SOURCE_SIZE))
    sha = hashlib.sha256(source).hexdigest()
    if sha != SOURCE_SHA256:
        raise ValueError('Вход - не стоковый EG Z50 C 2.60 (SHA-256 %s)' % sha)
    if binascii.crc_hqx(source, 0) != 0:
        raise ValueError('Остаток CRC стокового модуля не 0')
    if not (0 < avg_mbps <= max_mbps <= 400):
        raise ValueError('Битрейт: 0 < средний <= максимум <= 400 Мбит/с')
    if not 1 <= w <= 65535 and 1 <= h <= 65535:
        raise ValueError('Геометрия не влезает в 2H записи')

    out = bytearray(source[:-2])
    allowed = set(range(len(source) - 2, len(source)))
    changes = []

    hi = (max_mbps * 1_000_000, avg_mbps * 1_000_000)
    lo = (max_mbps * 500_000, avg_mbps * 500_000)
    new_rows = {
        20: (w, h, fps_hi[0], fps_hi[1], 0, (gop_hi << 16) | 1) + hi,
        21: (w, h, fps_hi[0], fps_hi[1], 0, (gop_hi << 16) | 1) + lo,
        22: (w, h, fps_lo[0], fps_lo[1], 0, (gop_lo << 16) | 1) + hi,
        23: (w, h, fps_lo[0], fps_lo[1], 0, (gop_lo << 16) | 1) + lo,
    }
    for n, new in new_rows.items():
        o = row_offset(n)
        old = source[o:o + REC]
        rw, rh = struct.unpack_from('<2H', source, o)
        if (rw, rh) != (1280, 720):
            raise ValueError('Строка %d по %#010x не 1280x720, а %dx%d: это не стоковая таблица'
                             % (n, BASE + o, rw, rh))
        struct.pack_into('<2H6I', out, o, *new)
        allowed.update(range(o, o + REC))
        changes.append(dict(file_offset='0x%X' % o, address='%#010x' % (BASE + o), old=old.hex(),
                            new=bytes(out[o:o + REC]).hex(), what='строка %d таблицы видеорежимов' % n))

    for address, old, new, what in code_edits(size_code):
        o = address - BASE
        if source[o:o + len(old)] != old:
            raise ValueError('По %#010x не те старые байты: %s (ожидалось %s)'
                             % (address, source[o:o + len(old)].hex(), old.hex()))
        out[o:o + len(new)] = new
        allowed.update(range(o, o + len(new)))
        changes.append(dict(file_offset='0x%X' % o, address='%#010x' % (address), old=old.hex(),
                            new=new.hex(), what=what))

    out += binascii.crc_hqx(out, 0).to_bytes(2, 'big')
    candidate = bytes(out)
    if binascii.crc_hqx(candidate, 0) != 0:
        raise ValueError('Остаток CRC результата не 0')
    diff = {i for i, (a, b) in enumerate(zip(source, candidate)) if a != b}
    if not diff <= allowed:
        raise ValueError('Изменились неожиданные байты: %s' % sorted(diff - allowed)[:16])
    return candidate, changes, new_rows


def main():
    ap = argparse.ArgumentParser(description='B4q: копия make_og_rows.py с геометрией/частотами как параметрами.')
    ap.add_argument('--source', required=True, type=Path)
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--name', required=True)
    ap.add_argument('--w', type=int, default=3840)
    ap.add_argument('--h', type=int, default=2560)
    ap.add_argument('--fps-hi', default='30000/1001', help='строки 20/21, TB/DUR')
    ap.add_argument('--fps-lo', default='25000/1000', help='строки 22/23, TB/DUR')
    ap.add_argument('--gop-hi', type=int, default=15, help='N (старшая половина GOP-слова) строк 20/21')
    ap.add_argument('--gop-lo', type=int, default=12, help='N строк 22/23')
    ap.add_argument('--max-mbps', type=int, default=180)
    ap.add_argument('--avg-mbps', type=int, default=150)
    ap.add_argument('--size-code', type=int, required=True)
    a = ap.parse_args()
    fps_hi, fps_lo = parse_fps(a.fps_hi), parse_fps(a.fps_lo)
    source = a.source.read_bytes()
    candidate, changes, new_rows = build(source, a.w, a.h, fps_hi, a.gop_hi, fps_lo, a.gop_lo,
                                         a.max_mbps, a.avg_mbps, a.size_code)
    out_path = a.out_dir / a.name
    if out_path.exists():
        raise SystemExit('Файл %s уже существует; скрипт ничего не перезаписывает' % out_path)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    print('B4q-вариант: %dx%d, hi %s (N=%d), lo %s (N=%d), size-code %d' %
          (a.w, a.h, a.fps_hi, a.gop_hi, a.fps_lo, a.gop_lo, a.size_code))
    print('результат: %s, %d байт, SHA-256 %s, остаток CRC 0' %
          (out_path, len(candidate), hashlib.sha256(candidate).hexdigest()))
    for n in range(20, 24):
        print('  строка %2d %#010x' % (n, BASE + row_offset(n)))
        print('       было:   ' + fmt_row(source, n))
        print('       станет: ' + fmt_row(candidate, n))
    for address, old, new, what in code_edits(a.size_code):
        print('  %#010x: %s -> %s (%s)' % (address, old.hex(' '), new.hex(' '), what))
    out_path.write_bytes(candidate)
    (a.out_dir / (a.name + '.diff.json')).write_text(
        json.dumps(dict(source_sha256=hashlib.sha256(source).hexdigest(),
                        result_sha256=hashlib.sha256(candidate).hexdigest(), result=str(out_path),
                        w=a.w, h=a.h, fps_hi=a.fps_hi, fps_lo=a.fps_lo, gop_hi=a.gop_hi, gop_lo=a.gop_lo,
                        max_mbps=a.max_mbps, avg_mbps=a.avg_mbps, size_code=a.size_code,
                        changes=changes, derived_from='make_og_rows.py (a2b-opengate)'),
                   indent=1, ensure_ascii=False), encoding='utf-8')
    print('Записано: %s' % out_path)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as e:
        print('ОШИБКА: %s' % e, file=sys.stderr)
        sys.exit(1)
