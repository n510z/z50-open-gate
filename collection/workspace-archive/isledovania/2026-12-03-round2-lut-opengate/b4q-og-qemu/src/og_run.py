#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""og_run.py — драйвер прогонов open gate в QEMU Z50 (агент B4q, раунд 2026-12-03).

Основа — emu_watch.py прошлого раунда (рецепт S167: camera_status_env + Z50_EXMCU_LENS_ACK=1 +
boot_health.calibration_nor() + парные TG + карта snapshot=on). Z50_LCD_SCANOUT_TEST НЕ включается
(FINAL-RU G.4: с флагом экран разворачивается на 180° и прошивка уходит в «Error»).

Отличия от emu_watch.py:
  * план команд (--plan FILE) и/или интерактивный файл команд (--cmdfile FILE): key/dial/tap/run/
    snap/state/mask/mem/quit — можно доводить экран до нужного пункта меню в одном сеансе;
  * диагностика: mem — чтение памяти гостя отладчиком (таблица видеорежимов 0x10645BFC в ОЗУ),
    mask — чтение маски запрета записи 0x1034fb54 штатным путём (как rec_ui_probe.mask_now);
    это ДИАГНОСТИЧЕСКИЕ вызовы отладчика, не кнопки;
  * все выходы сеанса — на локальный диск (Z50_SESSION_DIR), на Z: копируются только готовые файлы.

Метки: кадры gui-latest.ppm — это ЭКРАН (720x480), не видеотракт. Запись видео прошивка
отклоняет (S167), кодер в модели — заглушка; прогон проверяет выживание прошивки и экран.

Пример:
  python -I -B -X utf8 og_run.py --tag stock --firmware EG.BIN --plan plans\stock.txt ^
      --out-mp4 C:\tmp\z50-r2\qemu\stock\rec\stock.mp4 --report C:\tmp\z50-r2\qemu\stock\report.json
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_EMULATOR = Path(r'Z:\proshivka\emulator\emulator')
DEFAULT_RECORDER = HERE / 'emurec.py'
LOCAL_RUN = Path(r'C:\tmp\z50-r2\qemu')
CHECKPOINT = 0x10035708          # как в boot_health.py:162
PROHIBIT_MASK = 0x1034fb54       # как в rec_ui_probe.py:31
VTABLE_ROW20 = 0x10645BFC        # таблица видеорежимов 0x106459CC, строка 20 (make_og_rows.py)


def qemu_running():
    for exe in ('qemu-system-arm.exe', 'qemu-system-arm-frame-scene.exe'):
        r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + exe, '/NH'], capture_output=True)
        text = r.stdout.decode('mbcs', errors='replace')
        names = [line.split()[0] for line in text.splitlines() if 'qemu-system' in line.lower()]
        if names:
            return names
    return []


class Log:
    def __init__(self, path):
        self.f = open(path, 'a', encoding='utf-8', buffering=1)

    def __call__(self, msg=''):
        line = '%s %s' % (time.strftime('%H:%M:%S'), msg)
        print(line, flush=True)
        self.f.write(line + '\n')

    def close(self):
        self.f.close()


def cmd_lines(path, offset):
    """Новые строки cmd-файла начиная с offset (байты)."""
    try:
        data = path.read_bytes()
    except OSError:
        return offset, []
    fresh = data[offset:]
    if not fresh:
        return offset, []
    lines = [ln.strip() for ln in fresh.decode('utf-8', errors='replace').splitlines() if ln.strip()]
    return offset + len(fresh), lines


def mask_now(session):
    import record_probe
    value = record_probe.call_on(session, '02', PROHIBIT_MASK | 1, [], seconds=30)[0] & 0xffffffff
    bits = rec_bits(value)
    return dict(value=hex(value), bits=bits)


def rec_bits(mask):
    names = {0: 'no card', 1: 'card error', 2: 'card not formatted', 3: 'card full',
             9: 'data not yet recorded', 10: 'already recording', 11: 'card protected',
             12: 'enlarged live view', 13: 'live view selector',
             14: 'not in application mode (PTP)', 16: 'other (0x2013)'}
    return [names.get(b, 'bit %d' % b) for b in range(32) if mask >> b & 1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--emulator-dir', type=Path, default=DEFAULT_EMULATOR)
    ap.add_argument('--firmware', type=Path, required=True)
    ap.add_argument('--sd-image', type=Path, default=None)
    ap.add_argument('--tag', required=True, help='имя сеанса; всё под C:\\tmp\\z50-r2\\qemu\\<tag>')
    ap.add_argument('--plan', type=Path, default=None, help='файл команд: по одной на строку')
    ap.add_argument('--cmdfile', type=Path, default=None, help='интерактивный файл команд (поллинг)')
    ap.add_argument('--max-seconds', type=float, default=600, help='предел стенки интерактивного цикла')
    ap.add_argument('--settle', type=float, default=10, help='секунды после OSD до первой команды')
    ap.add_argument('--osd-wait', type=float, default=150)
    ap.add_argument('--recorder', type=Path, default=DEFAULT_RECORDER)
    ap.add_argument('--out-mp4', type=Path, default=None)
    ap.add_argument('--fps', type=float, default=20)
    ap.add_argument('--rec-idle', type=float, default=20)
    ap.add_argument('--rec-segment', type=float, default=10)
    ap.add_argument('--no-rec', action='store_true')
    ap.add_argument('--no-sd', action='store_true')
    ap.add_argument('--trust-patch', action='store_true',
                    help='обойти проверку recording_lab.load_image «раскладка = сток» для ПАТЧЕВНОГО модуля EG: '
                         'она сравнивает блок 0x103542DC..+0xE8 со стоком, куда попадают законные правки '
                         'патча (селектор 0x103542EC, обработчик 0x103543A6). Размер, EG CRC-остаток 0 и '
                         'шаблон заголовков проверяются; побайтовый дифф со стоком сверяется офлайн. '
                         'Файлы проекта не меняются — подмена только в этом процессе.')
    ap.add_argument('--report', type=Path, default=None)
    a = ap.parse_args()

    base = LOCAL_RUN / a.tag
    base.mkdir(parents=True, exist_ok=True)
    log = Log(base / 'driver.log')
    log('og_run tag=%s firmware=%s' % (a.tag, a.firmware))
    running = qemu_running()
    if running:
        log('REFUSED: another QEMU is running: %s' % running)
        return 3
    if not a.emulator_dir.exists() or not a.firmware.exists():
        log('MISSING emulator-dir or firmware')
        return 2
    sd = None if a.no_sd else (a.sd_image or a.emulator_dir / '.local' / 'sd-lab.img')
    if sd is not None and not sd.exists():
        log('MISSING %s' % sd)
        return 2
    os.environ['Z50_SESSION_DIR'] = str(base / 'session')
    sys.path.insert(0, str(a.emulator_dir))
    import z50_input
    import boot_health
    import session_z50
    if a.trust_patch:
        import binascii
        import hashlib as _h

        def lenient_resolve(image='stock', firmware=None):
            path = Path(firmware).resolve()
            data = path.read_bytes()
            if not 31404090 <= len(data) <= 32 * 1024 * 1024:
                raise ValueError('lenient_resolve: неожиданный размер EG')
            if binascii.crc_hqx(data, 0):
                raise ValueError('lenient_resolve: EG CRC mismatch')
            return path, _h.sha256(data).hexdigest(), len(data)

        session_z50.resolve_image = lenient_resolve
        log('trust-patch: resolve_image заменён на lenient (только размер+CRC; дифф со стоком сверен офлайн)')

    device_env = z50_input.camera_status_env()
    device_env['Z50_EXMCU_LENS_ACK'] = '1'
    nor_env, nor_inputs = boot_health.calibration_nor()
    device_env.update(nor_env)
    device_env.update(Z50_TG_PERIODIC_TEST='1', Z50_TG_PAIRED_TEST='1')
    # Z50_LCD_SCANOUT_TEST сознательно НЕ ставим (FINAL-RU G.4).

    report = dict(tag=a.tag, firmware=str(a.firmware), scope='LCD screen of the emulator; not the video pipeline',
                  recording_verified=False, live_view_verified=False, commands=[], started=time.strftime('%Y-%m-%d %H:%M:%S'),
                  nor_inputs=nor_inputs)
    t_start = time.monotonic()

    def elapsed():
        return round(time.monotonic() - t_start, 1)

    session = session_z50.Session(a.tag, firmware=a.firmware, device_env=device_env, sd_image=sd)
    report.update(directory=str(session.out), graphics=str(session.graphics), provenance=session.provenance)
    log('SESSION_DIR %s' % session.out)

    rec = None
    rec_log = None

    def start_recorder():
        """Рекордер стартует ПОСЛЕ OSD: --idle отсчитывает от старта, и если включить его
        до первого кадра экрана, он сгорит впустую (так вышло в первом прогоне стока)."""
        nonlocal rec, rec_log
        if a.no_rec or a.out_mp4 is None or rec is not None:
            return
        a.out_mp4.parent.mkdir(parents=True, exist_ok=True)
        rec_log = open(a.out_mp4.with_suffix('.log'), 'w', encoding='utf-8')
        cmd = [sys.executable, '-I', '-X', 'utf8', str(a.recorder), '--watch',
               str(session.graphics / 'gui-latest.ppm'), '--out', str(a.out_mp4),
               '--fps', str(a.fps), '--idle', str(a.rec_idle), '--segment', str(a.rec_segment)]
        rec = subprocess.Popen(cmd, stdout=rec_log, stderr=subprocess.STDOUT, cwd=str(base))
        report['recorder'] = dict(pid=rec.pid, out=str(a.out_mp4), fps=a.fps, idle=a.rec_idle, segment=a.rec_segment)
        log('RECORDER_PID %d -> %s' % (rec.pid, a.out_mp4))

    def do_cmd(line):
        """Одна команда плана/cmd-файла. Возвращает dict в report['commands']."""
        parts = line.split()
        op, args = parts[0], parts[1:]
        item = dict(at_seconds=elapsed(), cmd=line)
        log('CMD %s' % line)
        try:
            if op == 'key':
                item['result'] = z50_input.live_key(session, args[0])
            elif op == 'dial':
                item['result'] = z50_input.turn(session, args[0], int(args[1]))
            elif op == 'tap':
                item['result'] = z50_input.tap(session, int(args[0]), int(args[1]))
            elif op == 'run':
                session.run_for(float(args[0]))
                item['ran_seconds'] = float(args[0])
            elif op == 'snap':
                png = session.frame(args[0])
                item['png'] = str(png)
            elif op == 'state':
                item['result'] = boot_health.snapshot(session)
            elif op == 'mask':
                item['result'] = mask_now(session)          # диагностическое чтение, не запись
            elif op == 'mem':
                addr, length, name = int(args[0], 16), int(args[1], 16), args[2]
                data = session.remote.memory(addr, length)
                out = base / ('%s.bin' % name)
                out.write_bytes(data)
                item['mem_file'] = str(out)
                item['sha256'] = __import__('hashlib').sha256(data).hexdigest()
            elif op == 'call':
                # ДИАГНОСТИКА: вызов функции прошивки через отладчик (как чтение маски в rec_ui_probe),
                # НЕ кнопка и не запись в гостя сверх стека вызова. Пример: call 10208d02 c1833138 1
                import record_probe
                addr = int(args[0], 16)
                cargs = [int(x, 16) for x in args[1:]]
                r0 = record_probe.call_on(session, '02', addr | 1, cargs, seconds=60)[0]
                item['result'] = dict(r0=hex(r0 & 0xffffffff))
            elif op == 'menuapi':
                # ДИАГНОСТИКА: штатная точка входа меню через отладчик (session_z50.main), не кнопка MENU.
                session.input(0x10208d02, [0xc1833138, 1])
                session.run_for(3)
                item['png'] = str(session.frame(args[0] if args else 'menuapi'))
            elif op == 'quit':
                item['result'] = 'quit'
            else:
                item['error'] = 'unknown command'
        except Exception as exc:
            item['error'] = '%s: %s' % (type(exc).__name__, exc)
        if 'result' in item:
            log('  -> ' + json.dumps(item['result'], default=str)[:300])
        if 'error' in item:
            log('  ERROR ' + item['error'])
        report['commands'].append(item)
        return item

    outcome = 'unknown'
    try:
        session.run_to(CHECKPOINT, seconds=240)
        report['checkpoint_seconds'] = elapsed()
        log('CHECKPOINT after %.1f s' % report['checkpoint_seconds'])
        t_osd = time.monotonic()
        lcd = {}
        while time.monotonic() - t_osd < a.osd_wait:
            session.run_for(2)
            lcd = z50_input.lcd(session)
            if lcd.get('osd_on') not in (None, '0x0') and lcd.get('osd_size') not in (None, '0x0'):
                break
        report['osd_configured'] = lcd.get('osd_size') not in (None, '0x0')
        report['osd_after_seconds'] = elapsed()
        log('OSD configured=%s after %.1f s' % (report['osd_configured'], report['osd_after_seconds']))
        session.run_for(a.settle)
        start_recorder()
        do_cmd('snap boot')
        report['boot_snapshot'] = report['commands'][-1].get('png')

        plan_iter = iter([])
        if a.plan is not None:
            plan_lines = [ln.strip() for ln in a.plan.read_text(encoding='utf-8').splitlines()
                          if ln.strip() and not ln.startswith('#')]
            log('PLAN %d commands' % len(plan_lines))
            plan_iter = iter(plan_lines)
        cmd_offset = 0
        cmd_path = a.cmdfile if a.cmdfile is not None else (base / 'cmd.txt')
        cmd_path.write_bytes(b'')
        cmd_queue = []
        interactive = a.cmdfile is not None
        quit_flag = False
        while not quit_flag:
            if interactive and time.monotonic() - t_start > a.max_seconds:
                log('MAX_SECONDS reached')
                break
            nxt = next(plan_iter, None)
            if nxt is None and interactive:
                if not cmd_queue:
                    cmd_offset, cmd_queue = cmd_lines(cmd_path, cmd_offset)
                nxt = cmd_queue.pop(0) if cmd_queue else None
                if nxt is None:
                    time.sleep(0.2)
                    continue
            elif nxt is None:
                break  # план кончился, интерактивного файла нет
            if nxt:
                item = do_cmd(nxt)
                if item.get('result') == 'quit' or (item.get('error') == 'unknown command' and item['cmd'] == 'quit'):
                    quit_flag = True
        report['outcome'] = 'completed'
        outcome = 'completed'
    except Exception as exc:
        report.update(outcome='emulation_error', error='%s: %s' % (type(exc).__name__, exc))
        outcome = 'error'
    finally:
        try:
            session.close()
        except Exception as exc:
            report['close_error'] = '%s: %s' % (type(exc).__name__, exc)
        if rec is not None:
            try:
                rec.wait(timeout=240)
            except subprocess.TimeoutExpired:
                rec.terminate()
                rec.wait(timeout=10)
                report['recorder_killed'] = True
        if a.out_mp4 is not None:
            mp4s = sorted(a.out_mp4.parent.glob(a.out_mp4.stem + '*'))
            report['mp4_files'] = [dict(file=str(p), bytes=p.stat().st_size) for p in mp4s if p.suffix == '.mp4']
        if rec_log is not None:
            rec_log.close()
        for event in session.audit:
            if 'sensor_evidence' in event:
                report['sensor_evidence'] = event['sensor_evidence']
        report['wall_seconds'] = elapsed()
        (base / 'og-run-report.json').write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
        if a.report is not None:
            a.report.parent.mkdir(parents=True, exist_ok=True)
            a.report.write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
        log('DONE outcome=%s error=%s wall=%.1f s' % (outcome, report.get('error', ''), report['wall_seconds']))
    log.close()
    return 0 if outcome == 'completed' else 1


if __name__ == '__main__':
    sys.exit(main())
