# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Сравнение: нынешний способ камеры (только серая ось в кривые, без матрицы) против новой модели
«кривые + матрица». Печатает dE00 (медиана / p95 / max) для обоих вариантов по каждому .cube."""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_fit as cf


def stats(dE):
    return float(np.median(dE)), float(np.percentile(dE, 95)), float(dE.max())


def main(files):
    print('%-14s %-4s %5s | только серая ось (как камера сейчас): med p95 max | кривые+матрица: med p95 max' % ('LUT', 'kind', 'size'))
    for path in files:
        parsed = cf.parse_cube(path)
        M, f, _ = cf.fit_model(parsed, P=33)
        coords, vals = parsed['coords'], parsed['values']
        pred_fit = np.clip(cf.predict(M, f, coords), 0, 1)
        x3 = np.repeat(coords[:, :1], 3, axis=1)          # серая ось: один и тот же x на все каналы
        grey = cf.eval_curves(f, x3)
        dE_grey = cf.ciede2000(cf.srgb_to_lab(np.clip(grey, 0, 1)), cf.srgb_to_lab(vals))
        dE_fit = cf.ciede2000(cf.srgb_to_lab(pred_fit), cf.srgb_to_lab(vals))
        g, t = stats(dE_grey), stats(dE_fit)
        name = os.path.basename(path).replace('.cube', '')[:13]
        print('%-14s %-4s %5d | %13.2f %5.2f %6.2f | %13.2f %5.2f %6.2f'
              % (name, parsed['kind'], parsed['size'], g[0], g[1], g[2], t[0], t[1], t[2]))


if __name__ == '__main__':
    main(sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'input', '*', '*.cube'))))
