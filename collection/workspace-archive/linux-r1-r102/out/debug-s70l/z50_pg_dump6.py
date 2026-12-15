# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only stock read of whole 4 KiB USB / system control pages (same list as linux-r23 'z50: pg:'),
for the full stock/SAPP diff.   python z50_pg_dump6.py OUTDIR"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import z50_linux_dump as z

PG = [0x2b000000, 0x2b100000, 0x2b200000, 0x2aa0c000, 0x2aa20000, 0x2aa21000, 0x2aa22000, 0x2aa23000,
      0x2aa30000, 0x2aa31000, 0x2aa32000, 0x04200000, 0x04220000, 0x04230000, 0x04250000, 0x04251000,
      0x04264000, 0x04266000, 0x04268000, 0x0426a000, 0x0426c000, 0x0426f000, 0x04280000]
z.CORE[:] = [('pg_%08x' % p, p, 0x1000) for p in PG]
sys.argv = [sys.argv[0], 'dump', sys.argv[1] if len(sys.argv) > 1 else 'pg-dump6', '--stage', 'core']
z.main()
