#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""menu_probe3.py — M3 прогон 3: кто получил клавишу MENU и рисует ли меню вообще.

Известно из прогона 2 [Q]: путь клавиши доходит до обработчика «текущего приложения»
(0x10090f0a -> 0x1015c87a -> 0x10208d10(app, input), app=0xc1824ef8), но OPEN_MENU
(0x10208d02) и MENU_EVENT (0x1038449a) не вызываются, кадр не меняется.

Этот прогон:
  A. загрузка до экрана (как в прогоне 2);
  B. снять объект приложения 0xc1824ef8 (+0x4c = обработчик ввода, +0x30 = слот OPEN_MENU-обёртки),
     глобальный менеджер [0x1009127c] -> +0x8/+0xc/+0x14, APPCTL +0x134;
  C. найти [app+0x4c] в INDEX.csv, поставить брейкпоинт, нажать MENU, собрать попадания;
  D. прямой вызов OPEN_MENU(0xc1833138, 1) (как session_z50.main), кадр до/после, CURRENT_PAGE.
Выводы в лог JSONL; кадры PNG локально и на Z (это OSD эмулятора, не камеры).
"""
import argparse
import csv
import json
import os
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
DEFAULT_EMULATOR = Path(r'Z:\proshivka\emulator\emulator')
DEFAULT_FIRMWARE = Path(r'Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN')
DEFAULT_SD = HERE / 'sd-lab-copy.img'
Z_FRAMES = Path(r'Z:\proshivka\isledovania\2026-12-04-menu-ext\m3-qemu-menus\frames')
LOCAL_TEMP = Path(r'C:\Users\admin\AppData\Local\Temp')
CHECKPOINT = 0x10035708
APP_OBJ = 0xc1824ef8
MENU_OBJECT = 0xc1833138
OPEN_MENU = 0x10208d02
MENU_EVENT = 0x1038449a
CURRENT_PAGE = 0x1041e094
MGR_GLOBAL_LIT = 0x1009127c
INDEX = Path(r'Z:\proshivka\firewere\firmware\INDEX.csv')


def qemu_running():
    names = []
    for exe in ('qemu-system-arm.exe', 'qemu-system-arm-frame-scene.exe'):
        r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + exe, '/NH'], capture_output=True)
        text = r.stdout.decode('mbcs', errors='replace')
        names += [line.split()[0] for line in text.splitlines() if 'qemu-system' in line.lower()]
    return names


def index_lookup():
    out = {}
    with INDEX.open(encoding='utf-8', errors='replace') as f:
        for row in csv.DictReader(f):
            out[row['addr'].lower()] = row
    return out


class Probe:
    def __init__(self, session):
        self.s = session
        self.frames = Path(session.out) / 'frames'
        self.frames.mkdir(exist_ok=True)
        self.log_path = Path(session.out) / 'menu-probe3-log.jsonl'
        self.prev = None

    def log(self, record):
        record['t'] = round(time.monotonic(), 1)
        with self.log_path.open('a', encoding='utf-8') as f:
            f.write(json.dumps(record, default=str) + '\n')
        print(json.dumps(record, default=str)[:500], flush=True)

    def snap(self, name):
        ppm = self.s.graphics / 'gui-latest.ppm'
        if not ppm.is_file():
            self.log(dict(step=name, error='gui-latest.ppm missing'))
            return None
        local = self.frames / (name + '.ppm')
        shutil.copyfile(ppm, local)
        with Image.open(local) as im:
            rgb = im.convert('RGB')
            png = self.frames / (name + '.png')
            rgb.save(png)
            gray = rgb.convert('L')
            nonblack = sum(gray.histogram()[16:])
        item = dict(step=name, png=str(png), nonblack=nonblack,
                    sha256=hashlib_sha(local))
        if self.prev is not None:
            diff = ImageChops.difference(gray, self.prev)
            item['changed_vs_prev'] = sum(1 for v in diff.getdata() if v > 12)
        self.prev = gray
        try:
            shutil.copyfile(png, Z_FRAMES / (name + '.png'))
        except OSError as exc:
            item['z_copy_error'] = str(exc)[:120]
        self.log(item)
        return item

    def wait(self, seconds, chunk=2.0):
        left = seconds
        while left > 0:
            self.s.run_for(min(chunk, left))
            left -= chunk

    def words(self, address, count):
        return [hex(w) for w in struct.unpack('<%dI' % count,
                self.s.remote.memory(address, 4 * count))]


def hashlib_sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--emulator-dir', type=Path, default=DEFAULT_EMULATOR)
    ap.add_argument('--firmware', type=Path, default=DEFAULT_FIRMWARE)
    ap.add_argument('--sd-image', type=Path, default=DEFAULT_SD)
    args = ap.parse_args()

    running = qemu_running()
    if running:
        print('REFUSED: another QEMU is running: %s' % running)
        return 3
    for p in (args.emulator_dir, args.firmware, args.sd_image):
        if not p.exists():
            print('MISSING', p)
            return 2
    session_root = LOCAL_TEMP / 'a2emu' / ('menu3-' + time.strftime('%H%M%S'))
    session_root.mkdir(parents=True, exist_ok=True)
    os.environ['Z50_SESSION_DIR'] = str(session_root)
    sys.path.insert(0, str(args.emulator_dir))
    import z50_input
    import boot_health
    import session_z50

    device_env = z50_input.camera_status_env()
    device_env['Z50_EXMCU_LENS_ACK'] = '1'
    nor_env, _ = boot_health.calibration_nor()
    device_env.update(nor_env)
    device_env.update(Z50_TG_PERIODIC_TEST='1', Z50_TG_PAIRED_TEST='1')
    device_env['Z50_LCD_SCANOUT_TEST'] = '1'

    t0 = time.monotonic()
    session = session_z50.Session('a2emu-menu3', firmware=args.firmware, device_env=device_env,
                                  sd_image=args.sd_image)
    probe = Probe(session)
    probe.log(dict(step='start', session=str(session.out)))
    index = index_lookup()
    outcome = 'unknown'
    try:
        session.run_to(CHECKPOINT, seconds=240)
        probe.wait(14.0)
        up = False
        for i in range(12):
            sn = probe.snap('w%02d-wait' % i)
            probe.wait(5.0)
            if sn and sn.get('nonblack', 0) > 2000:
                up = True
                break
        probe.log(dict(step='screen', up=up))

        # B. кто есть кто
        g = struct.unpack('<I', session.remote.memory(MGR_GLOBAL_LIT, 4))[0]
        probe.log(dict(step='mgr-global', lit=hex(MGR_GLOBAL_LIT), g=hex(g),
                       g_words=probe.words(g, 10) if 0xc0000000 <= g < 0xd0000000 else None))
        probe.log(dict(step='app-object', obj=hex(APP_OBJ), words=probe.words(APP_OBJ, 0x24)))
        import z50_input as zi
        probe.log(dict(step='appctl', state=zi.power_state(session)))
        handler = struct.unpack('<I', session.remote.memory(APP_OBJ + 0x4c, 4))[0]
        row = index.get('%x' % (handler & ~1))
        probe.log(dict(step='input-handler', slot_4c=hex(handler),
                       index=(row['module'] + ' ' + row['name']) if row else 'not in index'))
        slot30 = struct.unpack('<I', session.remote.memory(APP_OBJ + 0x30, 4))[0]
        probe.log(dict(step='slot30-before', value=hex(slot30)))

        # C. клавиша MENU под брейкпоинтами: OPEN_MENU, MENU_EVENT, обработчик приложения
        import record_probe
        watch = {OPEN_MENU: 'OPEN_MENU', MENU_EVENT: 'MENU_EVENT',
                 (handler & ~1) or 2: 'app input handler'}
        def cap(r, regs):
            return dict(lr=regs['r14'], r0=regs['r0'], r1=regs['r1'], r2=regs['r2'],
                        r3=regs['r3'])
        down = zi.key_words(['menu'])
        probe.log(dict(step='press-observed', watch=[hex(k) for k in watch]))
        r0, store = zi.submit_state(session, down, observe=tuple(watch), capture=cap)
        probe.log(dict(step='press-r0', r0=hex(r0)))
        hits = record_probe.observe(session, 6.0, watch)
        probe.log(dict(step='observe-after-press', total=len(hits),
                       hits=[dict(stage=h.get('stage'),
                                  **{k: h.get(k) for k in ('lr', 'r0', 'r1', 'r2', 'r3')}) for h in hits[:40]]))
        zi.release(session)
        probe.wait(2.0)
        probe.snap('c03-after-menu-key')

        # D. прямой вызов OPEN_MENU (диагностика: умеет ли этот билд рисовать меню)
        slot30 = struct.unpack('<I', session.remote.memory(APP_OBJ + 0x30, 4))[0]
        probe.log(dict(step='slot30-after-key', value=hex(slot30)))
        probe.snap('d00-before-direct-open')
        res = session.input(OPEN_MENU, [MENU_OBJECT, 1])
        probe.log(dict(step='direct-open-menu', r0=res['registers']['r0'],
                       completed=res.get('completed')))
        probe.wait(3.0)
        probe.snap('d01-after-direct-open')
        try:
            page = session.input(CURRENT_PAGE, [])
            probe.log(dict(step='current-page', r0=page['registers']['r0']))
        except Exception as exc:
            probe.log(dict(step='current-page', error=str(exc)[:200]))
        probe.wait(2.0)
        probe.snap('d02-after-current-page')
        menu_obj = probe.words(MENU_OBJECT, 20)
        probe.log(dict(step='menu-object-after', words=menu_obj))
        outcome = 'done'
    except Exception as exc:
        outcome = 'error: %s: %s' % (type(exc).__name__, exc)
        probe.log(dict(step='error', error=outcome))
    finally:
        try:
            session.close()
        except Exception as exc:
            probe.log(dict(step='close-error', error=str(exc)[:200]))
        probe.log(dict(step='done', outcome=outcome, wall=round(time.monotonic() - t0, 1)))
    return 0 if outcome == 'done' else 1


if __name__ == '__main__':
    sys.exit(main())
