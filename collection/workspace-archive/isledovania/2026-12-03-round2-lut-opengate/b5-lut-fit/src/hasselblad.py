# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""hasselblad.py — кросс-камерная матрица «Nikon Z 50 -> Hasselblad» по открытым DNG-матрицам.

Источник матриц: darktable-org/rawspeed, data/cameras.xml (GPL-проект darktable; исторический файл
darktable src/external/adobe_coeff.c удалён, данные переехали в rawspeed). ColorMatrix в rawspeed —
это DNG ColorMatrix1 (XYZ -> RGB камеры, коэффициенты x10000).

Преобразование: RGB Nikon -> XYZ по inv(CM_Nikon) -> RGB Hasselblad по CM_Hass.
Матрица M_n2h = CM_Hass @ inv(CM_Nikon); затем нормировка по серому: строка o делится на
M@(1,1,1)[o], чтобы серый (равные RGB) переходил в серый (дневной баланс).

Честные ограничения (для отчёта): одна матрица на камеру (ColorMatrix1 = «дневной» источник света),
никакого раздельного A/B освещения; DNG-матрицы описывают спектральную чувствительность сенсора, а не
«вкус» HNCS; фирменные матрица и кривая Hasselblad Natural Colour Solution публично не опубликованы.
"""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_fit as cf

HERE = os.path.dirname(os.path.abspath(__file__))
XML = os.path.join(HERE, '..', 'input', 'cameras.xml')


def extract_cameras(xml_path):
    """-> {model: матрица 3x3 float} для всех записей ColorMatrix."""
    text = open(xml_path, encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'<Camera\b.*?</Camera>', text, re.S):
        blk = m.group(0)
        mm = re.search(r'model="([^"]+)"', blk)
        if not mm:
            continue
        rows = re.findall(r'<ColorMatrixRow plane="(\d+)">([^<]+)</ColorMatrixRow>', blk)
        if len(rows) == 3:
            mat = np.zeros((3, 3))
            for plane, row in rows:
                mat[int(plane)] = [float(v) for v in row.split()]
            out[mm.group(1)] = mat
    return out


def normalize_gray(M):
    """Серый -> серый: каждая строка делится на сумму строки, применённой к (1,1,1)."""
    v = M @ np.ones(3)
    return M / v[:, None]


def cross_matrix(cm_src, cm_dst):
    """RGB(исходная камера) -> XYZ -> RGB(целевая камера), нормировка по серому."""
    M = cm_dst @ np.linalg.inv(cm_src)
    return normalize_gray(M)


def main():
    cams = extract_cameras(XML)
    cm_nikon = cams['NIKON Z 50'] / 10000.0
    hass_names = {
        'X1D II 50C': 'Hasselblad X1D II 50C (и X1D, 907X 50C)',
        'X2D 100C': 'Hasselblad X2D 100C (и X2D II, 907X & CFV 100C)',
    }
    # независимый второй источник для X2D II 100C: DNG-матрица, извлечённая в проекте
    # PacoZhou1_--_Open-Hasselblad (research/prores-raw-20261013/prr_color.py, «sealed B3648 still»)
    cm_prr = np.array([19913 / 33464, -14029 / 95647, -1356 / 39731,
                       -37392 / 72475, 5536 / 4383, 28167 / 99667,
                       -9919 / 95535, 9151 / 54614, 54310 / 88279]).reshape(3, 3)
    result = {
        'source': 'darktable-org/rawspeed data/cameras.xml (GPL, develop), DNG ColorMatrix1 x10000',
        'nikon_z50': {
            'color_matrix_xyz_to_cam': (cams['NIKON Z 50'] / 10000.0).round(6).tolist(),
            'row_sums_wb_relative': (10000.0 / cams['NIKON Z 50'].sum(axis=1)).round(4).tolist(),
            'illuminant_note': 'ColorMatrix1, один источник света (см. доку DNG); без второй матрицы',
        },
        'cross_matrices': {},
    }
    for key, title in hass_names.items():
        cm_h = cams[key] / 10000.0
        M = cross_matrix(cm_nikon, cm_h)
        c6 = cf.colour_yc(M)
        fit_12bit = bool(np.abs(c6).max() <= 2048)
        result['cross_matrices'][key] = {
            'title': title,
            'color_matrix_xyz_to_cam': cm_h.round(6).tolist(),
            'M_nikon_to_hass': M.round(6).tolist(),
            'M_nikon_to_hass_int16_1024': np.round(M * 1024).astype(int).tolist(),
            'ycbcr_c_1024': [round(float(v), 1) for v in c6],
            'ycbcr_fits_12bit_2047': fit_12bit,
            'gray_check': {
                'nikon_gray_to_hass': (M @ np.ones(3)).round(6).tolist(),
                'white_blclip': bool(np.all(np.isfinite(M))),
            },
        }
    # демонстрация на ColorChecker: sRGB -> XYZ -> RGB Nikon -> M -> XYZ -> sRGB
    srgb2xyz = cf.SRGB_TO_XYZ
    xyz2nikon = np.linalg.inv(cm_nikon)
    patches = cf.COLORCHECKER_SRGB
    lin = cf.srgb_to_linear(patches)
    xyz = lin @ srgb2xyz.T
    rgb_nikon = xyz @ xyz2nikon.T
    demo = {}
    for key in hass_names:
        M = cross_matrix(cm_nikon, cams[key] / 10000.0)
        xyz_h = (rgb_nikon @ M.T) @ srgb2xyz.T
        srgb_h = cf.linear_to_srgb(xyz_h)
        lab_a = cf.srgb_to_lab(np.clip(srgb_h, 0, 1))
        lab_b = cf.srgb_to_lab(patches)
        dE = cf.ciede2000(lab_a, lab_b)
        demo[key] = {
            'note': 'демонстрация: sRGB-плашки через XYZ в координаты Nikon, кросс-матрица, обратно в sRGB',
            'dE00_vs_sRGB_median': round(float(np.median(dE)), 2),
            'dE00_vs_sRGB_max': round(float(dE.max()), 2),
            'patch_rgb_hasselblad_roundtrip': np.clip(srgb_h, 0, 1).round(4).tolist(),
        }
    result['colorchecker_demo'] = demo
    m_rs = cross_matrix(cm_nikon, cams['X2D 100C'] / 10000.0)
    m_prr = cross_matrix(cm_nikon, cm_prr)
    result['x2dii_cross_check'] = {
        'note': 'два независимых источника матрицы X2D II: rawspeed cameras.xml и DNG из Open-Hasselblad prr_color.py',
        'M_nikon_to_hass_by_rawspeed': m_rs.round(6).tolist(),
        'M_nikon_to_hass_by_prr_dng': m_prr.round(6).tolist(),
        'max_abs_difference': round(float(np.abs(m_rs - m_prr).max()), 4),
    }
    out_path = os.path.join(HERE, '..', 'out', 'hasselblad-matrix.json')
    with open(out_path, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print('матрицы извлечены из', os.path.basename(XML))
    print('Nikon Z 50 CM1 (XYZ->cam):'); print(cm_nikon.round(4))
    for key in hass_names:
        M = np.array(result['cross_matrices'][key]['M_nikon_to_hass'])
        print('%s -> M (nikon->hass):' % key); print(M.round(4))
        print('  YCbCr c[6] (1024=1.0):', result['cross_matrices'][key]['ycbcr_c_1024'],
              'влезает в 12 бит:', result['cross_matrices'][key]['ycbcr_fits_12bit_2047'])
    for key, d in demo.items():
        print('демо ColorChecker %s: dE00 против sRGB med %.2f max %.2f' % (key, d['dE00_vs_sRGB_median'], d['dE00_vs_sRGB_max']))
    print('JSON:', out_path)


if __name__ == '__main__':
    main()
