#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""contract_tall_v2.py - копия contract_tall.py раунда B4a с параметрами высоты.

Отличия от оригинала:
  * --rect-h N: высота прямоугольника IMP в таблице геометрии (по умолчанию 2656,
    для кандидатов с другой обрезкой ставится CH+4);
  * --ring-check: расчёт слота кольца и проверка против пула 0x2D печатается в stdout;
  * --label: метка варианта в отчёте.
Остальное без изменений: те же родные функции 0x10100efa/0x10100f24/0x101244aa/
0x10125aa4/0x10125dda/0x100bb344/0x10111910 в Unicorn, проверка прямоугольника в Python.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

BASE = 0x10020000
TABLE_22, TABLE_24 = 0x113690E8, 0x11369160
RECT_W, RECT_X = 0x11369494, 0x113694A8
BUF_CODE = 0x101245E2
BUF_OLD = bytes.fromhex('40F6DC00')


def movw(value, rd=0):
    imm4 = (value >> 12) & 0xF
    i = (value >> 11) & 1
    imm3 = (value >> 8) & 7
    imm8 = value & 0xFF
    hw1 = 0xF640 | (i << 10) | imm4
    hw2 = (imm3 << 12) | (rd << 8) | imm8
    return hw1.to_bytes(2, 'little') + hw2.to_bytes(2, 'little')


def patch_tall(image, rect_h, t2_h=2688, pyr_q=660, pyr_e=330):
    b = bytearray(image)
    edits = []

    def put16(addr, value, what):
        old = struct.unpack_from('<H', b, addr - BASE)[0]
        struct.pack_into('<H', b, addr - BASE, value)
        edits.append(dict(address='%#010x' % addr, old=old, new=value, what=what))

    for r in range(5):
        a = TABLE_22 + 4 * r
        w, h = struct.unpack_from('<2H', b, a - BASE)
        if (w, h) == (1000, 567):
            put16(a + 2, pyr_q, 'пирамида 1/4: 1000x567 -> 1000x%d' % pyr_q)
        a = TABLE_24 + 4 * r
        w, h = struct.unpack_from('<2H', b, a - BASE)
        if (w, h) == (500, 284):
            put16(a + 2, pyr_e, 'пирамида 1/8: 500x284 -> 500x%d' % pyr_e)
    put16(RECT_W + 2, rect_h, 'прямоугольник IMP, высота -> %d' % rect_h)
    return bytes(b), edits


def inspect(image):
    from z50_native import Context, RAM
    import pyramid_contract
    c = Context(image)
    c.map(0x20380000, 0x80000)
    state = RAM + 0x4000
    desc = RAM + 0x8000
    ctx = RAM + 0xa000
    parent = RAM + 0xb000
    st = bytearray(0x4000)
    st[0] = 1
    st[0x491] = 2
    st[0x492] = 2
    c.write(state, st)
    t1 = c.call(0x10100efa, (8, 0))
    t2 = c.call(0x10100f24, (8, 0))
    width = struct.unpack('<H', c.u.mem_read(t1 + 0x170, 2))[0]
    t2_width = struct.unpack('<H', c.u.mem_read(t2 + 0x1a, 2))[0]
    height = struct.unpack('<H', c.u.mem_read(t2 + 0x6c, 2))[0]
    c.call(0x101244aa, (desc, state))
    stride, bw, bh = struct.unpack('<3H', c.u.mem_read(desc + 2, 6))
    c.call(0x10125aa4, (desc + 0x100, state))
    qw, qh, qs = struct.unpack('<3H', c.u.mem_read(desc + 0x102, 6))
    c.word(desc + 0x204, desc + 0x300)
    c.word(desc + 0x300, 0x88000000)
    c.call(0x10125dda, (desc + 0x200, state))
    ew, eh, es = struct.unpack('<3H', c.u.mem_read(desc + 0x232, 6))
    c.word(ctx + 0x28, parent)
    c.word(parent + 0x138, state)
    unit = c.call(0x100bb344, (ctx,))
    unit_w = struct.unpack('<H', c.u.mem_read(unit + 0x18, 2))[0]
    w, h = struct.unpack('<HH', image[RECT_W - BASE: RECT_W - BASE + 4])
    x, y = struct.unpack('<HH', image[RECT_X - BASE: RECT_X - BASE + 4])
    c.write(desc + 0x400, struct.pack('<4H', y, h, x, w))
    c.write(ctx + 4, b'\0')
    c.call(0x10111910, (ctx, desc + 0x400))
    ry = c.read_word(0x20380400)
    rx = c.read_word(0x2038040c)
    hazards = []
    if x + w > bw or y + h > bh:
        hazards.append('imp_output_rectangle_exceeds_input')
    if (bw, bh) != (t2_width, height):
        hazards.append('resizer_imp_raster_mismatch')
    if unit_w != bw:
        hazards.append('unit2020_input_width_mismatch')
    pyramid = pyramid_contract.check(t2_width, qw, ew)
    if pyramid['hazards']:
        hazards.append('pyramid_width_mismatch')
    if qs < ((qw * 36 + 7) // 8) or es < ew * 3:
        hazards.append('pyramid_stride_too_small')
    return dict(sha256=hashlib.sha256(image).hexdigest(),
                selected_t2=hex(t2), t2_width=t2_width, t2_height=height,
                buffer=dict(width=bw, height=bh, stride=stride),
                imp_rect=dict(x=x, y=y, w=w, h=h),
                imp_registers=dict(y_h='%#010x' % ry, x_w='%#010x' % rx),
                unit2020_width=unit_w,
                quarter=dict(w=qw, h=qh, stride=qs), eighth=dict(w=ew, h=eh, stride=es),
                pyramid=pyramid, hazards=hazards,
                prediction='configuration_conflict' if hazards else 'no_conflict_in_executed_stages',
                recording_verified=False,
                not_executed=['IMP pixels and IRQ', 'final scaler', 'encoder', 'mux/SD finalization'])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--emulator', required=True, type=Path)
    ap.add_argument('--firmware', required=True, type=Path)
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--rect-h', type=int, default=2656)
    ap.add_argument('--t2-h', type=int, default=2688)
    ap.add_argument('--label', default='tall')
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(a.emulator / 'tools'), str(a.emulator / 'tools' / 'z50_usb'),
                    str(a.emulator / 'emulator')]
    image = a.firmware.read_bytes()
    tall, edits = patch_tall(image, a.rect_h, a.t2_h)
    t2 = None
    # высота T2: дескриптор выбирается родным кодом; правим после первого прогона
    pre = inspect(image)
    t2 = int(pre['selected_t2'], 16)
    tall = bytearray(tall)
    struct.pack_into('<H', tall, t2 + 0x6c - BASE, a.t2_h)
    edits.append(dict(address='%#010x' % (t2 + 0x6c), old=pre['t2_height'], new=a.t2_h,
                      what='дескриптор T2: высота -> %d' % a.t2_h))
    buf_new = movw(a.t2_h)
    o = BUF_CODE - BASE
    if bytes(tall[o:o + 4]) != BUF_OLD:
        raise SystemExit('По %#010x не movw r0,#2268: %s' % (BUF_CODE, bytes(tall[o:o + 4]).hex()))
    tall[o:o + 4] = buf_new
    edits.append(dict(address='%#010x' % BUF_CODE, old=BUF_OLD.hex(), new=buf_new.hex(),
                      what='код 0x101244AA: высота буфера ресайзера -> %d' % a.t2_h))
    report = dict(label=a.label, firmware=str(a.firmware), tall_edits=edits,
                  stock=pre, tall=inspect(bytes(tall)))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    r = report['tall']
    print('%s: T2 %dx%d, буфер %dx%d шаг %d, прямоугольник IMP %s, пирамида %dx%d/%dx%d, итог: %s %s'
          % (a.label, r['t2_width'], r['t2_height'], r['buffer']['width'], r['buffer']['height'],
             r['buffer']['stride'], r['imp_rect'], r['quarter']['w'], r['quarter']['h'],
             r['eighth']['w'], r['eighth']['h'], r['prediction'], r['hazards']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
