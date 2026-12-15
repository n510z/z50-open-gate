#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""menu_probe5.py — M3 прогон 5: таблица приложений UI и диагностический обход.

Из прогонов 2-4 [Q]: путь клавиши MENU доходит до «текущего приложения», но текущим
остаётся объект 0xc1824ef8 (тег APPLV, обработчик 0x102f17d0) — загрузочный экран;
прямой OPEN_MENU инициализирует объект APPMENU, но CURRENT_PAGE=0 и кадр не меняется.

Геттер 0x100e6208 [S]: текущее приложение = [0xc1817280 + mode*12 + 0x10],
mode — байт в 0xc1817280. Прогон:
  A. загрузка до экрана;
  B. снять байт режима и таблицу приложений (теги/обработчики +0x4c, модули из INDEX);
  C. ДИАГНОСТИЧЕСКИЙ ОБХОД (как force_power_on, не модель камеры): записать mode=2 (видео),
     нажать MENU штатным путём, кадр до/после; наблюдение OPEN_MENU/MENU_EVENT/обработчик;
  D. если кадр изменился — галерея стрелок; читать CURRENT_PAGE.
Это обход состояния прошивки в эмуляторе; подписано в кадрах и отчёте как диагностика.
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
UI_TABLE = 0xc1817280
MENU_OBJECT = 0xc1833138
OPEN_MENU = 0x10208d02
MENU_EVENT = 0x1038449a
CURRENT_PAGE = 0x1041e094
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


def hashlib_sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


class Probe:
    def __init__(self, session):
        self.s = session
        self.frames = Path(session.out) / 'frames'
        self.frames.mkdir(exist_ok=True)
        self.log_path = Path(session.out) / 'menu-probe5-log.jsonl'
        self.prev = None

    def log(self, record):
        record['t'] = round(time.monotonic(), 1)
        with self.log_path.open('a', encoding='utf-8') as f:
            f.write(json.dumps(record, default=str) + '\n')
        print(json.dumps(record, default=str)[:600], flush=True)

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
        item = dict(step=name, png=str(png), nonblack=nonblack, sha256=hashlib_sha(local))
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

    def tag(self, obj):
        raw = self.s.remote.memory(obj + 0x18, 8)
        return raw.split(b'\0')[0].decode('latin-1', errors='replace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--emulator-dir', type=Path, default=DEFAULT_EMULATOR)
    ap.add_argument('--firmware', type=Path, default=DEFAULT_FIRMWARE)
    ap.add_argument('--sd-image', type=Path, default=DEFAULT_SD)
    ap.add_argument('--mode', type=int, default=2, help='какой режим UI выставить (диагностика)')
    args = ap.parse_args()

    running = qemu_running()
    if running:
        print('REFUSED: another QEMU is running: %s' % running)
        return 3
    for p in (args.emulator_dir, args.firmware, args.sd_image):
        if not p.exists():
            print('MISSING', p)
            return 2
    session_root = LOCAL_TEMP / 'a2emu' / ('menu5-' + time.strftime('%H%M%S'))
    session_root.mkdir(parents=True, exist_ok=True)
    os.environ['Z50_SESSION_DIR'] = str(session_root)
    sys.path.insert(0, str(args.emulator_dir))
    import z50_input
    import boot_health
    import session_z50
    import record_probe

    device_env = z50_input.camera_status_env()
    device_env['Z50_EXMCU_LENS_ACK'] = '1'
    nor_env, _ = boot_health.calibration_nor()
    device_env.update(nor_env)
    device_env.update(Z50_TG_PERIODIC_TEST='1', Z50_TG_PAIRED_TEST='1')
    device_env['Z50_LCD_SCANOUT_TEST'] = '1'

    t0 = time.monotonic()
    session = session_z50.Session('a2emu-menu5', firmware=args.firmware, device_env=device_env,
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
        probe.wait(3.0)
        probe.log(dict(step='screen', up=up))

        # B. таблица приложений
        state_byte = session.remote.memory(0xc1817270, 1)[0]
        mode = session.remote.memory(UI_TABLE, 1)[0]
        probe.log(dict(step='ui-struct', state_0xc1817270=hex(state_byte), mode=mode))
        apps = {}
        for m in range(5):
            ptr = struct.unpack('<I', session.remote.memory(UI_TABLE + 0x10 + m * 12, 4))[0]
            entry = dict(app=hex(ptr))
            if 0xc0000000 <= ptr < 0xd0000000:
                h = struct.unpack('<I', session.remote.memory(ptr + 0x4c, 4))[0]
                row = index.get('%x' % (h & ~1))
                entry.update(tag=probe.tag(ptr), handler=hex(h),
                             module=(row['module'] + ':' + row['name']) if row else '?')
                apps[m] = entry
        probe.log(dict(step='app-table', mode=mode, apps=apps))

        # C. диагностический обход: mode=аргумент
        probe.snap('c00-before-mode-switch')
        record_probe.write(session, UI_TABLE, bytes([args.mode]))
        probe.wait(2.0)
        mode_after = session.remote.memory(UI_TABLE, 1)[0]
        cur = struct.unpack('<I', session.remote.memory(
            UI_TABLE + 0x10 + mode_after * 12, 4))[0]
        h = struct.unpack('<I', session.remote.memory(cur + 0x4c, 4))[0]
        row = index.get('%x' % (h & ~1))
        probe.log(dict(step='after-mode-switch', mode=mode_after, current_app=hex(cur),
                       handler=hex(h), module=(row['module'] + ':' + row['name']) if row else '?'))
        probe.snap('c01-after-mode-switch')

        # нажатие MENU под наблюдением
        watch = {OPEN_MENU: 'OPEN_MENU', MENU_EVENT: 'MENU_EVENT', (h & ~1) or 2: 'app input handler'}
        def cap(r, regs):
            return dict(lr=regs['r14'], r0=regs['r0'], r1=regs['r1'], r2=regs['r2'])
        down = z50_input.key_words(['menu'])
        r0, store = z50_input.submit_state(session, down, observe=tuple(watch), capture=cap)
        probe.log(dict(step='menu-press-r0', r0=hex(r0)))
        hits = record_probe.observe(session, 6.0, watch)
        probe.log(dict(step='observe-after-press', total=len(hits),
                       hits=[dict(stage=x.get('stage'), lr=x.get('lr'), r0=x.get('r0'),
                                  r1=x.get('r1'), r2=x.get('r2')) for x in hits[:40]]))
        z50_input.release(session)
        probe.wait(3.0)
        s_menu = probe.snap('c02-after-menu-key')
        opened = s_menu and s_menu.get('changed_vs_prev', 0) > 3000
        probe.log(dict(step='menu-decision', opened=bool(opened)))

        if opened:
            # D. галерея навигации
            for i, k in enumerate(['down', 'down', 'right', 'left', 'up', 'ok']):
                z50_input.live_key(session, k)
                probe.wait(1.6)
                probe.snap('n%02d-after-%s' % (i, k))
            try:
                page = session.input(CURRENT_PAGE, [])
                probe.log(dict(step='current-page', r0=page['registers']['r0']))
            except Exception as exc:
                probe.log(dict(step='current-page', error=str(exc)[:200]))
        else:
            # возможно, таблица приложений не единственный путь: читаем страницу и объект меню
            try:
                page = session.input(CURRENT_PAGE, [])
                probe.log(dict(step='current-page', r0=page['registers']['r0']))
            except Exception as exc:
                probe.log(dict(step='current-page', error=str(exc)[:200]))
            probe.log(dict(step='menu-object', words=probe.words(MENU_OBJECT, 20)))
            mode_read = session.remote.memory(UI_TABLE, 1)[0]
            probe.log(dict(step='mode-recheck', mode=mode_read,
                           note='держится ли выставленный режим'))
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
