#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ram_probe.py — coordinator probe (2026-12-04): read the menu engine's RAM structures of WO in QEMU.

Recipe as emu_watch.py / M3 menu_probe.py: WO firmware, SD snapshot, camera_status_env + lens ack +
calibration NOR + paired TG, checkpoint 0x10035708. Read-only for the guest: memory reads only.
Output: JSON on local disk (Z50_SESSION_DIR must be local).

  python -I -B -X utf8 ram_probe.py --settle 40 --out C:\\tmp\\z50-r3\\work\\coord\\ram-probe.json
"""
import argparse
import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_EMULATOR = Path(r'Z:\proshivka\emulator\emulator')
DEFAULT_FIRMWARE = Path(r'Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN')
DEFAULT_SD = Path(r'C:\tmp\z50-r3\work\m3-qemu-menus\sd-lab-copy.img')
LOCAL_TEMP = Path(r'C:\Users\admin\AppData\Local\Temp')
CHECKPOINT = 0x10035708

SLOT_TABLE = 0xc201d9c8
DESCRIPTORS = {'size 0xd5': 0xc187bd40, 'quality 0xd6': 0xc187bd58, 'movie root 0xd1': 0xc187faa8,
               'my-menu? 0x13d': 0xc187a738, 'placeholders 0x125': 0xc187c4c0, 'playback 0x255': 0xc187e338,
               'custom 0x2bb': 0xc187b0f8}
OBJECTS = {'MENU_OBJECT': 0xc1833138, 'QUALITY_OBJECT': 0xc1839ba8}


def qemu_running():
    names = []
    for exe in ('qemu-system-arm.exe', 'qemu-system-arm-frame-scene.exe'):
        r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + exe, '/NH'], capture_output=True)
        text = r.stdout.decode('mbcs', errors='replace')
        names += [line.split()[0] for line in text.splitlines() if 'qemu-system' in line.lower()]
    return names


def words(session, at, n):
    raw = session.remote.memory(at, 4 * n)
    return list(struct.unpack('<%dI' % n, raw))


def text_at(session, ptr, n=52):
    try:
        raw = session.remote.memory(ptr, n)
    except Exception as exc:  # noqa: BLE001
        return 'error %s' % exc
    return raw.hex(), raw.split(b'\0')[0].decode('cp1251', errors='replace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--emulator-dir', type=Path, default=DEFAULT_EMULATOR)
    ap.add_argument('--firmware', type=Path, default=DEFAULT_FIRMWARE)
    ap.add_argument('--sd-image', type=Path, default=DEFAULT_SD)
    ap.add_argument('--session-root', type=Path, default=None)
    ap.add_argument('--settle', type=float, default=40.0)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--allow-concurrent', action='store_true',
                    help='run even if another QEMU is running (only for read-only checks; timings are not representative)')
    a = ap.parse_args()
    running = qemu_running()
    if running and not a.allow_concurrent:
        print('REFUSED: another QEMU is running: %s' % running)
        return 3
    session_root = a.session_root or (LOCAL_TEMP / 'a2emu' / ('ram-' + time.strftime('%H%M%S')))
    session_root.mkdir(parents=True, exist_ok=True)
    os.environ['Z50_SESSION_DIR'] = str(session_root)
    sys.path.insert(0, str(a.emulator_dir))
    import z50_input
    import boot_health
    import session_z50

    device_env = z50_input.camera_status_env()
    device_env['Z50_EXMCU_LENS_ACK'] = '1'
    device_env.update(boot_health.calibration_nor()[0])
    device_env.update(Z50_TG_PERIODIC_TEST='1', Z50_TG_PAIRED_TEST='1')
    report = dict(firmware=str(a.firmware), started=time.strftime('%Y-%m-%d %H:%M:%S'), reads=[],
                  concurrent_qemu=running)
    t0 = time.monotonic()
    session = session_z50.Session('a2emu-ram', firmware=a.firmware, device_env=device_env, sd_image=a.sd_image)
    try:
        session.run_to(CHECKPOINT, seconds=240)
        report['checkpoint_seconds'] = round(time.monotonic() - t0, 1)
        left = a.settle
        while left > 0:
            session.run_for(min(3.0, left))
            left -= 3.0
        state = boot_health.snapshot(session)
        report['state'] = {k: state.get(k) for k in ('power', 'pending_mask', 'setup_state')}
        report['state']['lcd'] = state.get('lcd')
        snap = dict(at_seconds=round(time.monotonic() - t0, 1), descriptors={}, slots={}, objects={}, tables={})
        for name, ad in DESCRIPTORS.items():
            try:
                snap['descriptors'][name] = ['%08x' % x for x in words(session, ad, 6)]
            except Exception as exc:  # noqa: BLE001
                snap['descriptors'][name] = 'error %s' % exc
        for slot in list(range(0x36, 0x43)) + [0, 1, 2, 0x353, 0x354, 992]:
            try:
                rec = words(session, SLOT_TABLE + slot * 12, 3)
                item = ['%08x' % x for x in rec]
                if 0xc0000000 <= rec[1] < 0xd0000000:
                    item.append(text_at(session, rec[1]))
                snap['slots']['%#x' % slot] = item
            except Exception as exc:  # noqa: BLE001
                snap['slots']['%#x' % slot] = 'error %s' % exc
        for name, ad in OBJECTS.items():
            try:
                obj = words(session, ad, 24)
                snap['objects'][name] = ['%08x' % x for x in obj]
                ctx = obj[10]                                     # +0x28
                if 0xc0000000 <= ctx < 0xd0000000:
                    snap['objects'][name + ' ctx'] = ['%08x' % x for x in words(session, ctx, 12)]
            except Exception as exc:  # noqa: BLE001
                snap['objects'][name] = 'error %s' % exc
        try:
            tabs = words(session, 0xc2011538, 7)
            snap['tables']['0xc2011538'] = ['%08x' % x for x in tabs]
            snap['tables']['nodes'] = {}
            for i, t in enumerate(tabs):
                if 0xc0000000 <= t < 0xd0000000:
                    snap['tables']['nodes']['%d' % i] = ['%08x' % x for x in words(session, t, 11)]
        except Exception as exc:  # noqa: BLE001
            snap['tables']['error'] = str(exc)
        try:
            snap['registry_flash_0xd5'] = ['%08x' % x for x in words(session, 0x11d471a0, 11)]
            snap['descriptor_flash_0xd5'] = ['%08x' % x for x in words(session, 0x11d8936c, 6)]
        except Exception as exc:  # noqa: BLE001
            snap['flash'] = 'error %s' % exc
        report['reads'].append(snap)
        report['outcome'] = 'completed'
    except Exception as exc:  # noqa: BLE001
        report.update(outcome='emulation_error', error='%s: %s' % (type(exc).__name__, exc))
    finally:
        try:
            session.close()
        except Exception as exc:  # noqa: BLE001
            report['close_error'] = str(exc)
        report['wall_seconds'] = round(time.monotonic() - t0, 1)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
        print('DONE', report.get('outcome'), report.get('error', ''), 'wall', report['wall_seconds'], flush=True)
        for k, v in report.get('reads', [{}])[0].get('descriptors', {}).items():
            print('DESC', k, v)
        for k, v in report.get('reads', [{}])[0].get('slots', {}).items():
            print('SLOT', k, v)
        for k, v in report.get('reads', [{}])[0].get('objects', {}).items():
            print('OBJ', k, v)
        print('TABLES', json.dumps(report.get('reads', [{}])[0].get('tables', {}), default=str)[:1500])
    return 0 if report.get('outcome') == 'completed' else 1


if __name__ == '__main__':
    sys.exit(main())
