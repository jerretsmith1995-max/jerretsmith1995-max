"""SDF -> low poly mesh with UVs, and texel-space baking helpers."""
import numpy as np, numba as nb, time
from skimage import measure
import fast_simplification, xatlas, trimesh
from sdf import *
def pd(f, p):
    d = peval(f, p); return d[0] if isinstance(d, tuple) else d
def march(f, lo, hi, vox):
    """sparse marching cubes: coarse pass finds active blocks, dense eval only near the surface"""
    lo, hi = np.array(lo, F), np.array(hi, F); n = np.ceil((hi - lo) / vox).astype(int) + 1
    c = 4; nc = np.ceil((n - 1) / c).astype(int) + 1; ax = [lo[i] + np.arange(nc[i]) * vox * c for i in range(3)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3).astype(F); dc = pd(f, g)
    from scipy.ndimage import zoom
    n = (nc - 1) * c + 1; vol = zoom(dc.reshape(nc), n / nc, order=1, grid_mode=False).astype(F)
    m = np.abs(vol) < vox * c * 1.8 + 0.004; idx = np.argwhere(m)
    vol[m] = pd(f, (lo + idx * vox).astype(F))
    V, T, _, _ = measure.marching_cubes(vol, 0, spacing=(vox,) * 3); V = V + lo
    return V.astype(F), T[:, ::-1].astype(np.int32)
def project(f, V, it=3):
    for _ in range(it): d = pd(f, V); V = V - grad(f, V) * d[:, None] * 0.9
    return V
def simplify(V, T, tris, agg=3):
    if len(T) > tris: V, T = fast_simplification.simplify(V, T, target_count=int(tris), agg=agg)
    m = trimesh.Trimesh(V, T, process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices(); 
    # drop dust
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces)), min_len=24); k = np.zeros(len(m.faces), bool)
    for c in cc: k[c] = True
    m.update_faces(k); m.remove_unreferenced_vertices(); return np.asarray(m.vertices, F), np.asarray(m.faces, np.int32)
def low(f, lo, hi, vox, tris):
    t = time.time(); V, T = march(f, lo, hi, vox); a = len(T); V, T = simplify(V, T, tris)
    vol = trimesh.Trimesh(V, T, process=False).volume
    if vol < 0: T = T[:, ::-1]
    print(f'  mesh {a} -> {len(T)} tris {time.time() - t:.1f}s', flush=True); return V, T
def unwrap(meshes, scales=None, res=2048, pad=6, cost=2.0, ndw=2.0):
    """pack several (V,T) into one atlas, returns list of (vmap, T, uv)"""
    A = xatlas.Atlas()
    for i, (V, T) in enumerate(meshes): s = 1 if scales is None else scales[i]; A.add_mesh((V * s).astype(F), T.astype(np.uint32))
    c = xatlas.ChartOptions(); c.max_cost = cost; c.normal_deviation_weight = ndw; c.max_iterations = 3
    p = xatlas.PackOptions(); p.padding = pad; p.resolution = res; p.bilinear = True; p.rotate_charts = True; p.create_image = False
    # with only a resolution given xatlas picks the texel density; retry until everything lands in one page
    area = sum(trimesh.Trimesh(V * (1 if scales is None else scales[i]), T, process=False).area for i, (V, T) in enumerate(meshes))
    tpu = res * np.sqrt(0.80 / area)
    while True:
        A = xatlas.Atlas()
        for i, (V, T) in enumerate(meshes): s = 1 if scales is None else scales[i]; A.add_mesh((V * s).astype(F), T.astype(np.uint32))
        p.texels_per_unit = float(tpu); p.resolution = 0; A.generate(c, p)
        W = max(A.width, A.height); print(f'  atlas {A.chart_count} charts {A.width}x{A.height} tpu {tpu:.0f} util {A.utilization:.2f}', flush=True)
        if W <= res and W > res * 0.94: break
        tpu *= min(1.15, res * 0.985 / W)
    out = []
    for i in range(len(meshes)):
        vm, T, uv = A[i]; out.append((vm.astype(np.int32), T.astype(np.int32), (uv * [A.width, A.height] / res).astype(F)))
    return out
@nb.njit(cache=True)
def _raster(uv, T, res, fid, bc):
    for t in range(len(T)):
        a, b, c = uv[T[t, 0]] * res, uv[T[t, 1]] * res, uv[T[t, 2]] * res
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9: continue
        x0, x1 = max(0, int(min(a[0], b[0], c[0]) - 1)), min(res - 1, int(max(a[0], b[0], c[0]) + 1))
        y0, y1 = max(0, int(min(a[1], b[1], c[1]) - 1)), min(res - 1, int(max(a[1], b[1], c[1]) + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5
                w1 = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / d; w2 = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / d; w0 = 1 - w1 - w2
                m = min(w0, w1, w2)
                if m >= 0 or (m > -0.08 and fid[y, x] < 0): fid[y, x] = t; bc[y, x, 0] = w0; bc[y, x, 1] = w1; bc[y, x, 2] = w2
def raster(uv, T, res):
    fid = np.full((res, res), -1, np.int32); bc = np.zeros((res, res, 3), F); _raster(uv.astype(np.float64), T, res, fid, bc); return fid, bc
def lerp(a, T, fid, bc): return (a[T[fid]] * bc[..., None]).sum(1)
def tangent_normals(V, N, uv, T, fid, bc, n):
    """object normal n at each texel -> tangent space, using the same frame three.js derives from screen derivatives"""
    e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]; u1, u2 = uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]
    Nn = lerp(N, T, fid, bc); Nn /= np.maximum(length(Nn)[:, None], 1e-9)
    q0, q1, s0, s1 = e1[fid], e2[fid], u1[fid], u2[fid]
    q1p, q0p = np.cross(q1, Nn), np.cross(Nn, q0)
    Tn = q1p * s0[:, :1] + q0p * s1[:, :1]; Bn = q1p * s0[:, 1:] + q0p * s1[:, 1:]
    # derivative frame is evaluated on the visible side: orient by the sign of the geometric normal against N
    g = np.sign((np.cross(q0, q1) * Nn).sum(-1)); g[g == 0] = 1; Tn *= g[:, None]; Bn *= g[:, None]
    det = np.maximum((Tn * Tn).sum(-1), (Bn * Bn).sum(-1)); s = 1 / np.sqrt(np.maximum(det, 1e-20)); Tn *= s[:, None]; Bn *= s[:, None]
    M = np.stack([Tn, Bn, Nn], -1); d = np.linalg.det(M); bad = np.abs(d) < 1e-3; M[bad] = np.eye(3)
    r = np.linalg.solve(M, n[..., None])[..., 0]; r[bad] = [0, 0, 1]; r[:, 2] = np.maximum(r[:, 2], 0.12); return (r / length(r)[:, None]).astype(F)
@nb.njit(cache=True)
def dilate(img, mask, it):
    h, w, c = img.shape
    for _ in range(it):
        nm = mask.copy()
        for y in range(h):
            for x in range(w):
                if mask[y, x]: continue
                k = 0; s = np.zeros(c, np.float32)
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < h and 0 <= xx < w and mask[yy, xx]: s += img[yy, xx]; k += 1
                if k: img[y, x] = s / k; nm[y, x] = True
        mask = nm
    return img
def ao(scene, p, n, dist=0.35, rays=48, seed=0, chunk=400000):
    """cosine weighted ambient occlusion with embree. scene = trimesh"""
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    rmi = RayMeshIntersector(scene, scale_to_box=False); rng = np.random.default_rng(seed); out = np.zeros(len(p), F)
    a = np.where(np.abs(n[:, :1]) > .8, v(0, 1, 0), v(1, 0, 0)); t = np.cross(n, a); t /= length(t)[:, None]; b = np.cross(n, t); o = p + n * 0.0015
    ph = rng.random(len(p)) * 6.283; of = rng.random(len(p))
    for i in range(rays):
        u = (i + of) / rays % 1; r = np.sqrt(u); th = ph + i * 2.39996; d = t * (r * np.cos(th))[:, None] + b * (r * np.sin(th))[:, None] + n * np.sqrt(1 - u)[:, None]
        h = np.concatenate([_first(rmi, o[j:j + chunk], d[j:j + chunk]) for j in range(0, len(p), chunk)])
        out += np.where(h < dist, 1 - h / dist, 0) ** 0.7
    return 1 - out / rays
def _first(rmi, o, d):
    r = rmi._scene.run(o.astype(np.float32), d.astype(np.float32), query='DISTANCE'); return np.where(r > 1e8, 1e9, r)
