# Draw each mode's measured coverage on the reference photo, plus a contact sheet of the frames.
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D=Path(__file__).resolve().parent
r=json.loads((D/'register.json').read_text())['clips']
MODES=[('DSC_0098','UHD 3840x2160 25p (stock)',(255,220,0)),('DSC_0094','OG 3840x2560 25p',(0,200,255)),
       ('DSC_0095','OG 3216x2160 30p',(255,60,60)),('DSC_0096','WIDE 4096x2304 25p',(80,255,80))]
try:font=ImageFont.truetype('arial.ttf',72);small=ImageFont.truetype('arial.ttf',40)
except OSError:font=small=ImageFont.load_default()
ph=Image.open(D/'frames/DSC_0097.png').convert('RGB');dr=ImageDraw.Draw(ph)
for k,(n,label,col) in enumerate(MODES):
 x0,y0,x1,y1=r[n]['rect_photo_px'];g=k*14
 dr.rectangle([max(0,x0)+g,max(0,y0)+g,min(ph.width-1,x1)-g,min(ph.height-1,y1)-g],outline=col,width=12)
 dr.text((60,60+k*90),f"{label}: {r[n]['coverage_w']*100:.1f}% x {r[n]['coverage_h']*100:.1f}%  PAR {r[n]['pixel_aspect']:.3f}",fill=col,font=font,stroke_width=4,stroke_fill=(0,0,0))
t=ph.copy();t.thumbnail((1600,1600));t.save(D/'shots/coverage-overlay.jpg',quality=88)
# contact sheet: every frame shown at the shape the camera stored it (square pixels), plus the photo
tiles=[('DSC_0097','Photo 5568x3712 (full sensor)')]+[(n,l) for n,l,_ in MODES]
W=800;rows=[]
for n,l in tiles:
 im=Image.open(D/'frames'/(n+'.png')).convert('RGB');h=round(W*im.height/im.width);im=im.resize((W,h),Image.LANCZOS)
 c=Image.new('RGB',(W,h+50),(20,20,20));c.paste(im,(0,50));ImageDraw.Draw(c).text((10,5),f'{n}  {l}',fill=(255,255,255),font=small);rows.append(c)
sheet=Image.new('RGB',(W*2+10,sum(x.height for x in rows[::2])+10*3),(0,0,0))
y=[0,0]
for i,c in enumerate(rows):
 col=i%2;sheet.paste(c,(col*(W+10),y[col]));y[col]+=c.height+10
sheet=sheet.crop((0,0,sheet.width,max(y)));sheet.save(D/'shots/contact-sheet.jpg',quality=85)
# WIDE corrected for display (pixel aspect 27/32): 4096x2304 -> 3456x2304
w=Image.open(D/'frames/DSC_0096.png');w.resize((3456,2304),Image.LANCZOS).resize((1280,853),Image.LANCZOS).save(D/'shots/DSC_0096-par-corrected.jpg',quality=85)
print('ok')
