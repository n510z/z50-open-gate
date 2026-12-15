"""Static 3840x2560 Z50 take, before the transition at STOP.

Compare patches by presentation index, never coded packet index. A periodic
residual can show that three successive pictures are different. The period
alone cannot identify which hardware stage was responsible.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np


HEIGHT, WIDTH, STRIP, BLOCKS = 2560, 3840, 96, 48


def decode(movie, ffmpeg, frames):
    """Obtain native rows. A bad dimension makes crop reject width zero."""
    if frames < 18:
        raise ValueError('At least six complete triples required')
    vf = r'crop=if(eq(iw\,3840)*eq(ih\,2560)\,3840\,0):96:0:2464'
    cmd = [str(ffmpeg), '-nostdin', '-v', 'error', '-xerror',
           '-protocol_whitelist', 'file', '-f', 'mov', '-noautorotate', '-i', str(movie),
           '-map', '0:V:0', '-vf', vf, '-frames:v', str(frames), '-fps_mode', 'passthrough',
           '-pix_fmt', 'yuv420p', '-f', 'rawvideo', '-']
    size = WIDTH*STRIP*3//2
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        try:
            for _ in range(frames):
                data = process.stdout.read(size)
                if len(data) != size:
                    raise ValueError('Incomplete decode, verify dimensions and frame count')
                yield np.frombuffer(data, np.uint8).reshape(STRIP*3//2, WIDTH)
            if process.wait():
                raise subprocess.CalledProcessError(process.returncode, cmd)
        finally:
            if process.poll() is None:
                process.kill()


def patches(frames, limited=False, *, detail_sums=None):
    """Preserve all luma and 4:2:0 chroma rows, average horizontal blocks."""
    values = []
    for frame in frames:
        if frame.shape != (STRIP*3//2, WIDTH):
            raise ValueError('Expected 96 luma rows and 48 rows per chroma plane')
        if detail_sums is not None:
            detail_sums[len(values)%3] += frame[:STRIP]
        y = frame[:STRIP].reshape(STRIP, BLOCKS, -1).mean(-1)
        uv = frame[STRIP:].reshape(2, STRIP//2, BLOCKS, -1).mean(-1)
        if limited:
            y = (y-16)*255/219
            uv = (uv-128)*255/224 + 128
        values.append(np.concatenate([y, *uv]))
    a = np.asarray(values)
    if len(a) < 18:
        raise ValueError('At least six complete triples required')
    return np.split(a, [STRIP, STRIP+STRIP//2], axis=1)


def phases(samples):
    if len(samples) < 18:
        raise ValueError('At least six complete triples required')
    # Use every frame for the means. Odd/even triples below use complete
    # triples only. Baseline is matched separately per horizontal block.
    means = np.array([samples[k::3].mean(0) for k in range(3)])
    base = means[:, :samples.shape[1]//2].mean(1)
    return base, means-base[:, None, :]


def template(y, source):
    base, delta = phases(y)
    return dict(source=source, frames=len(y), shape=[3,32,48], first_row=2528, block_width=80,
                reference_rows=[2464,2512], baseline_y=np.round(base,2).tolist(),
                delta_y=np.rint(delta[:,-32:]).astype(int).tolist(), full_range=True)


def correlation(a, b):
    a = a.ravel()-a.mean()
    b = b.ravel()-b.mean()
    scale = float(np.linalg.norm(a)*np.linalg.norm(b))
    return round(float(a@b)/scale, 6) if scale else None


def horizontal_detail(array):
    """A five-tap low-pass followed by a zero-sum 16-pixel difference."""
    a = array.astype(float)
    smooth = sum(k*a[:,i:i+a.shape[1]-4] for i,k in enumerate((1,2,3,2,1)))/9
    return (smooth[:,8:-8]-.5*(smooth[:,:-16]+smooth[:,16:]))[:,32:-32]


def texture(photo, fit, phases_y):
    """Check whether photo texture survives despite the brightness change.

    s191_fov signs describe the centre-line scale/offset in reference space.
    No further shift search or frame selection is performed here. Rows beyond
    the still are unmeasurable. Correlations ignore additive DC and gain.
    """
    from PIL import Image, ImageOps
    if fit.get('extrapolated_edges') or 'error' in fit:
        raise ValueError('Need a match supporting all four edges')
    kx,ky = (fit[k]['relative_span_percent']/100 for k in ('x','y'))
    x0,y0 = (fit[k]['edge_loss_percent'][0]/100 for k in ('x','y'))
    if min(kx,ky) <= 0 or x0 < 0 or x0+kx > 1.0001:
        raise ValueError('Unsupported reference window')
    with Image.open(photo) as src:
        image = ImageOps.exif_transpose(src).convert('L')
        w,h = image.size
        coeff = (kx*w/WIDTH,0,x0*w,0,ky*h/HEIGHT,h*(y0+(HEIGHT-STRIP)*ky/HEIGHT))
        ref = image.transform((WIDTH,STRIP), Image.Transform.AFFINE, coeff,
                              resample=Image.Resampling.BICUBIC)
    x = horizontal_detail(np.asarray(ref))
    source_y = (np.arange(HEIGHT-STRIP,HEIGHT)+.5)*ky/HEIGHT+y0
    supported = (source_y >= 0) & (source_y < 1)
    def profile(image):
        detail = horizontal_detail(image)
        return [correlation(a,b) if valid else None
                for a,b,valid in zip(x, detail, supported)]
    return dict(reference=photo.name, registration_frame=fit['frame'],
                row_origin=HEIGHT-STRIP, average=profile(phases_y.sum(0)),
                by_phase=[profile(frame) for frame in phases_y])


def compare(profile, y):
    """Translate measured Y profile vertically in half-row steps, no rescaling."""
    target = np.array(profile['delta_y'], dtype=float)
    if target.shape != (3,32,48) or not profile['full_range']:
        raise ValueError('Expected three full-range phase maps of 32 by 48')
    _, delta = phases(y)
    scores = []
    for half in range(65):
        first = 64-half//2
        pred = delta[:, first:first+32]
        if half%2:
            pred = .5*(pred + delta[:, first-1:first+31])
        scores.append(dict(up=half/2, mae=round(float(np.abs(target-pred).mean()), 4),
                           correlation=correlation(target, pred)))
    return dict(reference=profile['source'], unshifted=scores[0],
                best=min(scores, key=lambda r:r['mae']), shifts=scores)


def summarize(samples, subsample=1):
    """Phase RMS in code values. Report only contiguous supporting rows."""
    base, delta = phases(samples)
    residual = delta-delta.mean(0)
    rms = np.sqrt(np.mean(residual**2, axis=(0,2)))
    level = max(2., 4*float(np.median(rms[:len(rms)//2])))
    centered = samples-samples[:,:samples.shape[1]//2].mean(1,keepdims=True)
    tail = centered[:, -20//subsample:]
    lag = [float(np.abs(tail[:-k]-tail[k:]).mean()) for k in range(1,10)]
    n = len(tail)//6
    alternating = tail[:6*n].reshape(n,2,3,*tail.shape[1:]).mean(0)
    alternating -= alternating.mean(1,keepdims=True)
    repeat = correlation(*alternating)
    periodic = (repeat is not None and repeat > .8 and
                max(lag[2],lag[5],lag[8]) < .8*min(lag[0],lag[1]))
    count = 4//subsample
    starts = [k for k in range(len(rms)//2, len(rms)-count+1)
              if np.all(rms[k:k+count] > level)]
    origin = HEIGHT-STRIP
    mean = delta+base[:, None, :]
    return dict(phase_count=[len(samples[k::3]) for k in range(3)],
                base=base.mean(1).round(3).tolist(),
                row_means=mean.mean(2).round(3).tolist(),
                row_block_sd=mean.std(2).round(3).tolist(),
                profile_rms=rms.round(3).tolist(), threshold=round(level, 3),
                peak_row=origin+int(rms.argmax())*subsample, peak_rms=round(float(rms.max()), 3),
                row_step=subsample, row_origin=origin,
                first_supported_row=origin+starts[0]*subsample if starts and periodic else None,
                phase_repeat_correlation=repeat, periodic=periodic,
                lag1_to_9_mae=np.round(lag,3).tolist())


def report(planes, source, reference=None):
    y,u,v = planes
    result = dict(source=source, frames=len(y), y=summarize(y),
                  u=summarize(u,2), v=summarize(v,2))
    if reference:
        result['profile_match'] = compare(reference, y)
    return result


def write(path, obj):
    path.write_text(json.dumps(obj, separators=(',',':'), allow_nan=False)+'\n', encoding='utf8')


def phase_bytes(profile):
    a = np.asarray(profile['delta_y'])
    if (a.shape != (3,32,48) or not profile.get('full_range') or
            a.dtype.kind not in 'iu' or a.min() < -128 or a.max() > 127):
        raise ValueError('Expected 3 x 32 x 48 signed luma bytes')
    return a.astype(np.int8).tobytes()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie', type=Path)
    p.add_argument('--frames', required=True, type=int, help='Number of frames before STOP transient')
    p.add_argument('--ffmpeg', default='ffmpeg')
    p.add_argument('--limited', action='store_true', help='For limited-range emulator MOV only')
    p.add_argument('--template', type=Path, help='Write relative Y correction map')
    p.add_argument('--phase-file', type=Path, help='Write QEMU signed Y phase table')
    p.add_argument('--compare', type=Path, help='Compare to a previous map')
    p.add_argument('--photo', type=Path, help='Still reference, requires --fit')
    p.add_argument('--fit', type=Path, help='s191_fov measurements including middle frame')
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    if bool(args.fit) != bool(args.photo):
        p.error('Use --photo and --fit together')
    sums = np.zeros((3,STRIP,WIDTH), dtype=float) if args.photo else None
    planes = patches(decode(args.movie, args.ffmpeg, args.frames), args.limited, detail_sums=sums)
    ref = json.loads(args.compare.read_text(encoding='utf8')) if args.compare else None
    result = report(planes, args.movie.name, ref)
    result['limited'] = args.limited
    if sums is not None:
        fit = json.loads(args.fit.read_text(encoding='utf8'))
        if fit['reference'] != args.photo.name or fit['video'] != args.movie.name:
            p.error('Photo or video differs from the supplied fit')
        middle = next(v for v in fit['measurements'] if v['frame'] == fit['frames']//2)
        result['texture'] = texture(args.photo, middle, sums)
    if args.template:
        write(args.template, template(planes[0], args.movie.name))
    if args.phase_file:
        args.phase_file.write_bytes(phase_bytes(template(planes[0], args.movie.name)))
    write(args.output, result)
    print(args.movie.name, 'first supported row', result['y']['first_supported_row'],
          'phase peak', result['y']['peak_rms'], result.get('profile_match',{}).get('best',{}))


if __name__ == '__main__':
    main()
