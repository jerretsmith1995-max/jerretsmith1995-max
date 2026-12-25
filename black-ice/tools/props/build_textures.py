#!/usr/bin/env python3
"""Packs the props texture array layers. usage: build_textures.py <dir with downloaded Poly Haven 1k files> <out dir>
Every layer is two WebPs: NN_a (albedo, AO multiplied in) and NN_n (normal x, normal y, roughness)."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
D, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def im(p, size=1024, mode='RGB'):
    i = Image.open(p).convert(mode)
    if i.size != (size, size): i = i.resize((size, size), Image.LANCZOS)
    return np.asarray(i, np.float32) / 255
def tex(n, k): return f'{D}/tex/{n}_{k}.jpg'
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def noise(size, cell, octaves=4, seed=0):
    """tileable fbm in 0..1"""
    r = np.random.default_rng(seed); o = np.zeros((size, size), np.float32); a = 1; t = 0
    for k in range(octaves):
        n = max(2, size * 2 ** k // cell); n = min(n, size)
        g = r.random((n, n), np.float32); g = np.pad(g, 3, mode='wrap')
        z = ndi.zoom(g, size / n, order=3)[int(3 * size / n):, int(3 * size / n):][:size, :size]
        o += z * a; t += a; a *= .5
    o /= t; return (o - o.min()) / (o.max() - o.min())
def h2n(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    l = np.sqrt(dx * dx + dy * dy + 1); return np.stack([-dx / l * .5 + .5, dy / l * .5 + .5], -1)
def addn(n, m, k=1):
    v = np.clip((n[..., :2] * 2 - 1) + (m[..., :2] * 2 - 1) * k, -.98, .98); return v * .5 + .5
def save(i, a, n, r, size=1024, qa=72, qn=74, name=None):
    A = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); N = Image.fromarray((np.clip(np.dstack([n[..., 0], n[..., 1], r]), 0, 1) * 255 + .5).astype(np.uint8))
    if size != A.size[0]: A = A.resize((size, size), Image.LANCZOS); N = N.resize((size, size), Image.LANCZOS)
    A.save(f'{OUT}/{i:02d}_a.webp', quality=qa, method=6); N.save(f'{OUT}/{i:02d}_n.webp', quality=qn, method=6)
    print(i, name, size, os.path.getsize(f'{OUT}/{i:02d}_a.webp') // 1024, os.path.getsize(f'{OUT}/{i:02d}_n.webp') // 1024)
def ph(n, ao=.7):
    a = lin(im(tex(n, 'Diffuse'))) * (1 - ao + ao * im(tex(n, 'AO'), mode='L')[..., None]); return a, im(tex(n, 'nor_gl')), im(tex(n, 'Rough'), mode='L')

# 0 clean snow, 1 snow with boot prints. Photogrammetry snow is captured grey: normalise to a fresh-snow albedo and keep only relative variation.
for i, n in ((0, 'snow_02'), (1, 'snow_01')):
    a, N, r = ph(n, .5); N = N - N.mean((0, 1)) + .5; l = a.mean(-1, keepdims=True); m = np.median(l)
    v = np.clip(l / m, .25, 1.12) ** .8; v = v * .86
    c = v * np.stack([1 - (1 - v[..., 0]) * .25, np.ones(v.shape[:2]), 1 + (1 - v[..., 0]) * .12], -1)  # dirt lifted to blue-ish shade
    save(i, srgb(c), N, np.clip(r * .5 + .45, 0, 1), name=n, qa=62)
# 2 hut boards, 3 rough wood, 4 pine bark
for i, n, g in ((2, 'weathered_planks', 1.5), (3, 'rough_wood', 1.05), (4, 'pine_bark', 1.0)):
    a, N, r = ph(n); save(i, srgb(a * g), N, r, name=n)
# 5 pale raw boards, grain along V
a, N, r = ph('raw_plank_wall', .6); a = np.rot90(a); r = np.rot90(r); N = np.rot90(N); N = np.stack([1 - N[..., 1], N[..., 0]], -1)
save(5, srgb(a * .95), N, r, name='raw planks', qa=68)
# 6 sawn log end: rings, checks, saw marks (radius fills the tile)
S = 512; y, x = np.mgrid[0:S, 0:S] / S * 2 - 1; w1, w2 = noise(S, 128, 3, 1) - .5, noise(S, 128, 3, 2) - .5
rr = np.hypot(x + w1 * .18, y + w2 * .18); th = np.arctan2(y, x)
ring = .5 + .5 * np.sin(rr * 170 + noise(S, 64, 3, 3) * 5); ring = ring ** 1.6
base = np.stack([.52, .34, .185], -1)[None, None] * (1 - .26 * ring[..., None]) * (.75 + .5 * noise(S, 16, 4, 4)[..., None])
heart = np.clip(1.15 - rr * 1.6, 0, 1)[..., None]; base = base * (1 - heart * np.array([.12, .28, .4]))
crack = np.zeros((S, S))
for k in range(9):
    t0 = rng.random() * 6.28; ln = .35 + rng.random() * .6; d = np.abs(np.angle(np.exp(1j * (th - t0 - w1 * .7)))) * rr; crack = np.maximum(crack, np.clip(1 - d / (.004 + .02 * np.clip(rr - (1 - ln), 0, 1)), 0, 1) * (rr > 1 - ln))
saw = .5 + .5 * np.sin((x * .9 + y * .35 + (y ** 2) * .1) * 120 + w1 * 4)
base = base * (1 - .85 * crack[..., None]) * (.94 + .06 * saw[..., None]); edge = np.clip((rr - .86) / .05, 0, 1)[..., None]; base = base * (1 - edge) + np.array([.07, .045, .03]) * edge
save(6, srgb(base), h2n(-crack * 3 - ring * .25 + saw * .25, 1.2), .8 + 0 * rr, 512, name='log end')
# 7 red enamel goal paint: chips to primer and steel, rust bleed, puck scuffs, scratches
S = 1024; f = noise(S, 200, 6, 11); g = noise(S, 48, 5, 12); m4 = im(tex('rusty_metal_04', 'Diffuse')); rust_mask = np.clip((m4[..., 0] - m4[..., 2] - .08) * 4, 0, 1)
hd = im(tex('rusty_metal_04', 'Displacement'), mode='L'); hd = (hd - hd.min()) / (np.ptp(hd) + 1e-6)
c = f * .28 + g * .5 + hd * .3; t = np.quantile(c, .962); chip = np.clip((c - t) / .008, 0, 1); prim = np.clip((c - t + .016) / .006, 0, 1); bleed = np.clip((ndi.gaussian_filter(chip, (22, 5), mode='wrap')) * 2.2, 0, 1)
red = np.array([.50, .018, .016]) * (.78 + .34 * noise(S, 256, 4, 13)[..., None]) * (.95 + .1 * noise(S, 8, 2, 14)[..., None])
steel = lin(im(tex('rusty_metal_04', 'Diffuse'))) * np.array([.8, .62, .5]) * .8; primer = np.array([.42, .36, .33])
col = red * (1 - .55 * bleed[..., None] * np.array([.5, 1, 1])) + bleed[..., None] * np.array([.05, .016, .004]); col = col * (1 - prim[..., None]) + primer * prim[..., None]; col = col * (1 - chip[..., None]) + steel * chip[..., None]
I = Image.new('L', (S, S), 0); d = ImageDraw.Draw(I)
for k in range(46):
    X, Y, L, W = rng.integers(0, S), rng.integers(0, S), rng.integers(30, 220), rng.integers(3, 26); an = rng.normal(0, .35)
    for q in range(5): o = rng.normal(0, W * .5); d.line([X, Y + o, X + L * np.cos(an), Y + o + L * np.sin(an)], fill=int(rng.integers(60, 230)), width=int(rng.integers(1, 7)))
scuff = np.asarray(I.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255 * (.35 + .9 * noise(S, 10, 3, 15)) ; scuff = np.clip(scuff, 0, .92)
I = Image.new('L', (S, S), 0); d = ImageDraw.Draw(I)
for k in range(130): X, Y, an, L = rng.integers(0, S), rng.integers(0, S), rng.random() * 6.28, rng.integers(10, 130); d.line([X, Y, X + L * np.cos(an), Y + L * np.sin(an)], fill=int(rng.integers(50, 200)), width=1)
scr = np.asarray(I, np.float32) / 255
col = col * (1 - scuff[..., None]) + np.array([.018, .017, .018]) * scuff[..., None]; col = col * (1 - .4 * scr[..., None]) + np.array([.4, .22, .2]) * .4 * scr[..., None]
r = .33 + .16 * noise(S, 100, 4, 16) + scuff * .3 + scr * .2; r = r * (1 - prim) + .7 * prim; r = r * (1 - chip) + (.5 + .4 * rust_mask) * chip
save(7, srgb(col), addn(h2n(-prim * 1.6 - chip * 1.2 + noise(S, 20, 3, 17) * .8, 1.3), np.dstack([im(tex('rusty_metal_04', 'nor_gl'))[..., 0] * chip + .5 * (1 - chip), im(tex('rusty_metal_04', 'nor_gl'))[..., 1] * chip + .5 * (1 - chip)])), r, name='goal paint', qa=80)
# 8 scuffed neutral sheet metal / enamel / plastic (tinted per vertex)
a, N, r = ph('blue_metal_plate', .3); l = a[..., 2:3] * .5 + a[..., 1:2] * .5; l = l / np.median(l); wear = np.clip((ndi.gaussian_filter(l[..., 0], 1) - 1.3) * 2, 0, 1)
save(8, srgb(np.repeat(np.clip(l, .3, 1.7) * .5, 3, -1)), N, r, 512, name='neutral metal')
# 9 wool plaid pushed to red and charcoal
a, N, r = ph('wool_boucle', .5); l = a.mean(-1, keepdims=True); l = l / l.max(); k = np.clip(l * 2.2, 0, 1)
yel = np.clip((a[..., :1] - a[..., 2:3]) * 6, 0, 1) * .8
c = np.array([.028, .025, .03]) * (1 - k) + np.array([.50, .035, .03]) * k; c = c * (1 - yel) + np.array([.62, .5, .3]) * k * yel; c = c * (.55 + .6 * l)
save(9, srgb(c), N, np.clip(r, .8, 1), name='plaid wool', qa=70, qn=60)
# 10 heavy woven nylon/canvas, 11 pebbled white vinyl/leather (tinted)
a, N, r = ph('denim_fabric_05', .6); l = a.mean(-1, keepdims=True); save(10, srgb(np.repeat(np.clip(l / np.median(l), .2, 2) * .5, 3, -1)), N, np.clip(r, .6, 1), 512, name='canvas')
a, N, r = ph('leather_white', .6); l = a.mean(-1, keepdims=True); save(11, srgb(np.repeat(np.clip(l / np.median(l), .2, 1.6) * .5, 3, -1)), N, np.clip(r, .4, 1), 512, name='vinyl')

# 12, 13 model atlases
def model(m, stem, size, fix=None):
    t = f'{D}/mod/{m}/textures/{stem}_'; a = im(t + 'diff_1k.jpg'); 
    if fix: a = fix(a.copy())
    arm = im(t + 'arm_1k.jpg'); n = im(t + 'nor_gl_1k.jpg') if os.path.exists(t + 'nor_gl_1k.jpg') else np.full((1024, 1024, 3), .5, np.float32)
    a = srgb(lin(a) * (.35 + .65 * arm[..., :1])); q = np.dstack([a, n[..., :2], arm[..., 1:2]]); s = 1024 // size
    return q.reshape(size, s, size, s, 6).mean((1, 3))
def fill(a, x0, y0, x1, y1, sx=0, sy=0):  # cover a sticker/label with a neighbouring patch
    a[y0:y1, x0:x1] = a[y0 + sy:y1 + sy, x0 + sx:x1 + sx]; return a
def fix_boom(a): a = fill(a, 555, 380, 700, 505, -260, 0); a = fill(a, 705, 505, 850, 640, 0, 130) if False else a; a[505:640, 705:850] = a[430:565, 100:245]; a[770:905, 705:850] = a[430:565, 100:245]; return a
def fix_thermos(a): a[770:915, 270:350] = a[770:915, 180:260]; return a
def fix_boots(a): a[45:95, 430:560] = a[110:160, 430:560]; a[380:440, 620:760] = a[460:520, 620:760]; return a
def fix_glove(a): a[690:790, 170:300] = a[590:690, 170:300]; return a
def atlas(i, cells, name):
    A = np.full((1024, 1024, 6), .5, np.float32)
    for (x, y), q in cells: s = q.shape[0]; A[y:y + s, x:x + s] = q
    save(i, A[..., :3], A[..., 3:5], A[..., 5], name=name, qa=80, qn=80)
atlas(12, [((0, 0), model('barrel_stove', 'barrel_stove', 512)), ((512, 0), model('boombox', 'boombox', 512, fix_boom)), ((0, 512), model('modified_thermos', 'modified_thermos', 512, fix_thermos)), ((512, 512), model('wooden_lantern_01', 'wooden_lantern_01', 512))], 'atlas A')
atlas(13, [((0, 0), model('wooden_axe_02', 'wooden_axe_02', 512)), ((512, 0), model('wooden_crate_02', 'wooden_crate_02', 512)), ((0, 512), model('dry_branches_medium_01', 'dry_branches_medium_01', 512)), ((512, 512), model('rubber_boots', 'rubber_boots', 256, fix_boots)), ((768, 512), model('garden_gloves_01', 'garden_gloves_01', 256, fix_glove)), ((512, 768), model('boombox', 'boombox_speakers', 256)), ((768, 768), model('fishermans_hat', 'fishermans_hat', 256))], 'atlas B')
