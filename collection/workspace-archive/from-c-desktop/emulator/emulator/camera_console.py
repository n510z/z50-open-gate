# SPDX-License-Identifier: GPL-2.0-or-later
"""S110 ЭМ-3: virtual camera console over a live QEMU boot.

A scripted REPL driving the REAL firmware through debugger-native calls:

  dial_main N / dial_sub N   signed detents through the original 48-byte
                             control report (submit 0x101acb5a; detent
                             offsets +0x10/+0x14 per the upstream z6
                             controller write-up and our disassembly of the
                             same submit function -- [ГИПОТЕЗА] until a
                             setting change is observed)
  read ID                    setting value via the native getter 0x10172412
  fee1                       FEE1 identity through the real S70R operation
                             wrapper (wire params captured at SEND_RESP)
  frame NAME                 save the current LCD/GUI render as PNG
  flags                      control-manager event flags word

Everything is the original firmware: no settings or RAM variables are
written directly. dial events use a zeroed report (all keys released).
"""
import argparse
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'tools'))

from session_z50 import Session          # noqa: E402
import record_probe                       # noqa: E402

SETTING_GET = 0x10172412
CTRL_SUBMIT = 0x101acb5a                  # dial/control report submit (Z50)
REPORT_BUF = 0xd0395300                   # 48-byte control report scratch
MGR_FLAGS_PTR = 0x101acbfc                # pool word: manager base = *ptr - 0x98


class Console:
    def __init__(self, session):
        self.s = session
        self.log = []

    def cmd(self, line):
        parts = line.split()
        if not parts:
            return None
        op = parts[0].lower()
        if op in ('dial_main', 'dial_sub'):
            detents = int(parts[1], 0)
            return self.dial(parts[0], detents)
        if op == 'read':
            return self.read_setting(int(parts[1], 0))
        if op == 'flags':
            return self.flags()
        if op == 'frame':
            target = self.s.frame(parts[1])
            return dict(frame=str(target))
        return dict(error='unknown command', line=line)

    def dial(self, which, detents):
        """Zeroed 48-byte report + one signed detent, submitted through the
        original firmware path. [ГИПОТЕЗА] offsets +0x10 main / +0x14 sub."""
        report = bytearray(48)
        off = 0x10 if which == 'dial_main' else 0x14
        struct.pack_into('<i', report, off, detents)
        record_probe.write(self.s, REPORT_BUF, bytes(report))
        r0 = record_probe.call_on(self.s, '02', CTRL_SUBMIT, [REPORT_BUF])[0]
        flags = self.flags()
        out = dict(command=which, detents=detents, submit_ret=r0,
                   hypothesis='detent offsets +0x10/+0x14 (z6 lineage, same submit fn)')
        out.update(flags or {})
        return out

    def read_setting(self, setting_id):
        value = record_probe.call_on(self.s, '02', SETTING_GET,
                                     [setting_id, 0, 0, 0])[0]
        return dict(setting=hex(setting_id), value=value)

    def flags(self):
        try:
            pool = struct.unpack('<I', self.s.remote.memory(MGR_FLAGS_PTR, 4))[0]
            mgr = (pool - 0x98) & 0xffffffff
            word = struct.unpack('<I', self.s.remote.memory(mgr + 0x10, 4))[0]
            return dict(mgr=hex(mgr), event_flags=hex(word))
        except Exception as e:
            return dict(flags_error=str(e)[:80])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--firmware', type=Path,
                   default=ROOT/'output/install-safe/EG1630SD.BIN')
    p.add_argument('--script', action='append', default=[],
                   help='command to run (repeatable); interactive REPL if empty')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    report = dict(firmware=str(a.firmware), commands=[], passed=False)
    s = Session(a.output.stem, firmware=a.firmware,
                sd_image=ROOT/'emulator/.local/sd-lab.img')
    report['directory'] = str(s.out)
    try:
        s.run_to(0x100531bc, seconds=240)
        s.run_for(1)
        report['provenance'] = s.provenance
        con = Console(s)
        for line in a.script:
            try:
                result = con.cmd(line)
                result = dict(result or {}, command=line)
            except Exception as e:
                result = dict(command=line, error=str(e)[:200])
            report['commands'].append(result)
        while not a.script:
            try:
                line = input('camera> ')
            except EOFError:
                break
            if line in ('quit', 'exit'):
                break
            result = con.cmd(line) or {}
            print(json.dumps(result, ensure_ascii=False))
            report['commands'].append(dict(result, command=line))
        report['outcome'] = 'completed'
    except Exception as e:
        report['outcome'], report['error'] = 'emulation_error', str(e)[:400]
    finally:
        s.close()
    report['passed'] = (report.get('outcome') == 'completed'
                        and report['commands']
                        and not any('error' in c and c.get('error') for c in report['commands']))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=1) + '\n', encoding='utf8')
    print(json.dumps({k: report.get(k) for k in ('passed', 'outcome', 'error')}))
    return 0 if report['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
