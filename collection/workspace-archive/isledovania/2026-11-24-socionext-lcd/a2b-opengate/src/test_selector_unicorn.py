#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_selector_unicorn.py - проверка исполнением (Unicorn) геттера строки таблицы
видеорежимов Nikon Z50 C 2.60 и двух его потребителей на родном коде из EG.

Функции (база образа 0x10020000, Thumb):
  0x103542DC  mode_row_index(in[3] = {размер, частота, качество}, out u8) -> номер строки
  0x103543C4  copy_record(in[3], out[28])      -> копия записи таблицы (memcpy 28 байт)
  0x103543E6  gop_n(in[3], out u32)            -> N кадра GOP (u16 с +0x12 записи)

Запуск (python -I):
  python -I test_selector_unicorn.py --image <eg.bin> [--label stock] [--model stock|ogrows]
                                     [--out-dir <dir>] [--sizes 0,1,2,3] [--rates 0-10] [--quality 0-3]

Для каждого входа (размер x частота x качество) скрипт:
  1. исполняет 0x103542DC и сверяет номер строки со статической моделью селектора;
  2. исполняет 0x103543C4 и сверяет 28 байт с записью таблицы по этому номеру;
  3. исполняет 0x103543E6 и сверяет результат с полем +0x12 записи;
  4. проверяет, что SP восстановлен и регистры r4-r11 сохранены.

Модель `stock` - карта строк из разбора селектора (OPEN-GATE-PLAN-RU.md §5.1):
  размер 0 (4K):   частота 2 -> 0/1, 3 -> 2/3, 4 -> 4/5, иначе 6
  размер 1 (1080): частота 0 -> 6/7, 1 -> 8/9, 2 -> 10/11, 3 -> 12/13, 4 -> 14/15,
                   5 -> 16/17, 6 -> 18/19, 7 -> 24/25, 8 -> 26/27, 9 -> 28/29, иначе 6
  размер 2 (720):  частота 0 -> 20/21, 1 -> 22/23, иначе 6
  прочие размеры:  6
  (первое число - качество 0 (High), второе - любое другое)
Модель `ogrows` - то же после патча make_og_rows.py (код размера задаётся --size-code, по
умолчанию 3):
  размер <код>:    частота 4 -> 20/21, 3 -> 22/23, иначе 6
  размер 2:        всегда 6 (строки 20-23 заняты записями 3:2)

Скрипт ничего не пишет в образ. Результат: <out-dir>/selector-unicorn-<label>.txt и .json
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
                               UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
                               UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)

BASE = 0x10020000
TABLE = 0x106459CC
F_ROW = 0x103542DC
F_COPY = 0x103543C4
F_GOP = 0x103543E6
REC = 0x1C
NROWS = 30

STACK = 0xD1000000
STACK_SIZE = 0x100000
RET = 0x20000000
RET_PAGE = RET & ~0xFFF
SP0 = STACK + STACK_SIZE - 0x2000
IN_BUF = SP0 - 0x1000
OUT_BUF = SP0 - 0x800
SENTINEL = {UC_ARM_REG_R4: 0x11111104, UC_ARM_REG_R5: 0x11111105, UC_ARM_REG_R6: 0x11111106,
            UC_ARM_REG_R7: 0x11111107, UC_ARM_REG_R8: 0x11111108, UC_ARM_REG_R9: 0x11111109,
            UC_ARM_REG_R10: 0x1111110A, UC_ARM_REG_R11: 0x1111110B}

STOCK_MODEL = {
    0: {2: (0, 1), 3: (2, 3), 4: (4, 5)},
    1: {0: (6, 7), 1: (8, 9), 2: (10, 11), 3: (12, 13), 4: (14, 15), 5: (16, 17), 6: (18, 19),
        7: (24, 25), 8: (26, 27), 9: (28, 29)},
    2: {0: (20, 1 + 20), 1: (22, 23)},
}


def model_row(kind, size, rate, quality, size_code=3):
    m = dict(STOCK_MODEL)
    if kind == 'ogrows':
        m[size_code] = {4: (20, 21), 3: (22, 23)}
        m[2] = {}
    pair = m.get(size, {}).get(rate)
    if pair is None:
        return 6
    return pair[0] if quality == 0 else pair[1]


class Runner:
    def __init__(self, image):
        self.image = image
        size = (len(image) + 0xFFF) & ~0xFFF
        self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        self.uc.mem_map(BASE, size)
        self.uc.mem_write(BASE, image)
        self.uc.mem_map(STACK, STACK_SIZE)
        self.uc.mem_map(RET_PAGE, 0x1000)
        self.instr = 0

    def call(self, func, args, nout, out_addr=OUT_BUF):
        uc = self.uc
        uc.mem_write(IN_BUF, bytes(args))
        uc.mem_write(out_addr, b'\xA5' * max(nout, 4))
        uc.reg_write(UC_ARM_REG_SP, SP0)
        uc.reg_write(UC_ARM_REG_R0, IN_BUF)
        uc.reg_write(UC_ARM_REG_R1, out_addr)
        uc.reg_write(UC_ARM_REG_R2, 0x22222222)
        uc.reg_write(UC_ARM_REG_R3, 0x33333333)
        uc.reg_write(UC_ARM_REG_LR, RET | 1)
        for r, v in SENTINEL.items():
            uc.reg_write(r, v)
        self.instr = 0

        def hook(_uc, _addr, _size, _user):
            self.instr += 1
        h = uc.hook_add(UC_HOOK_CODE, hook)
        try:
            uc.emu_start(func | 1, RET, count=200000)
        finally:
            uc.hook_del(h)
        pc = uc.reg_read(UC_ARM_REG_PC)
        if pc != RET:
            raise RuntimeError('%#x: останов не на RET (PC=%#x)' % (func, pc))
        if uc.reg_read(UC_ARM_REG_SP) != SP0:
            raise RuntimeError('%#x: SP не восстановлен' % func)
        for r, v in SENTINEL.items():
            if uc.reg_read(r) != v:
                raise RuntimeError('%#x: регистр %#x не сохранён' % (func, r))
        return bytes(uc.mem_read(out_addr, max(nout, 4)))[:nout]


def decode_row(image, row):
    o = row * REC + (TABLE - BASE)
    w, h = struct.unpack_from('<2H', image, o)
    tb, dur, zero, gop, mx, avg = struct.unpack_from('<6I', image, o + 4)
    return dict(w=w, h=h, timebase=tb, duration=dur, zero=zero, gop_m=gop & 0xFFFF,
                gop_n=gop >> 16, max_bps=mx, avg_bps=avg)


def run_image(path, label, kind, sizes, rates, qualities, size_code=3):
    image = Path(path).read_bytes()
    sha = hashlib.sha256(image).hexdigest()
    lines = []
    res = {'image': str(path), 'label': label, 'model': kind, 'size_code': size_code,
           'sha256': sha, 'size': len(image),
           'matrix': [], 'mismatches': [], 'errors': []}

    def say(s=''):
        print(s)
        lines.append(s)

    say('Образ: %s' % path)
    say('  размер %d, SHA-256 %s, модель %s' % (len(image), sha, kind))
    r = Runner(image)
    rows_used = {}
    n = 0
    for size in sizes:
        for rate in rates:
            for q in qualities:
                n += 1
                key = (size, rate, q)
                try:
                    row_b = r.call(F_ROW, key, 1)[0]
                    rec = bytes(r.call(F_COPY, key, REC))
                    gop = struct.unpack('<I', r.call(F_GOP, key, 4))[0]
                except Exception as e:  # ошибка исполнения - отдельный разряд
                    res['errors'].append('%s: %s' % (key, e))
                    say('  ОШИБКА ИСПОЛНЕНИЯ %s: %s' % (key, e))
                    continue
                want = model_row(kind, size, rate, q, size_code)
                row = decode_row(image, row_b) if row_b < NROWS else None
                item = dict(size=size, rate=rate, quality=q, row=row_b, model_row=want)
                if row:
                    item.update(row)
                rec_ok = bool(row) and rec == image[TABLE - BASE + row_b * REC: TABLE - BASE + row_b * REC + REC]
                gop_ok = bool(row) and gop == row['gop_n']
                item['copy_ok'] = rec_ok
                item['gop_ok'] = gop_ok
                item['match_model'] = (row_b == want)
                res['matrix'].append(item)
                rows_used.setdefault(row_b, 0)
                rows_used[row_b] += 1
                if row_b != want or not rec_ok or not gop_ok:
                    msg = ('  РАСХОЖДЕНИЕ %s: код вернул строку %d (модель %d), копия %s, GOP %s'
                           % (key, row_b, want, 'ок' if rec_ok else 'НЕ ВЕРНА', 'ок' if gop_ok else 'НЕ ВЕРЕН'))
                    res['mismatches'].append(msg.strip())
                    say(msg)
    mism = len(res['mismatches'])
    say('  входов: %d; расхождений с моделью или с таблицей: %d; ошибок исполнения: %d'
        % (n, mism, len(res['errors'])))
    say('  использованные строки (номер: число входов): %s'
        % ', '.join('%d:%d' % (k, v) for k, v in sorted(rows_used.items())))
    unused = [i for i in range(NROWS) if i not in rows_used]
    say('  строки, не выданные ни одним входом: %s' % (', '.join(map(str, unused)) or 'нет'))
    say('')
    say('  Матрица (размер, частота): качество 0 -> строка / качество 1 -> строка; запись строки для качества 0')
    seen = set()
    for it in res['matrix']:
        k = (it['size'], it['rate'])
        if k in seen:
            continue
        seen.add(k)
        a = it['row']
        b = next((x['row'] for x in res['matrix']
                  if (x['size'], x['rate'], x['quality']) == (k[0], k[1], 1)), None)
        if 'w' in it:
            desc = '%dx%d tb=%d/%d N=%d %0.0f/%0.0f Мбит/с' % (it['w'], it['h'], it['timebase'],
                                                             it['duration'], it['gop_n'],
                                                             it['max_bps'] / 1e6, it['avg_bps'] / 1e6)
        else:
            desc = '(строка вне таблицы)'
        say('    размер %d, частота %2d: %2d / %s   %s' % (k[0], k[1], a, '?' if b is None else '%2d' % b, desc))
    say('')
    res['rows_used'] = {str(k): v for k, v in sorted(rows_used.items())}
    res['rows_unused'] = unused
    res['ok'] = (mism == 0 and not res['errors'])
    say('  ИТОГ: %s' % ('модель и таблица подтверждены исполнением' if res['ok'] else 'ЕСТЬ РАСХОЖДЕНИЯ'))
    return res, lines


def main():
    ap = argparse.ArgumentParser(description='Проверка селектора таблицы видеорежимов Z50 на Unicorn.')
    ap.add_argument('--image', action='append', required=True, help='EG-образ (можно несколько)')
    ap.add_argument('--label', action='append', default=[], help='метка образа (по порядку)')
    ap.add_argument('--model', action='append', default=[], choices=['stock', 'ogrows'])
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--sizes', default='0,1,2,3')
    ap.add_argument('--rates', default='0-10')
    ap.add_argument('--quality', default='0-3')
    ap.add_argument('--size-code', type=int, default=3, help='код размера для модели ogrows')
    ap.add_argument('--sizes-all', action='store_true', help='перебрать все коды размера 0..255')
    a = ap.parse_args()
    sizes = [int(x, 0) for x in a.sizes.split(',')]
    if a.sizes_all:
        sizes = list(range(256))
    lo, _, hi = a.rates.partition('-')
    rates = list(range(int(lo), int(hi or lo) + 1))
    lo, _, hi = a.quality.partition('-')
    qualities = list(range(int(lo), int(hi or lo) + 1))
    a.out_dir.mkdir(parents=True, exist_ok=True)
    all_lines = []
    all_res = []
    for i, img in enumerate(a.image):
        label = a.label[i] if i < len(a.label) else Path(img).stem
        kind = a.model[i] if i < len(a.model) else 'stock'
        res, lines = run_image(img, label, kind, sizes, rates, qualities, a.size_code)
        all_res.append(res)
        all_lines += lines
        (a.out_dir / ('selector-unicorn-%s.txt' % label)).write_text('\n'.join(lines) + '\n', encoding='utf-8')
        (a.out_dir / ('selector-unicorn-%s.json' % label)).write_text(
            json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    print('Сохранено в %s' % a.out_dir)
    return 0 if all(x['ok'] for x in all_res) else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:  # pragma: no cover
        print('ОШИБКА: %s: %s' % (type(e).__name__, e), file=sys.stderr)
        sys.exit(2)
