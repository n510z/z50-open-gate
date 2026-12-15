#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""gen_cards.py — карточки геометрии open gate (B4q). Только расчёт [П], без камеры и QEMU.

Фон: JPEG/MOV кадры камеры в reports-папках (emulator и mv10/apps/live) не найдены
(ls без рекурсии: только json/log/txt и один PNG экрана эмулятора) — используется
нейтральная сетка, как разрешено заданием.

Модель: og_geometry.py (док 25-OPEN-GATE-TALL-CLEAN-RU.md §1). Числа [К] (положение фазовых строк,
чистый/яркий/чёрный низ) взяты оттуда же. Всё остальное — [П] расчёт по формулам:
  строки сенсора r = s + y2*k; видимая вырезка T2 y2 ∈ [2*offY, 2*offY+CH); H = CH*W/3976;
  макроблоки (W/16)*(H/16); предел уровня 5.1 = 36 864 на кадр и 983 040 на секунду;
  аппаратный предел кодера ~1,28 млн МБ/с (док 09 §5.5) [К].

Запуск: python -I -B -X utf8 gen_cards.py --out-dir C:\tmp\z50-r2\cards
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from og_geometry import recipe, CLEAN_MAX, MB_FRAME, MB_SEC_LEVEL, MB_SEC_HW  # noqa: E402

READOUT_W, READOUT_H = 5600, 3728     # поле чтения сцены (mkscene, frame-device)
ACTIVE_W, ACTIVE_H = 5568, 3712       # активная матрица (задание; 5568x3712 = 20,7 МП)
WINDOW_W = 3976                        # ширина окна T2/IMP (og_geometry.STRIDE - 8)
PDAF_SENSOR = (3453.5, 3465.0)         # последние фазовые строки на ЧИПЕ [К]
CLEAN_BRIGHT, BLACK_FROM = 3756, 3758  # яркая строка ~3756, чёрные с ~3758 [К]

BG, GRID, FG, DIM = (24, 24, 28), (44, 44, 50), (232, 232, 235), (150, 150, 158)
ACCENT = (70, 170, 255)    # окно/поле зрения
GOOD = (90, 200, 120)
BAD = (255, 96, 80)
WARN = (255, 190, 70)
PDAF_C = (255, 150, 40)

VARIANTS = [
    dict(key='og-d', title='Рабочий рецепт D: 3840×2560 @ 23,976',
         sub='og-rows-c: строки 20/21 таблицы 0x106459CC; на камере 20.11.2026 DSC_0277/0282 [К]',
         r=(26, '7/5', 4, 2652, 3840, 2560, 2688, 23.976), note='рецепт c2.py --start 26 --offy 4; в §6 уточнён ch 2640 (DSC_0282)'),
    dict(key='k1', title='K1: 3840×2560 @ 29,97',
         sub='мой модуль k1-3840x2560-2997.bi: строки 20-23, size-code 3, N(GOP)=15',
         r=(26, '7/5', 4, 2652, 3840, 2560, 2688, 29.97), note='окно = рабочему рецепту D; 29,97 НЕ проверялась на камере [Г]'),
    dict(key='k2', title='K2: 3840×2880 @ 25',
         sub='мой модуль k2-3840x2880-25.bi: строки 20-23, size-code 4',
         r=(26, '7/5', 4, 2982, 3840, 2880, 3018, 25), note='CH выведен из H: 2880*3976/3840 = 2982; рецепт сенсора не существует'),
    dict(key='k3', title='K3: 4096×2736 @ 25',
         sub='мой модуль k3-4096x2736-25.bi: строки 20-23, size-code 5',
         r=(26, '7/5', 4, 2656, 4096, 2736, 2692, 25), note='ширина 4096 > окна 3976: изотропная модель масштаба нарушена'),
    dict(key='matrix', title='Вся матрица: 5568×3712 (фото, 20,7 МП)',
         sub='режим фото [К]; видеотракта на полную матрицу в прошивке нет',
         r=None, note='чтение 5600×3728, активное 5568×3712; для сравнения с open gate'),
]

TXT = dict(t18=(None, 18), b20=(None, 20), b26=(None, 26), b34=(None, 34))


def fonts():
    f = {}
    for name, (path, size) in TXT.items():
        f[name] = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf' if name.startswith('b') else
                                     r'C:\Windows\Fonts\arial.ttf', size)
    f['mono'] = ImageFont.truetype(r'C:\Windows\Fonts\consola.ttf', 17)
    return f


def dashed(d, box, color, width=2, dash=7):
    x0, y0, x1, y1 = box
    import itertools
    for a, b in (('h', (x0, y0, x1, y0)), ('h', (x0, y1, x1, y1)), ('v', (x0, y0, x0, y1)), ('v', (x1, y0, x1, y1))):
        segs = range(a[0], a[2] + 1, dash * 2) if b == a[1:2] else []
    # простая реализация: горизонтальные и вертикальные штрихи
    def hline(y):
        for x in range(x0, x1, dash * 2):
            d.line((x, y, min(x + dash, x1), y), fill=color, width=width)

    def vline(x):
        for y in range(y0, y1, dash * 2):
            d.line((x, y, x, min(y + dash, y1)), fill=color, width=width)
    hline(y0); hline(y1); vline(x0); vline(x1)


def bg_grid(W, H):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 40):
        d.line((x, 0, x, H), fill=GRID)
    for y in range(0, H, 40):
        d.line((0, y, W, y), fill=GRID)
    return img


def fmt_mb(mb, fps):
    mb_s = mb * fps
    per_frame = 'ок' if mb <= MB_FRAME else 'выше L5.1 (36 864)'
    if mb_s <= MB_SEC_LEVEL:
        per_sec = 'ок (≤ 0,983 млн/с)'
    elif mb_s <= MB_SEC_HW:
        per_sec = 'выше L5.1, в аппаратном пределе (~1,28 млн/с) [К], на камере не проверено'
    else:
        per_sec = 'ВЫШЕ аппаратного предела (~1,28 млн/с) [К]'
    return '%d (%s); %.2f млн/с — %s' % (mb, per_frame, mb_s / 1e6, per_sec)


def card(v, f, out):
    W, H = 1680, 1180
    img = bg_grid(W, H)
    d = ImageDraw.Draw(img)
    d.text((40, 24), v['title'], font=f['b34'], fill=FG)
    d.text((40, 72), v['sub'], font=f['t18'], fill=DIM)

    # ---- панель сенсора: домен = читаемые строки окна 0..3780 (видео-окно читает больше фото-чтения 3728) ----
    DOMAIN_H = 3780
    px0, py0 = 60, 190
    sc = 660 / READOUT_W
    rw, rh = int(READOUT_W * sc), int(DOMAIN_H * sc)           # 660 x ~446
    rx, ry = px0, py0
    aw, ah = int(ACTIVE_W * sc), int(ACTIVE_H * sc)
    ax, ay = rx + (rw - aw) // 2, ry + (DOMAIN_H - ACTIVE_H) // 2 * sc   # активная по центру чтения (гипотеза выравнивания)
    d.rectangle((rx, ry, rx + rw, ry + rh), fill=(16, 16, 19))
    d.rectangle((ax, ay, ax + aw, ay + ah), outline=FG, width=2)
    dashed(d, (rx - 6, ry - 6, rx + rw + 6, ry + rh + 6), DIM, 1, 5)
    d.text((rx, ry + rh + 14), 'пунктир — читаемые строки окна 0..3780 (модель); сплошное — активная матрица 5568×3712; залито — окно = поле зрения',
           font=f['t18'], fill=DIM)
    rec = None
    if v['r'] is not None:
        s, k, offy, ch, w_, h_, rh_, fps_ = v['r']
        rec = recipe(s, k, offy, ch, w_, h_, rh_, fps_)
        r_top, r_bot = float(rec['rows'].split('..')[0]), float(rec['rows'].split('..')[1])
        wy0 = ry + r_top * sc
        wy1 = ry + r_bot * sc
        wx0 = rx + (READOUT_W - WINDOW_W) // 2 * sc
        wx1 = wx0 + WINDOW_W * sc
        clip_lo, clip_hi = max(wy0, ry), min(wy1, ry + rh)
        over = wy1 > ry + rh + 0.5 or wy0 < ry - 0.5
        d.rectangle((wx0, clip_lo, wx1, clip_hi), fill=(30, 60, 90), outline=ACCENT, width=2)
        if over:
            d.rectangle((wx0, clip_hi, wx1, clip_hi + 14), fill=BAD)
            d.text((wx0, min(wy1, ry + rh) + 4), 'окно требует строки до %.0f — за пределами читаемых 3780!' % r_bot,
                   font=f['t18'], fill=BAD)
        # чистый/яркий/чёрный низ (строки сенсора [К])
        for row, col, lab in ((CLEAN_MAX, GOOD, 'чисто до 3753'),
                              (CLEAN_BRIGHT, WARN, 'яркая ~3756'),
                              (BLACK_FROM, BAD, 'чёрные с ~3758')):
            y = ry + row * sc
            if ry <= y <= ry + rh:
                d.line((rx, y, rx + rw, y), fill=col, width=2)
                d.text((rx + rw + 8, y - 8), lab, font=f['t18'], fill=col)
        # фазовые строки на чипе [К]
        for prow in PDAF_SENSOR:
            y = ry + prow * sc
            if wx0 - 4 <= y <= clip_hi:
                d.line((wx0, y, wx1, y), fill=PDAF_C, width=2)
        d.text((wx0, clip_lo - 24), 'окно сенсора (строки %.0f..%.0f)' % (r_top, r_bot),
               font=f['t18'], fill=ACCENT)
    # рамка выхода
    if v['r'] is not None:
        w_, h_ = v['r'][4], v['r'][5]
        bw = 150
        bsc = min(bw / w_, 110 / h_)
        bx, by = px0 + 20, ry + rh + 60
        d.rectangle((bx, by, bx + w_ * bsc, by + h_ * bsc), outline=GOOD, width=3)
        d.text((bx + w_ * bsc + 10, by + h_ * bsc / 2 - 10), 'кадр %d×%d' % (w_, h_), font=f['b20'], fill=GOOD)
    else:
        bw = 150
        bsc = min(bw / ACTIVE_W, 110 / ACTIVE_H)
        bx, by = px0 + 20, ry + rh + 60
        d.rectangle((bx, by, bx + ACTIVE_W * bsc, by + ACTIVE_H * bsc), outline=GOOD, width=3)
        d.text((bx + ACTIVE_W * bsc + 10, by + 20), 'кадр 5568×3712\n(весь, 3:2)', font=f['b20'], fill=GOOD)

    # ---- панель текста ----
    tx = 800
    ty = 190
    line_h = 30
    d.text((tx, ty), 'Числа [П], модель og_geometry.py / док 25 §1:', font=f['b20'], fill=FG)
    ty += 40

    def row(label, value, color=FG):
        nonlocal ty
        d.text((tx, ty), label, font=f['t18'], fill=DIM)
        d.text((tx + 240, ty), value, font=f['t18'], fill=color)
        ty += line_h

    if v['r'] is not None:
        s, k, offy, ch, w_, h_, rh_, fps_ = v['r']
        row('размер кадра / частота', '%d×%d @ %.2f к/с' % (w_, h_, fps_))
        row('пропорции', '%.3f (3:2 = 1,500)' % (w_ / h_))
        row('мегапикселей', '%.1f МП' % (w_ * h_ / 1e6))
        row('поле зрения (окно)', '3976×%d строк = %.1f%%×%.1f%% матрицы' %
            (ch, WINDOW_W / ACTIVE_W * 100, min(100.0, ch * (WINDOW_W / ACTIVE_W) / ACTIVE_H * 100)))
        row('строки сенсора', rec['rows'])
        row('фазовые строки', 's=%d: %s → %s' % (s, rec['pdaf_w'], rec['pdaf_corr']),
            GOOD if rec['stripe'] == 'none' else (WARN if rec['stripe'] == 'EDGE' else BAD))
        row('полоса T2 / низ', '%s / %s' % (rec['stripe'], rec['bottom']),
            GOOD if (rec['stripe'] == 'none' and rec['bottom'] == 'ok') else BAD)
        row('T2 вход (rh×k)', rec['t2_in'], GOOD if rec['t2_in'].startswith(('2', '3')) else BAD)
        row('кольцо 40 слотов / IMP', '%s / %s' % (rec['ring'], rec['imp']),
            GOOD if rec['ring'] == 'ok' and rec['imp'] == 'ok' else BAD)
        if w_ > WINDOW_W:
            row('ширина vs окно', '%d > 3976: нужен апскейл, модель изотропного масштаба нарушена' % w_, BAD)
        color = GOOD if (rec['mb'] <= MB_FRAME and rec['mb'] * fps_ <= MB_SEC_LEVEL) else \
            (WARN if rec['mb'] * fps_ <= MB_SEC_HW else BAD)
        row('макроблоки: кадр; сек', fmt_mb(rec['mb'], fps_), color)
    else:
        row('размер / пропорции', '5568×3712 @ видео нет — режим фото [К]')
        row('пропорции / МП', '1,500 (3:2) / 20,7 МП')
        row('макроблоки на кадр', '%d — только для сравнения; видеозапись полной матрицы прошивкой не предусмотрена' %
            ((ACTIVE_W + 15) // 16 * ((ACTIVE_H + 15) // 16)), DIM)
        row('в открытых прогонах', 'open gate ≤ 3840×2560; полная матрица — ориентир поля зрения', DIM)

    d.text((tx, ty + 10), 'Примечание: ' + v['note'], font=f['t18'], fill=WARN)
    d.text((tx, H - 64), 'Метки: [П] расчёт по модели, [К] измерено на камере (док 25, док 09 §5.5). Не железо и не QEMU: чистая геометрия.',
           font=f['t18'], fill=DIM)
    d.text((40, H - 40), 'Фон — нейтральная сетка: JPEG/MOV кадры камеры в reports не найдены. Агент B4q, 2026-12-03, раунд «LUT + open gate».',
           font=f['t18'], fill=DIM)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print('card ->', out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', type=Path, default=Path(r'C:\tmp\z50-r2\cards'))
    a = ap.parse_args()
    f = fonts()
    for v in VARIANTS:
        card(v, f, a.out_dir / ('card-%s.png' % v['key']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
