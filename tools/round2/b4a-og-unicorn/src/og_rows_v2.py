#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""og_rows_v2.py - параметризованная копия make_og_rows.py (раунд B4a 2026-12-03).

Отличия от оригинала:
  * размер и время строк 20-23 задаются ключами (--w --h --tb1 --dur1 --tb2 --dur2),
    а не зашиты как 3840x2560 24000/1001 и 25000/1000;
  * коды частоты обработчика задаются ключами --rate-ntsc (строки 20/21) и
    --rate-pal (строки 22/23): байты cmp r3,#N в 0x103543A6 меняются только в
    непосредственных значениях, длина и смещения переходов сохранены;
  * GOP (N/M) и битрейты High/Normal задаются ключами (для задачи «качество»);
  * сборки разных вариантов пишутся в разные папки, перезапись исключена.
Всё остальное - как в оригинале: проверки стока, 10 байт кода, CRC модуля,
список отличий. Оригинал: a2b-opengate/src/make_og_rows.py (не изменён).
"""
import argparse
import binascii
import hashlib
import json
import struct
import sys
from pathlib import Path

BASE = 0x10020000
TABLE = 0x106459CC
REC = 0x1C
SOURCE_SIZE = 31_404_090
SOURCE_SHA256 = '57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1'

try:
    import capstone
except Exception:
    capstone = None

LINES = []


def say(s=''):
    print(s)
    LINES.append(s)


def row_offset(n):
    return TABLE - BASE + n * REC


def decode(buf, n):
    o = row_offset(n)
    w, h = struct.unpack_from('<2H', buf, o)
    tb, dur, zero, gop, mx, avg = struct.unpack_from('<6I', buf, o + 4)
    return (w, h, tb, dur, zero, gop & 0xFFFF, gop >> 16, mx, avg, tb / dur if dur else 0.0)


def fmt_row(buf, n):
    w, h, tb, dur, zero, m, nn, mx, avg, fps = decode(buf, n)
    return '%4dx%-4d tb=%-6d dur=%-4d M=%d N=%-3d max=%6.0f avg=%6.0f Мбит/с (%.2f к/с)' % (
        w, h, tb, dur, m, nn, mx / 1e6, avg / 1e6, fps)


def handler_bytes(rate_pal, rate_ntsc):
    """cmp r3,#rate_pal; beq (строки 22/23); cmp r3,#rate_ntsc; bne default."""
    return bytes([rate_pal, 0x2B, 0x06, 0xD0, rate_ntsc, 0x2B, 0x06, 0xD1])


def code_edits(size_code, rate_pal, rate_ntsc):
    if not 3 <= size_code <= 255:
        raise ValueError('Код размера должен быть 3..255')
    return (
        (0x103542EC, bytes([0x02, 0x2C]), bytes([size_code, 0x2C]),
         'селектор: cmp r4,#2 -> cmp r4,#%d' % size_code),
        (0x103543A6, bytes.fromhex('13B1012B05D006E0'), handler_bytes(rate_pal, rate_ntsc),
         'обработчик: cmp r3,#%d; beq (строки 22/23); cmp r3,#%d; bne default (строки 20/21)'
         % (rate_pal, rate_ntsc)),
    )


def build(source, cfg):
    if len(source) != SOURCE_SIZE:
        raise ValueError('Неожиданный размер входа: %d' % len(source))
    sha = hashlib.sha256(source).hexdigest()
    if sha != SOURCE_SHA256:
        raise ValueError('Вход - не стоковый EG Z50 C 2.60 (%s)' % sha)
    if binascii.crc_hqx(source, 0) != 0:
        raise ValueError('Остаток CRC стокового модуля не 0')
    if not (0 < cfg['avg_hi'] <= cfg['max_hi'] <= 480) or not (0 < cfg['avg_lo'] <= cfg['max_lo'] <= 480):
        raise ValueError('Битрейт: 0 < средний <= максимум')

    out = bytearray(source[:-2])
    allowed = set(range(len(source) - 2, len(source)))
    changes = []

    lo = (int(round(cfg['max_lo'] * 1_000_000)), int(round(cfg['avg_lo'] * 1_000_000)))
    hi = (int(round(cfg['max_hi'] * 1_000_000)), int(round(cfg['avg_hi'] * 1_000_000)))
    gop = (cfg['gop_n'] << 16) | cfg['gop_m']
    new_rows = {
        20: (cfg['w'], cfg['h'], cfg['tb1'], cfg['dur1'], 0, gop) + hi,
        21: (cfg['w'], cfg['h'], cfg['tb1'], cfg['dur1'], 0, gop) + lo,
        22: (cfg['w'], cfg['h'], cfg['tb2'], cfg['dur2'], 0, gop) + hi,
        23: (cfg['w'], cfg['h'], cfg['tb2'], cfg['dur2'], 0, gop) + lo,
    }
    for n, new in new_rows.items():
        o = row_offset(n)
        old = source[o:o + REC]
        struct.pack_into('<2H6I', out, o, *new)
        allowed.update(range(o, o + REC))
        changes.append(dict(file_offset='0x%X' % o, address='%#010x' % (BASE + o), old=old.hex(),
                            new=bytes(out[o:o + REC]).hex(), what='строка %d таблицы видеорежимов' % n))

    for address, old, new, what in code_edits(cfg['size_code'], cfg['rate_pal'], cfg['rate_ntsc']):
        o = address - BASE
        if source[o:o + len(old)] != old:
            raise ValueError('По %#010x не те старые байты: %s' % (address, source[o:o + len(old)].hex()))
        out[o:o + len(new)] = new
        allowed.update(range(o, o + len(new)))
        changes.append(dict(file_offset='0x%X' % o, address='%#010x' % address, old=old.hex(),
                            new=new.hex(), what=what))

    out += binascii.crc_hqx(out, 0).to_bytes(2, 'big')
    candidate = bytes(out)
    if binascii.crc_hqx(candidate, 0) != 0:
        raise ValueError('Остаток CRC результата не 0')
    diff = {i for i, (x, y) in enumerate(zip(source, candidate)) if x != y}
    if not diff <= allowed:
        raise ValueError('Изменились неожиданные байты')
    return candidate, changes, new_rows


def listing(buf, address, size):
    if capstone is None:
        return ['(capstone нет)']
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    return ['    %#010x: %-8s %s' % (i.address, i.mnemonic, i.op_str)
            for i in md.disasm(buf[address - BASE:address - BASE + size], address)]


def main():
    ap = argparse.ArgumentParser(description='Параметризованная сборка строк 20-23 (раунд B4a).')
    ap.add_argument('--source', required=True, type=Path)
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--name', required=True)
    ap.add_argument('--w', type=int, default=3840)
    ap.add_argument('--h', type=int, default=2560)
    ap.add_argument('--tb1', type=int, default=24000, help='время частоты строк 20/21')
    ap.add_argument('--dur1', type=int, default=1001, help='длительность кадра строк 20/21')
    ap.add_argument('--tb2', type=int, default=25000)
    ap.add_argument('--dur2', type=int, default=1000)
    ap.add_argument('--rate-ntsc', type=int, default=4, help='код частоты -> строки 20/21')
    ap.add_argument('--rate-pal', type=int, default=3, help='код частоты -> строки 22/23')
    ap.add_argument('--gop-n', type=int, default=12)
    ap.add_argument('--gop-m', type=int, default=1)
    ap.add_argument('--max-hi', type=float, default=180)
    ap.add_argument('--avg-hi', type=float, default=150)
    ap.add_argument('--max-lo', type=float, default=None, help='Normal максимум (по умолчанию половина High)')
    ap.add_argument('--avg-lo', type=float, default=None)
    ap.add_argument('--size-code', type=int, default=3)
    a = ap.parse_args()
    cfg = dict(w=a.w, h=a.h, tb1=a.tb1, dur1=a.dur1, tb2=a.tb2, dur2=a.dur2,
               rate_ntsc=a.rate_ntsc, rate_pal=a.rate_pal,
               gop_n=a.gop_n, gop_m=a.gop_m,
               max_hi=a.max_hi, avg_hi=a.avg_hi,
               max_lo=a.max_lo if a.max_lo is not None else a.max_hi / 2,
               avg_lo=a.avg_lo if a.avg_lo is not None else a.avg_hi / 2,
               size_code=a.size_code)
    source = a.source.read_bytes()
    candidate, changes, new_rows = build(source, cfg)
    out_path = a.out_dir / a.name
    if out_path.exists():
        raise SystemExit('Файл %s уже существует' % out_path)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    say('Сборка %s: %dx%d, tb %d/%d и %d/%d, коды частоты pal=%d ntsc=%d, GOP M=%d N=%d, '
        'битрейт %g/%g и %g/%g Мбит/с' % (a.name, a.w, a.h, a.tb1, a.dur1, a.tb2, a.dur2,
                                          a.rate_pal, a.rate_ntsc, a.gop_m, a.gop_n,
                                          a.max_hi, a.avg_hi, cfg['max_lo'], cfg['avg_lo']))
    say('  SHA-256: %s' % hashlib.sha256(candidate).hexdigest())
    for n in range(20, 24):
        say('  %2d %#010x  было: %s' % (n, BASE + row_offset(n), fmt_row(source, n)))
        say('                 станет: %s' % fmt_row(candidate, n))
    say('Листинг обработчика:')
    say('\n'.join(listing(candidate, 0x103543A6, 0x1E)))
    out_path.write_bytes(candidate)
    (a.out_dir / (a.name + '.diff.json')).write_text(
        json.dumps(dict(source_sha256=hashlib.sha256(source).hexdigest(),
                        result_sha256=hashlib.sha256(candidate).hexdigest(), cfg=cfg,
                        changes=changes), indent=1, ensure_ascii=False), encoding='utf-8')
    (a.out_dir / (a.name + '.diff.txt')).write_text('\n'.join(LINES) + '\n', encoding='utf-8')
    say('Записано: %s' % out_path)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as e:
        print('ОШИБКА: %s' % e, file=sys.stderr)
        sys.exit(1)
