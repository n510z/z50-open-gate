"""Offline diagnostic for one locked-off 25p full-range Nikon clip.

Use a known static interval, never infer STOP from scene motion. Fit on
complete triples and score on disjoint later frames after decoding the MOV.
Only phase-dependent offsets are removed. A common vignette survives.
"""
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np

from s193_band import WIDTH, HEIGHT, STRIP, BLOCKS, decode, patches, phases, report, write


def calibrate(samples, step):
    _, delta = phases(samples)
    residual = delta - delta.mean(0)
    r = residual[:, -32//step:]
    # Don't transfer tiny noise from the rest of the scene to the output.
    keep = np.sqrt(np.mean(r*r, axis=(0, 2))) > 0.7
    r[:, ~keep] = 0
    w = WIDTH//step
    x = (np.arange(BLOCKS)+.5)*(w/BLOCKS)
    pixels = np.arange(w)+.5
    return np.rint([[np.interp(pixels, x, row) for row in phase]
                    for phase in r]).astype(np.int16)


def compensate(data, maps, n):
    raw = np.frombuffer(data, np.uint8)
    y, u, v = np.split(raw, [WIDTH*HEIGHT, WIDTH*HEIGHT*5//4])
    for a, m in zip((y,u,v), maps):
        view = a[-m[n%3].size:].reshape(m.shape[1:])
        view[:] = (view.astype(np.int16)-m[n%3]).clip(0,255)


def process(src, dst, frames, maps, ff):
    size = WIDTH*HEIGHT*3//2
    cmd = [str(ff), '-nostdin', '-v', 'error', '-xerror', '-n']
    inp = ['-protocol_whitelist','file','-f','mov','-noautorotate','-i',str(src)]
    read = cmd + inp + ['-map','0:V:0','-frames:v',str(frames),'-fps_mode','passthrough',
                        '-pix_fmt','yuvj420p','-f','rawvideo','-']
    encode = cmd + ['-f','rawvideo','-pix_fmt','yuvj420p','-video_size','3840x2560',
                    '-framerate','25','-i','-'] + inp + [
        '-map','0:v','-map','1:a:0','-af',f'atrim=end_sample={frames*1920}',
        '-c:a','pcm_s16le','-c:v','libx264','-threads','4','-preset','veryfast',
        '-crf','14','-color_range','pc','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709','-movflags','+faststart',str(dst)]
    with subprocess.Popen(read, stdout=subprocess.PIPE) as dec:
        try:
            with subprocess.Popen(encode, stdin=subprocess.PIPE) as enc:
                try:
                    for i in range(frames):
                        data = bytearray(dec.stdout.read(size))
                        if len(data) != size:
                            raise ValueError('Incomplete source')
                        compensate(data, maps, i)
                        enc.stdin.write(data)
                    enc.stdin.close()
                    if enc.wait():
                        raise subprocess.CalledProcessError(enc.returncode, encode)
                finally:
                    if enc.poll() is None:
                        enc.kill()
            if dec.wait():
                raise subprocess.CalledProcessError(dec.returncode, read)
        finally:
            if dec.poll() is None:
                dec.kill()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie', type=Path)
    p.add_argument('static', type=Path, help='Verified s192 static STOP report')
    p.add_argument('output', type=Path)
    p.add_argument('--ffmpeg', default='ffmpeg')
    p.add_argument('--train', type=int, default=48)
    args = p.parse_args()
    meta = json.loads(args.static.read_text(encoding='utf8'))
    count = meta['tail_start']
    if (meta['movie'] != args.movie.name or meta['earlier_jumps'] or
            not count or count+meta['tail_frames'] != meta['frames'] or
            args.train % 3 or not 18 <= args.train <= count-18 or
            args.output.exists() or args.output.with_suffix('.json').exists()):
        p.error('Check clip, calibration interval and output paths')
    planes = patches(decode(args.movie,args.ffmpeg,count))
    train = [a[:args.train] for a in planes]
    if not report(train,args.movie.name)['y']['periodic']:
        p.error('No repeatable three-frame error')
    maps = [calibrate(a,step) for a,step in zip(train,(1,2,2))]
    process(args.movie,args.output,count,maps,args.ffmpeg)
    corrected = patches(decode(args.output,args.ffmpeg,count))
    def score(a, name):
        return report([v[args.train:] for v in a],name)
    result = dict(training_frames=args.train, kept=count, trimmed=meta['tail_frames'],
                  before=score(planes,args.movie.name),after=score(corrected,args.output.name))
    write(args.output.with_suffix('.json'),result)
    for key in ('before','after'):
        print(key, [result[key][ch]['peak_rms'] for ch in 'yuv'])


if __name__ == '__main__':
    main()
