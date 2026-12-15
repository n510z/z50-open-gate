# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only stock page-head read of 0x04290000-0x042fffff (hangs under SAPP).   python z50_sys_dump7.py OUTDIR"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import z50_linux_dump as z

z.CORE[:] = [('syspg_%08x' % p, p, 0x40) for p in range(0x04290000, 0x04300000, 0x1000)]
sys.argv = [sys.argv[0], 'dump', sys.argv[1] if len(sys.argv) > 1 else 'sys-dump7', '--stage', 'core']
z.main()
