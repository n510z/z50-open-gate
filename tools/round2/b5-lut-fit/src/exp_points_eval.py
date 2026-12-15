# -*- coding: utf-8 -*-
"""Сколько узлов кривой (P) нужно под размер LUT. Для 17^3 узлы решётки совпадают с чётными узлами
кривых при P=33 -> нечётные узлы не связаны данными (переобучение). Сравниваем P=17 и P=33,
free (cube_fit.fit_model) и mono (cube_fit_v2.fit_model_mono), по узлам решётки и на плотной
случайной выборке. Запуск: python -I -B -X utf8 p_eval.py INPUT.cube ..."""
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_fit as cf
import cube_fit_v2 as cv

rng = np.random.default_rng(7)
X = rng.random((40000, 3))
half = (np.arange(16) + 0.5) / 16.0
g = np.meshgrid(half, half, half, indexing='ij')
X = np.vstack([X, np.stack([g[2].ravel(), g[1].ravel(), g[0].ravel()], axis=1)])


def st(a, b):
    d = cf.ciede2000(cf.srgb_to_lab(np.clip(a, 0, 1)), cf.srgb_to_lab(np.clip(b, 0, 1)))
    return np.median(d), np.percentile(d, 95), d.max()


def fmt(t):
    return '%5.2f / %5.2f / %6.2f' % t


for path in sys.argv[1:]:
    parsed = cf.parse_cube(path)
    name = os.path.splitext(os.path.basename(path))[0]
    if parsed['kind'] != '3D':
        continue
    truth = cf.apply_cube(parsed, X)
    stock, top = cf.load_stock_curve(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'input', 'LUTLAB.BIN'))
    print('== %s (%d^3)' % (name, parsed['size']))
    for P in (9, 13, 17, 25, 33):
        for key, fit in (('free', cf.fit_model), ('mono', cv.fit_model_mono)):
            M, f, _ = fit(parsed, P=P, iters=8)
            tabs = cf.camera_tables(f, stock, top)
            r = cv.table_roughness(tabs)
            print('   P=%2d %-4s узлы %s | плотно %s | спадов %3d (худший %5d)'
                  % (P, key, fmt(st(cf.predict(M, f, parsed['coords']), parsed['values'])),
                     fmt(st(cf.predict(M, f, X), truth)), r['descending_steps'], r['largest_drop']), flush=True)
