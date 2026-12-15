# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only register dump from a Z50 running S70L (stock firmware, USB working), for the Linux bring-up.

  python z50_linux_dump.py identify
  python z50_linux_dump.py dump OUTDIR [--stage core|wide|all]

Mode dial on VIDEO (the S70R gate needs D1A6 = 1). Only FEE1/FEE2 and GetDevicePropValue are sent.
Blocks are read in priority order; every 16-byte read is appended to OUTDIR/<name>.bin and the progress
JSON is rewritten after each block, so a stall still leaves everything read before it.
"""
import argparse, hashlib, json, sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\tools\z50_usb')
from z50_ptp import WpdCamera
import z50_debug as dbg

S70L_RANGES = ((0x04000000, 0x04010000), (0x04200000, 0x04300000), (0x10000000, 0x10020000),
               (0x28000000, 0x28010000), (0x2a100000, 0x2a110000), (0x2aa00000, 0x2aa40000),
               (0x2b000000, 0x2b300000),
               (0x20000000, 0x20160000), (0x20180000, 0x202c0000), (0x202d0000, 0x20380000))

# (name, address, length): known registers first, then whole pages, then sparse probes
CORE = [('usb_ctrl_2b10', 0x2b100000, 0x40), ('exiu_2b00', 0x2b000000, 0x40), ('unit_2b20', 0x2b200000, 0x300),
        ('gpio_04281', 0x04281000, 0x100), ('gpio_04282', 0x04282000, 0x100),
        ('usb_glue', 0x2aa20000, 0x100), ('usb_glue_800', 0x2aa20800, 0x40), ('usb_phy', 0x2aa31000, 0x100),
        ('dwc3_global', 0x2aa0c100, 0x100), ('dwc3_device', 0x2aa0c700, 0x40),
        ('sd_gate', 0x28000000, 0x40), ('sd_bridge', 0x2a100200, 0x40),
        ('sys_04250', 0x04250000, 0x1000), ('sys_04264', 0x04264000, 0x1000), ('sys_04266', 0x04266000, 0x100),
        ('sys_0426c', 0x0426c000, 0x1000), ('sys_0426f', 0x0426f000, 0x100), ('sys_04280', 0x04280000, 0x100),
        ('gpio_04281_full', 0x04281000, 0x1000), ('sys_04287', 0x04287000, 0x100)]
WIDE = ([('loader_10000000', 0x10000000, 0x20000), ('sram_04000000', 0x04000000, 0x10000)]
        + [('sparse_042_%03x' % (p >> 12 & 0xfff), p, 0x40) for p in range(0x04200000, 0x04300000, 0x1000)]
        + [('sparse_20_%04x' % (blk >> 16), blk, 0x40) for blk in range(0x20000000, 0x20380000, 0x10000)
           if not (0x20160000 <= blk < 0x20180000 or 0x202c0000 <= blk < 0x202d0000)])


def run(args):
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    report = dict(schema=1, kind='s70l_linux_dump', started=datetime.now(timezone.utc).isoformat(), blocks=[])
    path = out / 'dump.json'
    save = lambda: path.write_text(json.dumps(report, indent=1), encoding='utf8')
    camera = WpdCamera(device_id=args.device, require_vid='vid_04b0&pid_0444')
    with camera:
        report['camera'] = camera.device_info()
        client = dbg.DebugClient(camera)
        client.extra_ranges = S70L_RANGES
        report['debugger'] = client.probe()
        print('debugger', report['debugger'])
        report['d1a6'] = client.property(0xd1a6)
        save()
        if args.command == 'identify':
            return 0
        rows = (CORE if args.stage == 'core' else WIDE if args.stage == 'wide' else
                [r for r in WIDE if r[0].startswith('sparse_20')] if args.stage == 'disp' else CORE + WIDE)
        for name, addr, length in rows:
            f = out / f'{name}.bin'
            if f.exists() and f.stat().st_size == length:
                continue
            entry = dict(name=name, address=hex(addr), length=length, t0=time.time()); report['blocks'].append(entry); save()
            data = bytearray()
            with f.open('wb') as s:
                for off in range(0, length, 16):
                    d = client.words(addr + off)
                    s.write(d); s.flush(); data += d
            entry.update(done=True, seconds=round(time.time() - entry['t0'], 1), sha256=hashlib.sha256(data).hexdigest())
            if length <= 0x300:
                entry['words'] = {hex(addr + i): hex(int.from_bytes(data[i:i + 4], 'little')) for i in range(0, len(data), 4)}
            save()
            print(f'{name:22} {addr:#010x} {length:#7x} ok {entry["seconds"]}s')
    report['finished'] = datetime.now(timezone.utc).isoformat(); save()
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=('identify', 'dump'))
    p.add_argument('out', nargs='?', default='s70l-dump')
    p.add_argument('--stage', choices=('core', 'wide', 'all', 'disp'), default='core')
    p.add_argument('--device')
    sys.exit(run(p.parse_args()))


if __name__ == '__main__':
    main()
