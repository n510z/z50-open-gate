"""Independent decoded checks for a stationary full-range C2b test clip."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import numpy as np

import s193_band as band
import s192_static as static


def validate(original, processed, photo, ffmpeg):
    fit = json.loads((original.parent.parent/'fit.json').read_bytes())
    stop = json.loads((original.parent.parent/'static.json').read_bytes())
    count = stop['tail_start']
    if fit['video'] != original.name or fit['reference'] != photo.name or stop['movie'] != original.name:
        raise ValueError('Clip or reference mismatch')
    middle = next(v for v in fit['measurements'] if v['frame']==fit['frames']//2)
    results = {}
    for name, path in [('original',original),('output',processed)]:
        cmd = [ffmpeg,'-v','error','-nostdin','-xerror','-protocol_whitelist','file',
               '-f','mov','-i',str(path)]
        pcm = subprocess.check_output(cmd+['-map','0:a:0','-f','s16le','-'])
        n = count*1920*4
        if len(pcm)<n or (name=='output' and len(pcm)!=n):
            raise ValueError('Unexpected stereo 48 kHz audio length')
        sums = np.zeros((3,band.STRIP,band.WIDTH))
        band.patches(band.decode(path,ffmpeg,count),detail_sums=sums)
        detail = band.texture(photo,middle,sums)
        measured = [v for v in detail['average'][-18:] if v is not None]
        result = dict(sha256=sha256(path.read_bytes()).hexdigest(),samples_per_channel=len(pcm)//4,
                      audio_prefix=sha256(pcm[:n]).hexdigest(),texture=detail,
                      median_last18=float(np.median(measured)) if measured else None,
                      measured_rows_last18=len(measured), last=detail['average'][-1])
        if name=='output':
            scan = static.scan(static.decode(path,ffmpeg))
            if scan['frames'] != count or scan['earlier_jumps'] or scan['tail_frames']:
                raise ValueError('Unexpected frame count or STOP transient')
            result['scan'] = scan
        results[name] = result
    if results['original']['audio_prefix'] != results['output']['audio_prefix']:
        raise ValueError('Retained PCM differs')
    return results


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('original',type=Path)
    p.add_argument('processed',type=Path)
    p.add_argument('photo',type=Path)
    p.add_argument('--ffmpeg', default='ffmpeg')
    args=p.parse_args()
    results=validate(args.original,args.processed,args.photo,args.ffmpeg)
    band.write(args.processed.with_suffix('.check.json'),results)
    print(args.original.name, 'PCM matched, no STOP jumps, median texture correlation',
          [v['median_last18'] for v in results.values()])
