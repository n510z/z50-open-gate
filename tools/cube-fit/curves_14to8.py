# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""curves_14to8.py — «14 бит внутри, 8 бит снаружи» + встроенные кривые «Hasselblad-подобная».

Сравнение трёх вариантов тракта «линейный сигнал -> тон-кривая -> 8 бит»:
  STOCK   — штатная кривая камеры (захват LUTLAB.BIN);
  LOG10   — встроенная лог-кривая (make_luts.py log_curve(10), формулы 77-81);
  HASSEY  — плёночная кривая с плечом и носком (tanh по log2 экспозиции, базовая плотность 0.03),
            вместе с кросс-матрицей Nikon->Hasselblad X2D из hasselblad.py.

Таблицы: коды 8 бит на ступень экспозиции -6..+3 EV (серый 18% = EV 0), где клип; полосность на
плавном градиенте EV -8..+3 (число различных кодов, максимальное плато, пропущенные коды).

Генерация (без перезаписи существующих файлов проекта):
  out/lut_builtin_hasselblad.h       — заголовок в формате lut_builtin.h (кривая HASSEY + комментарий
                                       с матрицей для lutlab2.c);
  out/hasselblad_addon_make_luts.py  — вставка для make_luts.py (функция кривой в терминах make_luts);
  out/HASSEY.NKC2                    — готовый файл кривой+матрицы для LUTLAB 2 (можно класть на карту).
"""
import json
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_fit as cf
import hasselblad as hb

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'out')
FULL15 = 32767.0
GRAY15 = 6144.0                      # средне-серый на линейном входе (make_luts.py)
UCLIP = FULL15 / GRAY15              # 5.333: сенсорный клип в стопах от серого (+2.41 EV)
KNOTS = 205
TOP = 29271

GRID = cf.GRID


def load_stock():
    tbl, top = cf.load_stock_curve(os.path.join(HERE, '..', 'input', 'LUTLAB.BIN'))
    return tbl, top


def stock_eval(tbl, top, x15):
    """Штатная кривая: линейный вход (код 15 бит) -> код картинки 0..1 (1 = 29271 = код 255)."""
    x = np.clip(np.asarray(x15, dtype=np.float64), 0, FULL15)
    y = np.interp(x, GRID.astype(np.float64), tbl)
    return y / top


def log_curve_norm(u, stops=10.0):
    """make_luts.py log_curve(stops): вход u 0..1 = 0..клип сенсора; ровно `stops` стопов ниже клипа."""
    u = np.clip(np.asarray(u, dtype=np.float64), 0.0, 1.0)
    b = 2.0 ** -stops
    lo, hi = math.log2(b), math.log2(1.0 + b)
    return (np.log2(u + b) - lo) / (hi - lo)


def hassey_tone(u):
    """Плёночная кривая: u — экспозиция в стопах от серого (u = x/6144), клип сенсора = +2.41.
    Гладкая S-кривая tanh по логарифму экспозиции (H&D-тип): носок, плечо, базовая плотность 0.03.
    Точка середины и наклон выбраны так: серый ~47% кода, плечо доходит до белого у клипа сенсора."""
    L = np.log2(np.maximum(np.asarray(u, dtype=np.float64), 1e-9))
    y = 0.03 + 0.97 * (0.5 + 0.5 * np.tanh((L - 0.114) / 1.0))
    y_clip = float(0.03 + 0.97 * (0.5 + 0.5 * np.tanh((math.log2(UCLIP) - 0.114) / 1.0)))
    return y / y_clip


def variants(tbl, top):
    """имя -> функция (линейный вход 15 бит, коды) -> код картинки 0..1."""
    return {
        'STOCK': lambda x: stock_eval(tbl, top, x),
        'LOG10': lambda x: log_curve_norm(x / FULL15, 10.0),
        'LOG12': lambda x: log_curve_norm(x / FULL15, 12.0),
        'HASSEY': lambda x: hassey_tone(x / GRAY15),
    }


def ev_table(vs, stock_tbl, stock_top):
    """Коды 8 бит для EV -6..+3 (шаг 1 EV от серого) + где клип."""
    rows = []
    for ev in range(-6, 4):
        x = min(GRAY15 * 2.0 ** ev, FULL15)
        row = {'ev': ev, 'x15': int(round(x)), 'x14': int(round(x / 2))}
        for name, f in vs.items():
            row[name] = int(round(float(f(x)) * 255))
        rows.append(row)
    clips = {}
    for name, f in vs.items():
        xv = np.linspace(GRAY15, FULL15, 20001)
        yv = f(xv) * 255.0
        i = np.argmax(yv >= 254.5)
        clips[name] = round(float(math.log2(xv[i] / GRAY15)), 2) if yv[i] >= 254.5 else None
    return rows, clips


def banding(f, ev_lo=-8.0, ev_hi=3.0, n=60000):
    """Полосность: градиент в стопах от серого -> 8-бит коды; число различных кодов,
    максимальная ширина плато (в стопах), число пропущенных кодов (скачки >= 2)."""
    xs = GRAY15 * 2.0 ** np.linspace(ev_lo, ev_hi, n)
    xs = np.minimum(xs, FULL15)
    codes = np.round(f(xs) * 255.0).astype(int)
    uniq = np.unique(codes)
    # плато
    edges = np.flatnonzero(np.diff(codes) != 0)
    bounds = np.concatenate([[0], edges + 1, [n]])
    plateaus = np.diff(bounds)
    i_max = int(np.argmax(plateaus))
    widths_stops = np.diff(np.log2(xs))[0]
    max_plateau = float(plateaus[i_max] * widths_stops)
    at = xs[bounds[i_max]]
    skipped = int(np.sum(np.diff(uniq) >= 2))
    codes_per_ev = []
    for ev in range(-8, 3):
        m = (np.log2(xs / GRAY15) >= ev) & (np.log2(xs / GRAY15) < ev + 1)
        codes_per_ev.append({'ev': ev, 'unique_codes': int(len(np.unique(codes[m])))})
    return {'ev_range': [ev_lo, ev_hi], 'unique_codes': int(len(uniq)),
            'max_plateau_stops': round(max_plateau, 3), 'max_plateau_at_ev': round(float(math.log2(at / GRAY15)), 2),
            'skipped_codes': skipped, 'codes_per_ev': codes_per_ev,
            'code_at_ev_-6': int(codes[np.searchsorted(np.log2(xs / GRAY15), -6.0)]),
            'code_at_ev_-9_clamped': int(codes[0])}


def render_pngs(vs, out):
    from PIL import Image, ImageDraw
    # 1) кривые: по лог2(x) от -8 до +2.5
    W, H, ml, mb = 900, 520, 52, 40
    img = Image.new('RGB', (W, H), (250, 250, 250))
    dr = ImageDraw.Draw(img)
    lo, hi = -8.0, math.log2(UCLIP)
    def px(L): return int(ml + (L - lo) / (hi - lo) * (W - ml - 16))
    def py(y): return int(H - mb - y * (H - mb - 30))
    for g in range(0, 13):
        yy = py(g / 12.0)
        dr.line([ml, yy, W - 16, yy], fill=(225, 225, 225))
        dr.text((6, yy - 6), '%3d' % round(g / 12.0 * 255), fill=(90, 90, 90))
    for ev in range(-8, 3):
        xx = px(ev)
        dr.line([xx, 10, xx, H - mb], fill=(235, 235, 235))
        dr.text((xx - 6, H - mb + 6), '%+d' % ev, fill=(90, 90, 90))
    colors = {'STOCK': (190, 60, 60), 'LOG10': (60, 110, 200), 'LOG12': (110, 60, 200), 'HASSEY': (30, 140, 60)}
    Ls = np.linspace(lo, hi, 1200)
    xs = np.minimum(GRAY15 * 2.0 ** Ls, FULL15)
    for name, f in vs.items():
        ys = f(xs)
        pts = [(px(float(L)), py(float(y))) for L, y in zip(Ls, ys)]
        dr.line(pts, fill=colors[name], width=3)
    dr.text((ml + 8, 12), '8-bit code vs exposure stops vs mid grey (EV0 = grey 18%), input linear 15-bit', fill=(30, 30, 30))
    x0 = ml + 8
    for name, c in colors.items():
        dr.rectangle([x0, 34, x0 + 14, 44], fill=c)
        dr.text((x0 + 18, 34), name, fill=(30, 30, 30))
        x0 += 96
    img.save(os.path.join(out, 'tones-curves.png'))
    # 2) градиентные полосы 8 бит, EV -8..+3
    n = 1400
    Ls = np.linspace(-8, 3, n)
    xs = np.minimum(GRAY15 * 2.0 ** Ls, FULL15)
    ph = 40
    img2 = Image.new('RGB', (n, (ph + 16) * len(vs) + 16), (250, 250, 250))
    dr2 = ImageDraw.Draw(img2)
    for k, (name, f) in enumerate(vs.items()):
        codes = np.round(f(xs) * 255.0).astype(int)
        strip = np.repeat(codes[None, :, None], ph, axis=1)
        img_s = Image.fromarray(np.repeat(strip, 3, axis=2).astype(np.uint8)[:, :, 0:3] if False else np.dstack([strip] * 3).astype(np.uint8))
        y0 = 16 + k * (ph + 16)
        img2.paste(img_s, (0, y0))
        b = banding(f)
        dr2.text((8, y0 - 13), '%s: unique %d, max plateau %.2f st @ EV%+.1f, skipped %d' %
                 (name, b['unique_codes'], b['max_plateau_stops'], b['max_plateau_at_ev'], b['skipped_codes']), fill=(30, 30, 30))
    img2.save(os.path.join(out, 'tones-gradient.png'))


def write_builtin_h(tbl, top, M, c6, out):
    """lut_builtin.h-формат: кривая HASSEY (205 значений по сетке прошивки) + матрица в комментарии."""
    curve = [int(round(float(min(max(hassey_tone(g / GRAY15), 0.0), 1.0)) * top)) for g in GRID]
    curve[-1] = top
    rows = ',\n     '.join(', '.join('%5d' % v for v in curve[i:i + 16]) for i in range(0, len(curve), 16))
    mint = np.round(np.asarray(M) * 1024).astype(int)
    text = f"""/* SPDX-License-Identifier: GPL-3.0-or-later
 * Built-in curve "Hasselblad-like" (HASSEY) - generated by curves_14to8.py (round 2, agent B5).
 * STANDALONE file: existing lutlab2.c / lut_builtin.h / make_luts.py were NOT overwritten.
 *
 * Tone: tanh S-curve over log2 exposure (H&D film type), mid grey ~47% of code, toe 0.03,
 * shoulder reaches white at the sensor clip +2.41 EV above grey. Table input is the LINEAR
 * 15-bit signal on the firmware grid (same grid as make_luts.py grid()).
 *
 * Matrix "Nikon Z 50 -> Hasselblad X2D" (DNG ColorMatrix1 from rawspeed cameras.xml, grey
 * normalized), M (1024 = 1.0), rows in RGB:
 *     {mint[0].tolist()}
 *     {mint[1].tolist()}
 *     {mint[2].tolist()}
 * In Y, Cb, Cr coordinates (colour_yc, BT.709): c[6] = {[round(float(v), 1) for v in c6]} -
 * fits the 12-bit color_apply limit (+-2047). In lutlab2.c set it like the built-in MATRIX
 * (cm[9] + cm_used), or simply use the HASSEY.NKC file from the card.
 */
#ifndef LUT_BUILTIN_HASSEY_H
#define LUT_BUILTIN_HASSEY_H
#include <stdint.h>

#define HASSEY_COUNT 1u
static const char HASSEY_NAME[HASSEY_COUNT][12] = {{ "HASSEY" }};
/* одна строка BUILTIN_CURVE для всех трёх каналов (тон нейтральный; цвет несёт матрица) */
static const uint16_t HASSEY_CURVE[{KNOTS}] = {{
    {rows} }};
#endif
"""
    path = os.path.join(out, 'lut_builtin_hasselblad.h')
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return path, curve


def write_make_luts_addon(M, out):
    """Вставка в make_luts.py: та же кривая формулой (строки в терминах make_luts.py)."""
    text = '''# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# hasselblad_addon_make_luts.py — вставка для make_luts.py (серия 2026-12-03/04, B5), файл отдельный,
# существующий make_luts.py не изменялся. Добавить в make_luts.py:
#
#   import hasselblad_addon_make_luts as hass
#   out['HASSEY'] = ('Hasselblad-подобная: плёночная кривая с плечом и носком + кросс-матрица '
#                    'Nikon->X2D (DNG ColorMatrix1, rawspeed); матрица задаётся в lutlab2.c '
#                    'или файлом HASSEY.NKC2', same(hass.hassey), None)
#
# Матрица M (RGB, 1024 = 1.0) и её вид Y,Cb,Cr (colour_yc) — в JSON hasselblad-matrix.json и в
# шапке lut_builtin_hasselblad.h.

import math

GRAY = 6144.0 / 32767.0      # серый на линейном входе (как в make_luts.py)
UCLIP = 32767.0 / 6144.0     # клип сенсора в стопах от серого


def hassey(x):
    """x — линейный вход 0..1 (1.0 = клип сенсора); выход 0..1 код картинки."""
    u = max(x / GRAY, 1e-9)
    L = math.log2(u)
    y = 0.03 + 0.97 * (0.5 + 0.5 * math.tanh((L - 0.114) / 1.0))
    y_clip = 0.03 + 0.97 * (0.5 + 0.5 * math.tanh((math.log2(UCLIP) - 0.114) / 1.0))
    return min(max(y / y_clip, 0.0), 1.0)
'''
    path = os.path.join(out, 'hasselblad_addon_make_luts.py')
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return path


def write_hassey_nkc(M, tbl, top, out):
    """HASSEY.NKC2: кривая из write_builtin_h + матрица, формат nkc_pack2."""
    curve = [int(round(float(min(max(hassey_tone(g / GRAY15), 0.0), 1.0)) * top)) for g in GRID]
    mint = np.round(np.asarray(M) * 1024).astype(np.int64)
    data = cf.pack_nkc2('HASSEY', [np.array(curve)] * 3, mint, colour=True)
    path = os.path.join(out, 'HASSEY.NKC')
    with open(path, 'wb') as fh:
        fh.write(data)
    back = cf.unpack_nkc2(data)
    assert back and back['tables'][0] == curve and back['m'] == mint.ravel().tolist() and back['colour']
    return path


def write_hassey_png(vs, M, out):
    """ColorChecker: верх — только кривая HASSEY, низ — кривая + кросс-матрица Nikon->X2D.
    Цепочка: sRGB-плашка -> линейный свет -> XYZ -> камерный RGB (DNG CM1, нормировка белого) ->
    кросс-матрица -> тон поканально (тракт камеры: кривые на линейном сигнале) -> коды картинки."""
    from PIL import Image, ImageDraw
    patches = cf.COLORCHECKER_SRGB
    tone = vs['HASSEY']
    cams = hb.extract_cameras(hb.XML)
    cm_nik = cams['NIKON Z 50'] / 10000.0
    xyz = cf.srgb_to_linear(patches) @ cf.SRGB_TO_XYZ.T
    # нормировка: белый D65 -> (1,1,1) в координатах камеры (клип сенсора)
    white_nik = cm_nik @ cf.WHITE_D65
    u_nik = (xyz @ cm_nik.T) / white_nik[None, :] * UCLIP      # стопы от серого
    white_h = (M @ (cm_nik @ cf.WHITE_D65))
    u_h = ((xyz @ cm_nik.T) @ M.T) / white_h[None, :] * UCLIP
    via_tone = np.stack([np.clip(u_nik, 0, None)] * 1, axis=0)
    via_tone = hassey_tone(np.clip(u_nik, 0, UCLIP))
    via_matrix = hassey_tone(np.clip(u_h, 0, UCLIP))
    ps, gap = 44, 3
    Wt, Ht = 6 * (ps + gap) + gap, 4 * (ps + gap) + gap + 40
    img = Image.new('RGB', (Wt, Ht), (24, 24, 24))
    dr = ImageDraw.Draw(img)
    # честная метрика: сдвиг, вносимый именно кросс-матрицей (нижний ряд против верхнего)
    dE = cf.ciede2000(cf.srgb_to_lab(np.clip(via_matrix, 0, 1)), cf.srgb_to_lab(np.clip(via_tone, 0, 1)))
    for i in range(24):
        r, c = divmod(i, 6)
        for row, arr in ((0, via_tone), (1, via_matrix)):
            col = tuple(int(round(v * 255)) for v in np.clip(arr[i], 0, 1))
            x0, y0 = gap + c * (ps + gap), gap + (r * 2 + row) * (ps + gap)
            dr.rectangle([x0, y0, x0 + ps, y0 + ps], fill=col)
        dr.text((gap + c * (ps + gap) + 2, Ht - 40 + (r % 2) * 12), '%d %.1f' % (i + 1, dE[i]), fill=(220, 220, 220))
    dr.text((4, 2), 'HASSEY: top = tone only (Nikon RGB), bottom = tone + Nikon->X2D matrix; dE00 = matrix shift per patch', fill=(255, 255, 255))
    path = os.path.join(out, 'hasselblad-colorchecker.png')
    img.save(path)
    return path, {'dE00_median': float(np.median(dE)), 'dE00_max': float(dE.max())}


def main():
    os.makedirs(OUT, exist_ok=True)
    tbl, top = load_stock()
    vs = variants(tbl, top)
    rows, clips = ev_table(vs, tbl, top)
    band = {name: banding(f) for name, f in vs.items()}
    cams = hb.extract_cameras(hb.XML)
    M = hb.cross_matrix(cams['NIKON Z 50'] / 10000.0, cams['X2D 100C'] / 10000.0)
    c6 = cf.colour_yc(M)
    h_path, curve = write_builtin_h(tbl, top, M, c6, OUT)
    addon = write_make_luts_addon(M, OUT)
    nkc = write_hassey_nkc(M, tbl, top, OUT)
    png_cc, cc_stats = write_hassey_png(vs, M, OUT)
    render_pngs(vs, OUT)
    report = {'ev_table': rows, 'clip_ev': clips, 'banding': band,
              'hassey': {'parameters': 'tanh по log2: y = 0.03 + 0.97*(0.5+0.5*tanh((log2(u)-0.114)/1.0)), u в стопах от серого 6144, нормировка к белому у клипа сенсора',
                         'grey_code': int(round(float(hassey_tone(1.0)) * 255)),
                         'matrix_nikon_to_x2d_int16_1024': np.round(M * 1024).astype(int).tolist(),
                         'ycbcr_c_1024': [round(float(v), 1) for v in c6],
                         'builtin_header': h_path, 'make_luts_addon': addon, 'nkc2': nkc,
                         'colorchecker_png': png_cc, 'colorchecker_dE00': cc_stats}}
    with open(os.path.join(OUT, 'tones-14to8-report.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print('%-6s' % 'EV', 'x14', ' | '.join('%7s' % n for n in vs))
    for r in rows:
        print('%-6d %5d | ' % (r['ev'], r['x14']) + ' | '.join('%7d' % r[n] for n in vs))
    print('клип (255), EV от серого:', clips)
    for name, b in band.items():
        print('%-7s уникальных кодов %3d, макс. плато %.2f ст (EV%+.1f), пропущено %d, коды/EV: %s'
              % (name, b['unique_codes'], b['max_plateau_stops'], b['max_plateau_at_ev'], b['skipped_codes'],
                 ' '.join('%d:%d' % (c['ev'], c['unique_codes']) for c in b['codes_per_ev'])))
    print('серый HASSEY = код', report['hassey']['grey_code'], '/255')
    print('файлы:', h_path, addon, nkc, png_cc)


if __name__ == '__main__':
    main()
