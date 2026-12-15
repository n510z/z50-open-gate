# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only stock read of the 0x042xxxxx pages that were readable under SAPP (linux-r21 scan),
0x40 bytes per page.   python z50_sys_dump5.py OUTDIR"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import z50_linux_dump as z

pages = [int(x, 16) for x in (Path(__file__).resolve().parent / 'safe042.txt').read_text().split()]
z.CORE[:] = [('syspg_%08x' % p, p, 0x40) for p in pages]
sys.argv = [sys.argv[0], 'dump', sys.argv[1] if len(sys.argv) > 1 else 'sys-dump5', '--stage', 'core']
z.main()
