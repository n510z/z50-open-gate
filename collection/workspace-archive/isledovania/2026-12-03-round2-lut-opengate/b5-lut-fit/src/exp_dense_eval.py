# -*- coding: utf-8 -*-
"""Оценка подгонки на ПЛОТНОЙ случайной выборке внутри куба (а не только в узлах решётки LUT).
Узлы решётки 17^3 совпадают с чётными узлами кривых (P=33), поэтому нечётные узлы кривых данными
не связаны — ошибка «по узлам» их не видит. Здесь: 40 000 случайных точек, трилинейная выборка LUT
как истина, обе подгонки (free = cube_fit.fit_model, mono = cube_fit_v2.fit_model_mono).
Заодно: монотонность исходного LUT вдоль осей каналов (r,0,0), (0,g,0), (0,0,b).
Запуск: python -I -B -X utf8 dense_eval.py INPUT.cube"""
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cube_fit as cf
import cube_fit_v2 as cv

rng = np.random.default_rng(7)
X = rng.random((40000, 3))
# плюс точки на полупутях между узлами решётки (там нечётные узлы кривых и «живут»)
half = (np.arange(16) + 0.5) / 16.0
g = np.meshgrid(half, half, half, indexing='ij')
X = np.vstack([X, np.stack([g[2].ravel(), g[1].ravel(), g[0].ravel()], axis=1)])


def stats(a, b):
    d = cf.ciede2000(cf.srgb_to_lab(np.clip(a, 0, 1)), cf.srgb_to_lab(np.clip(b, 0, 1)))
    return d


def axis_monotonic(lut3, ch):
    """Исходный LUT вдоль оси канала ch = 0/1/2 = r/g/b (остальные входы 0): выход того же канала.
    Оси lut3: (b, g, r, rgb) -> ось входа канала ch имеет номер 2-ch. -> (убывающих шагов, худший спад)."""
    ax = 2 - ch
    idx = [0, 0, 0]
    idx[ax] = slice(None)
    v = lut3[tuple(idx)][:, ch]
    s = np.diff(v)
    return int((s < -1e-9).sum()), round(float(s.min()), 4)


for path in sys.argv[1:]:
    parsed = cf.parse_cube(path)
    name = os.path.splitext(os.path.basename(path))[0]
    if parsed['kind'] != '3D':
        continue
    truth = cf.apply_cube(parsed, X)
    Mf, ff, _ = cf.fit_model(parsed, P=33, iters=8)
    Mm, fm, _ = cv.fit_model_mono(parsed, P=33, iters=8)
    grid = parsed['coords']
    res = {}
    for key, M, f in (('free', Mf, ff), ('mono', Mm, fm)):
        dg = stats(cf.predict(M, f, grid), parsed['values'])
        dd = stats(cf.predict(M, f, X), truth)
        res[key] = (dg, dd)
    lut3 = cf.cube_3d_lut(parsed)
    print('== %s (%d^3)' % (name, parsed['size']))
    try:
        ax = [axis_monotonic(lut3, ch) for ch in range(3)]
        print('   исходный LUT вдоль осей r/g/b (выход того же канала): убывающих шагов / худший спад = %s' % ax)
    except Exception as exc:                                     # noqa: BLE001 - диагностика не должна ронять оценку
        print('   монотонность исходного LUT не посчитана: %r' % (exc,))
    for key in ('free', 'mono'):
        dg, dd = res[key]
        print('   %-4s по узлам решётки: med %5.2f p95 %5.2f max %6.2f | на плотной выборке: med %5.2f p95 %5.2f max %6.2f mean %5.2f'
              % (key, np.median(dg), np.percentile(dg, 95), dg.max(), np.median(dd), np.percentile(dd, 95), dd.max(), dd.mean()), flush=True)
    # контроль: сама модель «кривые+матрица» против трилинейного LUT между узлами — насколько исходный LUT гладкий
    # (ошибка трилинейной интерполяции LUT самого себя непримерима; вместо неё — доля точек, где free хуже mono)
    dd_f, dd_m = res['free'][1], res['mono'][1]
    print('   доля точек плотной выборки, где free хуже mono: %.1f %%; где mono хуже free: %.1f %%'
          % (100.0 * (dd_f > dd_m + 0.05).mean(), 100.0 * (dd_m > dd_f + 0.05).mean()))
