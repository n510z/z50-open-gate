"""I2C ch2 (Cadence, 0x2c01a000) writes in a QEMU stock boot (boot_health --lens-ack --calibration-nor
--paired-tg inputs). Write watchpoints on DATA (+0x0c) and ADDR (+0x08); each hit records pc, lr, r0-r12 and
the 4 instruction halfwords before pc, so the stored value and the caller can be read offline.
Usage: python i2c_probe.py firmware sd out.json [seconds]"""
import json
import sys
import time
from pathlib import Path

EMU = Path(r'Z:\proshivka\emulator\emulator')
sys.path.insert(0, str(EMU))
import z50_input  # noqa: E402
import boot_health  # noqa: E402
from session_z50 import Session  # noqa: E402

WATCH = {0x2c01a00c: 'data', 0x2c01a008: 'addr'}


def main():
    firmware, sd, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    seconds = float(sys.argv[4]) if len(sys.argv) > 4 else 150
    env = z50_input.camera_status_env()
    env['Z50_ORIENTATION_MODEL'] = '1'
    env['Z50_EXMCU_LENS_ACK'] = '1'
    nor_env, _ = boot_health.calibration_nor()
    env.update(nor_env)
    env.update(Z50_TG_PERIODIC_TEST='1', Z50_TG_PAIRED_TEST='1')
    s = Session('i2c-wp', firmware=firmware, device_env=env, sd_image=sd)
    r = s.remote
    report = dict(hits=[])
    try:
        s.run_to(0x10035708, seconds=240)
        for a in WATCH:
            report.setdefault('insert', []).append(r.command(f'Z2,{a:x},4'))
        end = time.monotonic() + seconds
        while time.monotonic() < end and len(report['hits']) < 120:
            r.send('c')
            r.sock.settimeout(max(0.05, end - time.monotonic()))
            try:
                pkt = r.receive()
            except Exception:
                r.sock.sendall(b'\x03')
                r.sock.settimeout(5)
                r.receive()
                break
            r.sock.settimeout(5)
            if not pkt.startswith('T05'):
                report['hits'].append(dict(stop=pkt))
                continue
            thread = pkt.split('thread:')[1].split(';')[0]
            r.command('Hg' + thread)
            regs = r.registers()
            pc = int(regs['r15'], 16)
            hit = dict(stop=pkt[:60], pc=f'{pc:08x}', lr=regs['r14'],
                       regs=[regs[f'r{i}'] for i in range(13)], code=r.memory(pc - 8, 12).hex())
            report['hits'].append(hit)
            for a in WATCH:
                r.command(f'z2,{a:x},4')
            r.send(f'vCont;s:{thread}')
            r.receive()
            for a in WATCH:
                r.command(f'Z2,{a:x},4')
        for a in WATCH:
            r.command(f'z2,{a:x},4')
    finally:
        out.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
        print(len(report['hits']), 'hits')
        s.close()


main()
