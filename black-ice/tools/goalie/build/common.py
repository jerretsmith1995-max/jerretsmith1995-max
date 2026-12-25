from sdf import *
def hexc(h): 
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], F); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(F)
# shared palette: vintage tan leather, chocolate trim, cream, navy, oxblood
TAN, BROWN, DARK, CREAM = hexc('#9a6637'), hexc('#54311c'), hexc('#2a1a12'), hexc('#d9ceb6')
NAVY, OX, BLACK, STEEL = hexc('#1a2438'), hexc('#6d1f1c'), hexc('#121315'), hexc('#b9bcc0')
WOOD, TAPE = hexc('#c49a62'), hexc('#d6d3ca')
def lay(c, col, a): return c + (np.asarray(col, F) - c) * a[:, None]
def stitch(d_line, along, pitch=0.0055, w=0.0009, h=0.0006):
    """raised thread in a slight groove: returns height offset, mask"""
    s = np.abs((along / pitch) % 1 - .5) * 2
    m = sstep(w * 1.35, w * .5, np.abs(d_line)) * sstep(.12, .3, 1 - s * .92 + .0); g = sstep(w * 3.2, 0, np.abs(d_line))
    return h * m - h * .7 * g, m
def scuffs(p, seed=0, f=60):
    """anisotropic scratches 0..1"""
    a = vnoise(p * v(1, .12, .3), f, seed); b = vnoise(p * v(.15, 1, .3), f * .9, seed + 3); m = fbm(p, 9, 3, seed + 5)
    return sstep(.80, .97, np.maximum(a, b)) * sstep(.42, .68, m)
def grime(p, seed=0): return sstep(.35, .75, fbm(p, 11, 5, seed))
