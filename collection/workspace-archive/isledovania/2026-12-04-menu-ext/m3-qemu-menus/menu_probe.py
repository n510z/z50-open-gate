#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""menu_probe.py — M3 (2026-12-04): может ли эмулятор Z50 открывать родные меню и водить по ним курсор.

Рецепт запуска — как emu_watch.py (2026-11-24): firmware WO EG1630WO.BIN, карта snapshot=on,
camera_status_env + lens ack + calibration NOR + paired TG, Z50_LCD_SCANOUT_TEST=1,
контрольная точка 0x10035708. Все выходы на локальный диск (Z50_SESSION_DIR).

Ход пробы:
  A. загрузка до экрана видеорежима, два базовых кадра (мерцание «Err» даёт естественную разницу);
  B. кнопка MENU штатным путём MCU (z50_input.live_key), кадр до/после;
  C. если кадр изменился заметно — галерея: стрелки/OK/диски, кадр после каждого шага;
     если нет — диагностика: брейкпоинты пути клавиши (OPEN_MENU, MENU_EVENT, worker),
     флаги менеджера клавиш, APPCTL.
Кадры: PNG (Pillow) в папку frames на Z и локально. Это кадры OSD эмулятора, не камеры.

Пример:
  python -I -B -X utf8 menu_probe.py --seconds-total 600
"""
import argparse
import hashlib
import json
import os
import shutil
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

# Точки наблюдения пути клавиши (чётные адреса для брейкпоинтов)
WATCH = {
    0x10208d02: 'OPEN_MENU+1',
    0x1038449a: 'MENU_EVENT',
    0x101acc7a: 'family2 key handler',
    0x101acb5a: 'copy to key store',
    0x101ac8ac: 'worker: compare word1',
    0x101acb08: 'worker: call subscriber',
    0x10090eb6: 'route input to app',
    0x10090f0a: 'deliver to app',
}


def qemu_running():
    names = []
    for exe in ('qemu-system-arm.exe', 'qemu-system-arm-frame-scene.exe'):
        r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + exe, '/NH'], capture_output=True)
        text = r.stdout.decode('mbcs', errors='replace')
        names += [line.split()[0] for line in text.splitlines() if 'qemu-system' in line.lower()]
    return names


class Probe:
    def __init__(self, session, out_dir):
        self.s = session
        self.out = out_dir
        self.frames = out_dir / 'frames'
        self.frames.mkdir(exist_ok=True)
        self.log_path = out_dir / 'menu-probe-log.jsonl'
        self.prev = None
        self.blink = None

    def log(self, record):
        record['t'] = round(time.monotonic(), 1)
        with self.log_path.open('a', encoding='utf-8') as f:
            f.write(json.dumps(record, default=str) + '\n')
        print(json.dumps(record, default=str)[:400], flush=True)

    def snap(self, name):
        """Снять gui-latest.ppm: сохранить ppm+png локально, png на Z, статистика и разница с прошлым кадром."""
        ppm = self.s.graphics / 'gui-latest.ppm'
        if not ppm.is_file():
            self.log(dict(step=name, error='gui-latest.ppm missing'))
            return None
        local_ppm = self.frames / (name + '.ppm')
        shutil.copyfile(ppm, local_ppm)
        with Image.open(local_ppm) as im:
            rgb = im.convert('RGB')
            png = self.frames / (name + '.png')
            rgb.save(png)
            gray = rgb.convert('L')
            hist = gray.histogram()
            nonblack = sum(hist[16:])               # пиксели ярче порога 16
            bbox = rgb.getbbox()
        item = dict(step=name, png=str(png), nonblack=nonblack, bbox=bbox,
                    sha256=hashlib.sha256(local_ppm.read_bytes()).hexdigest()[:16])
        if self.prev is not None:
            diff = ImageChops.difference(gray, self.prev).convert('L')
            changed = sum(1 for v in diff.getdata() if v > 12)
            item['changed_vs_prev'] = changed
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

    def key(self, name):
        import z50_input
        r = z50_input.live_key(self.s, name)
        self.log(dict(step='key-' + name, result=r))
        return r

    def state(self, name):
        import z50_input, boot_health
        import struct
        st = boot_health.snapshot(self.s)
        st['keys'] = z50_input.state(self.s)
        st['power_raw'] = z50_input.power_state(self.s)
        st['step'] = name
        self.log(st)
        return st

    def flags(self, name):
        import struct
        mgr_raw = self.s.remote.memory(0x101acc00, 4)
        mgr = struct.unpack('<I', mgr_raw)[0]
        out = dict(step=name, mgr=hex(mgr))
        try:
            subscriber = struct.unpack('<I', self.s.remote.memory(mgr + 4, 4))[0]
            pending, inhibited = struct.unpack('<II', self.s.remote.memory(mgr + 0x10, 8))
            out.update(subscriber=hex(subscriber), pending=hex(pending), inhibit=inhibited)
        except Exception as exc:
            out['error'] = str(exc)[:100]
        self.log(out)
        return out

    def observe(self, seconds, points):
        """record_probe.observe: собрать попадания в точки, пока гость работает свободно."""
        import record_probe
        hits = record_probe.observe(self.s, seconds, points)
        out = [dict(pc=h.get('pc'), stage=h.get('stage'), lr=h.get('lr'),
                    r0=h.get('r0'), r1=h.get('r1'), r2=h.get('r2')) for h in hits]
        by = {}
        for h in out:
            by[h['stage']] = by.get(h['stage'], 0) + 1
        self.log(dict(step='observe', seconds=seconds, total=len(out), by_stage=by, hits=out[:60]))
        return out


def menu_opened(snap, baseline_changed):
    """Решение по кадру: заметное отличие от мерцания (порог от базовой разницы)."""
    if snap is None or 'changed_vs_prev' not in snap:
        return False
    threshold = max(3000, 4 * max(1, baseline_changed or 1))
    return snap['changed_vs_prev'] > threshold


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--emulator-dir', type=Path, default=DEFAULT_EMULATOR)
    ap.add_argument('--firmware', type=Path, default=DEFAULT_FIRMWARE)
    ap.add_argument('--sd-image', type=Path, default=DEFAULT_SD)
    ap.add_argument('--session-root', type=Path, default=None)
    ap.add_argument('--settle', type=float, default=14.0, help='секунд стены после контрольной точки до первого кадра')
    ap.add_argument('--nav-steps', type=int, default=14, help='максимум шагов навигации')
    ap.add_argument('--diag-time', type=float, default=8.0, help='секунд окна наблюдения брейкпоинтов')
    args = ap.parse_args()

    running = qemu_running()
    if running:
        print('REFUSED: another QEMU is running: %s' % running)
        return 3
    for p in (args.emulator_dir, args.firmware, args.sd_image):
        if not p.exists():
            print('MISSING', p)
            return 2
    session_root = args.session_root or (LOCAL_TEMP / 'a2emu' / ('menu-' + time.strftime('%H%M%S')))
    session_root.mkdir(parents=True, exist_ok=True)
    os.environ['Z50_SESSION_DIR'] = str(session_root)
    sys.path.insert(0, str(args.emulator_dir))
    import z50_input
    import boot_health
    import session_z50

    device_env = z50_input.camera_status_env()
    device_env['Z50_EXMCU_LENS_ACK'] = '1'
    nor_env, nor_inputs = boot_health.calibration_nor()
    device_env.update(nor_env)
    device_env.update(Z50_TG_PERIODIC_TEST='1', Z50_TG_PAIRED_TEST='1')
    device_env['Z50_LCD_SCANOUT_TEST'] = '1'

    t0 = time.monotonic()
    session = session_z50.Session('a2emu-menu', firmware=args.firmware, device_env=device_env,
                                  sd_image=args.sd_image)
    probe = Probe(session, Path(session.out))
    probe.log(dict(step='start', session=str(session.out), firmware=str(args.firmware),
                   sd=str(args.sd_image), nor=nor_inputs['manifest']))
    outcome = 'unknown'
    try:
        # A. загрузка
        session.run_to(CHECKPOINT, seconds=240)
        probe.log(dict(step='checkpoint', seconds=round(time.monotonic() - t0, 1)))
        probe.wait(args.settle)
        # ждём, пока scanout начнёт писать неглухой кадр (24.11: OSD к 25 с после контрольной точки)
        screen_up = False
        s00 = None
        for i in range(12):
            s00 = probe.snap('w%02d-wait-screen' % i)
            probe.wait(5.0)
            if s00 and s00.get('nonblack', 0) > 2000:
                screen_up = True
                break
        probe.wait(3.0)
        s01 = probe.snap('s01-baseline-blink')
        blink = s01.get('changed_vs_prev', 0) if s01 else 0
        probe.log(dict(step='baseline', screen_up=screen_up, blink_changed=blink,
                       nonblack=(s01 or {}).get('nonblack')))
        probe.state('st-baseline')
        probe.flags('fl-baseline')

        # B. кнопка MENU
        probe.key('menu')
        probe.wait(4.0)
        s02 = probe.snap('s02-after-menu-key')
        opened = menu_opened(s02, blink)
        probe.log(dict(step='menu-decision', opened=opened, changed=s02.get('changed_vs_prev') if s02 else None))
        if opened:
            # C. галерея навигации
            steps = ['down', 'down', 'right', 'right', 'left', 'up', 'ok']
            for i, k in enumerate(steps):
                probe.key(k)
                probe.wait(1.6)
                probe.snap('n%02d-after-%s' % (i, k))
            # диски: главный (задний) — переключение вкладок, вспомогательный — вперёд
            import z50_input
            probe.log(dict(step='dial-main+1', result=z50_input.turn(session, 'main', 1)))
            probe.wait(1.6)
            probe.snap('n07-dial-main-plus1')
            probe.log(dict(step='dial-main-1', result=z50_input.turn(session, 'main', -1)))
            probe.wait(1.6)
            probe.snap('n08-dial-main-minus1')
            # попытка дойти до «Настройки кино»: вниз несколько раз и OK
            for i in range(1, min(6, args.nav_steps - 9) + 1):
                probe.key('down')
                probe.wait(1.2)
                probe.snap('m%02d-down%d' % (i, i))
            probe.key('ok')
            probe.wait(1.6)
            probe.snap('m07-ok-on-row')
            for i in range(1, 5):
                probe.key('down')
                probe.wait(1.2)
                probe.snap('p%02d-down%d' % (i, i))
            outcome = 'navigation-done'
        else:
            # D. диагностика: тот же путь клавиши под брейкпоинтами
            probe.state('st-before-diag')
            probe.flags('fl-before-diag')
            import record_probe
            import z50_input as zi
            down = zi.key_words(['menu'])
            cap = lambda r, regs: {'lr': regs['r14'], 'r0': regs['r0'], 'r1': regs['r1'],
                                   'stage': WATCH[int(regs['r15'], 16)] if int(regs['r15'], 16) in WATCH else '?'}
            probe.log(dict(step='diag-press-observed', words=[hex(w) for w in down]))
            # press через submit_state с наблюдением: путь клавиши виден целиком
            r0, store = zi.submit_state(session, down, observe=tuple(WATCH), capture=cap)
            probe.log(dict(step='diag-press-r0', r0=hex(r0), store=[hex(w) for w in store]))
            # свободное окно: пусть задачи интерфейса отработают под брейкпоинтами
            probe.observe(args.diag_time, WATCH)
            zi.release(session)
            probe.wait(2.0)
            probe.snap('s03-after-diag-release')
            probe.state('st-after-diag')
            probe.flags('fl-after-diag')
            # альтернативный вход: касание центра и диск
            try:
                probe.log(dict(step='tap-center', result=z50_input.tap(session, 360, 240)))
            except Exception as exc:
                probe.log(dict(step='tap-center', error=str(exc)[:150]))
            probe.wait(2.0)
            probe.snap('s04-after-tap')
            probe.log(dict(step='dial-main+1', result=z50_input.turn(session, 'main', 1)))
            probe.wait(2.0)
            probe.snap('s05-after-dial')
            outcome = 'menu-did-not-open-diag-done'
        probe.state('st-final')
    except Exception as exc:
        outcome = 'error: %s: %s' % (type(exc).__name__, exc)
        probe.log(dict(step='error', error=outcome))
    finally:
        try:
            session.close()
        except Exception as exc:
            probe.log(dict(step='close-error', error='%s: %s' % (type(exc).__name__, exc)))
        probe.log(dict(step='done', outcome=outcome, wall=round(time.monotonic() - t0, 1)))
    return 0 if outcome.startswith(('navigation', 'menu-did-not-open')) else 1


if __name__ == '__main__':
    sys.exit(main())
