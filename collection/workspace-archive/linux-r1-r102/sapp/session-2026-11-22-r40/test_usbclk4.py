
"""Compiled USBCLK4 tested against the existing mocked firmware services. Not a camera test."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'session-2026-11-22'))
import test_usbclk as old
old.APP=Path(__file__).resolve().parent
app=old.build()
for options in ({'press':'menu'}, {'press':'ok','up_wait':40}, {'press':'ok','up_wait':40,'busy_until':4000}):
 m=old.ClkMachine(app,**options)
 assert m.run()==0x600d
 text=m.card['A:\\USBCLK.TXT'.replace('\\\\','\\')].decode()
 assert 'USBCLK 4' in text and '== END' in text
 assert m.mmio_writes==[],m.mmio_writes
 assert 'BIT TEST' not in text
 if options.get('up_wait'): assert 'EVENT BUFFER SET at ms' in text
 if options.get('busy_until'): assert 'SAVED AFTER' in text
 print('PASS read-only trace/save',options)
