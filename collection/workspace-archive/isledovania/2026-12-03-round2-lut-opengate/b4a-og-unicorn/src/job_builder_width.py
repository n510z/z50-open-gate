#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""job_builder_width.py - настоящий построитель задания финального скейлера 0x1012A2D6
на Unicorn для ширин 4096/4224 (и контроля 3840).

Обёртка над s125_scaler_probe.job_builder (оригинал не изменяется): дескриптор
приёмника строится родным аксессором 0x101271C4 с подменённой шириной, источник -
синтетическая фикстура 3976x2652. Смотрю: слова коэффициентов, шаги, команда.
Не утверждает, что маршрут записи использует этот построитель (см. s125: wiring synthetic).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, r'Z:\proshivka\emulator\tools')
import s125_scaler_probe as sp


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--image', required=True, type=Path)
    ap.add_argument('--widths', default='3840,3856,4096,4224,4800')
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args()
    image = a.image.read_bytes()
    rows = []
    for w in (int(x) for x in a.widths.split(',')):
        for aspect in (1, 0):
            r = sp.job_builder(image, w, aspect)
            r = dict(width=w, aspect=aspect, outcome=r.get('outcome'),
                     horizontal_step=r.get('horizontal_step'), vertical_step=r.get('vertical_step'),
                     coefficient_words=r.get('coefficient_words'), command_hex=r.get('command_hex'),
                     error=r.get('error'))
            rows.append(r)
            print('ширина %4d aspect %d: %s шаги %s/%s коэффициенты %s команда %s %s'
                  % (w, aspect, r['outcome'], r['horizontal_step'], r['vertical_step'],
                     r['coefficient_words'], r['command_hex'], r['error'] or ''))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding='utf-8')
    print('saved', a.out)


if __name__ == '__main__':
    main()
