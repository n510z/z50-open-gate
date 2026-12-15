# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# hasselblad_addon_make_luts.py — вставка для make_luts.py (раунд 2, B5), файл отдельный,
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
