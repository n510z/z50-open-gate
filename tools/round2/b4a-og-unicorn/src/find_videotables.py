#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""find_videotables.py - поиск таблиц видеорежимов и геометрии видеотракта в
EG-модулях Nikon Z50 (C 2.60) и Z30 (C 1.20).

Только стандартная библиотека Python. Capstone используется, если он установлен,
и только для листингов (секции G и H); без него эти секции просто пропускаются.

Запуск (python -I):
  python -I find_videotables.py --z50 <z50-eg-stock.bin> --z30 <z30-eg-stock.bin> --out <dir>

Секции по каждому образу:
  A. идентификация: размер, SHA-256, остаток CRC-16;
  B. таблица видеорежимов (30 записей по 0x1C): известный адрес и автопоиск;
  C. кластеры пар (ширина, высота) u16 LE и арифметические прогрессии позиций
     (таблицы размеров с неизвестным шагом);
  D. пары (ширина, высота) на расстоянии 4 байта (прямоугольники, дескрипторы);
  E. кластеры битрейтов - маркеры таблицы режимов;
  F. кластеры геометрических констант тракта;
  G. кто ссылается на таблицу режимов;
  H. листинг селектора строки таблицы;
  I. строки-маркеры кодеков и RAW-видео;
  J. таблица запросов сенсора 24 x 0x50 (Z50: RAM 0xC18FAF48 + 0x8D0) и её поиски;
  K. сравнение таблиц Z50 и Z30 (выполняется один раз в конце).

Скрипт только читает образы. Результат: <out>/videotables-report.txt и
<out>/videotables-report.json.
"""
import argparse
import array
import binascii
import hashlib
import json
import struct
import sys
from pathlib import Path

BASE = 0x10020000
REC = 0x1C
NROWS = 30
KNOWN = {
    'z50': 0x106459CC,   # Z50 C 2.60: док 09, Aristyo2006 patch.py
    'z30': 0x10713154,   # Z30 C 1.20: wonder-lantern sensor-readout-locating.md
}
SELECTOR = {
    'z50': 0x103542DC,   # mode_row_index, док 09 §5
    'z30': 0x1035566C,   # селектор записи, wonder-lantern
}
STOCK_HASH = {
    'z50': '57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1',
    'z30': '8a99ced2d8220729ba067587b0624bf30c81757abc5d728768134b1c7fd457fa',
}
# ROM-адрес .data, соответствующий RAM 0xC1800000 (док 01 §3: .data 0x101A00 -> 0xC1800000)
DATA_VA = 0x10020000 + 0x101A00
DATA_RAM = 0xC1800000

VIDEO_WS = (1280, 1920, 3840, 4096)
VIDEO_HS = (720, 1080, 1088, 2160, 2560)
TIMEBASES = (23976, 24000, 25000, 29970, 30000, 50000, 59940, 60000, 100000, 119880, 120000)
DURATIONS = (500, 501, 1000, 1001, 2002, 4004)

SIZE_PAIRS = sorted(set([
    # видео
    (3840, 2160), (1920, 1080), (1280, 720), (3840, 2560), (4096, 2160), (4096, 2731),
    (3840, 2880), (3840, 1600), (1920, 1088), (4032, 2688), (6048, 3402), (6048, 4032),
    # фото
    (5568, 3712), (5568, 3128), (5568, 3132), (5568, 3144), (3712, 3712), (4176, 2784),
    (2784, 1856), (4176, 2344), (2784, 1560), (4176, 2346),
    # окно сенсора и тракт
    (5600, 3728), (5600, 3780), (5600, 3174), (5600, 1058), (5600, 3144),
    (4000, 2268), (4000, 2688), (3984, 2176), (3984, 2180), (3976, 2236), (3980, 2240),
    (3980, 2656), (3976, 2652), (1862, 1050), (1000, 567), (500, 284), (1000, 660), (500, 330),
    # Z6III open gate (RdWing)
    (6060, 4040), (4040, 2692),
]))
BITRATES = [144000000, 120000000, 56000000, 48000000, 28000000, 24000000, 200000000,
            168000000, 108000000, 90000000, 72000000, 60000000, 100000000, 84000000, 70000000,
            40000000, 48000000]
GEOM = [5600, 3728, 3780, 3174, 5568, 3712, 4000, 2268, 2688, 2240, 2236, 3984, 3980, 2176,
        3840, 1862, 1058, 1050, 2344, 3128, 2652, 2656, 2576, 2640, 1088]
CODEC_STRINGS = [b'NRAW', b'N-RAW', b'NEV', b'nvraw', b'NRaw', b'hvc1', b'hev1', b'hvcC',
                 b'HEVC', b'H265', b'H.265', b'avc1', b'avcC', b'ProRes', b'praw', b'vapr',
                 b'rwar', b'cdv1', b'cdv2', b'N-Log', b'NLog', b'10bit', b'H264', b'H.264',
                 b'A264', b'ARAW', b'MOVIE', b'Movie']

try:
    import capstone
except Exception:  # capstone необязателен
    capstone = None

LINES = []
JSON_OUT = {}


def out(line=''):
    print(line)
    LINES.append(line)


def va(o):
    return BASE + o


def off(address):
    return address - BASE


def hexdump_u16(buf, o, count):
    vals = struct.unpack_from('<%dH' % count, buf, o)
    return ' '.join('%d' % v for v in vals)


def hexdump_u32(buf, o, count):
    vals = struct.unpack_from('<%dI' % count, buf, o)
    return ' '.join('0x%08X' % v for v in vals)


def cluster(positions, gap=0x400):
    """Группирует отсортированные смещения в кластеры не дальше gap друг от друга."""
    res = []
    cur = []
    for p in positions:
        if cur and p - cur[-1] > gap:
            res.append(cur)
            cur = []
        cur.append(p)
    if cur:
        res.append(cur)
    return res


def decode_record(buf, o):
    w, h = struct.unpack_from('<2H', buf, o)
    tb, dur, zero, gop, mx, avg = struct.unpack_from('<6I', buf, o + 4)
    return dict(w=w, h=h, timebase=tb, duration=dur, zero=zero, gop_m=gop & 0xFFFF,
                gop_n=gop >> 16, max_bps=mx, avg_bps=avg)


def looks_like_mode_row(r):
    return (r['w'] in VIDEO_WS and r['h'] in VIDEO_HS and r['timebase'] in TIMEBASES
            and r['duration'] in DURATIONS and r['zero'] == 0
            and 0 <= r['gop_m'] <= 4 and 1 <= r['gop_n'] <= 240
            and 0 < r['avg_bps'] <= r['max_bps'] <= 400000000)


def fps_text(r):
    if not r['duration']:
        return '-'
    f = r['timebase'] / r['duration']
    return ('%.2f' % f).rstrip('0').rstrip('.')


def find_mode_tables(buf):
    """Серии из >= 6 подряд идущих правдоподобных записей по 0x1C байт."""
    n = len(buf)
    hits = []
    run = 0
    start = 0
    o = 0
    while o + REC <= n:
        if looks_like_mode_row(decode_record(buf, o)):
            if run == 0:
                start = o
            run += 1
        else:
            if run >= 6:
                hits.append((start, run))
            run = 0
        o += REC
    if run >= 6:
        hits.append((start, run))
    return hits


def u16_array(buf):
    a = array.array('H')
    a.frombytes(buf[:len(buf) & ~1])
    if a.itemsize != 2:
        raise RuntimeError('array itemsize != 2')
    return a


def u32_array(buf):
    a = array.array('I')
    a.frombytes(buf[:len(buf) & ~3])
    if a.itemsize != 4:
        raise RuntimeError('array itemsize != 4')
    return a


def scan_pairs(a, stride_halfwords=1):
    """Позиции (байты), где u16 LE (W, H) из SIZE_PAIRS идут с заданным шагом в полусловах."""
    by_w = {}
    for (w, h) in SIZE_PAIRS:
        by_w.setdefault(w, set()).add(h)
    hits = []
    step = stride_halfwords
    for i in range(len(a) - step):
        s = by_w.get(a[i])
        if s is not None and a[i + step] in s:
            hits.append((i * 2, a[i], a[i + step]))
    return hits


def scan_u32(a, values):
    want = set(values)
    return [(i * 4, v) for i, v in enumerate(a) if v in want]


def scan_u16(a, values):
    want = set(values)
    return [(i * 2, v) for i, v in enumerate(a) if v in want]


def all_strides(buf):
    """Прогрессии пар (W,H) для шагов 1..0x100 байт (по 2 байта)."""
    a = u16_array(buf)
    by_w = {}
    for (w, h) in SIZE_PAIRS:
        by_w.setdefault(w, set()).add(h)
    # позиции в БАЙТАХ (i * 2), как и в scan_pairs
    hits = [(i * 2, a[i], a[i + 1]) for i in range(len(a) - 1)
            if a[i] in by_w and a[i + 1] in by_w[a[i]]]
    pos = [h[0] for h in hits]
    found = []
    per_start = {}
    pset = set(pos)
    for p in pos:
        runs = []
        for d in range(2, 0x201, 2):
            if (p - d) in pset:
                break_ = False
            k = 1
            while (p + d * k) in pset and k < 200:
                k += 1
            if k >= 3 and (p - d) not in pset:
                runs.append((d, k))
        if not runs:
            continue
        # на каждый старт: минимальный шаг и самый длинный ряд (убирает кратные подряды)
        keep = {min(runs), max(runs, key=lambda t: (t[1], -t[0]))}
        for d, k in sorted(keep):
            found.append((p, d, k))
    return hits, sorted(found)


def thumb_func_start(buf, site_va, max_back=0x400):
    """Оценка начала функции: ближайший push {..., lr} не далее max_back назад, от которого
    Capstone разбирает код до site без остановки. Эвристика: истинное начало функции может
    лежать чуть раньше (внешний push)."""
    if capstone is None:
        return None
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    site_o = off(site_va)
    best = None
    for p in range(site_o - 2, max(0, site_o - max_back), -2):
        hw = struct.unpack_from('<H', buf, p)[0]
        push16 = (hw & 0xFF80) == 0xB500 and (hw & 0x1FF) != 0  # push {.., lr}
        hw2 = struct.unpack_from('<H', buf, p + 2)[0] if p + 4 <= len(buf) else 0
        push32 = (hw & 0xFFE0) == 0xE92D and (hw2 & 0x4000)  # push.w {.., lr}
        if not (push16 or push32):
            continue
        ok = True
        reached = False
        for ins in md.disasm(buf[p:site_o], va(p)):
            if ins.address + ins.size > site_va:
                break
            reached = ins.address + ins.size == site_va
        if not reached:
            continue
        best = va(p) | 1
        break
    return best


def disasm_list(buf, address, size):
    if capstone is None:
        return ['(capstone не установлен - листинг пропущен)']
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    o = off(address)
    code = buf[o:o + size]
    res = []
    for ins in md.disasm(code, address):
        res.append('  %#010x: %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
        if len(res) > 400:
            res.append('  ... (листинг ограничен 400 инструкциями)')
            break
    if not res:
        res.append('  (не разобрано)')
    return res


def section_a(name, buf):
    out('')
    out('=' * 100)
    out('ОБРАЗ %s' % name.upper())
    out('=' * 100)
    out('[A] Идентификация')
    h = hashlib.sha256(buf).hexdigest()
    crc = binascii.crc_hqx(buf, 0)
    out('  размер: %d байт' % len(buf))
    out('  SHA-256: %s' % h)
    out('  остаток CRC-16 (crc_hqx): 0x%04X %s' % (crc, '(цел)' if crc == 0 else '(НЕ НОЛЬ)'))
    stock = (h == STOCK_HASH.get(name))
    out('  совпадает со стоковым хешем: %s' % ('да' if stock else 'НЕТ'))
    JSON_OUT.setdefault(name, {})['identity'] = dict(size=len(buf), sha256=h, crc_residue=crc,
                                                     stock=stock)
    return stock


def print_mode_table(buf, address, nrows=NROWS):
    rows = []
    for i in range(nrows):
        o = off(address) + i * REC
        r = decode_record(buf, o)
        r['row'] = i
        r['address'] = address + i * REC
        rows.append(r)
    return rows


def format_row(r):
    return ('    %2d  %#010x  %4dx%-4d  tb=%-6d dur=%-4d  M=%d N=%-3d  max=%6.0f  avg=%6.0f  (%s к/с)'
            % (r['row'], r['address'], r['w'], r['h'], r['timebase'], r['duration'],
               r['gop_m'], r['gop_n'], r['max_bps'] / 1e6, r['avg_bps'] / 1e6, fps_text(r)))


def section_b(name, buf):
    out('')
    out('[B] Таблица видеорежимов')
    found = find_mode_tables(buf)
    out('  автопоиск серий >= 6 записей по 0x1C: %s' % (
        ', '.join('%#010x x%d' % (va(o), n) for o, n in found) or 'ничего'))
    address = KNOWN[name]
    rows = print_mode_table(buf, address)
    ok = sum(1 for r in rows if looks_like_mode_row(r))
    out('  известный адрес %#010x: правдоподобных записей %d из %d' % (address, ok, NROWS))
    out('    №   адрес        размер      время          GOP        битрейт, Мбит/с')
    for r in rows:
        out(format_row(r))
    tall = [r for r in rows if r['w'] * 2 == r['h'] * 3 and r['w']]
    out('  записи с отношением 3:2: %s' % (', '.join('№%d' % r['row'] for r in tall) or 'нет'))
    other = [r for r in rows if r['w'] * 2 == r['h'] * 3 and r['h'] != r['w']]
    out('  записи с отношением 3:2 (только 3:2, без квадратов): %s'
        % (', '.join('№%d' % r['row'] for r in other) or 'нет'))
    JSON_OUT[name]['mode_table'] = dict(address=address, record_size=REC, auto=found, rows=rows,
                                        tall_rows=[r['row'] for r in other])


def section_c(name, buf):
    out('')
    out('[C] Таблицы размеров: кластеры пар (W,H) u16 LE')
    a = u16_array(buf)
    hits, strides = all_strides(buf)
    out('  всего пар (W,H) подряд: %d' % len(hits))
    cls = cluster([h[0] for h in hits], 0x100)
    out('  кластеры (не дальше 0x100 байт), не менее 2 пар: %d' % len(cls))
    table = []
    for cl in cls:
        if len(cl) < 2:
            continue
        members = [h for h in hits if cl[0] <= h[0] <= cl[-1]]
        table.append((va(cl[0]), va(cl[-1]), members))
    for start, end, members in table:
        sizes = ' '.join('%dx%d' % (m[1], m[2]) for m in members[:14])
        out('    %#010x .. %#010x (%d пар): %s%s' % (start, end, len(members), sizes,
                                                     ' ...' if len(members) > 14 else ''))
    out('')
    out('  арифметические прогрессии пар (>= 3 членов, шаг 2..0x200 байт):')
    for p, d, k in strides:
        out('    %#010x  шаг %#x  длина %d' % (va(p), d, k))
    JSON_OUT[name]['size_pairs'] = dict(hits=len(hits),
                                        clusters=[dict(start=s, end=e, n=len(m),
                                                       pairs=['%dx%d' % (x[1], x[2]) for x in m])
                                                  for s, e, m in table],
                                        progressions=[dict(address=va(p), stride=d, count=k)
                                                      for p, d, k in strides])
    return strides


def section_d(name, buf):
    out('')
    out('[D] Пары (W,H) на расстоянии 4 байта (прямоугольники, дескрипторы)')
    a = u16_array(buf)
    hits = scan_pairs(a, 2)
    out('  всего: %d' % len(hits))
    shown = 0
    for o, w, h in hits:
        x, y = struct.unpack_from('<2H', buf, o + 2)
        if (x, y) == (0, 0) or shown < 60:
            out('    %#010x  +2:(%d,%d)  WxH=%dx%d' % (va(o), x, y, w, h))
            shown += 1
        if shown >= 120:
            out('    ... (вывод ограничен)')
            break
    JSON_OUT[name]['pairs_dist4'] = dict(hits=len(hits),
                                         first=['%#x:(%d,%d)%dx%d' % (va(o), *struct.unpack_from('<2H', buf, o + 2), w, h)
                                                for o, w, h in hits[:400]])


def section_e(name, buf):
    out('')
    out('[E] Кластеры битрейтов (u32, бит/с)')
    a = u32_array(buf)
    hits = scan_u32(a, BITRATES)
    out('  всего совпадений: %d' % len(hits))
    for cl in cluster([h[0] for h in hits], 0x80):
        if len(cl) < 2:
            continue
        members = [h for h in hits if cl[0] <= h[0] <= cl[-1]]
        out('    %#010x .. %#010x (%d): %s' % (va(cl[0]), va(cl[-1]), len(members),
                                             ' '.join('%.0f' % (m[1] / 1e6) for m in members[:16])))
    JSON_OUT[name]['bitrate_hits'] = dict(count=len(hits))


def section_f(name, buf):
    out('')
    out('[F] Кластеры геометрических констант тракта (u16; не менее 5 разных чисел в окне 0x80 байт)')
    a = u16_array(buf)
    hits = scan_u16(a, GEOM)
    out('  всего совпадений u16: %d' % len(hits))
    scored = []
    for cl in cluster([h[0] for h in hits], 0x80):
        members = [h for h in hits if cl[0] <= h[0] <= cl[-1]]
        distinct = sorted(set(m[1] for m in members))
        if len(distinct) >= 5 and cl[-1] - cl[0] <= 0x200:
            scored.append((len(distinct), cl[0], cl[-1], members, distinct))
    scored.sort(key=lambda t: (-t[0], t[1]))
    out('  кластеров: %d; показаны первые 40' % len(scored))
    for n, s, e, members, distinct in scored[:40]:
        out('    %#010x .. %#010x  (%d разных): %s' % (va(s), va(e), n, ' '.join(map(str, distinct))))
    out('')
    out('  отдельные числа (первые 25 позиций каждого):')
    for v in (5600, 3780, 3174, 1058, 2268, 2688, 2240, 2176, 4000):
        pos = [h[0] for h in hits if h[1] == v]
        out('    %-5d: %d поз.; %s' % (v, len(pos), ' '.join('%#x' % va(p) for p in pos[:25])))
    JSON_OUT[name]['geometry_clusters'] = [
        dict(start=va(s), end=va(e), distinct=n, values=distinct)
        for n, s, e, members, distinct in scored[:80]]


def section_g(name, buf):
    out('')
    out('[G] Кто ссылается на таблицу режимов %#010x (+%d байт)' % (KNOWN[name], NROWS * REC))
    lo = KNOWN[name]
    hi = lo + NROWS * REC
    a = u32_array(buf)
    a16 = u16_array(buf)
    res = {'literal_pool': [], 'thumb_ldr_literal': [], 'thumb_adr': [],
           'arm_ldr_literal': [], 'movw_movt': []}
    for i, v in enumerate(a):
        if lo <= v < hi and (v & 3) == 0:
            res['literal_pool'].append((i * 4, v))
    for i in range(len(a16) - 1):
        hw = a16[i]
        kind = None
        if (hw & 0xF800) == 0x4800:
            kind = 'thumb_ldr_literal'
        elif (hw & 0xF800) == 0xA000 and ((hw >> 8) & 7) != 7:
            kind = 'thumb_adr'
        if kind:
            t = ((va(i * 2) + 4) & ~3) + (hw & 0xFF) * 4
            if lo <= t < hi:
                res[kind].append((i * 2, t))
        if (i & 1) == 1:  # слово по нечётному индексу полуслова = адрес 2 mod 4: ARM-код не здесь
            pass
    # ARM LDR Rd,[PC,#imm]
    for i, w in enumerate(a):
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = (w & 0xFFF) * 4
            t = va(i * 4) + 8 + (imm if (w >> 23) & 1 else -imm)
            if lo <= t < hi:
                res['arm_ldr_literal'].append((i * 4, t))
    # MOVW+MOVT
    pending = {}
    for i in range(len(a16) - 1):
        hw = a16[i]
        if (hw & 0xFBF0) == 0xF240:
            hw2 = a16[i + 1]
            if (hw2 & 0x8000) == 0:  # hw2 MOVW: 0 imm3 Rd imm8 (биты 14:12 - часть imm16)
                imm = (((hw & 0xF) << 12) | (((hw >> 10) & 1) << 11)
                       | (((hw2 >> 12) & 0x7) << 8) | (hw2 & 0xFF))
                rd = (hw2 >> 8) & 0xF
                pending[rd] = (i, imm)
        elif (hw & 0xFBF0) == 0xF2C0:
            hw2 = a16[i + 1]
            if hw2 & 0x8000:
                continue
            hi16 = (((hw & 0xF) << 12) | (((hw >> 10) & 1) << 11)
                    | (((hw2 >> 12) & 0x7) << 8) | (hw2 & 0xFF))
            rd = (hw2 >> 8) & 0xF
            if rd in pending and 0 < i - pending[rd][0] <= 16:
                full = (hi16 << 16) | pending[rd][1]
                if lo <= full < hi:
                    res['movw_movt'].append((pending[rd][0] * 2, full))
    out('  литеральные пулы (слово = адрес в таблице): %d' % len(res['literal_pool']))
    for o, v in res['literal_pool'][:80]:
        out('    %#010x -> %#010x (запись №%d, смещение +%#x)'
            % (va(o), v, (v - lo) // REC, (v - lo) % REC))
    out('  Thumb LDR Rd,[PC,#imm] в таблицу: %d' % len(res['thumb_ldr_literal']))
    for o, v in res['thumb_ldr_literal'][:80]:
        fs = thumb_func_start(buf, va(o))
        out('    %#010x -> литерал %#010x (запись №%d +%#x); функция ~ %s'
            % (va(o), v, (v - lo) // REC, (v - lo) % REC,
               ('%#010x' % fs) if fs else '?'))
    out('  Thumb ADR (ADD Rd,PC) в таблицу: %d' % len(res['thumb_adr']))
    for o, v in res['thumb_adr'][:80]:
        out('    %#010x -> %#010x' % (va(o), v))
    out('  ARM LDR Rd,[PC,#imm] в таблицу: %d' % len(res['arm_ldr_literal']))
    for o, v in res['arm_ldr_literal'][:40]:
        out('    %#010x -> %#010x' % (va(o), v))
    out('  MOVW+MOVT адресов в таблице: %d' % len(res['movw_movt']))
    for o, v in res['movw_movt'][:80]:
        fs = thumb_func_start(buf, va(o))
        out('    %#010x -> %#010x (запись №%d +%#x); функция ~ %s'
            % (va(o), v, (v - lo) // REC, (v - lo) % REC, ('%#010x' % fs) if fs else '?'))
    JSON_OUT[name]['xrefs'] = dict(
        literal_pool=['%#x->%#x' % (va(o), v) for o, v in res['literal_pool']],
        thumb_ldr_literal=['%#x->%#x' % (va(o), v) for o, v in res['thumb_ldr_literal']],
        thumb_adr=['%#x->%#x' % (va(o), v) for o, v in res['thumb_adr']],
        arm_ldr_literal=['%#x->%#x' % (va(o), v) for o, v in res['arm_ldr_literal']],
        movw_movt=['%#x->%#x' % (va(o), v) for o, v in res['movw_movt']])
    return res


def section_h(name, buf):
    out('')
    out('[H] Листинг селектора строки таблицы %#010x (0x180 байт, Thumb)' % SELECTOR[name])
    for line in disasm_list(buf, SELECTOR[name], 0x180):
        out(line)


def section_i(name, buf):
    out('')
    out('[I] Строки-маркеры кодеков и RAW-видео (ASCII, с учётом регистра)')
    low = buf.lower()
    res = {}
    for s in CODEC_STRINGS:
        cnt = buf.count(s)
        if cnt == 0:
            continue
        first = buf.find(s)
        res[s.decode('latin1')] = dict(count=cnt, first=hex(va(first)))
        out('  %-8r %5d поз.; первое %#010x' % (s.decode('latin1'), cnt, va(first)))
    out('  (без учёта регистра, lowercased образ):')
    for s in (b'nraw', b'n-raw', b'hvc1', b'hev1', b'hevcc', b'hevc', b'h265', b'prores',
              b'praw', b'vapr', b'rwar', b'10bit', b'10-bit'):
        cnt = low.count(s)
        if cnt:
            first = low.find(s)
            out('    %-10r %5d поз.; первое %#010x' % (s.decode('latin1'), cnt, va(first)))
    JSON_OUT[name]['codec_strings'] = res


def section_j(name, buf):
    out('')
    out('[J] Таблица запросов сенсора (24 x 0x50)')
    out('  ROM-адрес по RAM-адресу без scatter-таблицы не восстанавливается; ищем по сигнатуре.')
    out('  поиск массивов с шагом 0x50, где в записи есть 5600/5568 и шаг повторяется >= 6 раз:')
    a = u16_array(buf)
    pos = [h[0] for h in scan_u16(a, (5600, 5568))]
    pset = set(pos)
    starts = []
    for p in pos:
        k = 1
        while (p + 0x50 * k) in pset and k < 40:
            k += 1
        if k >= 6 and (p - 0x50) not in pset:
            starts.append((p, k))
    for p, k in starts[:20]:
        out('    %#010x: %d записей по 0x50 с числом 5600/5568' % (va(p), k))
    if not starts:
        out('    (не найдено)')
    out('  массивы с другими шагами (>= 6 записей), где в записи есть 5600/5568 или 3728/3712:')
    pos2 = sorted(set([h[0] for h in scan_u16(a, (5600, 5568, 3728, 3712))]))
    pset2 = set(pos2)
    found2 = []
    for p in pos2:
        for d in range(4, 0x401, 2):
            k = 1
            while (p + d * k) in pset2 and k < 60:
                k += 1
            if k >= 6 and (p - d) not in pset2:
                found2.append((p, d, k))
    # оставляем только максимальные по длине для каждого начала
    best = {}
    for p, d, k in found2:
        if p not in best or k > best[p][1]:
            best[p] = (d, k)
    for p in sorted(best)[:40]:
        out('    %#010x: шаг %#x, записей %d' % (va(p), best[p][0], best[p][1]))
    JSON_OUT[name]['sensor_request_arrays'] = ['%#x x%d' % (va(p), k) for p, k in starts[:20]]


def section_k(z50rows, z30rows):
    out('')
    out('=' * 100)
    out('[K] Сравнение таблиц Z50 и Z30')
    same = 0
    for i in range(NROWS):
        x, y = z50rows[i], z30rows[i]
        keys = ('w', 'h', 'timebase', 'duration', 'gop_m', 'gop_n', 'max_bps', 'avg_bps')
        eq = all(x[k] == y[k] for k in keys)
        same += eq
        if not eq:
            out('  запись %2d различается: Z50 %dx%d tb=%d dur=%d N=%d %0.0f/%0.0f | '
                'Z30 %dx%d tb=%d dur=%d N=%d %0.0f/%0.0f'
                % (i, x['w'], x['h'], x['timebase'], x['duration'], x['gop_n'],
                   x['max_bps'] / 1e6, x['avg_bps'] / 1e6, y['w'], y['h'], y['timebase'],
                   y['duration'], y['gop_n'], y['max_bps'] / 1e6, y['avg_bps'] / 1e6))
    out('  одинаковых записей: %d из %d' % (same, NROWS))
    JSON_OUT['compare'] = dict(same_rows=same, total=NROWS)


def analyze(name, path):
    buf = path.read_bytes()
    section_a(name, buf)
    section_b(name, buf)
    section_c(name, buf)
    section_d(name, buf)
    section_e(name, buf)
    section_f(name, buf)
    section_g(name, buf)
    section_h(name, buf)
    section_i(name, buf)
    section_j(name, buf)
    return print_mode_table(buf, KNOWN[name])


def main():
    ap = argparse.ArgumentParser(description='Поиск таблиц видеорежимов в EG Z50/Z30.')
    ap.add_argument('--z50', required=True, type=Path)
    ap.add_argument('--z30', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    out('find_videotables.py: база образа %#010x; capstone: %s'
        % (BASE, 'есть' if capstone else 'нет'))
    rows = {}
    for name, p in (('z50', args.z50), ('z30', args.z30)):
        rows[name] = analyze(name, p)
    section_k(rows['z50'], rows['z30'])
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'videotables-report.txt').write_text('\n'.join(LINES) + '\n', encoding='utf-8')
    (args.out / 'videotables-report.json').write_text(
        json.dumps(JSON_OUT, indent=1, ensure_ascii=False), encoding='utf-8')
    out('')
    out('Сохранено: %s' % (args.out / 'videotables-report.txt'))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:  # pragma: no cover
        print('ОШИБКА: %s: %s' % (type(e).__name__, e), file=sys.stderr)
        sys.exit(2)
