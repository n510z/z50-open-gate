"""AVC diagnostics for the aborted DSC_0046. No device or source file writes."""
import hashlib
import json
import struct
import subprocess
from pathlib import Path

import av
from s229_planes import slots
from s229_width import require

REPORTS = Path(__file__).resolve().parents[2]/'emulator/reports/s229-evidence'
BAD_SHA = 'ef3b2f3fd22455449ef2ebf14c7cc787b4b0c14a6aa462b230a6c94892d2b824'


def ue_count(n):
    return '0'*(n.bit_length()-1) + bin(n)[2:]


def width_in_memory(config, mb, rows=176):
    # This is only for the specific Nikon AVC configuration below. Never
    # search/replace arbitrary files. Replace the width in SPS in memory.
    require(config.hex()=='01640033ffe1001b67640033ad00d20042005869b808080a000003000200000300650801000468ce1f2c',
            'unknown camera SPS')
    sps = config[8:35].replace(b'\x00\x00\x03',b'\x00\x00')
    bits = ''.join(format(b,'08b') for b in sps).rstrip('0')
    size = ue_count(264)+ue_count(176)
    require(bits.count(size)==1 and 1<=mb<=272,'unexpected SPS dimensions')
    require(128<=rows<=192,'test row count')
    bits = bits.replace(size,ue_count(mb)+ue_count(rows))
    bits += '0'*(-len(bits)%8)
    out=bytearray()
    for b in int(bits,2).to_bytes(len(bits)//8,'big'):
        if b<=3 and out.endswith(b'\x00\x00'):
            out.append(3)
        out.append(b)
    return config[:6]+struct.pack('>H',len(out))+bytes(out)+config[35:]


def strict(config,packets):
    decoder=av.CodecContext.create('h264','r')
    decoder.extradata=config
    decoder.thread_count=1
    decoder.options={'err_detect':'explode'}
    good=0
    error=None
    with av.logging.Capture() as log:
        try:
            for data in [*packets,None]:
                for f in decoder.decode(av.Packet(data) if data else None):
                    if f.is_corrupt:
                        raise ValueError('corrupt')
                    good+=1
        except (av.error.FFmpegError,ValueError) as ex:
            error=type(ex).__name__
    return dict(good=good,error=error,log=[s.strip() for _,_,s in log][:4])


def sample(path):
    with av.logging.Capture():
        with av.open(str(path)) as mov:
            v=mov.streams.video[0]
            packets=[bytes(p) for p in mov.demux(v) if p.size]
            cfg=v.codec_context.extradata
            meta=dict(width=v.codec_context.width,height=v.codec_context.height,rate=str(v.average_rate),frames=v.frames,
                      duration=float(v.duration*v.time_base),level=cfg[3])
        with av.open(str(path)) as mov:
            audio=mov.streams.audio[0]
            meta.update(audio_samples=sum(f.samples for f in mov.decode(audio)),rate_hz=audio.codec_context.sample_rate)
    meta['packet_bytes']=[len(p) for p in packets]
    meta['slices']=[]
    for packet in packets:
        i=0
        nal=[]
        while i<len(packet):
            n=struct.unpack_from('>I',packet,i)[0]
            require(0<n<=len(packet)-i-4,'broken NAL length')
            nal.append(packet[i+4]&31)
            i+=4+n
        meta['slices'].append(nal)
    return meta,packets,cfg


def run():
    from s228_wide import plan
    folder=REPORTS/'4224m'
    path=folder/'camera.mov'
    require(hashlib.sha256(path.read_bytes()).hexdigest()==BAD_SHA,'wrong recording')
    meta,packets,cfg=sample(path)
    require(cfg==width_in_memory(cfg,264),'SPS round trip')
    require(len(packets)==meta['frames']==12 and meta['slices']==[[9,5]]+[[9,1]]*11,'unexpected NALs')
    decode=strict(cfg,packets)
    p=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-threads','1','-xerror',
                      '-i',str(path),'-map','0:v','-f','null','-'],capture_output=True,text=True)
    require(p.returncode!=0 and '256 0' in p.stderr,'check first ffmpeg error')
    # Alter SPS only for decoding the same unmodified IDR packet locally.
    widths={n:strict(width_in_memory(cfg,n),packets[:1])
            for n in [8,16,120,128,192,232,240,248,252,255,256,257,258,260,261,262,263,264,265,272]}
    good,control,cfg2=sample(REPORTS/'guard72-repeat/camera.mov')
    ref=strict(cfg2,control[:12])
    require(ref['good']==12 and not ref['error'],'Guard decoder control')
    data=json.loads((folder/'during.json').read_bytes())
    pool=json.loads((folder/'expanded.json').read_bytes())['pools']['45'][1:3]
    layout=slots(plan('4224m'),pool,data)
    return dict(sha256=BAD_SHA,meta=meta,strict=decode,ffmpeg_code=p.returncode,ffmpeg=p.stderr.splitlines()[:8],
                idr_sps_mb_widths=widths,guard_first_12=ref,layout=layout)


if __name__=='__main__':
    r=run()
    print(r['meta'],r['strict'],r['ffmpeg'],r['guard_first_12'],r['layout']['observed_indices'])
    for k,v in r['idr_sps_mb_widths'].items():
        print(k,v['good'],v['log'][:1])
    with (REPORTS/'4224m/avc-audit.json').open('x') as fp:
        json.dump(r,fp,indent=2)
