#!/usr/bin/env python3
"""Simulates the shovelled bank around the rink on an unrolled (along perimeter s, outward t) heightfield:
shovel throws land near the crest as angular slabs and clods, slump to an angle of repose, get cut by the blade on the rink side and wind-smoothed on the far side.
Writes banks.webp (lossless): R,G = height (hi, lo; 0.6 mm steps, 50 mm offset)."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
OUT = sys.argv[1]; rng = np.random.default_rng(42)
HW, Z0, Z1, R = 12., -24., 20., 2.
seg = [2 * (HW - R), np.pi * R / 2, (Z1 - Z0) - 2 * R, np.pi * R / 2] * 2; L = sum(seg)
W, H, T0, T1 = 6144, 192, -.6, 3.4; ds, dt = L / W, (T1 - T0) / H
s = (np.arange(W) + .5) * ds; t = T0 + (np.arange(H) + .5) * dt; SS, TT = np.meshgrid(s, t)
def s_of(side, v):  # side + world coordinate -> s
    return {'back': v + HW - R, 'right': seg[0] + seg[1] + v - (Z0 + R), 'near': sum(seg[:4]) + (HW - R) - v, 'left': sum(seg[:6]) + (Z1 - R) - v}[side]
def n1(cell, seed, amp=1., oct=3):
    r = np.random.default_rng(seed); o = np.zeros(W); a = 1.
    for k in range(oct):
        n = max(3, int(L / cell * 2 ** k)); g = r.standard_normal(n); x = s / L * n; i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f); o += a * (g[i % n] * (1 - f) + g[(i + 1) % n] * f); a *= .5
    return o * amp
def n2(cell, seed, oct=4):
    r = np.random.default_rng(seed); o = np.zeros((H, W)); a = 1.; tot = 0
    for k in range(oct):
        nx = max(3, int(L / cell * 2 ** k)); ny = max(2, int((T1 - T0) / cell * 2 ** k)) + 4
        if nx > W: break
        g = r.standard_normal((ny, nx)); g = np.concatenate([g, g[:, :4]], 1)
        o += a * ndi.map_coordinates(g, [(TT - T0) / (T1 - T0) * (ny - 4) + 1, (SS / L * nx) % nx], order=1 if k > 2 else 3, mode='nearest'); tot += a * a; a *= .5
    return o / np.sqrt(tot)
def sm(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def bump(c, w, e): d = np.abs((s - c + L / 2) % L - L / 2); return 1 - sm(d, w / 2 - e / 2, w / 2 + e / 2)
wrap = lambda a, sig: ndi.gaussian_filter(a, sig, mode=('nearest', 'wrap'))

alcove = bump(s_of('left', -6.5), 4.4, 1.0)
gaps = np.clip(bump(s_of('back', -7.4), 1.7, .9) + bump(s_of('right', -14.6), 1.9, .9) + bump(s_of('near', 4.5), 1.8, .9), 0, 1)
crest = .78 + n1(5, 1, .11) + n1(1.3, 2, .05) + alcove * 1.45; h0 = np.clip(.43 + n1(7, 3, .11) + n1(1.6, 4, .055), .27, .68)
toe = n1(2.2, 5, .055) + n1(.5, 6, .03) + alcove * 1.35
# base ridge: steep pushed-up inner face, soft lee side
x = (TT - toe) / np.maximum(crest - toe, .2); inner = np.clip(x, 0, 1); inner = inner ** .85 * (1.12 - .12 * inner)
y = np.clip((TT - crest) / (1.55 + n1(4, 7, .2)), 0, 1.4); outer = np.exp(-(y * 1.75) ** 1.7)
Hh = h0 * np.where(TT < crest, np.maximum(inner, 0), outer) * .8
Hh += .03 * n2(.7, 8) * sm(Hh, .02, .2)

def relax(a, tan, it):
    for _ in range(it):
        for ax, d, sh in ((0, dt, 1), (0, dt, -1), (1, ds, 1), (1, ds, -1)):
            b = np.roll(a, sh, ax); 
            if ax == 0: (b[0] if sh == 1 else b[-1])[:] = a[0] if sh == 1 else a[-1]
            q = np.maximum(a - b - tan * d, 0) * .22; a = a - q; q = np.roll(q, -sh, ax)
            if ax == 0: (q[-1] if sh == 1 else q[0])[:] = 0
            a = a + q
    return a
def throws(a, n, smin, smax, spread, hk):
    for _ in range(n):
        c = rng.random() * W; j = int(c); tc = crest[j] + rng.normal(-.05, spread); r = smin + (smax - smin) * rng.random() ** 2
        an = rng.random() * 3.14; ex, ey = r * (.7 + .8 * rng.random()), r * (.5 + .5 * rng.random()); pw = rng.choice([2., 3., 6., 9.])
        k = int(max(ex, ey) * 1.5 / ds) + 2; ii = np.arange(j - k, j + k + 1); jt = int((tc - T0) / dt); j0, j1 = max(0, jt - k), min(H, jt + k + 1)
        if j1 <= j0: continue
        u = (ii * ds - c * ds)[None]; v = (t[j0:j1] - tc)[:, None]; p = (u * np.cos(an) + v * np.sin(an)) / ex; q = (-u * np.sin(an) + v * np.cos(an)) / ey
        d = (np.abs(p) ** pw + np.abs(q) ** pw); m = np.clip(1.25 - d, 0, 1) ** (.5 if pw > 4 else 1.); hh = r * hk * (.6 + .7 * rng.random())
        top = hh * m * (1 + rng.normal(0, .45) * p + rng.normal(0, .45) * q); idx = ii % W; sub = a[j0:j1][:, idx]; w = h0[j] / .43 * (1 - gaps[j])
        a[j0:j1][:, idx] = sub; base = a[j0:j1]; base[:, idx] = sub + np.maximum(top, 0) * w
    return a
Hh = throws(Hh, 1500, .12, .30, .26, .34); Hh = relax(Hh, 1.1, 22)
# shovel cuts: flat, steep facets a blade wide, with fine drag grooves
j = 0.
while j < L:
    w = .36 + rng.random() * .2
    if rng.random() < .62:
        i0, i1 = int(j / ds), int(min(L, j + w) / ds); mid = (i0 + i1) // 2 % W; tt0 = toe[mid] + rng.normal(.05, .06); sl = rng.uniform(1.3, 3.0); yaw = rng.normal(0, .22)
        loc = (np.arange(i0, i1) - (i0 + i1) / 2) * ds; pl = (TT[:, i0:i1] - tt0 - yaw * loc[None]) * sl + .02 + .006 * np.sin(loc * 260 + j)[None] * (rng.random() < .5)
        cur = Hh[:, i0:i1]; cut = np.where(TT[:, i0:i1] < crest[mid] + .1, np.maximum(pl, 0), 9); Hh[:, i0:i1] = np.minimum(cur, np.maximum(cut, np.minimum(cur, .012)))
    j += w * rng.uniform(.8, 1.5)
Hh = throws(Hh, 5200, .035, .12, .30, .55); Hh = relax(Hh, 2.2, 5)
Hh = throws(Hh, 9000, .018, .05, .36, .7)
# crumbs that rolled down to the ice on the rink side
for _ in range(5200):
    c = rng.random() * W; j = int(c); r = .010 + .032 * rng.random() ** 2.2; tc = toe[j] + .06 - abs(rng.normal(0, .15)); k = int(r * 1.5 / ds) + 1
    ii = np.arange(j - k, j + k + 1); jt = int((tc - T0) / dt); j0, j1 = max(0, jt - k), min(H, jt + k + 1)
    if j1 <= j0: continue
    d2 = ((ii * ds - c * ds)[None] ** 2 + (t[j0:j1] - tc)[:, None] ** 2) / r ** 2; b = Hh[j0:j1]; b[:, ii % W] += r * 1.1 * np.sqrt(np.clip(1.1 - d2, 0, 1)) * (1 - gaps[j])
# wind packs and smooths the lee side, with shallow ripples
lee = sm(TT, crest + .05, crest + .7); soft = wrap(Hh, (4.5, 5)); Hh = Hh * (1 - lee * .85) + (soft + .006 * n2(.35, 12) + .02 * n2(1.1, 13)) * lee * .85
rough = n2(.09, 14, 3); Hh += .0035 * rough * sm(Hh, .02, .12) * (1 - .6 * lee)
# entrances: trampled down with a lumpy packed floor
tr = .035 + .012 * n2(.22, 15) + .01 * n2(.5, 16); G = gaps[None]; Hh = Hh * (1 - G) + np.minimum(Hh, np.maximum(tr, 0) * sm(TT, -.35, .1) + .05 * Hh) * G
al = alcove[None] * (1 - sm(TT, crest - .75, crest - .35)) * sm(TT, -.1, .25); Hh = Hh * (1 - al) + (.03 + .013 * n2(.2, 17) + .008 * n2(.5, 18)) * al
# thin out below the ice at both feet so the contact line is ragged
foot = sm(TT, T1 - .1, T1 - 1.2 + .25 * n2(1.2, 19)); Hh = Hh * np.clip(foot, 0, 1) - .02 * (1 - np.clip(foot, 0, 1))
f0 = sm(TT, toe - .5, toe + .03); Hh = Hh - .012 * (1 - f0) + .004 * n2(.12, 20, 2) * (1 - f0)
Hh[:2] = -.03; Hh[-2:] = -.03
Hh = np.where(Hh > .5, .5 + .3 * np.tanh((Hh - .5) / .3), Hh); Hh = wrap(Hh, .62)
q = np.clip(np.round((Hh + .05) / .0006), 0, 65535).astype(np.uint32); im = np.dstack([q >> 8, q & 255, q * 0]).astype(np.uint8)
# image rows run along t; wrap into 3 bands of 2048 so mobile texture limits are never an issue
im = np.concatenate([im[:, k * 2048:(k + 1) * 2048] for k in range(3)], 0)
Image.fromarray(im).save(OUT, lossless=True, quality=100, method=6, exact=True); print(L, Hh.min(), Hh.max(), np.percentile(Hh.max(0), [5, 50, 95]), im.shape, len(open(OUT, 'rb').read()) >> 10, 'KB')
if len(sys.argv) > 2:  # shaded preview
    gy, gx = np.gradient(Hh, dt, ds); n = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); sh = np.clip((-gx * .6 + gy * -.6 + .5) * n, 0, 1) * .9 + .1
    P = [sh[:, a:a + 1400] for a in (0, 1900, 4600)]; Image.fromarray((np.concatenate(P, 0) * 255).astype(np.uint8)).save(sys.argv[2])
