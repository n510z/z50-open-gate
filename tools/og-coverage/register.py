# Map every video frame into the full-sensor photo with an axis-aligned model
#   x_photo = sx * u + tx,   y_photo = sy * v + ty      (u, v = video pixel; x, y = photo pixel)
# fitted by maximising normalised cross-correlation of gradient images (numpy only, coarse-to-fine Nelder-Mead).
# Coverage = the photo rectangle the video sees; sx/sy != 1 means non-square (stretched) pixels.
#   py -3.12 -B register.py
import json,math
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
D=Path(__file__).resolve().parent
info=json.loads((D/'extract.json').read_text())
PHOTO='DSC_0097'
CLIPS=['DSC_0098','DSC_0089','DSC_0094','DSC_0095','DSC_0096']
_full={};_cache={}
def gray(path,scale):
 key=(str(path),round(scale,4))
 if key in _cache:return _cache[key]
 if str(path) not in _full:_full[str(path)]=Image.open(path).convert('L')
 im=_full[str(path)]
 w,h=im.size
 im=im.resize((max(8,round(w/scale)),max(8,round(h/scale))),Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.0))
 a=np.asarray(im,np.float32)
 gx=np.zeros_like(a);gy=np.zeros_like(a)
 gx[:,1:-1]=a[:,2:]-a[:,:-2];gy[1:-1]=a[2:]-a[:-2]
 _cache[key]=(np.hypot(gx,gy),(w,h))
 return _cache[key]
def sample(img,x,y):
 h,w=img.shape
 ok=(x>=0)&(y>=0)&(x<=w-1.001)&(y<=h-1.001)
 x=np.clip(x,0,w-1.001);y=np.clip(y,0,h-1.001)
 x0=x.astype(int);y0=y.astype(int);fx=x-x0;fy=y-y0
 v=(img[y0,x0]*(1-fx)*(1-fy)+img[y0,x0+1]*fx*(1-fy)+img[y0+1,x0]*(1-fx)*fy+img[y0+1,x0+1]*fx*fy)
 return v,ok
def score(p,V,P,vs,ps):
 sx,sy,tx,ty=p
 hv,wv=V.shape
 u=(np.arange(wv)+0.5)*vs;v=(np.arange(hv)+0.5)*vs
 X=(sx*u[None,:]+tx)/ps-0.5;Y=(sy*v[:,None]+ty)/ps-0.5
 X=np.broadcast_to(X,V.shape);Y=np.broadcast_to(Y,V.shape)
 s,ok=sample(P,X,Y)
 if ok.mean()<0.85:return -1+ok.mean()
 a=V[ok];b=s[ok];a=a-a.mean();b=b-b.mean()
 return float((a*b).sum()/math.sqrt((a*a).sum()*(b*b).sum()+1e-9))
def nelder(f,x0,step,iters=300):
 n=len(x0);pts=[np.array(x0,float)]+[np.array(x0,float)+np.eye(n)[i]*step[i] for i in range(n)]
 vals=[f(p) for p in pts]
 for _ in range(iters):
  order=np.argsort(vals)[::-1];pts=[pts[i] for i in order];vals=[vals[i] for i in order]
  c=np.mean(pts[:-1],axis=0);r=c+(c-pts[-1]);fr=f(r)
  if fr>vals[0]:
   e=c+2*(c-pts[-1]);fe=f(e)
   pts[-1],vals[-1]=(e,fe) if fe>fr else (r,fr)
  elif fr>vals[-2]:pts[-1],vals[-1]=r,fr
  else:
   k=c+0.5*(pts[-1]-c);fk=f(k)
   if fk>vals[-1]:pts[-1],vals[-1]=k,fk
   else:
    pts=[pts[0]+0.5*(q-pts[0]) for q in pts];vals=[f(q) for q in pts]
 i=int(np.argmax(vals));return pts[i],vals[i]
photo=D/'frames'/(PHOTO+'.png')
PW,PH=info[PHOTO+'.JPG']['size']
res={}
for clip in CLIPS:
 vid=D/'frames'/(clip+'.png')
 W,H=info[clip+'.MOV']['coded']
 best=None
 # coarse: several starting coverages around the centre
 for cw in (0.85,0.95,1.0):
  for ch in (0.75,0.9,1.0):
   sx=cw*PW/W;sy=ch*PH/H
   p0=[sx,sy,(PW-sx*W)/2,(PH-sy*H)/2]
   V,_=gray(vid,W/240);P,_=gray(photo,PW/320)
   f=lambda p:score(p,V,P,W/V.shape[1],PW/P.shape[1])
   p,v=nelder(f,p0,[0.03*sx,0.03*sy,PW*0.02,PH*0.02],150)
   if best is None or v>best[1]:best=(p,v)
 p=best[0]
 for vw,pw,st in ((480,700,0.01),(960,1400,0.004),(1280,1856,0.0015)):
  V,_=gray(vid,W/vw);P,_=gray(photo,PW/pw)
  f=lambda q:score(q,V,P,W/V.shape[1],PW/P.shape[1])
  p,v=nelder(f,p,[st*p[0],st*p[1],PW*st,PH*st],160)
 sx,sy,tx,ty=map(float,p)
 x0,y0,x1,y1=tx,ty,tx+sx*W,ty+sy*H
 r=dict(coded=[W,H],ncc=round(v,4),sx=round(sx,5),sy=round(sy,5),pixel_aspect=round(sx/sy,4),
        rect_photo_px=[round(x0,1),round(y0,1),round(x1,1),round(y1,1)],
        coverage_w=round((x1-x0)/PW,4),coverage_h=round((y1-y0)/PH,4),coverage_area=round((x1-x0)*(y1-y0)/(PW*PH),4),
        offset_center_px=[round((x0+x1)/2-PW/2,1),round((y0+y1)/2-PH/2,1)],
        margins_px=dict(left=round(x0,1),right=round(PW-x1,1),top=round(y0,1),bottom=round(PH-y1,1)),
        seen_aspect=round((x1-x0)/(y1-y0),4),coded_aspect=round(W/H,4))
 res[clip]=r;print(clip,r,flush=True)
(D/'register.json').write_text(json.dumps(dict(photo=PHOTO,photo_size=[PW,PH],model='x=sx*u+tx, y=sy*v+ty; NCC of gradient images',clips=res),indent=2))
