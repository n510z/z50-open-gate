# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE2 collector -> out/SNAKE.NKA (runs from the Apps line of the S138+ loader in video mode).
The firmware signature (hook bytes at 0x10053884) and the ring capacity come from the firmware manifest."""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, r'Z:\proshivka\emulator\tools')
import build_nka as nka


def build():
    manifest = json.loads((ROOT / 'out' / 'EG1630XV.json').read_text(encoding='utf-8'))
    hook = next(e for e in manifest['edits'] if int(e['offset'], 16) == 0x10053884 - 0x10020000)
    w0, w1 = struct.unpack('<2I', bytes.fromhex(hook['replacement_hex'])[:8])
    text = (ROOT / 'collector.c').read_text(encoding='utf-8')
    text = text.replace('@HOOK0@', hex(w0)).replace('@HOOK1@', hex(w1))
    text = text.replace('@CAPACITY@', str(manifest['ring']['capacity']))
    work = ROOT / 'out' / 'collector.gen.c'
    work.write_text(text, encoding='utf-8')
    nka.APPS['usbtrace2'] = ([work], 'trace_main', 'USBTRACE2')
    data, info = nka.build_app('usbtrace2')
    (ROOT / 'out' / 'SNAKE.NKA').write_bytes(data)
    return data, info, (w0, w1)


if __name__ == '__main__':
    data, info, sig = build()
    print(info, [hex(x) for x in sig])
