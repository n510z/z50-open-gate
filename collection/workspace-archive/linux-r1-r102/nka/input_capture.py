"""Build the Nikon input recorder or compare its output with a Linux snapshot."""
import argparse
import json
import re
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out/input-capture-r1'
CONFIG = [base + offset for base in (0x2c0a0000, 0x2c0a0100)
          for offset in (8, 12, 16, 24, 28, 32, 52, 56, 60, 76)]
ROW = struct.Struct('<9I')


def build():
    sys.path.insert(0, str(HERE.parents[1] / 'emulator/tools'))
    import build_nka
    build_nka.APPS['input_capture'] = ([HERE/'input_capture.c'], 'input_capture_main', 'INPUT TRACE')
    image, _ = build_nka.build_app('input_capture')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'SNAKE.NKA').write_bytes(image)
    print(len(image), 'bytes')


def snapshot(port):
    import serial
    values = {}
    with serial.Serial(port, 115200, timeout=.1, write_timeout=2) as s:
        for addr in CONFIG:
            command = f'peek 0x{addr:08x}'
            s.write((command+'\n').encode())
            end = time.monotonic()+3
            reply = bytearray()
            while time.monotonic()<end:
                reply.extend(s.read(s.in_waiting or 1))
                if command.encode() in reply and reply.endswith(b'z50> '):
                    break
            match = re.search(fr'(?m)^{addr:08x}: ([0-9a-f]{{8}})'.encode(), reply)
            if not match:
                raise RuntimeError(f'no valid readback at {addr:08x}')
            values[f'{addr:08x}'] = int(match[1],16)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'linux-spi.json').write_text(json.dumps(values, indent=2))
    print(f'{len(values)} Linux register values saved')


def compare(path):
    data = path.read_bytes()
    if len(data)<16:
        raise ValueError('missing header')
    magic, version, complete, n = struct.unpack_from('<4I',data)
    if (magic,version)!=(0x31545049,1) or n>1000 or complete!=n//200:
        raise ValueError('invalid trace header')
    if len(data)==16 and n==0:
        print('Recorder started. First acquisition did not complete.')
        return
    start = 16+8*len(CONFIG)
    if len(data)!=start+n*ROW.size:
        raise ValueError('incomplete file')
    linux = json.loads((OUT/'linux-spi.json').read_text())
    for expected, (addr,val) in zip(CONFIG,struct.iter_unpack('<II',data[16:start])):
        if addr!=expected:
            raise ValueError('unexpected configuration register')
        other=linux[f'{addr:08x}']
        if other!=val:
            print(f'{addr:08x}: Nikon {val:08x} Linux {other:08x}')
    for phase in range((n+199)//200):
        rows=list(ROW.iter_unpack(data[start+phase*200*ROW.size:start+(phase+1)*200*ROW.size]))
        print(f'phase {phase+1}: {len(rows)} samples; keys {sorted({r[1] for r in rows})}; '
              f'touch-down {sum(bool(r[3]) for r in rows)}; '
              f'GPIO5 bit10 high {sum(bool(r[5]&0x400) for r in rows)}')
    print(f'{complete}/5 complete phases')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    cmd=p.add_subparsers(dest='action',required=True)
    cmd.add_parser('build')
    cmd.add_parser('linux').add_argument('port')
    cmd.add_parser('compare').add_argument('trace',type=Path)
    args=p.parse_args()
    if args.action=='build': build()
    elif args.action=='linux': snapshot(args.port)
    else: compare(args.trace)
