# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only: DWC3 event-buffer / FIFO / endpoint registers from a Z50 running S70L (stock USB working).
Answers whether the stock firmware's GEVNTADR (0x2aa0c400) reads back (Linux under SAPP reads 0).

  python z50_usb_dump2.py OUTDIR
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import z50_linux_dump as z

z.CORE[:] = [('dwc3_evbuf_c400', 0x2aa0c400, 0x40), ('dwc3_epcmd_c800', 0x2aa0c800, 0x80),
             ('dwc3_c200', 0x2aa0c200, 0x200), ('dwc3_dev_c700', 0x2aa0c700, 0x100),
             ('dwc3_global2', 0x2aa0c100, 0x100), ('lcd_2014c000_2', 0x2014c000, 0x100)]
sys.argv = [sys.argv[0], 'dump', sys.argv[1] if len(sys.argv) > 1 else 'usb-dump2', '--stage', 'core']
z.main()
