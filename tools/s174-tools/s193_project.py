"""Project changes in decoded OG1 margins onto a real C2/JPEG registration.

The affine relationship is a hypothesis. No use of the Y4 fit in estimation.
"""
import json
from pathlib import Path


def project(base, candidate, photo):
    result = {}
    for axis, full, pixels in (('x',5600,5568),('y',3728,3712)):
        before = base[axis]['scene_missing']
        after = candidate[axis]['scene_missing']
        fraction = photo[axis]['relative_span_percent']/100
        slope = pixels*fraction/(full-sum(before))
        result[axis] = [round(pixels*error/100 + (b-a)*slope,2)
                        for error,a,b in zip(photo[axis]['edge_loss_percent'],before,after)]
    return result


if __name__=='__main__':
    root = Path(__file__).resolve().parents[2]/'emulator/reports'
    out = root/'s193-evidence'
    prior = root/'s191-evidence'
    def read(path):
        return json.loads(path.read_bytes())
    runs = {row['profile']:row for row in read(out/'edges-final.json')}
    runs['c2-y4'] = next(row for row in read(prior/'imp-edges.json') if row['profile']=='c2-y4')
    photo = read(prior/'usb-fov2/fit.json')['measurements']
    y4 = read(prior/'usb-y4/fit.json')['measurements']
    predictions = []
    for i in (0,1):
        if photo[i]['extrapolated_edges'] or y4[i]['extrapolated_edges']:
            raise ValueError('Incomplete observation at an edge')
        base = runs['c2']['frames'][i]
        predicted = {k:project(base,r['frames'][i],photo[i]) for k,r in runs.items()}
        measured = project(base,base,y4[i])
        predictions.append(dict(c2_frame=photo[i]['frame'],y4_frame=y4[i]['frame'],
                                predicted=predicted,measured_y4=measured))
    (out/'projection.json').write_text(json.dumps(dict(
        scope='Estimates only. Signed missing JPEG pixels left/right, top/bottom. Negative means beyond.',
        samples=predictions),indent=2)+'\n',encoding='utf8')
