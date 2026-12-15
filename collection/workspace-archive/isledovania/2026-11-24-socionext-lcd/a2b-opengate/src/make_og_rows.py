#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_og_rows.py - рецепт и сборка патча «строки 20-23 -> 3:2 3840x2560» для EG Nikon Z50 C 2.60.

ТОЛЬКО ДЛЯ ПОЛЬЗОВАТЕЛЯ. Скрипт не прошивает камеру, не пишет на карту и не трогает исходный
образ: он читает стоковый модуль EG и создаёт его изменённую КОПИЮ в заданной папке.

Что меняется (адреса виртуальные, база образа 0x10020000; смещение в файле = адрес - 0x10020000):

1. Таблица видеорежимов 0x106459CC, записи по 0x1C байт. Строки 20-23 - это 1280x720 60p/50p,
   которых в меню Z50 нет. Они заменяются записями 3:2:

     строка  адрес        было                     станет
     20      0x10645BFC  1280x720 59.94p High      3840x2560 23.976p High   (M=1, N=12)
     21      0x10645C18  1280x720 59.94p Normal    3840x2560 23.976p Normal
     22      0x10645C34  1280x720 50p High         3840x2560 25p High
     23      0x10645C50  1280x720 50p Normal       3840x2560 25p Normal

   Битрейты по умолчанию: High 180/150 Мбит/с (максимум/средний), Normal - половина (90/75),
   как у стока (144/120 и 72/60). 180 Мбит/с - величина, проверенная нашими сборками.

2. Селектор 0x103542DC, 10 байт кода:
     0x103542EC: 02 2C  (cmp r4, #2)  -> 03 2C  (cmp r4, #3)
     0x103543A6: 13 B1 01 2B 05 D0 06 E0
                  (cbz r3; cmp r3,#1; beq; b default)
               -> 03 2B 06 D0 04 2B 06 D1
                  (cmp r3,#3; beq путь_25p; cmp r3,#4; bne default)
   После этого код размера 3 даёт: частота 4 (23.976p) -> строки 20/21, частота 3 (25p) ->
   строки 22/23, любая другая частота -> строка 6, как у стока для нерасписанных входов.
   Код размера 2 теперь не расписан и тоже даёт строку 6 (в стоке он давал 20-23).
   Размеры 0 и 1 не меняются.

3. Контрольная сумма модуля: последние 2 байта так, чтобы остаток CRC-16/X.25 (crc_hqx)
   по всему модулю был 0; байты записываются старшим вперёд - так же, как в патче
   Aristyo2006 z50-HighBitrate (patch.py:93-96).

Чего этот патч НЕ делает: он не создаёт пункт меню и ничего не заставляет выдавать код
размера 3. Пока вышестоящий код не передал в селектор (3, частота, качество), камера
ведёт себя как сток. Геометрию тракта (окно сенсора, ресайзер, кодер) он тоже не задаёт -
это рецепт c2.py из mv10\\docs\\25-OPEN-GATE-TALL-CLEAN-RU.md.

Запуск (python -I):
  python -I make_og_rows.py --source <z50-eg-stock.bin> --out-dir <dir>
                            [--max-mbps 180 --avg-mbps 150]
Проверка результата исполнением:
  python -I test_selector_unicorn.py --image <out>\\eg1630_026000.og-rows.bi --label og-rows
        --model ogrows --out-dir <dir>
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

# (адрес, старые байты, новые байты, что это)
HANDLER_EDIT = (
    0x103543A6, bytes.fromhex('13B1012B05D006E0'), bytes.fromhex('032B06D0042B06D1'),
    'обработчик: cbz r3; cmp r3,#1; beq; b default -> cmp r3,#3; beq (25p); cmp r3,#4; bne default (24p)')


def code_edits(size_code):
    """Правки кода под выбранный код размера (1..255, кроме 2: 0 и 1 заняты 4K и 1080p)."""
    if not 3 <= size_code <= 255:
        raise ValueError('Код размера должен быть 3..255: 0 и 1 заняты (4K, 1080p), 2 - штатные 720p')
    return (
        (0x103542EC, bytes([0x02, 0x2C]), bytes([size_code, 0x2C]),
         'селектор: cmp r4,#2 -> cmp r4,#%d (код размера %d заходит в обработчик строк 20-23)'
         % (size_code, size_code)),
        HANDLER_EDIT,
    )

try:
    import capstone
except Exception:  # capstone необязателен: без него листинг пропускается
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
    fps = tb / dur if dur else 0.0
    return (w, h, tb, dur, zero, gop & 0xFFFF, gop >> 16, mx, avg, fps)


def fmt_row(buf, n):
    w, h, tb, dur, zero, m, nn, mx, avg, fps = decode(buf, n)
    return '%4dx%-4d tb=%-6d dur=%-4d M=%d N=%-3d max=%6.0f avg=%6.0f Мбит/с (%.2f к/с)' % (
        w, h, tb, dur, m, nn, mx / 1e6, avg / 1e6, fps)


def build(source, max_mbps, avg_mbps, size_code=3):
    if len(source) != SOURCE_SIZE:
        raise ValueError('Неожиданный размер входа: %d байт; ожидалось %d' % (len(source), SOURCE_SIZE))
    sha = hashlib.sha256(source).hexdigest()
    if sha != SOURCE_SHA256:
        raise ValueError('Вход - не стоковый EG Z50 C 2.60 (SHA-256 %s)' % sha)
    if binascii.crc_hqx(source, 0) != 0:
        raise ValueError('Остаток CRC стокового модуля не 0')
    if not (0 < avg_mbps <= max_mbps <= 400):
        raise ValueError('Битрейт: 0 < средний <= максимум <= 400 Мбит/с')

    out = bytearray(source[:-2])
    allowed = set(range(len(source) - 2, len(source)))
    changes = []

    # 1. строки 20-23
    hi = (max_mbps * 1_000_000, avg_mbps * 1_000_000)
    lo = (max_mbps * 500_000, avg_mbps * 500_000)
    new_rows = {
        20: (3840, 2560, 24000, 1001, 0, (12 << 16) | 1) + hi,
        21: (3840, 2560, 24000, 1001, 0, (12 << 16) | 1) + lo,
        22: (3840, 2560, 25000, 1000, 0, (12 << 16) | 1) + hi,
        23: (3840, 2560, 25000, 1000, 0, (12 << 16) | 1) + lo,
    }
    for n, new in new_rows.items():
        o = row_offset(n)
        old = source[o:o + REC]
        w, h = struct.unpack_from('<2H', source, o)
        if (w, h) != (1280, 720):
            raise ValueError('Строка %d по %#010x не 1280x720, а %dx%d: это не стоковая таблица'
                             % (n, BASE + o, w, h))
        struct.pack_into('<2H6I', out, o, *new)
        allowed.update(range(o, o + REC))
        changes.append(dict(file_offset='0x%X' % o, address='%#010x' % (BASE + o), old=old.hex(),
                            new=bytes(out[o:o + REC]).hex(), what='строка %d таблицы видеорежимов' % n))

    # 2. код селектора
    for address, old, new, what in code_edits(size_code):
        o = address - BASE
        if source[o:o + len(old)] != old:
            raise ValueError('По %#010x не те старые байты: %s (ожидалось %s)'
                             % (address, source[o:o + len(old)].hex(), old.hex()))
        out[o:o + len(new)] = new
        allowed.update(range(o, o + len(new)))
        changes.append(dict(file_offset='0x%X' % o, address='%#010x' % address, old=old.hex(),
                            new=new.hex(), what=what))

    # 3. CRC модуля
    out += binascii.crc_hqx(out, 0).to_bytes(2, 'big')
    candidate = bytes(out)
    if binascii.crc_hqx(candidate, 0) != 0:
        raise ValueError('Остаток CRC результата не 0')
    diff = {i for i, (a, b) in enumerate(zip(source, candidate)) if a != b}
    if not diff <= allowed:
        raise ValueError('Изменились неожиданные байты: %s' % sorted(diff - allowed)[:16])
    return candidate, changes, new_rows


def listing(buf, address, size):
    if capstone is None:
        return ['(capstone не установлен - листинг пропущен)']
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    res = []
    for ins in md.disasm(buf[address - BASE: address - BASE + size], address):
        res.append('    %#010x: %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    return res


def main():
    ap = argparse.ArgumentParser(description='Сборка копии EG Z50 C 2.60 со строками 20-23 = 3:2 3840x2560.')
    ap.add_argument('--source', required=True, type=Path, help='стоковый eg1630_026000.bi')
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--name', default='eg1630_026000.og-rows.bi')
    ap.add_argument('--max-mbps', type=int, default=180)
    ap.add_argument('--avg-mbps', type=int, default=150)
    ap.add_argument('--size-code', type=int, default=3,
                    help='код размера, который будет получать строки 20-23 (по умолчанию 3)')
    a = ap.parse_args()
    source = a.source.read_bytes()
    candidate, changes, new_rows = build(source, a.max_mbps, a.avg_mbps, a.size_code)
    out_path = a.out_dir / a.name
    if out_path.exists():
        raise SystemExit('Файл %s уже существует; скрипт ничего не перезаписывает' % out_path)
    a.out_dir.mkdir(parents=True, exist_ok=True)

    say('Патч «строки 20-23 -> 3:2 3840x2560» (Z50 C 2.60, только модуль EG)')
    say('  исходник: %s' % a.source)
    say('    размер %d, SHA-256 %s, остаток CRC 0' % (len(source), hashlib.sha256(source).hexdigest()))
    say('  результат: %s' % out_path)
    say('    размер %d, SHA-256 %s, остаток CRC 0' % (len(candidate), hashlib.sha256(candidate).hexdigest()))
    say('')
    say('Строки 20-23: было -> станет')
    for n in range(20, 24):
        say('  %2d %#010x' % (n, BASE + row_offset(n)))
        say('       было:   ' + fmt_row(source, n))
        say('       станет: ' + fmt_row(candidate, n))
    say('')
    say('Код селектора: было -> станет')
    for address, old, new, what in code_edits(a.size_code):
        say('  %#010x (файл 0x%X): %s -> %s' % (address, address - BASE, old.hex(' '), new.hex(' ')))
        say('      ' + what)
    say('')
    say('Листинг обработчика после патча (0x103543A6, 30 байт):')
    for line in listing(candidate, 0x103543A6, 0x1E):
        say(line)
    say('')
    say('Полный список отличий от стока (%d участков, %d байтов; ещё 2 байта CRC):' % (
        len(changes), sum(1 for x, y in zip(source, candidate) if x != y)))
    for c in changes:
        say('  файл %-9s адрес %-12s %s' % (c['file_offset'], c['address'], c['what']))
    say('')
    say('  old -> new (hex):')
    for c in changes:
        say('    %-12s %s -> %s' % (c['address'], c['old'], c['new']))
    say('')
    say('ВНИМАНИЕ: код размера 3 встречается в данных стока рядом с таблицей (частота, размер):'
         ' 0x11DCBF50 = 04 03 04 00 04 01 04 03. Какой режим его выдаёт, не установлено.') if a.size_code == 3 else None
    say('ВНИМАНИЕ: это не прошиваемый контейнер, а только модуль EG. На камере не проверялось.')
    say('Пункт меню и код размера 3 этот патч не создаёт; без них поведение = сток.')
    out_path.write_bytes(candidate)
    (a.out_dir / (a.name + '.diff.json')).write_text(
        json.dumps(dict(source_sha256=hashlib.sha256(source).hexdigest(),
                        result_sha256=hashlib.sha256(candidate).hexdigest(),
                        result=str(out_path), max_mbps=a.max_mbps, avg_mbps=a.avg_mbps, size_code=a.size_code,
                        changes=changes), indent=1, ensure_ascii=False), encoding='utf-8')
    (a.out_dir / (a.name + '.diff.txt')).write_text('\n'.join(LINES) + '\n', encoding='utf-8')
    say('')
    say('Записано: %s' % out_path)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as e:
        print('ОШИБКА: %s' % e, file=sys.stderr)
        sys.exit(1)
