"""Validate and split an SNP1 measurement. Only use on a PC."""
from pathlib import Path
import sys,struct,hashlib,json,tempfile

def decode(data):
    if len(data)!=182944:raise ValueError("Invalid length")
    header=struct.unpack_from('<8I',data)
    if header[:6]!=(0x31504e53,len(data),24,80,8,0x5860) or len(data)!=32+1920+8*0x5860:
        raise ValueError("Invalid SNP1 size/header")
    h=0
    for b in data[32:]:
        h=((h^b)*16777619)&0xffffffff
    if h!=header[6] or header[7]!=2:raise ValueError("Checksum mismatch")
    parts={"sensor_modes_24.bin":data[32:1952]}
    for i,name in enumerate(["0_2","1","3","4_9","5","6","7","8"]):
        a=1952+i*0x5860
        parts["calibration_req"+name+".bin"]=data[a:a+0x5860]
    return parts

if __name__=="__main__":
    parts=decode(Path(sys.argv[1]).read_bytes())
    out=Path(tempfile.mkdtemp(dir=Path.cwd(),prefix="Z50-SNP1-"))
    for name,b in parts.items():(out/name).write_bytes(b)
    modes=parts["sensor_modes_24.bin"]
    info={"reads_per_block":2,"model":"Z50 YA sensor data only","sha256":{n:hashlib.sha256(v).hexdigest() for n,v in parts.items()},
          "modes":[dict(mode=i,halfwords=list(struct.unpack_from("<40H",modes,i*80))) for i in range(24)]}
    (out/"report.json").write_text(json.dumps(info,indent=2),"utf8")
    print(out,info["sha256"]["sensor_modes_24.bin"])
