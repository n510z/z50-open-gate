"""Plot phase-only luma errors on the held-out section of a real MOV."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont


def plot(path):
    data=json.loads(path.read_bytes())
    im=Image.new('RGB',(1024,506),'#111e2f')
    draw=ImageDraw.Draw(im)
    def label(x,y,text,size=18,color='#c3d1e7',bold=False):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        draw.text((x,y),text,fill=color,font=font)
    label(34,22,'Nikon Z50   /   Мерцание у нижнего края',30,'#f4f7ff',True)
    label(34,67,f"DSC_0306.MOV    •    Кадры {data['training_frames']}–{data['kept']-1}    •    Сравнение трёх фаз по яркости",20)
    for y in range(0,21,5):
        pos=394-y*11
        draw.line((80,pos,962,pos),fill='#395069')
        label(40,pos-10,str(y))
    for x in (0,8,16,24,31):
        label(58+x*28,404,str(2528+x))
    for i,(key,name,color) in enumerate([('before','Исходник','#ffad73'),('after','После обработки MOV','#48d6b4')]):
        profile=data[key]['y']['profile_rms'][-32:]
        label(78+i*420,112,f'{name}    пик {max(profile):.2f}'.replace('.',','),21,color,True)
        pts=[(80+x*28,394-11*v) for x,v in enumerate(profile)]
        draw.line(pts,fill=color,width=4)
        for x,y in pts:
            draw.ellipse((x-3,y-3,x+3,y+3),fill=color)
    label(34,458,'По горизонтали — номер строки. По вертикали — среднеквадратичное отклонение яркости Y.')
    im.save(path.with_suffix('.png'))


if __name__=='__main__':
    import sys
    plot(Path(sys.argv[1]))
