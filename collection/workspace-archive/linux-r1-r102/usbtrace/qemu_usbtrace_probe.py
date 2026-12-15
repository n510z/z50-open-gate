# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE2 in native QEMU: boot EG1630XV to the init-task checkpoint, let it run, read the RAM ring over the
gdbstub and decode it with read_usbtrace. Shows that the hooks run on the real code path at boot and that the
boot continues; QEMU lets every access succeed (no exclusive monitor, no USB cable), so this is not camera proof.
Usage: python qemu_usbtrace_probe.py [--seconds 30]  -> out/qemu-boot.json, out/qemu-ring.bin/.txt
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EMU = Path(r'Z:\proshivka\emulator')
sys.path[:0] = [str(EMU / 'emulator'), str(EMU / 'tools'), str(ROOT)]
from session_z50 import Session                     # noqa: E402
from guest_evidence import guest_fault_evidence     # noqa: E402
import read_usbtrace as R                           # noqa: E402
import build_usbtrace as B                          # noqa: E402

RING = 0xd0387000


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--firmware', type=Path, help='default: EG1630XV built with the QEMU-readable address table')
    p.add_argument('--seconds', type=float, default=30)
    a = p.parse_args()
    variant = None
    if a.firmware is None:                           # QEMU cannot open the Cyrillic project path
        image, manifest = B.build(B.SOURCE.read_bytes(), B.qemu_logger())
        a.firmware = EMU / 'emulator/.local/usbtrace2/EG1630XV-qemu.BIN'
        a.firmware.parent.mkdir(parents=True, exist_ok=True)
        a.firmware.write_bytes(image)
        real = (ROOT / 'out' / 'EG1630XV.BIN').read_bytes()
        variant = dict(sha256=manifest['sha256'], differs_from_real_in_appended_table_only=
                       len(real) == len(image) and all(x == y for x, y in zip(real[:int(manifest['append_address'], 16) - 0x10020000], image)))
    report = dict(firmware=str(a.firmware), qemu_variant=variant)
    s = Session('usbtrace2-' + a.firmware.stem, firmware=a.firmware, sd_image=EMU / 'emulator/.local/sd-lab.img')
    report['directory'], report['provenance'] = str(s.out), s.provenance
    try:
        s.run_to(0x100531bc, seconds=240)
        report['boot_checkpoint_reached'] = True
        ring1 = bytes(s.remote.memory(RING, 0x5000))
        s.run_for(a.seconds)
        ring2 = bytes(s.remote.memory(RING, 0x5000))
        report['outcome'] = 'completed'
    except Exception as e:                           # report, do not hide
        report.update(outcome='emulation_error', error=str(e))
        report.setdefault('boot_checkpoint_reached', False)
        ring1 = ring2 = None
    finally:
        s.close()
    report['guest_faults'] = guest_fault_evidence(s.out)
    for name, ring in (('at_checkpoint', ring1), ('after_run', ring2)):
        if ring is None:
            continue
        (ROOT / 'out' / f'qemu-ring-{name}.bin').write_bytes(ring)
        try:
            result = R.decode(ring)
            report[name] = dict(header=result['header'], invalid_slots=result['invalid_slots'],
                                records=len(result['records']),
                                ids=[r['id'] for r in result['records']][:120])
            (ROOT / 'out' / f'qemu-ring-{name}.txt').write_text(R.text(result), encoding='utf-8')
        except ValueError as e:
            report[name] = dict(error=str(e), head=ring[:64].hex())
    (ROOT / 'out' / 'qemu-boot.json').write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: report.get(k) for k in ('outcome', 'boot_checkpoint_reached', 'error')}))
    print(json.dumps(report['guest_faults'].get('exceptions')))
    for name in ('at_checkpoint', 'after_run'):
        print(name, json.dumps(report.get(name), default=str)[:1500])


if __name__ == '__main__':
    main()
