"""Measure the abort's encoded macroblock count through two over-height probes.

No camera access. Keep the original file and packets unchanged. Decoder
concealment counts are evidence, not a measurement of internal chip registers.
"""
import hashlib
import json
import re
import subprocess
from collections import Counter

import av
import numpy as np
from s229_avc import BAD_SHA, REPORTS, sample, strict, width_in_memory, require


def annexb(cfg,packets):
    n=int.from_bytes(cfg[6:8],'big')
    units=[cfg[8:8+n],cfg[11+n:]]
    for pkt in packets:
        j=0
        while j<len(pkt):
            k=int.from_bytes(pkt[j:j+4],'big')
            require(0<k<=len(pkt)-j-4,'invalid NAL')
            units.append(pkt[j+4:j+4+k])
            j+=k+4
    return b''.join(b'\x00\x00\x00\x01'+x for x in units)


def concealment(cfg,packets,rows):
    video=annexb(width_in_memory(cfg,256,rows),packets)
    p=subprocess.run(['ffmpeg','-hide_banner','-v','debug','-threads','1','-f','h264',
                      '-i','pipe:0','-f','null','-'],input=video,capture_output=True)
    # The probe may decode a prefix before the actual decoding pass. Keep all log entries.
    hits=re.findall(rb'concealing (\d+) DC, (\d+) AC, (\d+) MV errors in ([IP]) frame',p.stderr)
    require(len(hits)>=len(packets),'incomplete debug log')
    require(all(dc==ac==mv for dc,ac,mv,_ in hits),'unequal concealment counts')
    counts=Counter(int(r[0]) for r in hits)
    require(len(counts)==1,'non-constant missing area')
    missing=next(iter(counts))
    return dict(width_mb=256,height_mb=rows,log_entries=len(hits),missing=missing,
                inferred=rows*256-missing)


def layout_control(cfg,packets):
    decoder=av.CodecContext.create('h264','r')
    decoder.thread_count=1
    decoder.extradata=width_in_memory(cfg,256,182)
    with av.logging.Capture():
        first=decoder.decode(av.Packet(packets[0]))[0]
    stats={}
    for plane,n,name in zip(first.planes,(16,8,8),'YUV',strict=True):
        x=np.frombuffer(plane,dtype=np.uint8).reshape(-1,plane.line_size)[:plane.height,:plane.width]
        blocks=x.reshape(182,n,256,n).transpose(0,2,1,3).reshape(-1,n,n)
        y=blocks[:46464].reshape(176,264,n,n).transpose(0,2,1,3).reshape(176*n,264*n)
        def jump(a):
            return float(np.mean(abs(a[n::n].astype(float)-a[n-1:-1:n])))
        stats[name]=dict(original=jump(x[:176*n]),reordered=jump(y))
    return stats


def measure():
    f=REPORTS/'4224m/camera.mov'
    require(hashlib.sha256(f.read_bytes()).hexdigest()==BAD_SHA,'source MOV')
    _,packets,cfg=sample(f)
    matrix=[concealment(cfg,packets,rows) for rows in (182,192)]
    require(all(case['inferred']==264*176 for case in matrix),'unexpected inferred count')
    sweep={n:strict(width_in_memory(cfg,n),packets[:1])['good'] for n in range(240,273)}
    require([k for k,v in sweep.items() if v]==[256],'different width matches')
    return dict(sha256=BAD_SHA,probes=matrix,strict_idr_widths=sweep,
                first_picture_boundary_mae=layout_control(cfg,packets),
                ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0])


if __name__=='__main__':
    r=measure()
    print(r)
    with (REPORTS/'4224m/row-audit.json').open('x') as fp:
        json.dump(r,fp,indent=2)
