# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""cube_fit.py — 3D/1D .cube -> кривые + матрица NKC2 для LUTLAB (Nikon Z50), серия исследований 2026-12-03/04, под-исследование B5.

Модель богаче нынешнего cube_convert (lut_core.h): не только серая ось в кривые, а

    LUT(r, g, b) ~= M @ (f_R(r), f_G(g), f_B(b)),   суммы строк M = 1,

где f_ch — входные кривые по каналам (в камеру идут как f_ch(stock(x))), M — матрица 3x3 в RGB,
в железо она пишется как C = K M K^-1 (BT.709) поверх штатной матрицы прошивки (colour_apply,
lutlab2.c 217-253, формат NKC2 из nkc_pack2, lut_core.h). Подбор итеративный: чередуем точное
наименьшие-квадраты решение для M (с ограничением сумм строк, ККН 4x4) и совместный ЛНМ сразу для
всех трёх кривых (нормальные уравнения, numpy.linalg.lstsq; scipy не нужен).

Метрика — CIEDE2000 (написан здесь на numpy по Sharma 2005) по всей решётке LUT: медиана, p95,
максимум; отдельно нейтральная ось, кожа, небо, зелень, насыщенные цвета. PNG: градиент и
ColorChecker 24.

Запуск:
    python -I -B -X utf8 cube_fit.py INPUT.cube --out OUTDIR [--name NAME] [--iters 8]
        [--points 33] [--stock LUTLAB.BIN] [--no-png]

Выход: OUTDIR/NAME.NKC (NKC2, 1272 байта), OUTDIR/NAME-report.json, OUTDIR/NAME-*.png.
"""
import argparse
import json
import os
import struct

import numpy as np

# --------------------------------------------------------------- константы тракта (lut_core.h / make_luts.py)
LUT_KNOTS = 205                     # узлов тоно-таблицы
TOP_DEFAULT = 29271                 # максимум штатной кривой = код 255 файла (док, раздел 12)
NKC_BYTES = 16 + 3 * 206 * 2        # 1252
NKC2_BYTES = NKC_BYTES + 20         # 1272
K709 = np.array([[3483, 11718, 1183], [-1877, -6315, 8192], [8192, -7441, -751]], dtype=np.float64) / 16384.0
K709_BACK = np.array([[16384, 0, 25802], [16384, -3069, -7670], [16384, 30402, 0]], dtype=np.float64) / 16384.0


def firmware_grid():
    """Сетка входа прошивки (make_luts.py grid()): линейный сигнал 0..32767, мелкий шаг в тенях."""
    out, x = [0], 0
    for step, count in ((1, 8), (2, 4), (4, 4), (8, 12), (16, 8), (32, 24), (64, 16), (128, 16), (256, 112)):
        for _ in range(count):
            x += step
            out.append(x)
    out[-1] = 32767
    assert len(out) == LUT_KNOTS
    return np.array(out, dtype=np.int64)


GRID = firmware_grid()


def load_stock_curve(path):
    """Штатная кривая из захвата LUTLAB.BIN (205 u16 по смещению 0x140). -> (таблица 0..TOP, TOP)."""
    with open(path, 'rb') as fh:
        data = fh.read()
    tbl = np.array(struct.unpack('<205H', data[0x140:0x140 + 410]), dtype=np.float64)
    top = float(tbl[-1])
    if not (20000 < top <= 32767):
        raise ValueError('подозрительный TOP=%d в %s' % (top, path))
    return tbl, top


# --------------------------------------------------------------- парсер .cube
def parse_cube(path):
    """-> dict(kind='1D'|'3D', size, domain, coords (N,3) вход 0..1, values (N,3) выход 0..1).
    Порядок 3D: r бежит быстрее всех (b внешняя), по спецификации .cube."""
    kind, size = None, 0
    lo, hi = np.zeros(3), np.ones(3)
    rows = []
    with open(path, 'r', encoding='utf-8', errors='replace') as fh:
        for line in fh:
            w = line.split()
            if not w or w[0].startswith('#'):
                continue
            if w[0] == 'LUT_3D_SIZE':
                kind, size = '3D', int(w[1])
            elif w[0] == 'LUT_1D_SIZE':
                kind, size = '1D', int(w[1])
            elif w[0] == 'DOMAIN_MIN' and len(w) >= 4:
                lo = np.array([float(v) for v in w[1:4]])
            elif w[0] == 'DOMAIN_MAX' and len(w) >= 4:
                hi = np.array([float(v) for v in w[1:4]])
            elif w[0] in ('LUT_3D_INPUT_RANGE', 'LUT_1D_INPUT_RANGE') and len(w) >= 3:
                lo = np.full(3, float(w[1])); hi = np.full(3, float(w[2]))
            elif w[0][0] in '+-.0123456789':
                rows.append([float(v) for v in w[:3]])
    if kind is None:
        raise ValueError('нет LUT_xD_SIZE: это не .cube файл')
    if kind == '3D' and not (2 <= size <= 65):
        raise ValueError('3D размер %d вне 2..65' % size)
    rows = np.asarray(rows, dtype=np.float64)
    want = size ** 3 if kind == '3D' else size
    if len(rows) != want:
        raise ValueError('строк данных %d, ожидается %d (kind=%s size=%d)' % (len(rows), want, kind, size))
    rows = np.clip(rows, 0.0, 1.0)
    rng = hi - lo
    rng = np.where(rng > 0, rng, 1.0)
    if kind == '3D':
        gg = np.linspace(0.0, 1.0, size)
        b, g, r = np.meshgrid(gg, gg, gg, indexing='ij')     # r быстрее всех
        coords = np.stack([r.ravel(), g.ravel(), b.ravel()], axis=1)
    else:
        coords = np.repeat(np.linspace(0.0, 1.0, size)[:, None], 3, axis=1)
    coords = np.clip((coords - lo) / rng, 0.0, 1.0)
    return {'kind': kind, 'size': size, 'domain': (lo.tolist(), hi.tolist()),
            'coords': coords, 'values': rows, 'path': path}


def cube_3d_lut(parsed):
    """3D LUT -> (S,S,S,3) для трилинейной выборки: axis0 = b, axis1 = g, axis2 = r."""
    assert parsed['kind'] == '3D'
    return parsed['values'].reshape(parsed['size'], parsed['size'], parsed['size'], 3)


def apply_cube_3d(lut3, rgb):
    """Трилинейная выборка 3D LUT: rgb (...,3) в 0..1 -> (...,3) в 0..1."""
    s = lut3.shape[0]
    x = np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0) * (s - 1)
    i0 = np.floor(x).astype(np.int64)
    i1 = np.minimum(i0 + 1, s - 1)
    w = x - i0
    out = np.zeros(x.shape[:-1] + (3,), dtype=np.float64)
    for db in (0, 1):
        wb = w[..., 2] if db else 1.0 - w[..., 2]
        for dg in (0, 1):
            wg = w[..., 1] if dg else 1.0 - w[..., 1]
            for dr in (0, 1):
                wr = w[..., 0] if dr else 1.0 - w[..., 0]
                out += lut3[i1[..., 2] if db else i0[..., 2],
                            i1[..., 1] if dg else i0[..., 1],
                            i1[..., 0] if dr else i0[..., 0]] * (wb * wg * wr)[..., None]
    return out


def apply_cube(parsed, rgb):
    """Применить LUT (1D или 3D) к rgb (...,3)."""
    if parsed['kind'] == '3D':
        return apply_cube_3d(cube_3d_lut(parsed), rgb)
    vals = parsed['values']
    xs = np.linspace(0.0, 1.0, parsed['size'])
    rgb = np.asarray(rgb, dtype=np.float64)
    out = np.empty_like(rgb)
    for ch in range(3):
        out[..., ch] = np.interp(rgb[..., ch], xs, vals[:, ch])
    return out


# --------------------------------------------------------------- цвет: sRGB -> Lab, CIEDE2000
SRGB_TO_XYZ = np.array([
    [0.4124564, 0.3575761, 0.1804375],
    [0.2126729, 0.7151522, 0.0721750],
    [0.0193339, 0.1191920, 0.9503041]])
WHITE_D65 = np.array([0.95047, 1.00000, 1.08883])
EPS_C = 216.0 / 24389.0
KAPPA = 24389.0 / 27.0


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((np.abs(c) + 0.055) / 1.055) ** 2.4 * np.sign(c))


def linear_to_srgb(c):
    """Линейный свет 0..1 -> коды sRGB 0..1 (с клипом)."""
    c = np.clip(np.asarray(c, dtype=np.float64), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def srgb_to_lab(rgb):
    """rgb (...,3) коды 0..1 -> Lab D65 (вход клипится в 0..1)."""
    lin = srgb_to_linear(np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0))
    xyz = lin @ SRGB_TO_XYZ.T
    t = xyz / WHITE_D65
    f = np.where(t > EPS_C, np.cbrt(t), (KAPPA * t + 16.0) / 116.0)
    L = 116.0 * f[..., 1] - 16.0
    a = 500.0 * (f[..., 0] - f[..., 1])
    b = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)


def ciede2000(lab1, lab2):
    """CIEDE2000, векторизованный (Sharma 2005). lab* (...,3)."""
    L1, a1, b1 = np.moveaxis(np.asarray(lab1, dtype=np.float64), -1, 0)
    L2, a2, b2 = np.moveaxis(np.asarray(lab2, dtype=np.float64), -1, 0)
    C1 = np.hypot(a1, b1)
    C2 = np.hypot(a2, b2)
    Cb = (C1 + C2) / 2.0
    G = 0.5 * (1.0 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25.0 ** 7)))
    a1p, a2p = (1.0 + G) * a1, (1.0 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.where(C1p == 0, 0.0, np.mod(np.degrees(np.arctan2(b1, a1p)), 360.0))
    h2p = np.where(C2p == 0, 0.0, np.mod(np.degrees(np.arctan2(b2, a2p)), 360.0))
    dLp = L2 - L1
    dCp = C2p - C1p
    hdiff = h2p - h1p
    hsum = h1p + h2p
    dhp = np.where(np.abs(hdiff) <= 180.0, hdiff,
                   np.where(hsum < 360.0, hdiff + 360.0, hdiff - 360.0))
    dhp = np.where((C1p * C2p) == 0.0, 0.0, dhp)
    dHp = 2.0 * np.sqrt(C1p * C2p) * np.sin(np.radians(dhp) / 2.0)
    Lbp = (L1 + L2) / 2.0
    Cbp = (C1p + C2p) / 2.0
    hbp = np.where(np.abs(hdiff) <= 180.0, hsum / 2.0,
                   np.where(hsum < 360.0, (hsum + 360.0) / 2.0, (hsum - 360.0) / 2.0))
    hbp = np.where((C1p * C2p) == 0.0, hsum, hbp)   # Sharma: если C1'C2' == 0, h̄' = сумма
    T = (1.0 - 0.17 * np.cos(np.radians(hbp - 30.0)) + 0.24 * np.cos(np.radians(2 * hbp))
         + 0.32 * np.cos(np.radians(3 * hbp + 6.0)) - 0.20 * np.cos(np.radians(4 * hbp - 63.0)))
    dtheta = 30.0 * np.exp(-((hbp - 275.0) / 25.0) ** 2)
    RC = 2.0 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25.0 ** 7))
    SL = 1.0 + 0.015 * (Lbp - 50.0) ** 2 / np.sqrt(20.0 + (Lbp - 50.0) ** 2)
    SC = 1.0 + 0.045 * Cbp
    SH = 1.0 + 0.015 * Cbp * T
    RT = -np.sin(np.radians(2 * dtheta)) * RC
    tL, tC, tH = dLp / SL, dCp / SC, dHp / SH
    return np.sqrt(tL * tL + tC * tC + tH * tH + RT * tC * tH)


def hue_sat_val(rgb):
    """RGB 0..1 -> (h градусы 0..360, s, v)."""
    rgb = np.asarray(rgb, dtype=np.float64)
    mx = rgb.max(axis=-1)
    mn = rgb.min(axis=-1)
    df = mx - mn
    v = mx
    s = np.where(mx > 0, df / np.maximum(mx, 1e-12), 0.0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.zeros_like(mx)
    m = df > 1e-12
    idx = m & (mx == r)
    h[idx] = (60 * ((g - b) / np.where(m, df, 1)))[idx] % 360
    idx = m & (mx == g) & (mx != r)
    h[idx] = (60 * ((b - r) / np.where(m, df, 1)) + 120)[idx]
    idx = m & (mx == b) & (mx != r) & (mx != g)
    h[idx] = (60 * ((r - g) / np.where(m, df, 1)) + 240)[idx]
    return h, s, v


# --------------------------------------------------------------- модель
def eval_curves(f, x):
    """f (3,P) в узлах 0..1; x (...,3) -> (...,3), линейная интерполяция поканально."""
    P = f.shape[1]
    t = np.clip(x, 0.0, 1.0) * (P - 1)
    i0 = np.floor(t).astype(np.int64)
    i1 = np.minimum(i0 + 1, P - 1)
    w = t - i0
    out = np.empty_like(w)
    for ch in range(3):
        out[..., ch] = f[ch][i0[..., ch]] * (1.0 - w[..., ch]) + f[ch][i1[..., ch]] * w[..., ch]
    return out


def predict(M, f, coords):
    """M (3,3), f (3,P), coords (N,3) -> (N,3)."""
    return eval_curves(f, coords) @ M.T


def fit_matrix(coords, target, f, ridge=1e-9):
    """Точное НК для M при фиксированных кривых, суммы строк = 1 (ККН, 4x4 на строку выхода)."""
    F = eval_curves(f, coords)
    G = F.T @ F + ridge * np.eye(3)
    b_all = F.T @ target
    kkt = np.zeros((4, 4))
    kkt[:3, :3] = G
    kkt[:3, 3] = 1.0
    kkt[3, :3] = 1.0
    M = np.zeros((3, 3))
    for o in range(3):
        sol = np.linalg.solve(kkt, np.concatenate([b_all[:, o], [1.0]]))
        M[o] = sol[:3]
    return M


def fit_curves(coords, target, f, M, anchors, lam=3e-3, w_anchor=1e3):
    """Совместный ЛНМ для всех трёх кривых (3P неизвестных) при фиксированной M.
    Строки системы: i*3+o. Столбцы: ch*P+p. Плюс пришитые концы серой оси (вес w_anchor)
    и слабая регуляризация к тождественной кривой (lam)."""
    P = f.shape[1]
    N = len(coords)
    t = np.clip(coords, 0.0, 1.0) * (P - 1)
    i0 = np.floor(t).astype(np.int64)
    i1 = np.minimum(i0 + 1, P - 1)
    w1 = t - i0
    W = np.zeros((N, 3, P))                       # веса интерполяции
    rows_i = np.arange(N)
    for ch in range(3):
        np.add.at(W[:, ch], (rows_i, i0[:, ch]), 1.0 - w1[:, ch])
        np.add.at(W[:, ch], (rows_i, i1[:, ch]), w1[:, ch])
    A = np.einsum('oc,ncp->nocp', M, W).reshape(3 * N, 3 * P)
    tgt = target.reshape(-1)                          # порядок строк i*3+o
    # пришиваем концы серой оси
    n_extra = 3 * 2 + 3 * P
    A2 = np.zeros((n_extra, 3 * P))
    b2 = np.zeros(n_extra)
    r = 0
    for e, (x, wgt) in enumerate(((0.0, w_anchor), (1.0, w_anchor))):
        for ch in range(3):
            A2[r, ch * P + (0 if e == 0 else P - 1)] = wgt
            b2[r] = wgt * anchors[ch, e]
            r += 1
    ident = np.tile(np.linspace(0.0, 1.0, P), 3)
    for p in range(3 * P):
        A2[r, p] = lam
        b2[r] = lam * ident[p]
        r += 1
    sol, *_ = np.linalg.lstsq(np.vstack([A, A2]), np.concatenate([tgt, b2]), rcond=None)
    return sol.reshape(3, P)


def grey_axis(parsed):
    """Значения серой оси (3,2): вход 0 и 1 -> LUT(0,0,0), LUT(1,1,1)."""
    if parsed['kind'] == '3D':
        lut3 = cube_3d_lut(parsed)
        return np.stack([lut3[0, 0, 0], lut3[-1, -1, -1]], axis=1)   # (3,2)
    return np.stack([parsed['values'][0], parsed['values'][-1]], axis=1)


def init_curves(parsed, P):
    """Начало: серая ось LUT, растянутая на P узлов (для 3D), для 1D — сами столбцы."""
    S = parsed['size']
    xs = np.linspace(0.0, 1.0, P)
    if parsed['kind'] == '3D':
        grey = apply_cube(parsed, np.stack([xs, xs, xs], axis=1))     # (P,3)
        return grey.T.copy()
    vals = parsed['values']                                           # (S,3)
    old = np.linspace(0.0, 1.0, S)
    return np.stack([np.interp(xs, old, vals[:, ch]) for ch in range(3)])


def fit_model(parsed, P=33, iters=8, train_cap=12000, seed=1):
    """Итеративный подбор (M, f). -> (M (3,3), f (3,P), история ошибок)."""
    coords, values = parsed['coords'], parsed['values']
    N = len(coords)
    rng = np.random.default_rng(seed)
    idx = np.arange(N) if N <= train_cap else np.sort(rng.choice(N, train_cap, replace=False))
    X, Y = coords[idx], values[idx]
    anchors = grey_axis(parsed)
    f = init_curves(parsed, P)
    M = np.eye(3)
    history = []
    for it in range(iters):
        M = fit_matrix(X, Y, f)
        f = fit_curves(X, Y, f, M, anchors)
        err = ciede2000(srgb_to_lab(np.clip(predict(M, f, X), 0, 1)), srgb_to_lab(Y))
        history.append(float(np.median(err)))
        if len(history) > 1 and history[-2] - history[-1] < 1e-5:
            break
    return M, f, history


# --------------------------------------------------------------- NKC2 (порт nkc_pack2 / nkc_valid / nkc_unpack из lut_core.h)
def pack_nkc2(name, tables, m_int16, colour):
    """tables — 3 списков по 205 int 0..32767 (последний элемент 0 добавляется сам);
    m_int16 — 9 int; format NKC2 = 1272 байт."""
    out = bytearray(NKC2_BYTES)
    out[0:4] = b'NKC2'
    nm = name.encode('ascii', 'replace')[:11]
    out[4:4 + len(nm)] = nm
    p = 16
    for ch in range(3):
        for i in range(LUT_KNOTS):
            v = int(tables[ch][i]) & 0xFFFF
            out[p] = v & 0xFF
            out[p + 1] = (v >> 8) & 0xFF
            p += 2
        p += 2                                            # нулевой 206-й u16
    p = NKC_BYTES
    m_flat = np.asarray(m_int16, dtype=np.int64).ravel()
    for i in range(9):
        v = int(m_flat[i]) & 0xFFFF
        out[p + i * 2] = v & 0xFF
        out[p + i * 2 + 1] = (v >> 8) & 0xFF
    out[NKC_BYTES + 18] = 1 if colour else 0
    out[NKC_BYTES + 19] = 0
    return bytes(out)


def unpack_nkc2(data):
    """Порт nkc_valid + nkc_unpack + nkc_colour (lut_core.h 294-314). -> (kind, name, tables, m, colour) | None."""
    if len(data) == NKC_BYTES and data[:4] == b'NKC1':
        kind = 1
    elif len(data) == NKC2_BYTES and data[:4] == b'NKC2':
        kind = 2
    else:
        return None
    name = data[4:16].rstrip(b'\0').decode('ascii', 'replace')
    tables = []
    for ch in range(3):
        p = 16 + ch * 206 * 2
        tables.append([int.from_bytes(data[p + i * 2:p + i * 2 + 2], 'little') for i in range(LUT_KNOTS)])
    m = []
    if kind == 2:
        p = NKC_BYTES
        for i in range(9):
            v = int.from_bytes(data[p + i * 2:p + i * 2 + 2], 'little')
            m.append(v - 0x10000 if v & 0x8000 else v)
    colour = bool(data[NKC_BYTES + 18]) if kind == 2 else False
    return {'kind': kind, 'name': name, 'tables': tables, 'm': m, 'colour': colour}


def matrix_to_int16(M):
    """M RGB (3,3), 1024 = 1.0, как в cube_colour/nkc_pack2."""
    m = np.round(np.asarray(M) * 1024.0).astype(np.int64)
    return np.clip(m, -32768, 32767)


def matrix_is_identity(m_int16, tol=12):
    """Критерий cube_colour: отклонение от единичной больше +-12/1024 = матрица меняет цвет."""
    ident = np.zeros((3, 3), dtype=np.int64)
    np.fill_diagonal(ident, 1024)
    return bool(np.any(np.abs(np.asarray(m_int16) - ident) > tol))


def colour_yc(M):
    """Порт colour_yc (lut_core.h 273-290), float: M RGB -> c[6] в Y,Cb,Cr (1024 = 1.0)."""
    t = M @ K709_BACK
    full = K709 @ t
    return np.array([full[0, 1], full[0, 2], full[1, 1], full[1, 2], full[2, 1], full[2, 2]])


def camera_tables(f, stock, top):
    """Кривые модели (0..1) на линейном входе: table[ch][i] = round(f_ch(stock(x_i)/top) * top)."""
    xs = np.linspace(0.0, 1.0, f.shape[1])
    tabs = []
    for ch in range(3):
        vals = np.clip(np.interp(stock / top, xs, f[ch]), 0.0, 1.0)
        tabs.append(np.round(vals * top).astype(np.int64))
    return tabs


# --------------------------------------------------------------- метрики по областям
SKIN_ANCHORS = np.array([
    [0.937, 0.792, 0.725], [0.898, 0.737, 0.671], [0.863, 0.678, 0.608], [0.780, 0.576, 0.482],
    [0.573, 0.443, 0.373], [0.474, 0.333, 0.290], [0.396, 0.271, 0.235], [0.815, 0.666, 0.580]])
SKY_ANCHORS = np.array([
    [0.620, 0.770, 0.940], [0.720, 0.820, 0.950], [0.500, 0.680, 0.890],
    [0.400, 0.600, 0.860], [0.800, 0.870, 0.960], [0.310, 0.520, 0.800]])
GREEN_ANCHORS = np.array([
    [0.290, 0.420, 0.150], [0.360, 0.490, 0.200], [0.450, 0.560, 0.270],
    [0.550, 0.620, 0.330], [0.200, 0.320, 0.120], [0.260, 0.390, 0.140]])
ANCHOR_RADIUS = 0.085


def subset_masks(coords):
    """Маски областей: нейтральная ось, кожа, небо, зелень, насыщенные."""
    h, s, v = hue_sat_val(coords)
    neutral = (np.abs(coords[:, 0] - coords[:, 1]) <= 0.02) & (np.abs(coords[:, 1] - coords[:, 2]) <= 0.02) \
        & (np.abs(coords[:, 0] - coords[:, 2]) <= 0.02)
    def near(anchors):
        d = np.linalg.norm(coords[:, None, :] - anchors[None, :, :], axis=2)
        return (d <= ANCHOR_RADIUS).any(axis=1)
    return {
        'neutral': neutral,
        'skin': near(SKIN_ANCHORS),
        'sky': near(SKY_ANCHORS),
        'greenery': near(GREEN_ANCHORS),
        'saturated': (s >= 0.6) & (v >= 0.15),
    }


def err_stats(dE):
    if len(dE) == 0:
        return None
    return {'n': int(len(dE)), 'median': float(np.median(dE)), 'p95': float(np.percentile(dE, 95)),
            'max': float(dE.max()), 'mean': float(dE.mean())}


def evaluate(parsed, M, f):
    """Полная оценка по решётке: общий + по областям + 5 худших точек."""
    pred = np.clip(predict(M, f, parsed['coords']), 0.0, 1.0)
    dE = ciede2000(srgb_to_lab(pred), srgb_to_lab(parsed['values']))
    out = {'overall': err_stats(dE)}
    for name, mask in subset_masks(parsed['coords']).items():
        out[name] = err_stats(dE[mask])
    worst = np.argsort(dE)[-5:][::-1]
    out['worst_points'] = [
        {'rgb': [round(float(v), 4) for v in parsed['coords'][i]],
         'lut': [round(float(v), 4) for v in parsed['values'][i]],
         'fit': [round(float(v), 4) for v in pred[i]],
         'dE00': round(float(dE[i]), 2)} for i in worst]
    return out, dE


# --------------------------------------------------------------- PNG сравнения
COLORCHECKER_SRGB = np.array([
    [94, 60, 42], [225, 173, 150], [100, 151, 187], [66, 84, 29], [77, 77, 79], [91, 143, 122],
    [222, 91, 39], [80, 61, 78], [194, 85, 59], [95, 59, 38], [163, 161, 49], [222, 194, 38],
    [6, 78, 143], [6, 131, 131], [166, 36, 24], [239, 197, 29], [98, 84, 157], [66, 157, 181],
    [237, 236, 234], [202, 201, 200], [161, 161, 160], [122, 121, 121], [85, 85, 84], [35, 34, 33]],
    dtype=np.float64) / 255.0
COLORCHECKER_NAMES = ['dark skin', 'light skin', 'blue sky', 'foliage', 'blue flower', 'bluish green',
                      'orange', 'purplish blue', 'moderate red', 'purple', 'yellow green', 'orange yellow',
                      'blue', 'green', 'red', 'yellow', 'magenta', 'cyan', 'white 9.5', 'neutral 8',
                      'neutral 6.5', 'neutral 5', 'neutral 3.5', 'black 2']


def render_compare_pngs(parsed, M, f, outdir, name):
    from PIL import Image, ImageDraw
    patches = COLORCHECKER_SRGB
    via_lut = np.clip(apply_cube(parsed, patches), 0, 1)
    via_fit = np.clip(predict(M, f, patches), 0, 1)
    dE_patch = ciede2000(srgb_to_lab(via_fit), srgb_to_lab(via_lut))
    ps, gap = 44, 3
    Wt = 6 * (ps + gap) + gap
    Ht = 4 * (ps + gap) + gap + 46
    img = Image.new('RGB', (Wt, Ht), (24, 24, 24))
    dr = ImageDraw.Draw(img)
    for i in range(24):
        r, c = divmod(i, 6)
        for row, arr in ((0, via_lut), (1, via_fit)):
            col = tuple(int(round(v * 255)) for v in arr[i])
            x0 = gap + c * (ps + gap)
            y0 = gap + (r * 2 + row) * (ps + gap)
            dr.rectangle([x0, y0, x0 + ps, y0 + ps], fill=col)
        dr.text((gap + c * (ps + gap) + 2, Ht - 44 + (r % 2) * 12), '%d %.1f' % (i + 1, dE_patch[i]), fill=(220, 220, 220))
    dr.text((4, 2), 'top: original LUT, bottom: NKC2 fit (curves+matrix); dE00 per patch', fill=(255, 255, 255))
    path_cc = os.path.join(outdir, '%s-colorchecker.png' % name)
    img.save(path_cc)

    # градиенты: серая шкала, тон + оттенок (V=0.75), тёмный тон+оттенок (V=0.45)
    n = 256
    xs = np.linspace(0, 1, n)
    grey = np.stack([xs] * 3, axis=1)
    import colorsys
    hue = np.linspace(0, 1, n)
    def hsv_row(vv, ss):
        return np.array([colorsys.hsv_to_rgb(float(hh), ss, vv) for hh in hue])
    panels = [grey, hsv_row(0.75, 1.0), hsv_row(0.45, 0.85), hsv_row(0.95, 0.55)]
    labels = ['neutral ramp', 'hue sweep V=0.75 S=1.0', 'hue sweep V=0.45 S=0.85', 'hue sweep V=0.95 S=0.55']
    ph = 46
    Wg = 2 * n + 3
    Hg = len(panels) * (ph + 18) + 18
    img2 = Image.new('RGB', (Wg, Hg), (24, 24, 24))
    dr2 = ImageDraw.Draw(img2)
    dE_grad = None
    for k, (panel, lab) in enumerate(zip(panels, labels)):
        o = np.clip(apply_cube(parsed, panel), 0, 1)
        f_ = np.clip(predict(M, f, panel), 0, 1)
        dd = ciede2000(srgb_to_lab(f_), srgb_to_lab(o))
        y0 = 18 + k * (ph + 18)
        img_o = Image.fromarray((np.repeat(o[None, :, :], ph, axis=0) * 255).astype(np.uint8))
        img_f = Image.fromarray((np.repeat(f_[None, :, :], ph, axis=0) * 255).astype(np.uint8))
        img2.paste(img_o, (0, y0))
        img2.paste(img_f, (n + 3, y0))
        dr2.text((4, y0 - 13), '%s   LUT | fit   dE00 med %.1f p95 %.1f max %.1f' % (lab, np.median(dd), np.percentile(dd, 95), dd.max()), fill=(255, 255, 255))
        if k == 0:
            dE_grad = (float(np.median(dd)), float(np.percentile(dd, 95)), float(dd.max()))
    path_gr = os.path.join(outdir, '%s-gradient.png' % name)
    img2.save(path_gr)
    return {'colorchecker_png': path_cc, 'gradient_png': path_gr,
            'colorchecker_dE00': {'median': float(np.median(dE_patch)), 'p95': float(np.percentile(dE_patch, 95)),
                                  'max': float(dE_patch.max())},
            'gradient_neutral_dE00': {'median': dE_grad[0], 'p95': dE_grad[1], 'max': dE_grad[2]}}


# --------------------------------------------------------------- основной проход
def process(path_in, outdir, name=None, points=33, iters=8, stock_path=None, do_png=True):
    parsed = parse_cube(path_in)
    if name is None:
        name = ''.join(ch for ch in os.path.splitext(os.path.basename(path_in))[0] if ch.isascii() and (ch.isalnum() or ch in '-_'))[:11].upper() or 'LUT'
    stock, top = (None, TOP_DEFAULT)
    if stock_path:
        stock, top = load_stock_curve(stock_path)
    if parsed['kind'] == '1D':
        f = parsed['values'].T.copy()                       # 1D: кривые = столбцы, матрица тождество
        M = np.eye(3)
        history = []
    else:
        M, f, history = fit_model(parsed, P=points, iters=iters)
    stats, _ = evaluate(parsed, M, f)
    m_int16 = matrix_to_int16(M)
    colour = bool(matrix_is_identity(m_int16))       # True = матрица отклоняется от единичной больше чем на 12/1024
    result = {'input': os.path.abspath(path_in), 'kind': parsed['kind'], 'size': parsed['size'],
              'points': len(parsed['coords']), 'name': name,
              'model': 'curves per channel -> 3x3 RGB matrix (rows sum to 1)',
              'iterations': history, 'matrix_rgb_1024': m_int16.tolist(),
              'matrix_rgb_float': [[round(float(v), 6) for v in row] for row in M],
              'colour_flag': colour,
              'ycbcr_c_1024': [round(float(v), 1) for v in colour_yc(M)],
              'stats': stats, 'curve_endpoints': [[round(float(f[ch, 0]), 4), round(float(f[ch, -1]), 4)] for ch in range(3)],
              'stock_top': top}
    os.makedirs(outdir, exist_ok=True)
    if stock is not None:
        tabs = camera_tables(f, stock, top)
        nkc = pack_nkc2(name, tabs, m_int16, colour)
        nkc_path = os.path.join(outdir, '%s.NKC' % name)
        with open(nkc_path, 'wb') as fh:
            fh.write(nkc)
        result['nkc2'] = {'path': os.path.abspath(nkc_path), 'bytes': len(nkc),
                          'tables_minmax': [[int(tabs[ch].min()), int(tabs[ch].max())] for ch in range(3)],
                          'grey_mid_knot': int(tabs[1][100])}
    if do_png:
        result['png'] = render_compare_pngs(parsed, M, f, outdir, name)
    rep_path = os.path.join(outdir, '%s-report.json' % name)
    with open(rep_path, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    st = stats['overall']
    print('%-12s %s %2d  dE00 med %6.2f  p95 %6.2f  max %7.2f   (skin %s sky %s green %s sat %s neutral %s)'
          % (name, parsed['kind'], parsed['size'], st['median'], st['p95'], st['max'],
             '%.1f' % stats['skin']['median'] if stats.get('skin') else '-',
             '%.1f' % stats['sky']['median'] if stats.get('sky') else '-',
             '%.1f' % stats['greenery']['median'] if stats.get('greenery') else '-',
             '%.1f' % stats['saturated']['median'] if stats.get('saturated') else '-',
             '%.1f' % stats['neutral']['median'] if stats.get('neutral') else '-'))
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description='3D/1D .cube -> curves + matrix -> NKC2 + report')
    ap.add_argument('input')
    ap.add_argument('--out', default='out')
    ap.add_argument('--name', default=None)
    ap.add_argument('--points', type=int, default=33, help='узлов кривой (P)')
    ap.add_argument('--iters', type=int, default=8)
    ap.add_argument('--stock', default=None, help='LUTLAB.BIN для масштаба камерных таблиц')
    ap.add_argument('--no-png', action='store_true')
    a = ap.parse_args(argv)
    if a.stock is None:
        guess = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'input', 'LUTLAB.BIN')
        if os.path.exists(guess):
            a.stock = guess
    return process(a.input, a.out, a.name, a.points, a.iters, a.stock, not a.no_png)


if __name__ == '__main__':
    main()
