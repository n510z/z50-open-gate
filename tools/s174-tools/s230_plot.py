"""Plot actual IIP read times and elapsed polling intervals, without resampling."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2] / 'emulator/reports/s230-evidence'


def series(name):
    rows = [json.loads(line)[1] for line in (ROOT/name/'record.jsonl').read_text().splitlines()]
    return [(v['times'][3], v['depth'], v['times'][4], 1000*(v['times'][4]-v['times'][0]))
            for v in rows]


def plot():
    scale = 2
    page = Image.new('RGB', (1080*scale,670*scale), '#f8fafc')
    g = ImageDraw.Draw(page)
    def xy(*values):
        return tuple(round(x*scale) for x in values)
    def text(x,y,label,size=16,bold=False,color='#162c43',anchor='la'):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size*scale)
        g.text(xy(x,y),label,fill=color,font=font,anchor=anchor)
    text(38,24,'Nikon Z50    /    4096 × 2560    /    25p',28,True)
    text(38,67,'Три дубля на WT. Время отсчитывается от подтверждения REC.',18)
    lines = [('take1','#006f88','DSC_0050   ·   NR 2'),('nr0','#c44c15','DSC_0051   ·   NR 0'),
             ('rate40','#7845b8','DSC_0052   ·   NR 2, цель 40 Мбит/с')]
    for i,(name,color,title) in enumerate(lines):
        text(40+260*i,103,title,19,True,color)
    for k,(top,h,title,limit,inc) in enumerate([(178,199,'Очередь IIP, кадров',20,5),
                                               (441,130,'Интервал от первого до последнего ответа USB, мс',1200,400)]):
        text(40,top-34,title,17,True)
        for y in range(0,limit+1,inc):
            a=top+h-y*h/limit
            g.line(xy(91,a,1029,a),fill='#ccd6e0',width=2)
            text(78,a,str(y),15,anchor='rm')
        for sec in range(8):
            if k:
                text(91+sec*134,589,str(sec),16,anchor='mm')
        for name,color,_ in lines:
            points=[xy(91+134*row[2*k],top+h-h*row[2*k+1]/limit) for row in series(name)]
            g.line(points,fill=color,width=5)
            for x,y in points:
                g.ellipse((x-8,y-8,x+8,y+8),fill=color,outline='white',width=2)
    text(1040,589,'с',16,anchor='lm')
    text(40,624,'Точки — отдельные опросы. Между точками состояние очереди неизвестно.',16,color='#45596d')
    page.resize((1080,670),Image.Resampling.LANCZOS).save(ROOT/'queue.png')


if __name__ == '__main__':
    plot()
