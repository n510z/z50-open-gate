# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""cube_fit_v2.py — исправленная версия cube_fit.py (серия исследований 2026-12-03/04, 2026-12-04).

Что не так было в cube_fit.py (проверено на 13 LUT): кривые всегда строились на 33 узлах, а ошибка
считалась только в узлах решётки LUT. У LUT 17^3 узлы решётки совпадают лишь с чётными узлами кривых,
поэтому нечётные узлы ничем не связаны с данными: там подгонка «гуляет» — выдавала пилу (спады до
-765 из 32767 между соседними узлами камерной таблицы) и ошибку МЕЖДУ узлами решётки в 5–20 раз хуже
отчётной (teal_orange: по узлам med 0.27 / max 2.88, между узлами med 3.40 / max 18.5).

Что сделано здесь (cube_fit.py не меняется, здесь только его вызовы):
  1. Число узлов кривых по умолчанию = размер LUT (для чётного размера — size/2+1), чтобы каждый узел
     кривой стоял на узле решётки и был связан данными. Явное --points оставлено с предупреждением.
  2. Ошибка считается дважды: по узлам решётки И на плотной выборке внутри куба (случайные точки +
     точки на полпути между узлами), истина — трилинейная выборка LUT, как в видеоредакторе.
  3. Проверка монотонности камерных таблиц. Если свободная подгонка дала спады — выдаётся вариант
     с монотонными кривыми (проекция PAVA после каждого шага подбора); об этом пишется в отчёт.
     Флаг --free разрешает выдать немонотонный результат как есть.

Запуск:
    python -I -B -X utf8 cube_fit_v2.py INPUT.cube --out OUTDIR [--stock LUTLAB.BIN] [--name NAME]
        [--points P] [--iters 8] [--free] [--no-png]
    python -I -B -X utf8 cube_fit_v2.py --all DIR --out OUTDIR [--stock LUTLAB.BIN]

Выход: OUTDIR/NAME.NKC (NKC2, 1272 байта), OUTDIR/NAME-report.json, OUTDIR/NAME-*.png.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_fit as cf


def pava(y):
    """Изотоническая (неубывающая) регрессия, равные веса: минимум суммы квадратов отклонений."""
    vals, wts = [], []
    for v in np.asarray(y, dtype=np.float64):
        vals.append(float(v))
        wts.append(1)
        while len(vals) > 1 and vals[-2] > vals[-1]:
            n = wts[-2] + wts[-1]
            m = (vals[-2] * wts[-2] + vals[-1] * wts[-1]) / n
            vals = vals[:-2] + [m]
            wts = wts[:-2] + [n]
    out = np.empty(len(y))
    i = 0
    for v, w in zip(vals, wts):
        out[i:i + w] = v
        i += w
    return out


def fit_model_mono(parsed, P=33, iters=8, train_cap=12000, seed=1):
    """Как cube_fit.fit_model, но кривые после каждого шага проецируются на монотонные."""
    coords, values = parsed['coords'], parsed['values']
    N = len(coords)
    rng = np.random.default_rng(seed)
    idx = np.arange(N) if N <= train_cap else np.sort(rng.choice(N, train_cap, replace=False))
    X, Y = coords[idx], values[idx]
    anchors = cf.grey_axis(parsed)
    f = cf.init_curves(parsed, P)
    for ch in range(3):
        f[ch] = pava(f[ch])
    history = []
    for _ in range(iters):
        M = cf.fit_matrix(X, Y, f)
        f = cf.fit_curves(X, Y, f, M, anchors)
        for ch in range(3):
            f[ch] = pava(f[ch])
        err = cf.ciede2000(cf.srgb_to_lab(np.clip(cf.predict(M, f, X), 0, 1)), cf.srgb_to_lab(Y))
        history.append(float(np.median(err)))
    M = cf.fit_matrix(X, Y, f)                       # матрица — точно под итоговые кривые
    return M, f, history


def default_points(size):
    """Узлы кривых = узлы решётки: для нечётного размера — size, для чётного — size/2+1 (каждый второй)."""
    return size if size % 2 == 1 else size // 2 + 1


def dense_sample(size, n_random=24000, seed=7):
    """Плотная выборка внутри куба: случайные точки + точки на полпути между узлами решётки."""
    rng = np.random.default_rng(seed)
    X = rng.random((n_random, 3))
    if size >= 2:
        half = (np.arange(size - 1) + 0.5) / (size - 1)
        g = np.meshgrid(half, half, half, indexing='ij')
        X = np.vstack([X, np.stack([g[2].ravel(), g[1].ravel(), g[0].ravel()], axis=1)])
    return X


def dense_stats(parsed, M, f, X, truth):
    d = cf.ciede2000(cf.srgb_to_lab(np.clip(cf.predict(M, f, X), 0, 1)), cf.srgb_to_lab(truth))
    return {'n': int(len(d)), 'median': float(np.median(d)), 'p95': float(np.percentile(d, 95)),
            'max': float(d.max()), 'mean': float(d.mean())}


def table_roughness(tabs):
    """По камерным таблицам (3×205): число убывающих шагов и самый большой спад (в единицах 0..32767)."""
    neg, worst = 0, 0
    for t in tabs:
        steps = np.diff(np.asarray(t))
        neg += int((steps < 0).sum())
        worst = min(worst, int(steps.min()))
    return {'descending_steps': neg, 'largest_drop': worst}


def lut_axis_monotonic(parsed):
    """Монотонность самого LUT вдоль осей r/g/b (выход того же канала): (число убывающих шагов, худший спад)."""
    lut3 = cf.cube_3d_lut(parsed)
    out = []
    for ch in range(3):
        idx = [0, 0, 0]
        idx[2 - ch] = slice(None)                    # оси lut3: (b, g, r)
        s = np.diff(lut3[tuple(idx)][:, ch])
        out.append([int((s < -1e-9).sum()), round(float(s.min()), 5)])
    return out


def run(path_in, outdir, name=None, points=None, iters=8, stock_path=None, do_png=True, force_free=False):
    parsed = cf.parse_cube(path_in)
    if name is None:
        name = ''.join(ch for ch in os.path.splitext(os.path.basename(path_in))[0]
                       if ch.isascii() and (ch.isalnum() or ch in '-_'))[:11].upper() or 'LUT'
    stock, top = cf.load_stock_curve(stock_path)
    result = {'input': os.path.abspath(path_in), 'tool': 'cube_fit_v2.py', 'name': name,
              'kind': parsed['kind'], 'size': parsed['size'],
              'model': 'curves per channel -> 3x3 RGB matrix (rows sum to 1)'}
    notes = []
    variants = {}
    if parsed['kind'] == '3D':
        P = default_points(parsed['size']) if points is None else int(points)
        if (parsed['size'] - 1) % (P - 1) != 0:
            notes.append('УЗЛЫ КРИВЫХ НЕ СОВПАДАЮТ С УЗЛАМИ РЕШЁТКИ (size-1 не кратно P-1): свободные узлы могут дать пилу')
        variants['free'] = cf.fit_model(parsed, P=P, iters=iters)
        variants['mono'] = fit_model_mono(parsed, P=P, iters=iters)
        result['points'] = P
        result['lut_axis_monotonic_r_g_b'] = lut_axis_monotonic(parsed)
    else:
        P = 0
        f = parsed['values'].T.copy()
        fm = f.copy()
        for ch in range(3):
            fm[ch] = pava(fm[ch])
        variants['free'] = (np.eye(3), f, [])
        variants['mono'] = (np.eye(3), fm, [])
    X = dense_sample(parsed['size'])
    truth = np.clip(cf.apply_cube(parsed, X), 0.0, 1.0)
    for key, (M, f, hist) in variants.items():
        stats, _ = cf.evaluate(parsed, M, f)
        tabs = cf.camera_tables(f, stock, top)
        result[key] = {'grid': stats, 'dense': dense_stats(parsed, M, f, X, truth),
                       'roughness': table_roughness(tabs), 'matrix_rgb_1024': cf.matrix_to_int16(M).tolist(),
                       'iterations': hist}
    exported = 'free'
    if result['free']['roughness']['descending_steps'] > 0 and not force_free:
        exported = 'mono'
        notes.append('СВОБОДНАЯ ПОДГОНКА ДАЛА СПАДЫ (%d, худший %d) — ВЫДАН ВАРИАНТ С МОНОТОННЫМИ КРИВЫМИ'
                     % (result['free']['roughness']['descending_steps'], result['free']['roughness']['largest_drop']))
    elif result['free']['roughness']['descending_steps'] > 0:
        notes.append('ВНИМАНИЕ: выданный результат НЕМОНОТОНЕН (%d спадов, худший %d) — возможно, пила на градиентах'
                     % (result['free']['roughness']['descending_steps'], result['free']['roughness']['largest_drop']))
    M, f, _ = variants[exported]
    stats, _ = cf.evaluate(parsed, M, f)
    m_int16 = cf.matrix_to_int16(M)
    colour = bool(cf.matrix_is_identity(m_int16))
    tabs = cf.camera_tables(f, stock, top)
    nkc = cf.pack_nkc2(name, tabs, m_int16, colour)
    os.makedirs(outdir, exist_ok=True)
    nkc_path = os.path.join(outdir, '%s.NKC' % name)
    with open(nkc_path, 'wb') as fh:
        fh.write(nkc)
    result['exported'] = exported
    result['notes'] = notes
    result['stats'] = stats
    result['dense'] = result[exported]['dense']
    result['roughness'] = result[exported]['roughness']
    result['matrix_rgb_float'] = [[round(float(v), 6) for v in row] for row in M]
    result['matrix_rgb_1024'] = m_int16.tolist()
    result['colour_flag'] = colour
    result['ycbcr_c_1024'] = [round(float(v), 1) for v in cf.colour_yc(M)]
    result['stock_top'] = top
    result['curve_endpoints'] = [[round(float(f[ch, 0]), 4), round(float(f[ch, -1]), 4)] for ch in range(3)]
    result['nkc2'] = {'path': os.path.abspath(nkc_path), 'bytes': len(nkc),
                      'tables_minmax': [[int(t.min()), int(t.max())] for t in tabs]}
    if do_png:
        result['png'] = cf.render_compare_pngs(parsed, M, f, outdir, name)
    with open(os.path.join(outdir, '%s-report.json' % name), 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    gr, de = result[exported]['grid']['overall'], result[exported]['dense']
    print('%-12s %s%2d P=%2d %-4s | по узлам med %5.2f p95 %5.2f max %6.2f | между узлами med %5.2f p95 %5.2f max %6.2f | спадов %d'
          % (name, parsed['kind'], parsed['size'], P, exported, gr['median'], gr['p95'], gr['max'],
             de['median'], de['p95'], de['max'], result[exported]['roughness']['descending_steps']), flush=True)
    for n in notes:
        print('    !! %s' % n, flush=True)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description='cube_fit v2: узлы кривых = размеру LUT, оценка между узлами, монотонность')
    ap.add_argument('input', nargs='?')
    ap.add_argument('--all', default=None, help='каталог с *.cube')
    ap.add_argument('--out', default='out_v2')
    ap.add_argument('--name', default=None)
    ap.add_argument('--points', type=int, default=None, help='узлов кривой (по умолчанию = размер LUT)')
    ap.add_argument('--iters', type=int, default=8)
    ap.add_argument('--stock', default=None, help='LUTLAB.BIN (SAVE CAPTURE со своей камеры; в репозиторий не входит)')
    ap.add_argument('--free', action='store_true', help='выдать свободную подгонку, даже если она немонотонна')
    ap.add_argument('--no-png', action='store_true')
    a = ap.parse_args(argv)
    if a.stock is None:
        here = os.path.dirname(os.path.abspath(__file__))
        for guess in (os.path.join(here, '..', 'input', 'LUTLAB.BIN'), os.path.join(here, '..', 'out', 'LUTLAB.BIN')):
            if os.path.exists(guess):
                a.stock = guess
                break
    if a.stock is None:
        raise SystemExit('нужен --stock LUTLAB.BIN (файл захвата SAVE CAPTURE со своей камеры)')
    if a.all:
        files = sorted(glob.glob(os.path.join(a.all, '*.cube')))
        if not files:
            raise SystemExit('нет *.cube в %s' % a.all)
    elif a.input:
        files = [a.input]
    else:
        raise SystemExit('нужен INPUT.cube или --all DIR')
    for path in files:
        run(path, a.out, a.name if len(files) == 1 else None, a.points, a.iters, a.stock, not a.no_png, a.free)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
