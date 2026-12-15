#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""contract_tall.py - контракт-проверка потребителей параметров тракта 4K на высоту 2640.

Адаптация стенда emulator\\emulator\\downstream_contract_lab.py (S84+): те же родные функции
исполняются в Unicorn на выбранном образе, но
  * проверка прямоугольника IMP делается в Python (x+w <= ширина входа, y+h <= высота входа)
    вместо компилируемой C-модели: стенд компилирует обёртку в emulator\\emulator\\.local,
    а эта ветка не должна ничего писать в чужие папки;
  * прямоугольник IMP читается из таблицы 0x11369494/0x113694A8 выбранного образа, поэтому
    «высокий» вариант проверяется на копии образа с изменёнными таблицами;
  * ключ --patch-tall правит таблицы в памяти (файл не пишется): T2 -> 4000x2688,
    буфер IMP -> 3980x2656, пирамида -> 1000x660 и 500x330.

Запуск (python -I -B: -B чтобы не писать .pyc в чужие папки):
  python -I -B contract_tall.py --emulator <Z:\\proshivka\\emulator> --firmware <eg.bi>
          --output <json> [--patch-tall]
Ничего не записывает, кроме файла --output. Пикселей, кодера, очередей IRQ и карты нет:
это проверка конфигурации, а не записи.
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


def patch_tall(image):
    """Возвращает копию образа с высокими таблицами и список правок."""
    b = bytearray(image)
    edits = []

    def put16(addr, value, what):
        old = struct.unpack_from('<H', b, addr - BASE)[0]
        struct.pack_into('<H', b, addr - BASE, value)
        edits.append(dict(address='%#010x' % addr, old=old, new=value, what=what))

    # T1/T2 дескрипторы типа 8: узнаём адреса родным кодом нельзя до создания контекста,
    # поэтому правим по известным полям после первого прогона (см. main: двухпроходная схема).
    for r in range(5):
        a = TABLE_22 + 4 * r
        w, h = struct.unpack_from('<2H', b, a - BASE)
        if (w, h) == (1000, 567):
            put16(a + 2, 660, 'пирамида 1/4, строка %d: 1000x567 -> 1000x660' % r)
        a = TABLE_24 + 4 * r
        w, h = struct.unpack_from('<2H', b, a - BASE)
        if (w, h) == (500, 284):
            put16(a + 2, 330, 'пирамида 1/8, строка %d: 500x284 -> 500x330' % r)
    put16(RECT_W + 2, 2656, 'прямоугольник IMP, высота: 2240 -> 2656')
    return bytes(b), edits


BUF_CODE = 0x101245E2     # movw r0,#0x8dc (2268): высота буфера ресайзера 4000 x 2268, шаг 6000
BUF_OLD = bytes.fromhex('40F6DC00')
BUF_NEW = bytes.fromhex('40F68020')   # movw r0,#0xa80 (2688): imm4=0, i=1, imm3=2, imm8=0x80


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
                selected_t1=hex(t1), selected_t2=hex(t2),
                t1_width=width, t2_width=t2_width, t2_height=height,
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
    ap.add_argument('--patch-tall', action='store_true')
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(a.emulator / 'tools'), str(a.emulator / 'tools' / 'z50_usb'),
                    str(a.emulator / 'emulator')]
    image = a.firmware.read_bytes()
    report = {'firmware': str(a.firmware), 'stock': inspect(image)}
    if a.patch_tall:
        tall, edits = patch_tall(image)
        # высота T2: дескриптор, выбранный родным кодом, правится в копии образа
        t2 = int(report['stock']['selected_t2'], 16)
        old = struct.unpack_from('<H', tall, t2 + 0x6c - BASE)[0]
        tall = bytearray(tall)
        struct.pack_into('<H', tall, t2 + 0x6c - BASE, 2688)
        edits.append(dict(address='%#010x' % (t2 + 0x6c), old=old, new=2688,
                          what='дескриптор T2 (тип 8): высота -> 2688'))
        o = BUF_CODE - BASE
        if bytes(tall[o:o + 4]) != BUF_OLD:
            raise SystemExit('По %#010x не байты movw r0,#2268: %s' % (BUF_CODE, bytes(tall[o:o + 4]).hex()))
        tall[o:o + 4] = BUF_NEW
        edits.append(dict(address='%#010x' % BUF_CODE, old=BUF_OLD.hex(), new=BUF_NEW.hex(),
                          what='код 0x101244AA: высота буфера ресайзера 2268 -> 2688'))
        report['tall_edits'] = edits
        report['tall_sha256'] = hashlib.sha256(bytes(tall)).hexdigest()
        report['tall'] = inspect(bytes(tall))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for k in ('stock', 'tall'):
        if k in report:
            r = report[k]
            print('%s: T2 %dx%d, буфер %dx%d шаг %d, прямоугольник IMP %s, пирамида %dx%d/%dx%d, '
                  'итог: %s %s' % (k, r['t2_width'], r['t2_height'], r['buffer']['width'],
                                   r['buffer']['height'], r['buffer']['stride'], r['imp_rect'],
                                   r['quarter']['w'], r['quarter']['h'], r['eighth']['w'],
                                   r['eighth']['h'], r['prediction'], r['hazards']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
