"""Fit a *relative* sector correction on a PC. Never writes to the card.

Model: full-range BT.709, angular interpolation, unity luma-delta gain.
The 32-column order is a Z30 hypothesis for Z50. See RECORD-HARDWARE-RU.md.
No vendor tables, offsets or absolute registers are generated here.
"""
import binascii
from pathlib import Path
import struct

import numpy as np

# Counterclockwise from positive Cb, then map angle index to packed column.
HW = np.array([*range(24, 32), *range(23, 15, -1),
               *range(8), *range(15, 7, -1)])
DEFAULT = Path(__file__).resolve().parent


def samples(path, x=None):
    """Evaluate Z3D1 on 33^3 full-range RGB samples, R fastest."""
    with Path(path).open('rb') as f:
        data = f.read(37 + 65**3 * 12)
    if len(data) < 36:
        raise ValueError('short Z3D')
    magic, n = struct.unpack_from('<4sI', data)
    if magic != b'Z3D1' or not 2 <= n <= 65 or len(data) != 36 + 12 * n**3:
        raise ValueError('bad Z3D1 size or header')
    if binascii.crc32(data[:-4]) != struct.unpack_from('<I', data, len(data)-4)[0]:
        raise ValueError('Z3D CRC32 mismatch')
    lo, hi = np.frombuffer(data, '<i4', count=6, offset=8).reshape(2, 3)
    if np.any(lo >= hi) or np.any(lo < -1048576) or np.any(hi > 1048576):
        raise ValueError('invalid domain')
    rgb = np.frombuffer(data, '<i4', count=3*n**3, offset=32).reshape(-1, 3)
    if rgb.min() < -1048576 or rgb.max() > 1048576:
        raise ValueError('out-of-range LUT nodes')
    if x is None: x = np.indices((33, 33, 33))[::-1].reshape(3, -1).T / 32
    # Tetrahedral interpolation, clipping after interpolation.
    coords = np.clip((65535*x - lo) / (hi-lo), 0, 1) * (n-1)
    p = np.minimum(coords.astype(int), n-2)
    frac = coords-p
    order = np.argsort(-frac, axis=1)
    strides = np.array([1, n, n*n])
    i0 = p @ strides
    corners = np.column_stack((i0, i0[:, None] + np.cumsum(strides[order], axis=1)))
    weights = -np.diff(np.take_along_axis(frac, order, axis=1),
                       prepend=1., append=0., axis=1)
    return x, np.clip(np.einsum('ijk,ij->ik', rgb[corners], weights) / 65535, 0, 1)


def _ycc(rgb):
    y = rgb @ np.array([.2126, .7152, .0722])
    return y, (rgb[:, 2]-y)/1.8556, (rgb[:, 0]-y)/1.5748


def _basis(u, v):
    hue = np.arctan2(v, u) * (16 / np.pi)
    h = np.floor(hue).astype(int)
    f = hue - h
    w = np.zeros((len(u), 32))
    w[np.arange(len(u)), h % 32] = 1-f
    w[np.arange(len(u)), (h+1) % 32] = f
    return w


def _solve(x, target):
    y, u, v = _ycc(x)
    Y, U, V = _ycc(target)
    w = _basis(u, v)
    # Chroma rotation/scale and luma delta are independent least-squares
    # problems. Different basis functions share a periodic smoothness prior.
    bu, bv = w*u[:, None], w*v[:, None]
    norms = bu.T @ bu + bv.T @ bv
    diff = np.eye(32) - np.roll(np.eye(32), 1, axis=0)
    penalty = .02 * (diff.T @ diff) + 1e-7*np.eye(32)
    rhs = np.column_stack((bu.T@U + bv.T@V, bv.T@U - bu.T@V))
    a, b = np.linalg.solve(norms + penalty, rhs).T
    basis = np.column_stack((bu, bv))
    normal = basis.T @ basis + np.kron(np.eye(2), penalty)
    e, f = np.linalg.solve(normal, basis.T @ (Y-y)).reshape(2, 32)
    # Limit relative terms well inside signed 12-bit saturation. Preserve
    # exact c=-b and d=a after quantisation, including extreme input LUTs.
    rows = np.rint(256*np.stack((a, b, -b, a, e, f))).clip(-1024, 1024)
    packed = np.empty((6, 32), dtype='<i2')
    packed[:, HW] = rows
    return packed


def fit(path):
    """Return a C-contiguous (6,32) little-endian int16 Q8 delta matrix.

    Rows are A,B,-B,A,E,F. Identity column = [256,0,0,256,0,0].
    Left-compose with stock. Do not replace stock with these values.
    """
    return _solve(*samples(path))


def predict(rgb, packed):
    """Host approximation for N x 3 normalized RGB values."""
    y, u, v = _ycc(np.asarray(rgb, dtype=float))
    a, b, c, d, e, f = (np.asarray(packed)[:, HW] @ _basis(u, v).T) / 256.
    Y = y + e*u + f*v
    R, B = Y+1.5748*(c*u+d*v), Y+1.8556*(a*u+b*v)
    return np.clip(np.column_stack((R, (Y-.2126*R-.0722*B)/.7152, B)), 0, 1)


def evaluate(path):
    x, target = samples(path)
    packed = _solve(x, target)
    rms = lambda pred: float(255*np.sqrt(np.mean((pred-target)**2)))
    # Unconstrained least-squares baseline with three independent 1D curves.
    independent = np.empty_like(x)
    for i in range(3):
        levels = np.int32(x[:, i]*32)
        independent[:, i] = (np.bincount(levels, weights=target[:, i]) /
                             np.bincount(levels))[levels]
    return dict(identity=rms(x), curves=rms(independent),
                sectors=rms(predict(x, packed)), low=int(packed.min()),
                high=int(packed.max()))


if __name__ == '__main__':
    import sys
    paths = [Path(arg) for arg in sys.argv[1:]] or [
        *sorted((DEFAULT/'card').glob('*.Z3D')), DEFAULT/'out/library/LUT01.Z3D']
    print('file           identity  1D    sectors   min    max  (RMSE out of 255)')
    for path in paths:
        print(f'{path.name:14} ' + ('{identity:7.2f} {curves:6.2f} {sectors:7.2f} '
                                  '{low:6} {high:6}').format(**evaluate(path)))
