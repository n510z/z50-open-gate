"""Physical Z50 clips only. Use decoded phase RMS and JPEG registration."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont


def collect(root):
    rows = []
    for folder in root.glob('*/*/video'):
        take = folder.parent
        def read(filename):
            return json.loads((take/filename).read_bytes())
        log = read(next(take.glob('*-c2b-*.json')).name)
        fit = read('fit.json')
        y = read('band.json')['y']
        check = read('static.json')
        snap = log['snaps']['rec_1.5s']
        h = int(snap['isp_row5'][5],16)
        imp_y = int(snap['imp0_rect'][0],16)>>16
        middle = fit['measurements'][1]
        rows.append(dict(movie=fit['video'], crop=h, imp_y=imp_y, frames=fit['frames'],
                         adjacent=log['steps'].get('adjacent_stop',False),
                         overlap=middle.get('rectangular_overlap_percent'),
                         tail=check['tail_frames'], early=check['earlier_jumps'],
                         peak=y['peak_rms'], first=y['first_supported_row'],
                         periodic=y['periodic'], rms=y['profile_rms'][-32:]))
    return sorted(rows,key=lambda row: row['movie'])


def plot(rows, output):
    im = Image.new('RGB',(1024,202+len(rows)*76),'#111e2f')
    draw = ImageDraw.Draw(im)
    def label(x,y,text,size=18,color='#c3d1e7',bold=False):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        draw.text((x,y),text,fill=color,font=font)
    label(30,18,'Nikon Z50    /    Мерцание у нижнего края',30,'#f4f7ff',True)
    label(30,63,'MOV с камеры    •    3840 × 2560, 25 к/с    •    Без последующей коррекции',20)
    for x,title in zip((32,188,360,513,720,854),
                       ('Файл','Окно / Y','Охват фото','Строки 2528–2559','Пик RMS','Сбой в конце')):
        label(x,108,title,17)
    for i,r in enumerate(rows):
        y=151+i*76
        draw.line((30,y-12,986,y-12), fill='#36475f')
        color='#ffad73' if r['first'] is not None else '#48d6b4'
        label(32,y,r['movie'][0:8],19,'#f1f4ff',True)
        label(32,y+25,str(r['frames'])+' кадр.',16)
        label(188,y,f"{r['crop']} / {r['imp_y']}",20)
        label(188,y+25,'быстрый STOP' if r['adjacent'] else 'обычный STOP',15)
        label(360,y,('%.2f %%'%r['overlap']).replace('.',',') if r['overlap'] else '—',20)
        for k,v in enumerate(r['rms']):
            x=513+5*k
            draw.rectangle((x,y+39-round(min(v,25)*1.7),x+3,y+40),fill=color)
        label(720,y,('%.3f'%r['peak']).replace('.',','),20,color,True)
        label(854,y,str(r['tail'])+' кадр.' if r['tail'] else 'нет',19,
              '#ffad73' if r['tail'] else '#48d6b4')
    label(30,im.height-43,'Охват по среднему кадру и DSC_0005.JPG. Пик RMS — отклонение яркости между тремя фазами.',17)
    im.save(output)


if __name__ == '__main__':
    import sys
    root=Path(sys.argv[1])
    rows=collect(root)
    (root/'summary.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
    plot(rows,root/'summary.png')
