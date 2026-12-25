"""Left leg pad in shin space (origin knee, -Y to ankle, +Z front, +X outside of the leg)."""
from common import *
FACE, ROLL, BIND, SIDE, STRAP, METAL, WRAP, TIE, CREAMP = range(9)
LO, HI = (-.19, -.60, -.13), (.19, .335, .31)
V0, V1, W = -.548, .298, .140
def zc(y):  # rear plane of the board
    k = np.maximum(-.335 - y, 0); t = np.maximum(y - .13, 0); return .070 + .50 * k * k / (k + .05) - .10 * t * t / (t + .08) 
def uvw(p): return p[:, 0], p[:, 1], p[:, 2] - zc(p[:, 1])
def halfw(y): return W - .012 * sstep(-.36, -.55, y) - .010 * sstep(.20, .30, y)
KR = [(.022, .034), (.088, .032), (.150, .030)]
def bump(u, y):
    """front relief above the 72 mm core"""
    x = lambda c, h: np.sqrt(np.maximum(1 - ((y - c) / h) ** 2, 0))
    inner = sstep(.094, .084, u) * sstep(-.137, -.122, u)
    k = 0
    for c, h in KR: k = np.maximum(k, x(c, h) ** .8 * .024)
    o = np.sqrt(np.maximum(1 - ((u - .111) / .024) ** 2, 0)) ** .85 * .023
    br = 1 - .75 * sstep(.007, 0, np.abs(y + .012)) - .75 * sstep(.007, 0, np.abs(y - .186)) - .6 * sstep(.006, 0, np.abs(y + .335)); o = o * np.clip(br, 0, 1)
    crown = .010 * (1 - ((u + .02) / .12) ** 2)
    g = 0
    for c in (-.335, -.205, .186, .244): g = g + .007 * sstep(.007, 0, np.abs(y - c))        # horizontal breaks
    g = g + .007 * sstep(.005, 0, np.abs(u - .087)) + .004 * sstep(.004, 0, np.abs(u + .108)) * (y < -.012)
    return k * inner + o + np.maximum(crown, 0) * inner * (k == 0) - g * inner
FINE = [0]
def stitches(u, y):
    h = 0; m = 0
    for d, al in ((u - .0905, y), (u + .1035, y), (y + .327, u), (y + .213, u), (y + .197, u), (y - .194, u), (y - .252, u), (y - .236, u), (np.abs(np.abs(u) - .134), y)):
        a, b = stitch(d, al); h = h + a; m = np.maximum(m, b)
    return h, m
def sdf(p):
    p = p.astype(F); u, y, w = uvw(p); n = len(p); o = U(n)
    hw = halfw(y); T = .072; b = bump(u, y)
    if FINE[0]:
        b = b + stitches(u, y)[0] + .0016 * (fbm(p, 24, 3, 3) - .5) + .0030 * (fbm(p, 9, 2, 9) - .5)
        wr = np.abs(vnoise(p * v(1, 2.2, 1), 55, 21) - .5) * 2; b = b - .0010 * sstep(.16, 0, wr) * sstep(.4, .7, fbm(p, 14, 2, 4))
    w2 = w - T / 2; fr = sstep(0, T / 2, w2); w2 = w2 - b * fr
    d2 = box2(u * (W / hw), y - (V0 + V1) / 2, W, (V1 - V0) / 2, .032)
    core = extrude(d2, w2, T / 2, .014) * .86
    mat = np.where(w2 > T / 2 - .014, FACE, SIDE)
    kr = (y > -.012) & (y < .186) & (u < .087) & (u > -.137); mat = np.where((mat == FACE) & (kr | (u > .087)), ROLL, mat)
    cr = (mat == FACE) & (((y > -.205) & (y < -.165)) | ((y > .186) & (y < .244)) | ((y < -.262) & (y > -.292))); mat = np.where(cr, CREAMP, mat)
    o.d, o.m = core.astype(F), mat.astype(np.int32)
    # leather binding round the front and back edges
    for zz in (T - .008, .006):
        r = np.sqrt((d2 + .004) ** 2 + (w - zz) ** 2) - .0062; o.add(r * .9, BIND, .003)
    # calf channel wings
    q = p; ell = np.sqrt((q[:, 0] / .094) ** 2 + ((q[:, 2] + .002) / .088) ** 2); sh = np.abs((ell - 1) * .088) - .0065
    ang = np.arctan2(q[:, 2], np.abs(q[:, 0]) + 1e-6); top = np.where(u > 0, -.055, -.075) - .05 * ang
    wing = smax(smax(sh, np.abs(y + .215) - .150 - .02 * np.cos(ang * 3), .01), -(ang + .95) * .08, .01); o.add(wing * .8, WRAP)
    # knee landing blocks (inside of the leg) and outer knee wing
    o.add(box(p - v(-.093, .040, .012), (.030, .070, .068), .014), WRAP, .006); o.add(box(p - v(.108, .035, .030), (.014, .065, .050), .010), WRAP, .006)
    # straps + buckles
    for i, (c, rx, rz) in enumerate(((-.075, .103, .099), (-.195, .103, .097), (-.305, .101, .095))):
        e = np.sqrt((q[:, 0] / rx) ** 2 + ((q[:, 2] + .002) / rz) ** 2); sag = .010 * np.sin(np.arctan2(q[:, 0], q[:, 2]) + i)
        s = extrude(np.abs((e - 1) * rz), y - c - sag, .0125, .001) - .0014; s = np.maximum(s, p[:, 2] - .085); o.add(s * .85, STRAP)
        bk = p - v(rx * .86, c + .004, -.050); bk = bk @ rot('y', .55); o.add(np.maximum(box(bk, (.004, .018, .020), .002), -box(bk, (.02, .011, .012), .002)), METAL)
    # toe bridge and lace
    o.add(box(xf(p, (0, -.552, zc(np.array([-.552]))[0] + .020), rot('x', -.45)), (.050, .012, .030), .008), BIND, .008)
    o.add(polyline(p, ((-.012, -.555, .215), (-.016, -.572, .222), (0, -.578, .216), (.016, -.572, .222), (.012, -.555, .215)), .0035), TIE)
    return o.d, o.m
def paint(p, n, m):
    u, y, w = uvw(p); N = len(p); c = np.zeros((N, 3), F); r = np.full(N, .5, F); mt = np.zeros(N, F)
    base = {FACE: TAN, ROLL: BROWN, BIND: DARK, SIDE: CREAM * .92, STRAP: BLACK, METAL: STEEL * .7, WRAP: BROWN * .8, TIE: CREAM * .8, CREAMP: CREAM}
    rough = {FACE: .50, ROLL: .46, BIND: .42, SIDE: .58, STRAP: .75, METAL: .38, WRAP: .72, TIE: .85, CREAMP: .55}
    for k in base: s = m == k; c[s] = base[k]; r[s] = rough[k]; mt[s] = .9 if k == METAL else 0
    leather = np.isin(m, (FACE, ROLL, SIDE, CREAMP, BIND))
    t = fbm(p, 7, 5, 11); c *= (.72 + .56 * t)[:, None]                                        # uneven dye
    fr = np.isin(m, (FACE, ROLL, CREAMP)); _, sm = stitches(u, y); c = lay(c, CREAM * .75, sm * fr * .85)
    # wear: high spots rub lighter, grooves hold dirt
    rel = bump(u, y); hi = sstep(.012, .026, rel) * fr * sstep(.40, .70, fbm(p, 26, 4, 5)); c = lay(c, c * 1.75 + .02, hi * .55); r += hi * .12
    dirt = sstep(.004, -.006, rel) * fr; c *= (1 - .45 * dirt)[:, None]
    sc = scuffs(p, 2) * leather; c = lay(c, c * 1.9 + .03, sc * .6); r += sc * .15
    med = sstep(-.105, -.137, u) * sstep(.42, .62, fbm(p * v(1, .5, 1), 30, 4, 8)) * leather; c = lay(c, c * .45, med * .6); r += .1 * med   # ice rub on the inside edge
    low = sstep(-.38, -.56, y) * sstep(.35, .7, fbm(p, 20, 4, 14)); c = lay(c, c * .55, low * .5)
    return np.clip(c, 0, 1), np.clip(r, .05, 1), mt
