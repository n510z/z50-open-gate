# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only page-head scan (first 0x40 bytes of every 4 KiB page) of the USB and 0x2B0x areas on S70L.
  python z50_usb_dump3.py OUTDIR"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import z50_linux_dump as z

rows = [('usbpg_%08x' % p, p, 0x40) for p in range(0x2aa00000, 0x2aa40000, 0x1000)]
rows += [('b2pg_%08x' % p, p, 0x40) for p in range(0x2b000000, 0x2b300000, 0x1000)]
z.CORE[:] = rows
sys.argv = [sys.argv[0], 'dump', sys.argv[1] if len(sys.argv) > 1 else 'usb-dump3', '--stage', 'core']
z.main()
