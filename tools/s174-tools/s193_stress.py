"""Check 25p WI cycles from saved traces, including every in-record IRQ."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from s185_record import evaluate
from s193_pool import verified


def inspect(folder):
    tr = json.loads((folder/'trace.json').read_bytes())
    m = json.loads((folder/'movie.json').read_bytes())
    movie, = m['movies']
    profile = tr['uhd25']
    samples = [e for e in tr['events'] if e.get('name')=='0x102bed12' and e['prep']==3]
    if len(samples)!=tr['record_irqs'] or not samples:
        raise ValueError(f'Incomplete recording IRQ series in {folder}')
    def bounds(key):
        series = [e[key] for e in samples]
        return [min(series),max(series)]
    n = movie['decoded_frames']
    cycle = evaluate(tr,m)
    payload = (folder/'fat-001.mov').read_bytes()
    if (not cycle['passed'] or not m['cycle']['passed'] or not m['native_dates_match']
            or movie['size']!=len(payload) or movie['audio']['delta_samples']!=0
            or movie['dimensions']!='3840x2560' or movie['decode_time_base']!='1/25'
            or m['input_path']['transfers']!=n or m['input_path']['repeated_buffers']
            or tr['provenance']['firmware']['sha256']!=profile['lab_sha256']
            or ('pool34' in profile and not verified(profile.get('allocator',{})))):
        raise ValueError(f'Inconsistent record cycle in {folder}: {cycle["failures"]}')
    return dict(run=folder.name, profile=profile['profile'], lab=profile['lab_sha256'],
                qemu=tr['provenance']['qemu']['sha256'], sha256=sha256(payload).hexdigest(),
                checked_irqs=len(samples), decoded=n, seconds=n/25, pcm=movie['audio'],
                capture_queue=bounds('queue'), input_balance=bounds('input_balance'),
                output_balance=bounds('output_balance'),
                iip_max=[max(series) for series in zip(*(e['wi_iip_queues'] for e in samples))],
                idle_frame_advance=cycle['idle_frame_advance'],last=cycle['last'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    args = parser.parse_args()
    rows = [inspect(args.root/name) for name in ('193-long','193-aligned','193-aligned-stress',
                                                '193-wide','193-w4')]
    if rows[1]['lab']!=rows[2]['lab'] or rows[1]['qemu']!=rows[2]['qemu']:
        raise ValueError('Cannot compare different builds')
    (args.root/'stress.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
