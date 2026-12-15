#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""mkscene.py — фото (PPM/PNG/JPEG/BMP/TIFF) -> сцена для Z50_FRAME_SCENE (5600x3728, LE16, мозаика Байера).

Зачем: это уровень «У2 — впрыск кадров». Модель эмулятора умеет брать строки кадра из файла сцены
(emulator/qemu/nikon-z50-frame-device.h:85-96, переменная Z50_FRAME_SCENE, frame-device.h:245-255),
но требует ровно 5600*3728*2 = 41 735 680 байт LE16. Скрипт собирает такой файл из любого фото.

ВАЖНО (честные метки):
  * Это СИНТЕТИЧЕСКИЙ вход. Никакая калибровка, чёрный уровень, шум или оптика сенсора не моделируются.
  * Фаза Байера — ГИПОТЕЗА (по умолчанию RGGB, как в emulator/sensor_source.py:34-35 «CFA phase is
    hypothetical»). Паттерн задаётся параметром --pattern.
  * Положение эффективной области 5568x3712 внутри растра считывания 5600x3728 — ГИПОТЕЗА (16,8):
    полная матрица 5656x3918, эффективная 5568x3712 со смещениями 72/198 (emulator/README-RU.md:640-641)
    -> (72-56, 198-190). Задаётся параметром --origin.
  * Штатный инструмент проекта (live_camera.py / boot_health.py --frame-image) делает то же самое
    своим кодом (sensor_source.image_source) и вписывает фото в ВЕСЬ растр 5600x3728. Чтобы идти тем
    штатным путём с моей разметкой — экспортируйте PNG растра (--export-raster-png).

Режимы:
  build  одно фото -> один файл сцены (+ .json-манифест, + PNG-превью)
  seq    несколько фото -> scene-0000.le16, scene-0001.le16, ... + scenes.txt (для модели с
         последовательностью кадров; штатная модель читает только ОДИН кадр — frame-device.h:250)
  test   selftest: запись/чтение LE16, фаза Байера для 4 паттернов, мозаика -> демозаика -> погрешность

Примеры:
  python -I mkscene.py build --image photo.jpg --out scene.le16 --check
  python -I mkscene.py build --image photo.jpg --out scene.le16 --markers pdaf,crop169,recipeD --check
  python -I mkscene.py seq --glob 'frames/*.png' --out-dir C:/Users/admin/AppData/Local/Temp/a2emu/seq
  python -I mkscene.py test --out-dir C:/Users/admin/AppData/Local/Temp/a2emu/mkscene-test
"""
import argparse
import glob
import hashlib
import io
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

RASTER_W, RASTER_H = 5600, 3728                 # растр считывания (frame-device.h:250-252)
FRAME_BYTES = RASTER_W * RASTER_H * 2           # 41 735 680
EFF_W, EFF_H = 5568, 3712                       # эффективная область сенсора (README-RU.md:640-641)
EFF_ORIGIN = (16, 8)                            # гипотеза, см. docstring

# (dy, dx, channel): channel 0=R, 1=G, 2=B; строка y имеет тип y&1, столбец x — x&1
PATTERNS = {
    'RGGB': ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 2)),
    'BGGR': ((0, 0, 2), (0, 1, 1), (1, 0, 1), (1, 1, 0)),
    'GRBG': ((0, 0, 1), (0, 1, 0), (1, 0, 2), (1, 1, 1)),
    'GBRG': ((0, 0, 1), (0, 1, 2), (1, 0, 0), (1, 1, 1)),
}

# Разметка в координатах эффективной области (как NEF 5568x3712). Источники — наши документы:
#   фазовые строки PDAF: шаг 12, 285..3441 (mv10/docs/25 §1.1: «шаг 12, 285…3441»)
#   окно 16:9: (0,292)-(5568,3420) (emulator/README-RU.md:739-740, окно области 2)
#   рецепт D: старт окна 26, строки сенсора 35..3752 (mv10/docs/25 §1.2); строка сенсора = NEF + ~24 (§1.1)
#   предел исправления фазовых строк: строка сенсора ~3453.5 (док 25 §1.1)
MARKERS = {
    'pdaf':     dict(kind='rows', start=285, step=12, end=3441, color=(4095, 4095, 0), width=2),
    'fixlimit': dict(kind='line', y=3453 - 24, color=(4095, 0, 4095), width=4),
    'crop169':  dict(kind='box', rect=(0, 292, 5568, 3420), color=(4095, 0, 0), width=4),
    'recipeD':  dict(kind='box', rect=(0, 35 - 24, 5568, 3752 - 24), color=(0, 4095, 4095), width=4),
    'grid':     dict(kind='grid', step=500, color=(0, 1300, 1300), width=2),
}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def transfer_lut12(transfer, gain):
    """LUT: 8-бит код значения -> 12-бит линейное значение сенсора."""
    v = np.arange(256, dtype=np.float64) / 255.0
    if transfer == 'srgb':
        lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    elif transfer == 'linear':
        lin = v
    else:
        raise ValueError('transfer must be srgb or linear')
    return np.clip(np.rint(4095.0 * lin * gain), 0, 4095).astype(np.uint16)


def load_fitted(path, box_w, box_h, fit):
    """Фото -> RGB uint8 ровно box_w x box_h. Возвращает (массив, сведения о вписывании)."""
    data = Path(path).read_bytes()
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im)
        rgb = im.convert('RGB')
        sw, sh = rgb.size
        if fit == 'stretch':
            tw, th = box_w, box_h
        elif fit == 'cover':
            s = max(box_w / sw, box_h / sh)
            tw, th = max(box_w, int(round(sw * s))), max(box_h, int(round(sh * s)))
        elif fit == 'contain':
            s = min(box_w / sw, box_h / sh)
            tw, th = max(1, min(box_w, int(round(sw * s)))), max(1, min(box_h, int(round(sh * s))))
        else:
            raise ValueError('fit must be contain, cover or stretch')
        if (tw, th) != (sw, sh):
            rgb = rgb.resize((tw, th), Image.Resampling.LANCZOS)
        arr = np.asarray(rgb, dtype=np.uint8)
        if fit == 'cover':
            cx, cy = (tw - box_w) // 2, (th - box_h) // 2
            arr = arr[cy:cy + box_h, cx:cx + box_w]
            tw, th = box_w, box_h
        canvas = np.zeros((box_h, box_w, 3), dtype=np.uint8)
        ox, oy = (box_w - tw) // 2, (box_h - th) // 2
        canvas[oy:oy + th, ox:ox + tw] = arr
        info = dict(source=str(Path(path).resolve()), source_sha256=hashlib.sha256(data).hexdigest(),
                    source_size=[sw, sh], fit=fit, drawn_size=[tw, th], offset_in_box=[ox, oy])
    return canvas, info


def draw_markers(raster, origin, names):
    """Рисует разметку прямо в 12-битном RGB-растре (H,W,3) uint16, координаты — эффективной области."""
    drawn = []
    ox, oy = origin
    for name in names:
        m = dict(MARKERS[name])
        c = np.array(m['color'], dtype=np.uint16)
        w = m['width']
        if m['kind'] == 'rows':
            ys = [y for y in range(m['start'], m['end'] + 1, m['step']) if 0 <= y < EFF_H]
            for y in ys:
                raster[oy + y:oy + min(y + w, EFF_H), ox:ox + EFF_W] = c
            m['rows_drawn'] = len(ys)
        elif m['kind'] == 'line':
            y = m['y']
            if 0 <= y < EFF_H:
                raster[oy + y:oy + min(y + w, EFF_H), ox:ox + EFF_W] = c
        elif m['kind'] == 'box':
            x0, y0, x1, y1 = m['rect']
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(EFF_W, x1), min(EFF_H, y1)
            raster[oy + y0:oy + min(y0 + w, y1), ox + x0:ox + x1] = c
            raster[oy + max(y0, y1 - w):oy + y1, ox + x0:ox + x1] = c
            raster[oy + y0:oy + y1, ox + x0:ox + min(x0 + w, x1)] = c
            raster[oy + y0:oy + y1, ox + max(x0, x1 - w):ox + x1] = c
        elif m['kind'] == 'grid':
            s = m['step']
            for y in range(0, EFF_H, s):
                raster[oy + y:oy + min(y + w, EFF_H), ox:ox + EFF_W] = c
            for x in range(0, EFF_W, s):
                raster[oy:oy + EFF_H, ox + x:ox + min(x + w, EFF_W)] = c
        else:
            raise ValueError('unknown marker ' + name)
        m['color'] = list(int(v) for v in m['color'])
        if 'rect' in m:
            m['rect'] = list(m['rect'])
        drawn.append(m)
    return drawn


def mosaic(rgb12, pattern):
    """RGB uint16 (H,W,3) -> CFA uint16 (H,W): cfa[y,x] = rgb12[y,x, канал(y,x)]."""
    cfa = np.zeros(rgb12.shape[:2], dtype=np.uint16)
    for dy, dx, ch in PATTERNS[pattern]:
        cfa[dy::2, dx::2] = rgb12[dy::2, dx::2, ch]
    return cfa


def demosaic_bilinear(cfa, pattern):
    """Простая билинейная демозаика (только для самопроверки; это НЕ модель ISP Nikon)."""
    c = cfa.astype(np.float32)
    H, W = c.shape
    p = np.pad(c, 1, mode='edge')
    Hn = (p[1:-1, :-2] + p[1:-1, 2:]) * 0.5
    Vn = (p[:-2, 1:-1] + p[2:, 1:-1]) * 0.5
    Dn = (p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]) * 0.25
    isR = np.zeros((H, W), bool)
    isG = np.zeros((H, W), bool)
    isB = np.zeros((H, W), bool)
    for dy, dx, ch in PATTERNS[pattern]:
        (isR if ch == 0 else isG if ch == 1 else isB)[dy::2, dx::2] = True
    rowR = isR.any(axis=1)[:, None]
    rowB = isB.any(axis=1)[:, None]
    R = np.where(isR, c, np.where(isB, Dn, np.where(rowR, Hn, Vn)))
    B = np.where(isB, c, np.where(isR, Dn, np.where(rowB, Hn, Vn)))
    G = np.where(isG, c, (Hn + Vn) * 0.5)
    return np.stack([R, G, B], axis=-1)


def preview_png(cfa, pattern, factor, path):
    """Усреднение блоков factor x factor по каналам -> PNG (только для просмотра)."""
    H, W = cfa.shape
    Hb, Wb = H // factor, W // factor
    blk = cfa[:Hb * factor, :Wb * factor].reshape(Hb, factor, Wb, factor).astype(np.float64)
    out = np.zeros((Hb, Wb, 3), dtype=np.float64)
    for dy, dx, ch in PATTERNS[pattern]:
        out[..., ch] = blk[:, dy::2, :, dx::2].mean(axis=(1, 3))   # blk: (Hb, строка-в-блоке, Wb, столбец-в-блоке)
    lin = np.clip(out / 4095.0, 0, 1)
    enc = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    Image.fromarray(np.rint(255 * enc).astype(np.uint8)).save(path)
    return [Wb, Hb]


def build_scene(image, pattern, fit, origin, lut, border, markers):
    """Собирает CFA-растр. Возвращает (cfa uint16, rgb12 uint16, сведения)."""
    ox, oy = origin
    if ox % 2 or oy % 2:
        raise ValueError('origin must be even (the frame device keeps the CFA phase only for even offsets)')
    if ox + EFF_W > RASTER_W or oy + EFF_H > RASTER_H:
        raise ValueError('effective area does not fit into the raster')
    canvas, info = load_fitted(image, EFF_W, EFF_H, fit)
    rgb12 = lut[canvas]                                  # 8 бит -> 12 бит линейных
    raster = np.full((RASTER_H, RASTER_W, 3), border, dtype=np.uint16)
    raster[oy:oy + EFF_H, ox:ox + EFF_W] = rgb12
    del rgb12
    drawn = draw_markers(raster, origin, markers)
    cfa = mosaic(raster, pattern)
    info.update(pattern=pattern, origin=[ox, oy], border=border, markers=drawn,
                raster=[RASTER_W, RASTER_H], effective=[EFF_W, EFF_H])
    return cfa, raster, info


def write_le16(cfa, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    cfa.astype('<u2').tofile(path)


def read_le16(path):
    data = Path(path).read_bytes()
    if len(data) != FRAME_BYTES:
        raise ValueError('%s: %d bytes, expected %d' % (path, len(data), FRAME_BYTES))
    return np.frombuffer(data, dtype='<u2').reshape(RASTER_H, RASTER_W)


def check_scene(path, rgb12, pattern, origin, border):
    """Читает файл обратно: размер, мозаика совпадает с RGB по всем 4 классам позиций, рамка, SHA-256."""
    t0 = time.time()
    got = read_le16(path)
    phase = {}
    for dy, dx, ch in PATTERNS[pattern]:
        phase['y%d_x%d_ch%d' % (dy, dx, ch)] = bool(np.array_equal(got[dy::2, dx::2], rgb12[dy::2, dx::2, ch]))
    ox, oy = origin
    inside = np.ones(got.shape, bool)
    inside[oy:oy + EFF_H, ox:ox + EFF_W] = False
    border_ok = bool(np.all(got[inside] == border))
    return dict(file=str(path), bytes=FRAME_BYTES, sha256=sha256_of(path),
                cfa_phase_ok=all(phase.values()), cfa_phase=phase, border_ok=border_ok,
                seconds=round(time.time() - t0, 2))


def make_test_card(w, h, marker_x=None):
    """Тестовая таблица: 8 цветных полос, вертикальный рамп, ровная полоса 45..55 % высоты."""
    x = np.arange(w)
    bars = np.array([[191, 191, 191], [191, 191, 0], [0, 191, 191], [0, 191, 0],
                     [191, 0, 191], [191, 0, 0], [0, 0, 191], [0, 0, 0]], dtype=np.float64)
    row = bars[np.minimum(x * 8 // w, 7)]
    y = np.arange(h)[:, None, None]
    ramp = np.where((y >= int(h * 0.45)) & (y < int(h * 0.55)), 0.75, 0.25 + 0.75 * y / max(1, h - 1))
    img = np.clip(row[None, :, :] * ramp, 0, 255).astype(np.uint8)
    img[:8] = 255
    img[-8:] = 255
    img[:, :8] = 255
    img[:, -8:] = 255
    if marker_x is not None:
        img[:, marker_x:marker_x + 16] = 255
    return img


def parse_origin(text):
    x, y = (int(v) for v in text.split(','))
    return (x, y)


def cmd_build(a):
    t0 = time.time()
    lut = transfer_lut12(a.transfer, a.gain)
    markers = [m for m in (a.markers or '').split(',') if m]
    cfa, rgb12, info = build_scene(a.image, a.pattern, a.fit, parse_origin(a.origin), lut, a.border, markers)
    write_le16(cfa, a.out)
    res = dict(mode='build', out=str(Path(a.out).resolve()), bytes=FRAME_BYTES,
               seconds=round(time.time() - t0, 2), transfer=a.transfer, gain=a.gain, synthetic=True,
               hypotheses=['cfa_phase=' + a.pattern, 'effective_origin=' + a.origin], **info)
    res['sha256'] = sha256_of(a.out)
    if a.check:
        res['check'] = check_scene(a.out, rgb12, a.pattern, parse_origin(a.origin), a.border)
    if a.preview:
        res['preview'] = dict(file=str(Path(a.preview).resolve()), size=preview_png(cfa, a.pattern, 4, a.preview))
    if a.export_raster_png:
        # PNG растра для штатного пути --frame-image (там мозаику делает sensor_source.image_source)
        Image.fromarray(np.rint(rgb12 / 4095.0 * 255.0).astype(np.uint8)).save(a.export_raster_png)
        res['export_raster_png'] = str(Path(a.export_raster_png).resolve())
    Path(a.out).with_suffix('.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: res.get(k) for k in ('out', 'bytes', 'seconds', 'sha256', 'check', 'preview')}, ensure_ascii=False))
    ok = (not a.check) or (res['check']['cfa_phase_ok'] and res['check']['border_ok'])
    return 0 if ok else 1


def cmd_seq(a):
    t0 = time.time()
    paths = sorted(p for g in a.glob for p in glob.glob(g)) if a.glob else list(a.image)
    if a.limit:
        paths = paths[:a.limit]
    if not paths:
        raise SystemExit('seq: no input images (use --image or --glob)')
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    lut = transfer_lut12(a.transfer, a.gain)
    markers = [m for m in (a.markers or '').split(',') if m]
    entries = []
    for i, p in enumerate(paths):
        dst = out_dir / ('%s-%04d.le16' % (a.prefix, i))
        cfa, rgb12, info = build_scene(p, a.pattern, a.fit, parse_origin(a.origin), lut, a.border, markers)
        write_le16(cfa, dst)
        entry = dict(index=i, source=str(Path(p).resolve()), file=str(dst.resolve()),
                     sha256=sha256_of(dst), bytes=FRAME_BYTES)
        entries.append(entry)
        dst.with_suffix('.json').write_text(json.dumps(dict(mode='seq', synthetic=True, **entry, **info),
                                                       indent=1, ensure_ascii=False), encoding='utf-8')
    (out_dir / 'scenes.txt').write_text('\n'.join(e['file'] for e in entries) + '\n', encoding='utf-8')
    res = dict(mode='seq', count=len(entries), seconds=round(time.time() - t0, 2), pattern=a.pattern,
               synthetic=True, frames=entries, list=str((out_dir / 'scenes.txt').resolve()))
    (out_dir / 'scenes.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('count', 'seconds', 'list')}))
    return 0


def cmd_test(a):
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = []

    def check(name, ok, **kw):
        results.append(dict(name=name, passed=bool(ok), **kw))
        return bool(ok)

    # T1: запись/чтение LE16 на полном растре, независимые значения
    yy, xx = np.mgrid[0:RASTER_H, 0:RASTER_W]
    ramp = ((xx * 7 + yy * 13) & 0xFFF).astype(np.uint16)
    del yy, xx
    p = out / 'ramp.le16'
    write_le16(ramp, p)
    back = read_le16(p)
    check('T1_ramp_roundtrip', np.array_equal(back, ramp) and p.stat().st_size == FRAME_BYTES,
          bytes=p.stat().st_size, expected_bytes=FRAME_BYTES)
    # T2: little-endian и stride 5600: пиксель (1234,4321) лежит по смещению 2*(1234*5600+4321)
    raw = p.read_bytes()
    off = 2 * (1234 * RASTER_W + 4321)
    v = raw[off] | (raw[off + 1] << 8)
    check('T2_le16_stride', v == int(ramp[1234, 4321]) and raw[0] == int(ramp[0, 0] & 0xFF)
          and raw[1] == int(ramp[0, 0] >> 8), value=v, expected=int(ramp[1234, 4321]))
    # T3: фаза Байера — мозаика берёт ровно канал своей позиции, для всех 4 паттернов
    gy, gx = np.mgrid[0:256, 0:256]
    rgb = np.stack([(gx * 3) & 0xFFF, (gy * 5 + 1) & 0xFFF, ((gx + gy) * 7 + 2) & 0xFFF], -1).astype(np.uint16)
    for name in PATTERNS:
        c = mosaic(rgb, name)
        good = all(np.array_equal(c[dy::2, dx::2], rgb[dy::2, dx::2, ch]) for dy, dx, ch in PATTERNS[name])
        check('T3_cfa_phase_' + name, good)
    # T4: мозаика -> билинейная демозаика на гладком изображении 1392x928, все 4 паттерна
    rng = np.random.default_rng(1)
    base = (rng.random((116 + 2, 174 + 2, 3)) * 255).astype(np.uint8)
    img = np.asarray(Image.fromarray(base).resize((1392, 928), Image.Resampling.BICUBIC)).astype(np.float32)
    for name in PATTERNS:
        dm = demosaic_bilinear(mosaic(img.astype(np.uint16), name), name)
        mse = float(np.mean((dm - img) ** 2))
        psnr = 10.0 * math.log10(255.0 ** 2 / mse) if mse > 0 else 99.0
        check('T4_demosaic_' + name, psnr >= 30.0, psnr_db=round(psnr, 2), max_abs=round(float(np.max(np.abs(dm - img))), 2))
    # T5: полная сцена из тестовой таблицы на реальном растре, проверка файла и полос
    card = make_test_card(EFF_W, EFF_H)
    card_path = out / 'testcard.png'
    Image.fromarray(card).save(card_path)
    lut = transfer_lut12('srgb', 1.0)
    for name in ('RGGB', 'BGGR'):
        dst = out / ('scene-%s.le16' % name)
        t0 = time.time()
        cfa, rgb12, info = build_scene(str(card_path), name, 'stretch', EFF_ORIGIN, lut, 0, [])
        write_le16(cfa, dst)
        chk = check_scene(dst, rgb12, name, EFF_ORIGIN, 0)
        del rgb12
        # ровная полоса 45..55 % высоты: демозаика должна дать ровно LUT цвета полосы
        got = read_le16(dst)
        ox, oy = EFF_ORIGIN
        patch_err = []
        for k in range(8):
            cx = ox + (int((k + 0.5) * EFF_W / 8) & ~1)      # чётный центр: фаза Байера в вырезке та же, что в растре
            cy = oy + (int(EFF_H * 0.50) & ~1)
            dm = demosaic_bilinear(got[cy - 32:cy + 32, cx - 32:cx + 32].copy(), name)
            dm = dm[2:-2, 2:-2]      # кромка вырезки даёт краевые смеси дополнения; оцениваем внутренность
            bars = np.array([[191, 191, 191], [191, 191, 0], [0, 191, 191], [0, 191, 0],
                             [191, 0, 191], [191, 0, 0], [0, 0, 191], [0, 0, 0]], float)
            want = lut[np.rint(bars[k] * 0.75).astype(int)].astype(np.float32)
            patch_err.append(float(np.max(np.abs(dm - want))))
        check('T5_scene_' + name, chk['cfa_phase_ok'] and chk['border_ok'] and chk['bytes'] == FRAME_BYTES
              and max(patch_err) <= 2.0, seconds=round(time.time() - t0, 2), sha256=chk['sha256'],
              patch_max_abs_err=patch_err)
        if name == 'RGGB':
            prev = preview_png(cfa, name, 4, str(out / 'scene-preview.png'))
            results[-1]['preview'] = prev
    # T6: последовательность из 3 кадров
    seq_dir = out / 'seq'
    frames_dir = out / 'seq-src'
    frames_dir.mkdir(parents=True, exist_ok=True)
    for i in range(3):
        Image.fromarray(make_test_card(1392, 928, marker_x=200 + 400 * i)).save(frames_dir / ('f%02d.png' % i))
    paths = [str(frames_dir / ('f%02d.png' % i)) for i in range(3)]
    shas = []
    for i, src in enumerate(paths):
        dst = seq_dir / ('scene-%04d.le16' % i)
        cfa, rgb12, info = build_scene(src, 'RGGB', 'stretch', EFF_ORIGIN, lut, 0, [])
        write_le16(cfa, dst)
        shas.append(sha256_of(dst))
    check('T6_sequence', len(set(shas)) == 3 and all((seq_dir / ('scene-%04d.le16' % i)).stat().st_size == FRAME_BYTES
                                                      for i in range(3)), distinct_sha256=len(set(shas)))
    res = dict(mode='test', python=sys.version.split()[0], numpy=np.__version__, raster=[RASTER_W, RASTER_H],
               frame_bytes=FRAME_BYTES, passed=all(r['passed'] for r in results), results=results)
    (out / 'selftest.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    for r in results:
        print(('PASS ' if r['passed'] else 'FAIL ') + r['name'] + ' ' + json.dumps({k: v for k, v in r.items() if k not in ('name', 'passed')}))
    print(json.dumps(dict(passed=res['passed'], total=len(results), failed=[r['name'] for r in results if not r['passed']])))
    return 0 if res['passed'] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    def scene_options(sp):
        sp.add_argument('--pattern', choices=sorted(PATTERNS), default='RGGB')
        sp.add_argument('--fit', choices=('contain', 'cover', 'stretch'), default='contain')
        sp.add_argument('--origin', default='%d,%d' % EFF_ORIGIN, help='чётное смещение эффективной области, X,Y')
        sp.add_argument('--transfer', choices=('srgb', 'linear'), default='srgb')
        sp.add_argument('--gain', type=float, default=1.0)
        sp.add_argument('--border', type=int, default=0, help='12-бит значение вне эффективной области')
        sp.add_argument('--markers', default='', help='через запятую: ' + ','.join(sorted(MARKERS)))

    b = sub.add_parser('build', help='одно фото -> файл сцены')
    b.add_argument('--image', required=True)
    b.add_argument('--out', required=True, help='выходной .le16 (5600x3728)')
    b.add_argument('--check', action='store_true', help='прочитать файл обратно и сверить')
    b.add_argument('--preview', help='PNG-превью (1/4)')
    b.add_argument('--export-raster-png', help='PNG полного растра для штатного --frame-image')
    scene_options(b)

    s = sub.add_parser('seq', help='несколько фото -> последовательность сцен')
    s.add_argument('--image', action='append', default=[])
    s.add_argument('--glob', action='append', default=[])
    s.add_argument('--limit', type=int, default=0)
    s.add_argument('--out-dir', required=True)
    s.add_argument('--prefix', default='scene')
    scene_options(s)

    t = sub.add_parser('test', help='selftest')
    t.add_argument('--out-dir', required=True)

    a = ap.parse_args()
    return {'build': cmd_build, 'seq': cmd_seq, 'test': cmd_test}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
