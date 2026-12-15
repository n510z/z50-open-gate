"""Lossless AVC width diagnostic for a copy of DSC_0046. Never modify the original."""
import hashlib
import json
import struct
import subprocess
from s186_date import atoms
from s229_avc import BAD_SHA, REPORTS, require, sample, strict, width_in_memory
from s206_verify import check
from s212_mov import dimensions


def recover(source,output):
    data=bytearray(source.read_bytes())
    require(hashlib.sha256(data).hexdigest()==BAD_SHA,'only the known damaged recording is supported')
    _,packets,cfg=sample(source)
    alt=width_in_memory(cfg,256)
    require(len(cfg)==len(alt) and data.count(cfg)==1,'ambiguous AVC configuration')
    require(strict(alt,packets)['good']==12,'residual AVC errors')
    boxes=list(atoms(data,0,len(data)))
    (track,)=[(a,z) for k,a,z in boxes if k==b'moov/trak'
              and any(u.endswith(b'/hdlr') and a<=i<z and data[i+8:i+12]==b'vide' for u,i,_ in boxes)]
    def child(lo,hi,k):
        (box,)=[(a,z) for tag,a,z in atoms(data,lo,hi,b'x/') if tag==b'x/'+k]
        return box
    lo,hi=track
    _,end=child(lo,hi,b'tkhd')
    for k in (b'mdia',b'minf',b'stbl',b'stsd'):
        lo,hi=child(lo,hi,k)
    a,z=child(lo+8,hi,b'avc1')
    pos=data.index(cfg)
    require(a+78<pos<z and struct.unpack_from('>HH',data,a+24)==(4224,2816)
            and struct.unpack_from('>II',data,end-8)==(4224<<16,2816<<16),'incorrect original geometry')
    data[pos:pos+len(cfg)]=alt
    struct.pack_into('>H',data,a+24,4096)
    struct.pack_into('>I',data,end-8,4096<<16)
    diffs=[i for i,(x,y) in enumerate(zip(source.read_bytes(),data,strict=True)) if x!=y]
    require(len(diffs)==3,'unexpected changed bytes')
    if output.exists():
        require(output.read_bytes()==data,'different diagnostic copy')
    else:
        with output.open('xb') as fp:
            fp.write(data)
    _,out_packets,outcfg=sample(output)
    require(packets==out_packets and outcfg==alt,'data changed')
    subprocess.run(['ffmpeg','-loglevel','error','-threads','1','-xerror','-i',str(output),'-f','null','-'],check=True)
    try:
        geometry=dimensions(output)
    except OSError as exc:
        geometry=dimensions(output,decode_previews=False)
        geometry['preview_error']=str(exc)
    result=dict(original=BAD_SHA,copy=hashlib.sha256(data).hexdigest(),byte_offsets=diffs,
                same_video_packets=True,container=geometry,
                decoding=check(output,expected_size=(4096,2816)))
    print(result)
    return result


if __name__=='__main__':
    folder=REPORTS/'4224m'
    info=recover(folder/'camera.mov',folder/'DSC_0046-4096-diagnostic.MOV')
    with (folder/'recovered.json').open('x') as fp:
        json.dump(info,fp,indent=2)
