# SPDX-License-Identifier: GPL-3.0-or-later
"""Э7 (TZ-S109): 12-row residue beat periods against the vertical step.

Camera facts (AGENTS 2026-11-04, filter sweep on S96/S98, flat wall):
  [К] A ~0.4 %-of-level row-gain residue with a 12-SENSOR-row pattern is
      present in every open-gate build (starts 14/26/38/50 all show it) and
      its period measured in CODED rows depends on the T2 step:
        13/8 -> 7.14,  3/2 -> 7.71,  7/5 -> 8.27.
  [К] Stock 4K (S99) shows NEITHER 7.14 nor 8.27: the pattern itself belongs
      to the open-gate chain, not to the step.
  [К] Horizontal period 28 columns appears only with the narrow T1 (3446)
      and survives every encoder width tried; T1 4000 removes it (S98).

Model: a 12-row pattern compressed by the T2 step and then by the fixed
2236 -> 2160 final scale lands at
    coded_period = 12 * den / num * (2160 / 2236)
which reproduces all three camera periods within 0.02 rows:
    13/8 -> 7.13,  3/2 -> 7.73,  7/5 -> 8.28.
The lab never explains WHY the 12-row gain exists (unknown per S101/S108);
it reproduces the measured beat geometry only.
"""
from pathlib import Path
import argparse
import json

ROOT = Path(__file__).resolve().parents[1]

PATTERN_ROWS = 12          # sensor rows per pattern period (camera)
FINAL_SRC_ROWS = 2236      # ISP crop height feeding the final scale
FINAL_OUT_ROWS = 2160      # coded rows

# Camera anchors: (num, den, measured period, evidence)
EVIDENCE = [
    (13, 8, 7.14, 'S94..S108 T2 13/8, residue 0.37-0.55'),
    (3, 2, 7.71, 'S96 filter sweep, Z6 3/2 T2'),
    (7, 5, 8.27, 'S96/S98/S108, Nikon 7/5 T2; separate fixed-8.27 residue shares the value'),
]


def coded_period(num, den, pattern_rows=PATTERN_ROWS,
                 src_rows=FINAL_SRC_ROWS, out_rows=FINAL_OUT_ROWS):
    """Beat period of a pattern_rows-period gain, measured in coded rows."""
    if not num or not den:
        raise ValueError('step num/den must be non-zero')
    return pattern_rows * den / num * (out_rows / src_rows)


def horizontal_28_present(t1_out_width):
    """Camera table: period-28 column pattern exists iff T1 output is narrow.

    Measured: T1 3446 -> present (0.70-0.82); T1 4000 -> absent (S98).
    Values other than the measured pair are 'unknown'.
    """
    if t1_out_width == 3446:
        return True
    if t1_out_width == 4000:
        return False
    return None


def report():
    cases = []
    for num, den, measured, evidence in EVIDENCE:
        model = round(coded_period(num, den), 2)
        cases.append({'step': f'{num}/{den}', 'model_period': model,
                      'camera_period': measured,
                      'abs_error': round(abs(model - measured), 3),
                      'evidence': evidence})
    return {'schema': 1,
            'rule': 'coded_period = 12*den/num * 2160/2236',
            'scope': 'beat geometry of the camera-measured 12-row residue; '
                     'the cause of the residue is unknown and not modeled',
            'stock_reference': {'period_present': False,
                                'evidence': 'S99 stock 4K: no 7.14, no 8.27'},
            'horizontal': {'period_28_at_t1_3446': True, 'period_28_at_t1_4000': False,
                           'evidence': 'S96 filter sweep + S98'},
            'cases': cases,
            'max_abs_error': max(c['abs_error'] for c in cases)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=ROOT / 'reports/grid-beat-lab.json')
    a = p.parse_args()
    data = report()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'max_abs_error': data['max_abs_error'],
                      'periods': {c['step']: c['model_period'] for c in data['cases']}}))


if __name__ == '__main__':
    raise SystemExit(main())
