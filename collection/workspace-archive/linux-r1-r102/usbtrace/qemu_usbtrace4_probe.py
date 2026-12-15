# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE4 in native QEMU: boot EG1630XX (QEMU-readable address table) to the init-task checkpoint, let it run,
read the RAM ring over the gdbstub and decode it with read_usbtrace4. Shows that the hooks (RAM_PD hook 10 too)
run on the real code path at boot and that the boot continues; QEMU lets every access succeed (no exclusive
monitor, no USB cable), so this is not camera proof.
Usage: python qemu_usbtrace4_probe.py [--seconds 60]  -> out/v4/qemu-boot.json, out/v4/qemu-ring-*.bin/.txt
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EMU = Path(r'Z:\proshivka\emulator')
sys.dont_write_bytecode = True
sys.path[:0] = [str(EMU / 'emulator'), str(EMU / 'tools'), str(ROOT)]
from session_z50 import Session                     # noqa: E402
from guest_evidence import guest_fault_evidence     # noqa: E402
import read_usbtrace4 as R                          # noqa: E402
import build_usbtrace4 as B                         # noqa: E402

RING = 0xd0387000
OUT = ROOT / 'out' / 'v4'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seconds', type=float, default=60)
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    image, manifest = B.build(B.SOURCE.read_bytes(), B.qemu_logger())
    firmware = EMU / 'emulator/.local/usbtrace4/EG1630XX-qemu.BIN'     # QEMU cannot open the Cyrillic path
    firmware.parent.mkdir(parents=True, exist_ok=True)
    firmware.write_bytes(image)
    real = (ROOT / 'out' / 'EG1630XX.BIN').read_bytes()
    cut = int(manifest['append_address'], 16) - 0x10020000
    report = dict(firmware=str(firmware), qemu_variant=dict(
        sha256=manifest['sha256'],
        differs_from_real_in_appended_table_only=len(real) == len(image) and real[:cut] == image[:cut]))
    s = Session('usbtrace4-' + firmware.stem, firmware=firmware, sd_image=EMU / 'emulator/.local/sd-lab.img')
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
        (OUT / f'qemu-ring-{name}.bin').write_bytes(ring)
        try:
            result = R.decode(ring)
            report[name] = dict(header=result['header'], invalid_slots=result['invalid_slots'],
                                records=len(result['records']), pd=len(result['pd']), bmu=len(result['bmu']),
                                ids=[r['id'] for r in result['records']][:120])
            (OUT / f'qemu-ring-{name}.txt').write_text(R.text(result), encoding='utf-8')
        except ValueError as e:
            report[name] = dict(error=str(e), head=ring[:64].hex())
    (OUT / 'qemu-boot.json').write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: report.get(k) for k in ('outcome', 'boot_checkpoint_reached', 'error', 'qemu_variant')}))
    print(json.dumps(report['guest_faults'].get('exceptions')))
    for name in ('at_checkpoint', 'after_run'):
        print(name, json.dumps(report.get(name), default=str)[:1500])


if __name__ == '__main__':
    main()
