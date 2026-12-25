"""quick look: python prev.py part [view] -> Cycles clay/colour render of the SDF mesh"""
import sys, importlib, numpy as np
from mesh import *
def render(items, out, eye, tgt, res=(700, 800), lens=60, spp=24):
    import bpy, mathutils
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = spp; s.cycles.use_denoising = True
    try: s.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    s.render.resolution_x, s.render.resolution_y = res; s.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .65, .8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    L = bpy.data.lights.new('l', 'SUN'); L.energy = 3.5; L.angle = .05; L.color = (1, .85, .7); lo = bpy.data.objects.new('l', L); lo.rotation_euler = (.9, 0, .7); s.collection.objects.link(lo)
    R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    for V, T, C, r in items:
        me = bpy.data.meshes.new('m'); me.from_pydata((V @ R.T).tolist(), [], T.tolist()); 
        for q in me.polygons: q.use_smooth = True
        a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype(F).ravel())
        mt = bpy.data.materials.new('m'); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'c'
        nt.links.new(at.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = r; me.materials.append(mt); ob = bpy.data.objects.new('m', me); s.collection.objects.link(ob)
    cam = bpy.data.cameras.new('c'); cam.lens = lens; co = bpy.data.objects.new('c', cam); s.collection.objects.link(co); s.camera = co
    e, t = R @ np.array(eye, float), R @ np.array(tgt, float); co.location = e; co.rotation_euler = mathutils.Vector(t - e).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = out; import os; dn = os.dup(1); null = os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1); bpy.ops.render.render(write_still=True); os.dup2(dn, 1)
def item(mod, vox, off=(0, 0, 0)):
    m = importlib.import_module(mod); 
    if hasattr(m, 'FINE'): m.FINE[0] = 1
    V, T = march(m.sdf, m.LO, m.HI, vox); d, mt = peval(m.sdf, V); n = grad(m.sdf, V); c, r, _ = m.paint(V, n, mt); return V + v(*off), T, c, .5
if __name__ == '__main__':
    name = sys.argv[1]; vox = float(sys.argv[2]) if len(sys.argv) > 2 else .002
    V, T, c, r = item(name, vox); ctr = (V.min(0) + V.max(0)) / 2; s = np.max(V.max(0) - V.min(0))
    from PIL import Image; ims = []
    views = [(.5, .15, 1), (-.9, .2, .55), (.3, .1, -1), (.0, 0, 1)] if len(sys.argv) < 4 else [tuple(map(float, a.split(','))) for a in sys.argv[3:]]
    for i, d in enumerate(views):
        d = np.array(d) / np.linalg.norm(d); f = f'/tmp/claude-0/s/143137689761/scratchpad/goalie/p{i}.png'; render([(V, T, c, r)], f, ctr + d * s * 2.0, ctr, (480, 640)); ims.append(Image.open(f).convert('RGB'))
    W = Image.new('RGB', (480 * len(ims), 640)); [W.paste(im, (480 * i, 0)) for i, im in enumerate(ims)]; W.save(f'/tmp/claude-0/s/143137689761/scratchpad/goalie/{name}.png')
