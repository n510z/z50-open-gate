# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""screen_log_lut.py — режим «экран проявленный, файл в лог» для LOG10/LOG12 (серия исследований 2026-12-03/04, под-исследование B5).

Файл пишется с Log-кривой; чтобы оператор на ЖК видел штатный вид, в тракт экрана ставится
обратная кривая: код файла c -> x_lin = log_inverse(c) -> код экрана = stock(x_lin).

Выдача:
  (а) 33 точки для памяти кривых контроллера ЖК 0x2014a000 (док раздел 14: DISP_LUT, 33 точки)
      в двух шкалах: 0..255 и 0..1023 (формат записи регистра — отдельная задача);
  (б) таблица 256 значений u8 (индекс = код файла, значение = код на ЖК) для программного варианта;
  (в) симуляция на тестовом изображении: что в файле, что видит оператор с таблицей и без неё,
      ошибка против «настоящего» штатного вида (dE00), PNG.

Замечание по факту (из дока, раздел 15): память 0x2014a000 читается нулями — либо не используется,
либо только на запись; формат записи не разобран. Поэтому таблицы даются как данные, не как код.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_fit as cf
from curves_14to8 import (FULL15, GRAY15, TOP, load_stock, stock_eval, log_curve_norm)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'out')
KNOTS = 205


def log_inverse(y, stops):
    """make_luts.py log_curve: код 0..1 -> линейный вход 0..1 (1.0 = клип сенсора)."""
    b = 2.0 ** -stops
    lo, hi = math.log2(b), math.log2(1.0 + b)
    y = np.clip(np.asarray(y, dtype=np.float64), 0.0, 1.0)
    return 2.0 ** (lo + y * (hi - lo)) - b


def screen_table(stops, stock_tbl, top, n=256):
    """Таблица экрана: индекс c (код файла 0..255) -> код ЖК 0..255 = stock(log_inv(c))."""
    c = np.arange(n) / (n - 1.0)
    x_lin = log_inverse(c, stops) * FULL15                 # линейный вход 15 бит
    return np.round(stock_eval(stock_tbl, top, x_lin) * 255.0).astype(int)


def screen_33(table256):
    """33 точки: узлы i*255/32 (0..255); в шкалах 0..255 и 0..1023."""
    idx = [round(i * 255.0 / 32.0) for i in range(33)]
    pts = table256[idx]
    return pts.tolist(), (pts * 4).tolist(), idx


def table33_interp_error(table256, idx):
    """Ошибка интерполяции 33 точек против полной таблицы 256 (линейная интерполяция)."""
    approx = np.interp(np.arange(256), np.array(idx, dtype=np.float64), table256[idx].astype(np.float64))
    return float(np.abs(approx - table256).max())


def simulate(stops, stock_tbl, top, name):
    """Тестовое изображение: градиент -7..+2.5 EV + плашки (кожа/небо/зелень/серые).
    -> PNG (4 полосы) и метрики dE00: экран без таблицы, экран с таблицей против эталона."""
    from PIL import Image, ImageDraw
    n = 1024
    stops_grad = np.linspace(-7.0, 2.5, n)
    x15 = np.clip(GRAY15 * 2.0 ** stops_grad, 0, FULL15)
    lin = x15 / FULL15                                     # линейный свет 0..1 (1 = клип)
    # плашки: sRGB -> линейный свет, яркость относительно серого 18%
    patches = cf.COLORCHECKER_SRGB[:18]
    lin_p = cf.srgb_to_linear(patches)
    px_w = 48
    ref_codes = np.round(stock_eval(stock_tbl, top, x15) * 255.0).astype(int)      # эталон: штатный вид
    file_codes = np.round(log_curve_norm(lin, stops) * 255.0).astype(int)          # что в файле
    tbl = screen_table(stops, stock_tbl, top)
    screen_fixed = tbl[file_codes]                                                 # экран с таблицей
    screen_raw = file_codes                                                        # экран без таблицы
    patch_ref = np.round(stock_eval(stock_tbl, top, np.clip(lin_p, 0, 1).ravel() * FULL15).reshape(lin_p.shape) * 255.0).astype(int)
    patch_file = np.round(log_curve_norm(lin_p, stops) * 255.0).astype(int)
    patch_fixed = tbl[patch_file]

    def dE(a, b):
        return cf.ciede2000(cf.srgb_to_lab(np.stack([a, a, a], axis=1) / 255.0),
                            cf.srgb_to_lab(np.stack([b, b, b], axis=1) / 255.0))
    dE_raw = dE(screen_raw, ref_codes)
    dE_fix = dE(screen_fixed, ref_codes)
    dEp_raw = cf.ciede2000(cf.srgb_to_lab(patch_file / 255.0), cf.srgb_to_lab(patch_ref / 255.0))
    dEp_fix = cf.ciede2000(cf.srgb_to_lab(patch_fixed / 255.0), cf.srgb_to_lab(patch_ref / 255.0))

    ph = 52
    W = n
    H = 4 * (ph + 18) + 16
    img = Image.new('RGB', (W, H), (24, 24, 24))
    dr = ImageDraw.Draw(img)

    def strip(arr, y, label):
        s = np.repeat(arr[None, :], ph, axis=0)
        img_s = Image.fromarray(np.dstack([s] * 3).astype(np.uint8))
        img.paste(img_s, (0, y))
        dr.text((6, y - 13), label, fill=(255, 255, 255))
    # градиент: 5 колонок по 5/12 EV с подписями; полосы: эталон, файл на экране без таблицы,
    # файл на экране с таблицей (проявленный), файл как есть
    x0 = 6
    strip(ref_codes, 18 + 0 * (ph + 18), 'reference: stock look (what the operator must see)')
    strip(screen_raw, 18 + 1 * (ph + 18), 'file codes on screen WITHOUT table (%s: flat, washed out)' % name)
    strip(screen_fixed, 18 + 2 * (ph + 18), 'file codes + screen table = stock look again (dE00 med %.2f max %.2f)' % (np.median(dE_fix), dE_fix.max()))
    # плашки: 3 строки по 18
    y = 18 + 3 * (ph + 18)
    dr.text((6, y - 13), 'patches: ref / screen+table (dE00 med %.2f max %.2f) / screen raw' % (np.median(dEp_fix), dEp_fix.max()), fill=(255, 255, 255))
    for row, arr in enumerate((patch_ref, patch_fixed, patch_file)):
        for i in range(arr.shape[0]):
            col = tuple(int(v) for v in np.clip(arr[i], 0, 255))
            dr.rectangle([x0 + i * (px_w + 2), y + row * (ph // 3), x0 + i * (px_w + 2) + px_w,
                          y + row * (ph // 3) + ph // 3 - 2], fill=col)
    path = os.path.join(OUT, 'screen-%s-simulation.png' % name.lower())
    img.save(path)
    return {'png': path,
            'gradient_dE00_raw': {'median': float(np.median(dE_raw)), 'max': float(dE_raw.max())},
            'gradient_dE00_fixed': {'median': float(np.median(dE_fix)), 'max': float(dE_fix.max())},
            'patches_dE00_raw': {'median': float(np.median(dEp_raw)), 'max': float(dEp_raw.max())},
            'patches_dE00_fixed': {'median': float(np.median(dEp_fix)), 'max': float(dEp_fix.max())}}


def main():
    stock_tbl, top = load_stock()
    os.makedirs(OUT, exist_ok=True)
    report = {}
    for stops, name in ((10.0, 'LOG10'), (12.0, 'LOG12')):
        t256 = screen_table(stops, stock_tbl, top)
        t33, t33_10, idx33 = screen_33(t256)
        err33 = table33_interp_error(t256, idx33)
        sim = simulate(stops, stock_tbl, top, name)
        report[name] = {
            'lcd_33_point_indices_0_255': idx33,
            'lcd_33_points_0_255': t33,
            'lcd_33_points_0_1023': t33_10,
            'table256_u8': t256.tolist(),
            'table33_interp_max_error_code': err33,
            'simulation': sim,
            'grey': {'file_code': int(round(float(log_curve_norm(GRAY15 / FULL15, stops)) * 255)),
                     'screen_code_from_file': int(t256[int(round(float(log_curve_norm(GRAY15 / FULL15, stops)) * 255))]),
                     'stock_code': int(round(float(stock_eval(stock_tbl, top, GRAY15)) * 255))},
        }
        print('%s: серый: в файле %d, на экране с таблицей %d (штатный %d); 33 точки: макс. ошибка инт. %.2f кода'
              % (name, report[name]['grey']['file_code'], report[name]['grey']['screen_code_from_file'],
                 report[name]['grey']['stock_code'], err33))
        print('   градиент dE00 экран с таблицей: med %.2f max %.2f (без таблицы med %.1f max %.1f)'
              % (sim['gradient_dE00_fixed']['median'], sim['gradient_dE00_fixed']['max'],
                 sim['gradient_dE00_raw']['median'], sim['gradient_dE00_raw']['max']))
        print('   33 точки 0..255:', t33)
    path = os.path.join(OUT, 'screen-log-tables.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print('JSON:', path)


if __name__ == '__main__':
    main()
