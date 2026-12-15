# Bottom-edge check of each decoded frame: save the lowest 12 % as a screenshot and look for row discontinuities
# (a band / repeated rows would show as a jump in the row-to-row difference profile).
import json
from pathlib import Path
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
CLIPS=['DSC_0098','DSC_0089','DSC_0094','DSC_0095','DSC_0096']
out={}
for c in CLIPS:
 im=Image.open(D/'frames'/(c+'.png')).convert('RGB')
 w,h=im.size
 crop=im.crop((0,int(h*0.88),w,h))
 t=crop.copy();t.thumbnail((1600,400));t.save(D/'shots'/(c+'-bottom.jpg'),quality=85)
 a=np.asarray(im.convert('L'),np.float32)
 d=np.abs(np.diff(a,axis=0)).mean(axis=1)          # mean |row(i+1)-row(i)|
 base=np.median(d[int(h*0.5):int(h*0.85)])
 lo=int(h*0.85)
 peaks=[(int(i+lo),round(float(d[i+lo]/base),2)) for i in np.argsort(d[lo:])[::-1][:5]]
 dup=int((d[lo:]<0.05).sum())                       # identical consecutive rows
 out[c]=dict(size=[w,h],row_diff_median=round(float(base),3),top_jumps_bottom15=peaks,identical_rows_bottom15=dup,
             last_rows_mean=[round(float(x),1) for x in a[-4:].mean(axis=1)])
 print(c,out[c])
(D/'bottom.json').write_text(json.dumps(out,indent=2))
