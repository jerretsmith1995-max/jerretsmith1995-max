"""Small vectorised SDF toolkit (numpy, float32, points as (N,3))."""
import numpy as np
from concurrent.futures import ThreadPoolExecutor
F = np.float32
def v(*a): return np.array(a, F)
def length(p, axis=-1): return np.sqrt(np.sum(p * p, axis=axis))
def clamp(x, a, b): return np.clip(x, a, b)
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t
def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * 0.25
def smax(a, b, k): return -smin(-a, -b, k)
def rot(axis, a):
    c, s = np.cos(a), np.sin(a)
    if axis == 'x': return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], F)
    if axis == 'y': return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], F)
def xf(p, t, R=None):
    """world -> local of a frame at t with rotation R (columns = axes)"""
    q = p - np.asarray(t, F); return q if R is None else q @ np.asarray(R, F)
def sphere(p, c, r): return length(p - v(*c)) - r
def ellipsoid(p, c, r):
    q = p - v(*c); r = v(*r); k0 = length(q / r); k1 = length(q / (r * r)); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def box(p, h, r=0.0):
    q = np.abs(p) - (v(*h) - r); return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
def box2(x, y, hx, hy, r=0.0):
    a, b = np.abs(x) - hx + r, np.abs(y) - hy + r
    return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r
def capsule(p, a, b, ra, rb=None):
    a, b = v(*a), v(*b); rb = ra if rb is None else rb
    pa, ba = p - a, b - a; h = np.clip(pa @ ba / (ba @ ba), 0, 1); return length(pa - h[:, None] * ba) - (ra + (rb - ra) * h)
def cyl(p, axis, h, r, rnd=0.0):
    """capped cylinder about a principal axis through the origin, half height h"""
    i = 'xyz'.index(axis); o = [j for j in range(3) if j != i]
    a = np.sqrt(p[:, o[0]] ** 2 + p[:, o[1]] ** 2) - r + rnd; b = np.abs(p[:, i]) - h + rnd
    return np.minimum(np.maximum(a, b), 0) + np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) - rnd
def extrude(d2, z, h, r=0.0):
    a, b = d2 + r, np.abs(z) - h + r; return np.minimum(np.maximum(a, b), 0) + np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) - r
def polyline(p, pts, r):
    """tube along a polyline"""
    pts = np.asarray(pts, F); d = np.full(len(p), 1e3, F)
    for a, b in zip(pts[:-1], pts[1:]): d = np.minimum(d, capsule(p, a, b, r))
    return d
def poly2(x, y, pts):
    """signed distance to a 2D polygon"""
    pts = np.asarray(pts, F); n = len(pts); d = (x - pts[0, 0]) ** 2 + (y - pts[0, 1]) ** 2; s = np.ones(len(x), F); j = n - 1
    for i in range(n):
        ex, ey = pts[j] - pts[i]; wx, wy = x - pts[i, 0], y - pts[i, 1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1, c2, c3 = y >= pts[i, 1], y < pts[j, 1], ex * wy > ey * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s); j = i
    return s * np.sqrt(d)
_rng = np.random.default_rng(7); _perm = _rng.permutation(4096); _val = _rng.random(4096).astype(F)
def vnoise(p, f=1.0, seed=0):
    """value noise 0..1"""
    q = p * f + seed * 17.31; i = np.floor(q).astype(np.int64); f_ = (q - i).astype(F); u = f_ * f_ * (3 - 2 * f_); r = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); k = i + o
        h = _val[_perm[(_perm[(_perm[k[:, 0] & 4095] + k[:, 1]) & 4095] + k[:, 2]) & 4095]]
        w = np.prod(np.where(o, u, 1 - u), axis=-1); r = r + h * w
    return r.astype(F)
def fbm(p, f=1.0, oct=4, seed=0, gain=0.5):
    a, s, t = 1.0, 0, 0
    for o in range(oct): s = s + a * vnoise(p, f * 2.03 ** o, seed + o); t += a; a *= gain
    return s / t
class U:
    """union that remembers which material is nearest"""
    def __init__(s, n): s.d = np.full(n, 1e3, F); s.m = np.zeros(n, np.int32)
    def add(s, d, m, k=0.0):
        c = d < s.d; s.m = np.where(c, m, s.m); s.d = (np.minimum(s.d, d) if k == 0 else smin(s.d, d, k)).astype(F); return s
    def cut(s, d, m=None, k=0.0):
        nd = -d
        if m is not None: s.m = np.where(nd > s.d, m, s.m)
        s.d = (np.maximum(s.d, nd) if k == 0 else smax(s.d, nd, k)).astype(F); return s
_pool = ThreadPoolExecutor(4)
def peval(f, p, chunk=200000):
    parts = list(_pool.map(f, [p[i:i + chunk] for i in range(0, len(p), chunk)]))
    if isinstance(parts[0], tuple): return tuple(np.concatenate(c) for c in zip(*parts))
    return np.concatenate(parts)
def grad(f, p, e=4e-4):
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F); g = np.zeros_like(p)
    for o in k:
        d = peval(f, p + o * e); d = d[0] if isinstance(d, tuple) else d; g += o * d[:, None]
    return g / np.maximum(length(g)[:, None], 1e-9)
