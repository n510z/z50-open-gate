# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Тесты cube_fit.py. Запуск: python -I -B -X utf8 test_cube_fit.py (из папки src/)."""
import os
import struct
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_fit as cf

TMP = tempfile.mkdtemp(prefix='cubefit-test-')
FAILS = []


def check(name, cond, info=''):
    print('%-42s %s %s' % (name, 'OK' if cond else 'FAIL', info))
    if not cond:
        FAILS.append(name)


def write_cube3(path, size, fn, title='T'):
    lines = ['TITLE "%s"' % title, 'LUT_3D_SIZE %d' % size, 'DOMAIN_MIN 0.0 0.0 0.0', 'DOMAIN_MAX 1.0 1.0 1.0', '']
    n = size - 1
    for b in range(size):
        for g in range(size):
            for r in range(size):
                lines.append('%.6f %.6f %.6f' % fn(r / n, g / n, b / n))
    with open(path, 'w', encoding='ascii', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')


LUMA = np.array([0.2126, 0.7152, 0.0722])


def clamp01(v):
    return min(1.0, max(0.0, v))


# ---------------------------------------------------------------- 1. тождественный LUT -> нулевая ошибка
def test_identity():
    path = os.path.join(TMP, 'ident.cube')
    write_cube3(path, 17, lambda r, g, b: (r, g, b))
    res = cf.process(path, TMP, 'IDENT', stock_path=None, do_png=False)
    st = res['stats']['overall']
    check('identity: dE00 max < 1e-7 (нулевая с точностью float)', st['max'] < 1e-7, 'max=%g' % st['max'])
    check('identity: matrix = I', np.array_equal(np.array(res['matrix_rgb_1024']), np.eye(3, dtype=np.int64) * 1024))
    check('identity: colour flag off', res['colour_flag'] is False)


# ---------------------------------------------------------------- 2. чистая насыщенность -> матрицей точно
def test_saturation():
    s = 0.7
    Msat = np.diag([s, s, s]) + (1 - s) * np.ones((3, 3)) * LUMA[None, :]   # y + s(c-y)
    path = os.path.join(TMP, 'sat.cube')
    def fn(r, g, b):
        v = Msat @ np.array([r, g, b])
        return tuple(float(t) for t in v)
    write_cube3(path, 17, fn)
    res = cf.process(path, TMP, 'SAT', stock_path=None, do_png=False)
    st = res['stats']['overall']
    Mfit = np.array(res['matrix_rgb_float'])
    check('saturation: dE00 max < 0.05', st['max'] < 0.05, 'max=%g med=%g' % (st['max'], st['median']))
    check('saturation: matrix recovered, |dM| < 1e-6', np.abs(Mfit - Msat).max() < 1e-6,
          'dM=%g' % np.abs(Mfit - Msat).max())


# ---------------------------------------------------------------- 3. LUT только по серой оси -> кривой точно
def test_grey_only():
    path = os.path.join(TMP, 'grey.cube')
    def fn(r, g, b):
        # тон по каждому каналу свой (S-кривая + лёгкий сдвиг чёрного) — это чистые кривые
        def f(v, p, k):
            v = clamp01(0.02 + 0.94 * v)
            return clamp01(0.5 * (2 * v) ** 1.15 if v < 0.5 else 1 - 0.5 * (2 * (1 - v)) ** 1.15) + p
        return (clamp01(f(r, 0.01, 0)), clamp01(f(g, 0.0, 0)), clamp01(f(b, -0.01, 0)))
    write_cube3(path, 17, fn)
    res = cf.process(path, TMP, 'GREY', stock_path=None, do_png=False)
    st = res['stats']['overall']
    check('grey-only: dE00 max < 0.02', st['max'] < 0.02, 'max=%g' % st['max'])
    check('grey-only: matrix = I', np.array_equal(np.array(res['matrix_rgb_1024']), np.eye(3, dtype=np.int64) * 1024))
    check('grey-only: colour flag off', res['colour_flag'] is False)


# ---------------------------------------------------------------- 4. NOIR (монохром): матрица его должна спасти
def test_noir_mono():
    path = os.path.join(TMP, 'mono.cube')
    def fn(r, g, b):
        y = clamp01(0.2126 * r + 0.7152 * g + 0.0722 * b)
        y = clamp01(0.5 * (2 * y) ** 1.3 if y < 0.5 else 1 - 0.5 * (2 * (1 - y)) ** 1.3)
        return (y, y, y)
    write_cube3(path, 17, fn)
    res = cf.process(path, TMP, 'MONO', stock_path=None, do_png=False)
    st = res['stats']['overall']
    Mfit = np.array(res['matrix_rgb_float'])
    check('mono: dE00 max < 6 (тон до матрицы: T(luma) != luma(T), остаток ожидаем)', st['max'] < 6.0,
          'max=%g med=%g' % (st['max'], st['median']))
    check('mono: все строки M одинаковы (выход зависит только от люмы)',
          np.abs(Mfit - Mfit[0]).max() < 1e-6, 'd=%g' % np.abs(Mfit - Mfit[0]).max())
    check('mono: флаг цвета включён', res['colour_flag'] is True)


# ---------------------------------------------------------------- 5. круговой пуск NKC2: упаковка/чтение
def test_nkc_roundtrip():
    rng = np.random.default_rng(7)
    tabs = [rng.integers(0, 29272, size=205).astype(np.int64) for _ in range(3)]
    m = rng.integers(-2047, 2048, size=9).astype(np.int64)
    data = cf.pack_nkc2('TE38~1', tabs, m, colour=True)
    check('nkc: размер 1272', len(data) == cf.NKC2_BYTES, str(len(data)))
    check('nkc: магия NKC2', data[:4] == b'NKC2')
    back = cf.unpack_nkc2(data)
    check('nkc: парсер узнал файл', back is not None and back['kind'] == 2)
    ok_t = all(back['tables'][ch] == tabs[ch].tolist() for ch in range(3))
    ok_m = back['m'] == m.tolist()
    ok_c = back['colour'] is True
    check('nkc: таблицы совпали', ok_t)
    check('nkc: матрица совпала', ok_m)
    check('nkc: флаг цвета совпал', ok_c)
    check('nkc: усечённый файл отвергнут', cf.unpack_nkc2(data[:-4]) is None)
    data1 = cf.pack_nkc2('X', tabs, [1024, 0, 0, 0, 1024, 0, 0, 0, 1024], colour=False)
    check('nkc: NKC1-режим флага = кривые без цвета', cf.unpack_nkc2(data1)['colour'] is False)


# ---------------------------------------------------------------- 6. камерные таблицы из кривых модели
def test_camera_tables():
    stock, top = cf.load_stock_curve(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'input', 'LUTLAB.BIN'))
    P = 9
    f = np.tile(np.linspace(0.0, 1.0, P), (3, 1))          # тождественные кривые
    f[0] = np.linspace(0.05, 0.97, P)                       # R чуть другой
    tabs = cf.camera_tables(f, stock, top)
    ok = True
    for ch in range(3):
        vals = np.clip(np.interp(stock / top, np.linspace(0, 1, P), f[ch]), 0, 1)
        expect = np.round(vals * top).astype(np.int64)
        ok &= np.array_equal(tabs[ch], expect)
    check('camera tables: совпадают с f(stock(x))*top', ok)
    check('camera tables: диапазон 0..TOP, длина 205',
          all(t.shape == (205,) and t.min() >= 0 and t.max() <= top for t in tabs),
          'max=%d top=%d' % (max(t.max() for t in tabs), top))


# ---------------------------------------------------------------- 7. парсер .cube: порядок 3D (r быстрее всех) и DOMAIN
def test_parser():
    path = os.path.join(TMP, 'ord.cube')
    lines = ['TITLE "ord"', 'LUT_3D_SIZE 3', 'DOMAIN_MIN 0.0 0.0 0.0', 'DOMAIN_MAX 1.0 1.0 1.0']
    for b in range(3):
        for g in range(3):
            for r in range(3):
                lines.append('%.3f %.3f %.3f' % (r / 2, g / 2, b / 2))
    with open(path, 'w', encoding='ascii', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    p = cf.parse_cube(path)
    i = 0
    ok = True
    for b in range(3):
        for g in range(3):
            for r in range(3):
                ok &= np.allclose(p['coords'][i], [r / 2, g / 2, b / 2]) and np.allclose(p['values'][i], [r / 2, g / 2, b / 2])
                i += 1
    check('parser: порядок r-быстрее, значения на местах', ok)
    p1_path = os.path.join(TMP, 'ord1.cube')
    with open(p1_path, 'w', encoding='ascii', newline='\n') as fh:
        fh.write('LUT_1D_SIZE 4\n0 0 0\n0.3 0.3 0.3\n0.7 0.7 0.7\n1 1 1\n')
    p1 = cf.parse_cube(p1_path)
    check('parser: 1D читается, 4 точки', p1['kind'] == '1D' and p1['size'] == 4 and len(p1['values']) == 4)


# ---------------------------------------------------------------- 8. colour_yc: C = K M K^-1 в YCbCr
def test_colour_yc():
    # BACK в lut_core.h — целочисленное приближение K^-1*2^14, сходимость ~3e-5
    err_kb = np.abs(cf.K709 @ cf.K709_BACK - np.eye(3)).max()
    check('colour_yc: K@BACK ~ I (целые коэффициенты, < 1e-4)', err_kb < 1e-4, 'err=%g' % err_kb)
    s = 0.7
    Msat = np.diag([s, s, s]) + (1 - s) * np.ones((3, 3)) * LUMA[None, :]
    C = cf.K709 @ Msat @ cf.K709_BACK
    check('colour_yc: первый столбец = (1,0,0)', np.abs(C[:, 0] - np.array([1, 0, 0])).max() < 1e-9)
    rng = np.random.default_rng(3)
    rgb = rng.uniform(0, 1, size=(64, 3))
    ycc_direct = rgb @ Msat.T @ cf.K709.T          # строчная конвенция: (K M rgb) по строкам
    ycc_via_c = (rgb @ cf.K709.T) @ C.T            # YCbCr -> C -> ?
    check('colour_yc: применение C в YCbCr = матрица в RGB (точность BACK)', np.abs(ycc_direct - ycc_via_c).max() < 1e-4,
          'err=%g' % np.abs(ycc_direct - ycc_via_c).max())
    c6 = cf.colour_yc(Msat)
    check('colour_yc: c[6] = 6 коэффициентов правой части', np.abs(c6 - C[np.array([0, 0, 1, 1, 2, 2]), np.array([1, 2, 1, 2, 1, 2])]).max() < 1e-9)


# ---------------------------------------------------------------- 9. CIEDE2000 против опорных пар Sharma 2005
SHARMA_PAIRS = """50.0,2.6772,-79.7751,50.0,0.0,-82.7485,2.0425
50.0,3.1571,-77.2803,50.0,0.0,-82.7485,2.8615
50.0,2.8361,-74.02,50.0,0.0,-82.7485,3.4412
50.0,-1.3802,-84.2814,50.0,0.0,-82.7485,1.0
50.0,-1.1848,-84.8006,50.0,0.0,-82.7485,1.0
50.0,-0.9009,-85.5211,50.0,0.0,-82.7485,1.0
50.0,0.0,0.0,50.0,-1.0,2.0,2.3669
50.0,-1.0,2.0,50.0,0.0,0.0,2.3669
50.0,2.49,-0.001,50.0,-2.49,0.0009,7.1792
50.0,2.49,-0.001,50.0,-2.49,0.001,7.1792
50.0,2.49,-0.001,50.0,-2.49,0.0011,7.2195
50.0,2.49,-0.001,50.0,-2.49,0.0012,7.2195
50.0,-0.001,2.49,50.0,0.0009,-2.49,4.8045
50.0,-0.001,2.49,50.0,0.001,-2.49,4.8045
50.0,-0.001,2.49,50.0,0.0011,-2.49,4.7461
50.0,2.5,0.0,50.0,0.0,-2.5,4.3065
50.0,2.5,0.0,73.0,25.0,-18.0,27.1492
50.0,2.5,0.0,61.0,-5.0,29.0,22.8977
50.0,2.5,0.0,56.0,-27.0,-3.0,31.903
50.0,2.5,0.0,58.0,24.0,15.0,19.4535
50.0,2.5,0.0,50.0,3.1736,0.5854,1.0
50.0,2.5,0.0,50.0,3.2972,0.0,1.0
50.0,2.5,0.0,50.0,1.8634,0.5757,1.0
50.0,2.5,0.0,50.0,3.2592,0.335,1.0
60.2574,-34.0099,36.2677,60.4626,-34.1751,39.4387,1.2644
63.0109,-31.0961,-5.8663,62.8187,-29.7946,-4.0864,1.263
61.2901,3.7196,-5.3901,61.4292,2.248,-4.962,1.8731
35.0831,-44.1164,3.7933,35.0232,-40.0716,1.5901,1.8645
22.7233,20.0904,-46.694,23.0331,14.973,-42.5619,2.0373
36.4612,47.858,18.3852,36.2715,50.5065,21.2231,1.4146
90.8027,-2.0831,1.441,91.1528,-1.6435,0.0447,1.4441
90.9257,-0.5406,-0.9208,88.6381,-0.8985,-0.7239,1.5381
6.7747,-0.2908,-2.4247,5.8714,-0.0985,-2.2286,0.6377
2.0776,0.0795,-1.135,0.9033,-0.0636,-0.5514,0.9082"""


def test_ciede2000():
    rows = [r.split(',') for r in SHARMA_PAIRS.strip().split('\n')]
    l1 = np.array([[float(v) for v in row[:3]] for row in rows])
    l2 = np.array([[float(v) for v in row[3:6]] for row in rows])
    want = np.array([float(row[6]) for row in rows])
    got = cf.ciede2000(l1, l2)
    err = np.abs(got - want).max()
    check('ciede2000: 34 опорные пары Sharma 2005 (Rochester)', err < 5e-5, 'max err=%g' % err)


# ---------------------------------------------------------------- 10. sRGB -> Lab: опоры
def test_lab_basics():
    lab = cf.srgb_to_lab(np.array([[[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]]))   # (1,2,3)
    check('lab: L(0)=0', abs(lab[0, 0, 0]) < 1e-9)
    check('lab: L(белый)=100 (коэффициенты матрицы округлены, < 1e-4)', abs(lab[0, 1, 0] - 100.0) < 1e-4, 'L=%g' % lab[0, 1, 0])
    grey = cf.srgb_to_lab(np.full((1, 1, 3), 18.0 / 255.0))
    check('lab: a=b=0 для серого', abs(grey[0, 0, 1]) + abs(grey[0, 0, 2]) < 0.02)
    ramp = np.stack([np.linspace(0, 1, 64)] * 3, axis=1)
    check('lab: монотонность L по серой шкале', bool(np.all(np.diff(cf.srgb_to_lab(ramp)[:, 0]) > 0)))


def main():
    test_identity()
    test_saturation()
    test_grey_only()
    test_noir_mono()
    test_nkc_roundtrip()
    test_camera_tables()
    test_parser()
    test_colour_yc()
    test_ciede2000()
    test_lab_basics()
    print()
    if FAILS:
        print('ПРОВАЛЕНО: %d -> %s' % (len(FAILS), ', '.join(FAILS)))
        sys.exit(1)
    print('ВСЕ ТЕСТЫ ПРОЙДЕНЫ')


if __name__ == '__main__':
    main()
