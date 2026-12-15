"""Recreate S193 inputs for a QEMU session. No installer or device access."""
from argparse import ArgumentParser
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

from s190_uhd import Fixture, ISP, REQUEST, PRM

ROOT = Path(__file__).resolve().parents[2]
PROFILES = {'c2-i4':'193-i4', 'c2-i4-p666':'193-aligned', 'c2-wide-p666':'193-wide',
            'c2-w4-p666':'193-w4'}


def build(output, evidence):
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory() as work:
        assets = {}
        for name, run in PROFILES.items():
            f = Fixture(ROOT, ROOT/'mv10/apps/out/usbw/EG1630WI.BIN', Path(work), name)
            trace = json.loads((evidence/run/'trace.json').read_text(encoding='utf8'))
            result = json.loads((evidence/run/'movie.json').read_text(encoding='utf8'))
            if (not result['cycle']['passed'] or
                    any(trace['uhd25'][k] != f.info[k] for k in
                        ('profile','lab_sha256','prm_sha256','source_sha256','stock_sha256'))):
                raise ValueError(f'No matching REC cycle for {name}')
            if 'pool34' in f.info:
                from s193_pool import verified
                if not verified(trace['uhd25'].get('allocator',{})):
                    raise ValueError('Unconfirmed pyramid')
            # Keep the latch last, as in Fixture.observe. No write to ACT.
            plan = [(PRM, bytes(4)), (PRM+4, f.page[4:]),
                    (ISP, struct.pack('<8I',*f.row)), (PRM, f.page[:4]), (REQUEST,b'OGT1')]
            manifest = dict(**f.info, target='QEMU only, not installable',
                            recording=run, ram_mode=2,
                            ram_writes=[dict(addr=hex(addr),data=b.hex()) for addr,b in plan])
            assets[name+'.lab'] = f.path.read_bytes()
            assets[name+'.prm'] = f.page
            assets[name+'.json'] = (json.dumps(manifest,indent=2)+'\n').encode()
        output.mkdir(parents=True)
        for name, data in assets.items():
            (output/name).write_bytes(data)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('--evidence', type=Path, default=ROOT/'emulator/reports/s193-evidence')
    args = p.parse_args()
    build(args.output,args.evidence)
