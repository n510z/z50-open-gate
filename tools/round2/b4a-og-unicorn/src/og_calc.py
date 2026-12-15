#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""og_calc.py - расчёт кандидатов «open gate больше» B4a (без камеры, без QEMU).

Модель - док 25 §1.2 и og_geometry.py [Р]:
  T1=T2 шаг 7/5: T1 5568->3976 столбцов, T2 выход RH строк, читает RH*7/5 <= 3780 строк окна;
  обрезка IMP CH строк (выход IMP 3980x(CH+4), шаг 3984);
  финальный скейлер изотропный: H = CH * W/3976  =>  CH_нужно = ceil(H*3976/W);
  пиксель-в-пиксель по ширине невозможен при W>3976: T2 буфер 4000 столбцов всегда [К];
  кодер: MB/кадр = ceil(W/16)*ceil(H/16); предел уровня 5.1 36864/кадр [Р];
  железо ~1,28..1,31 млн МБ/с [К] (док 09 §5.5, enctest2);
  кольцо записи: слот = align(строка*(H/2*2+4)*1.5, 0x400), строка = 3984 при W<=3840
  (раскладка x=128), иначе round_up(W+16,16) с правкой x=0 [Г]; 40 слотов <= пул 0x2D 0x25464000;
  буфер IMP: 3984*(CH+4)*2 <= слот 0x146D000;
  пирамида: 660/330 строк, слот пула 34 0x351A00 - от T2, от кандидата не зависит [К, док 25 §7];
  опорные кадры кодера: ref = строка*(H+16)*1.5; ref0 растёт в области 0x17BB000 = 24 936 448 Б,
  ref1 лежит в 0xF236B000..0xF5553400 = 52 339 712 Б [К для 2560; для других размеров Г];
  карта: запрошенный битрейт на камере реализуется как ~88,5 % (200/168 -> 177 реальных [К]);
  безопасный битрейт = худшая скорость 1 МиБ * 8 * 0,75 (док 09 §5), худшая скорость не измерена.
"""
import argparse
import json
import math

RING_POOL, RING_N = 0x25464000, 40
IMP_SLOT = 0x146D000
STRIDE_BASE = 3984
PYR_SLOT = 0x351A00
REF0_AREA = 0x17BB000          # 24 936 448
REF1_AREA = 0xF5553400 - 0xF236B000   # 52 339 712
MB_FRAME_L51, MB_SEC_L51, MB_SEC_HW_LO, MB_SEC_HW_HI = 36864, 983040, 1_280_000, 1_310_000
T2_MAX, T2_IN_MAX, WINDOW = 2700, 3780, 3780   # жёсткий максимум T2 по окну 7/5

CANDIDATES = [
    # имя, W, H, к/с, заметка
    ('K1 3840x2560 29.97p', 3840, 2560, 29.97, '3:2, рабочая геометрия, другая частота'),
    ('K2 3840x2880 25p',    3840, 2880, 25,    '4:3'),
    ('K3 4096x2736 25p',    4096, 2736, 25,    '3:2 (дэк=1.50)'),
    ('K4 4224x2816 25p',    4224, 2816, 25,    '3:2'),
    ('K5 4800x3200 21p',    4800, 3200, 21,    '3:2'),
    ('K6 5376x3584 16p',    5376, 3584, 16,    '3:2'),
    ('K7 5568x3712 15p',    5568, 3712, 15,    'вся матрица 3:2'),
    ('K7b 5568x3712 16p',   5568, 3712, 16,    'вся матрица 3:2'),
    ('BASE 3840x2560 24p',  3840, 2560, 23.976, 'рабочий рецепт (контроль)'),
]


def calc(w, h, fps):
    mbw, mbh = (w + 15) // 16, (h + 15) // 16
    mb = mbw * mbh
    mbps = mb * fps
    ch_need = math.ceil(h * 3976 / w)
    t2_ok = ch_need <= T2_MAX
    window_ok = ch_need * 7 / 5 <= T2_IN_MAX + 2   # запас фильтра ±2
    # ширина: настоящие отсчёты 3976; всё, что больше, - интерполяция финального скейлера
    real_samples = min(w, 3976)
    pixel_path_ok = w <= 4000 or w == real_samples  # пиксельный путь по столбцам буфера T2
    pip = w > 3976 and w > real_samples            # апскейл, не настоящие столбцы
    # память
    stride = STRIDE_BASE if w <= 3840 else ((w + 16 + 15) // 16) * 16   # x=0 правка, шаг строки под выход
    plane = h + 16
    slot = (stride * (plane + 4) * 3 // 2 + 0x3FF) & ~0x3FF
    ring40 = RING_N * slot
    ring_ok = ring40 <= RING_POOL
    ring_max_slots = RING_POOL // slot
    imp_ok = STRIDE_BASE * (ch_need + 4) * 2 <= IMP_SLOT
    pyr_ok = True  # 660*(4512+752) = 3 478 752 <= 0x351A00 = 3 477 ... см. REPORT; фиксировано, не зависит от кандидата
    ref = stride * plane * 3 // 2
    ref0_ok, ref1_ok = ref <= REF0_AREA, ref <= REF1_AREA
    # битрейт: пиксельный коэффициент к доказанным 180/150
    pix_ratio = mb / 38400
    bitr_floor = 180 * pix_ratio
    return dict(w=w, h=h, fps=fps, mb=mb, mbps=mbps, ch_need=ch_need, t2_ok=t2_ok,
                window_rows=ch_need * 7 / 5, window_ok=window_ok, pip=pip, real_samples=real_samples,
                stride=stride, slot=slot, ring40=ring40, ring_ok=ring_ok,
                ring_max_slots=ring_max_slots, imp_ok=imp_ok, ref=ref,
                ref0_ok=ref0_ok, ref1_ok=ref1_ok, pix_ratio=pix_ratio,
                bitr_floor_mbps=bitr_floor,
                mb_frame_ok=mb <= MB_FRAME_L51, mb_sec_ok_hw=mbps <= MB_SEC_HW_LO,
                mb_sec_ok_l51=mbps <= MB_SEC_L51)


def verdict(r):
    v = []
    if not r['t2_ok']:
        v.append('T2: обрезка %d > 2700 строк (окно 3780 при 7/5) - тракту неоткуда взять высоту' % r['ch_need'])
    if r['pip']:
        v.append('ширина %d: настоящих столбцов только 3976, остальное интерполяция; пиксель-в-пиксель невозможен (буфер T2 4000)' % r['w'])
    if not r['window_ok']:
        v.append('окно сенсора: %d > 3780' % r['window_rows'])
    if not r['mb_frame_ok']:
        v.append('кодер: %d МБ/кадр > 36864 (уровень 5.1); не блокирует на железе (38400 уже пишется [К]), но декодеры-гости под вопросом' % r['mb'])
    if not r['mb_sec_ok_hw']:
        v.append('кодер: %.2f млн МБ/с > аппаратного предела 1,28-1,31 млн [К]' % (r['mbps'] / 1e6))
    elif not r['mb_sec_ok_l51']:
        v.append('кодер: %.2f млн МБ/с выше уровня 5.1 (0,983 млн), ниже железа' % (r['mbps'] / 1e6))
    if not r['ring_ok']:
        v.append('кольцо: 40 x %d = %d Б > пула 0x2D %d Б (максимум %d слотов)' % (
            r['slot'], r['ring40'], RING_POOL, r['ring_max_slots']))
    if not r['imp_ok']:
        v.append('буфер IMP 3984x%dx2 > слота 0x146D000' % (r['ch_need'] + 4))
    if not r['ref0_ok']:
        v.append('опорный кадр %.1f МБ > области ref0 24,9 МБ [Г]' % (r['ref'] / 1e6))
    return v


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    rows = []
    for name, w, h, fps, note in CANDIDATES:
        r = calc(w, h, fps)
        r['name'], r['note'], r['problems'] = name, note, verdict(r)
        r['verdict'] = 'проходит по модели' if not r['problems'] else 'не проходит: ' + '; '.join(r['problems'])
        rows.append(r)
    keys = ['name', 'w', 'h', 'fps', 'mb', 'mbps', 'ch_need', 'window_rows', 'stride', 'slot',
            'ring_max_slots', 'ref', 'bitr_floor_mbps', 'verdict']
    print(' | '.join(keys))
    for r in rows:
        print(' | '.join(str(round(x, 2)) if isinstance(x, float) else str(x) for x in
                         (r[k] if k != 'mbps' else '%.3f млн' % (r[k] / 1e6) for k in keys)))
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(rows, f, indent=1, ensure_ascii=False)
        print('saved', a.out)


if __name__ == '__main__':
    main()
