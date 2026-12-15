# Read-only: decode one frame per clip (at ~1 s) and the reference photo from the card, save full-size PNG + small JPG,
# and record container geometry (coded size, sample aspect, pasp/tkhd display size).
#   py -3.12 -B extract.py E:/
import sys,json,struct
from pathlib import Path
import av
from PIL import Image
D=Path(__file__).resolve().parent
card=Path(sys.argv[1] if len(sys.argv)>1 else 'E:/')/'DCIM/100NZ_50'
CLIPS=['DSC_0089.MOV','DSC_0094.MOV','DSC_0095.MOV','DSC_0096.MOV','DSC_0098.MOV']
PHOTO='DSC_0097.JPG'
(D/'frames').mkdir(exist_ok=True);(D/'shots').mkdir(exist_ok=True)
def boxes(f,start,end,path=()):
 while start+8<=end:
  f.seek(start);size,kind=struct.unpack('>I4s',f.read(8));head=8
  if size==1:size=struct.unpack('>Q',f.read(8))[0];head=16
  if size<head:break
  yield path+(kind,),start+head,start+size
  if kind in (b'moov',b'trak',b'mdia',b'minf',b'stbl'):
   yield from boxes(f,start+head,start+size,path+(kind,))
  if kind==b'stsd':
   yield from boxes(f,start+head+8,start+size,path+(kind,))
  if kind==b'avc1':
   yield from boxes(f,start+head+78,start+size,path+(kind,))
  start+=size
def container(p):
 out={}
 with p.open('rb') as f:
  end=p.stat().st_size
  for path,a,b in boxes(f,0,min(end,0x400000)):
   k=path[-1]
   if k==b'tkhd' and b'vide' not in out.get('_seen',b''):
    f.seek(b-8);w,h=struct.unpack('>II',f.read(8));out.setdefault('tkhd',[]).append([w/65536,h/65536])
   if k==b'pasp':f.seek(a);out['pasp']=list(struct.unpack('>II',f.read(8)))
   if k==b'avc1':f.seek(a+24);out['avc1']=list(struct.unpack('>HH',f.read(4)))
 return out
info={}
for name in CLIPS:
 p=card/name
 with av.open(str(p)) as m:
  v=m.streams.video[0]
  r=dict(coded=[v.codec_context.width,v.codec_context.height],fps=str(v.average_rate),
         frames=v.frames,sar=str(v.sample_aspect_ratio),duration=float(v.duration*v.time_base),**container(p))
  target=min(1.0,r['duration']/2)
  for fr in m.decode(video=0):
   if fr.time>=target:
    img=fr.to_image();break
 img.save(D/'frames'/(p.stem+'.png'))
 t=img.copy();t.thumbnail((1280,1280));t.save(D/'shots'/(p.stem+'.jpg'),quality=82)
 r['frame_time']=round(fr.time,3);info[name]=r;print(name,r,flush=True)
ph=Image.open(card/PHOTO)
exif=ph.getexif()
info[PHOTO]=dict(size=list(ph.size),model=exif.get(272),focal=str(exif.get_ifd(0x8769).get(0x920a)))
ph.convert('RGB').save(D/'frames'/(Path(PHOTO).stem+'.png'))
t=ph.convert('RGB');t.thumbnail((1280,1280));t.save(D/'shots'/(Path(PHOTO).stem+'.jpg'),quality=82)
print(PHOTO,info[PHOTO])
(D/'extract.json').write_text(json.dumps(info,indent=2))
