"""Offline H32 profiles. The file is tied to the payload CRC of its own source cube."""
from pathlib import Path
from fit_sectors import fit, predict, samples, evaluate
import json,binascii,struct,numpy as np
HERE=Path(__file__).resolve().parent
def pack(path):
    data=path.read_bytes()
    rows=fit(path)
    assert rows.shape==(6,32)
    block=b'H321'+data[-4:]+rows.tobytes()
    if data!=path.read_bytes():raise ValueError('Z3D changed during fitting')
    return block+struct.pack('<I',binascii.crc32(block))
def generate():
    out=HERE/'out/hue'
    out.mkdir(exist_ok=True)
    result={}
    for src in [*sorted((HERE/'card').glob('*.Z3D')),HERE/'out/library/LUT01.Z3D']:
        block=pack(src)
        (out/(src.stem+'.H32')).write_bytes(block)
        fit_rows=np.frombuffer(block,'<i2',offset=8,count=192).reshape(6,32)
        d=evaluate(src)
        x,ref=samples(src)
        d['green_lut']=np.rint(255*ref[32*33]).astype(int).tolist()
        d['green_model']=np.rint(255*predict(x[[32*33]],fit_rows)[0]).astype(int).tolist()
        result[src.name]=d
        print(src.name,round(d['sectors'],2),d['green_lut'],d['green_model'])
    (HERE/'report/hue-fit.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':generate()
