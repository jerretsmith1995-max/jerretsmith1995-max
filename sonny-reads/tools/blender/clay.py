"""Turns the flat creature drawings (parts/creatures.js) into 3D clay toys with Blender.

Usage:  pip install bpy pillow scipy scikit-image
        node tools/blender/shapes.js > shapes.json
        python tools/blender/clay.py shapes.json out_dir [names...]

Every drawing sits on a 100 x 100 grid. The camera looks straight on, so the eyes the
app draws (they blink and follow his finger) land exactly on the 3D body. Eyes are left out here.
"""
import bpy,json,math,re,sys,os
import numpy as np
from scipy import ndimage
from skimage import measure
from mathutils import Vector
shapes=json.load(open(sys.argv[1]));out=os.path.abspath(sys.argv[2]);only=sys.argv[3:]
os.makedirs(out,exist_ok=True)
VIEW=130  # drawing units across the picture: -15..115
RES=int(os.environ.get('RES','560'));SPP=int(os.environ.get('SPP','48'))

def lin(h):
    h=h.lstrip('#');h=''.join(c*2 for c in h) if len(h)==3 else h
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)]
    return [(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]+[1]
def mat(col,tex=None,rough=.42):
    m=bpy.data.materials.new('m');m.use_nodes=True;n=m.node_tree.nodes;b=n['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(col);b.inputs['Roughness'].default_value=rough
    b.inputs['Subsurface Weight'].default_value=.12;b.inputs['Subsurface Radius'].default_value=(4,2.5,2)
    b.inputs['Coat Weight'].default_value=.25;b.inputs['Coat Roughness'].default_value=.25
    if tex:  # stripes: a flat picture projected straight through the body
        l=m.node_tree.links;g=n.new('ShaderNodeNewGeometry');mp=n.new('ShaderNodeMapping');t=n.new('ShaderNodeTexImage')
        t.image=bpy.data.images.load(tex);mp.inputs['Scale'].default_value=(.01,.01,1);mp.inputs['Location'].default_value=(.5,.5,0)
        l.new(g.outputs['Position'],mp.inputs['Vector']);l.new(mp.outputs['Vector'],t.inputs['Vector']);l.new(t.outputs['Color'],b.inputs['Base Color'])
    return m
P=lambda x,y:(x-50,50-y)
def subpaths(d):
    tok=re.findall(r'[MLHVQZ]|-?\d*\.?\d+',d);i=0;cur=(0,0);subs=[];pts=None;c=None
    num=lambda:float(tok[i])
    while i<len(tok):
        if tok[i].isalpha():c=tok[i];i+=1
        if c=='Z':
            if pts:subs.append((pts,True));cur=pts[0];pts=None
            continue
        if c=='M':
            if pts:subs.append((pts,False))
            cur=(float(tok[i]),float(tok[i+1]));i+=2;pts=[cur];c='L';continue
        if pts is None:pts=[cur]
        if c=='L':cur=(float(tok[i]),float(tok[i+1]));i+=2;pts.append(cur)
        elif c=='H':cur=(float(tok[i]),cur[1]);i+=1;pts.append(cur)
        elif c=='V':cur=(cur[0],float(tok[i]));i+=1;pts.append(cur)
        elif c=='Q':
            a=cur;q=(float(tok[i]),float(tok[i+1]));e=(float(tok[i+2]),float(tok[i+3]));i+=4
            for k in range(1,11):
                t=k/10;pts.append(tuple((1-t)**2*a[j]+2*t*(1-t)*q[j]+t*t*e[j] for j in(0,1)))
            cur=e
    if pts:subs.append((pts,False))
    res=[]
    for p,cl in subs:
        o=[p[0]]
        for a in p[1:]:
            if math.dist(a,o[-1])>.05:o.append(a)
        if cl and len(o)>2 and math.dist(o[0],o[-1])<.05:o.pop()
        res.append((o,cl))
    return res
def curve(subs,fill,z,extrude,bevel,col,tube=0,tex=None):
    cu=bpy.data.curves.new('c','CURVE');cu.dimensions='2D' if fill else '3D'
    if fill:cu.fill_mode='BOTH';cu.extrude=extrude;cu.bevel_depth=bevel;cu.bevel_resolution=4;cu.offset=-bevel
    else:cu.bevel_depth=tube;cu.bevel_resolution=6;cu.use_fill_caps=True
    for pts,closed in subs:
        s=cu.splines.new('POLY');s.points.add(len(pts)-1);s.use_cyclic_u=closed or fill
        for q,(x,y) in zip(s.points,pts):q.co=(*P(x,y),0,1)
    ob=bpy.data.objects.new('o',cu);bpy.context.collection.objects.link(ob);ob.location.z=z
    cu.materials.append(mat(col,tex));return ob
def puff(subs,E,R,z,col,tex=None,round_=.9):
    """blow a flat outline up into soft clay: distance to the edge decides how thick it is"""
    k,lo,n=8,-20,140;W=n*k;w=np.zeros((W,W+1),int)
    for pts,_ in subs:  # winding count, so overlapping strokes join up and counters stay open
        q=[((x-lo)*k,(y-lo)*k) for x,y in pts]
        for (x0,y0),(x1,y1) in zip(q,q[1:]+q[:1]):
            up=y1<y0
            if up:x0,y0,x1,y1=x1,y1,x0,y0
            for r in range(max(0,math.ceil(y0-.5)),min(W,math.ceil(y1-.5))):
                x=x0+(r+.5-y0)*(x1-x0)/(y1-y0);w[r,min(W,max(0,math.ceil(x-.5)))]+=1 if up else -1
    m=np.cumsum(w,1)[:,:W]!=0
    d=(ndimage.distance_transform_edt(m)-ndimage.distance_transform_edt(~m))/k
    d=ndimage.gaussian_filter(d,round_*k)[::4,::4];h=4/k          # half-unit grid
    Z=np.arange(-(E+R)-1.5,E+R+1.51,.5);dx=np.maximum(R-d,0)
    f=np.stack([R-np.sqrt(dx**2+max(abs(q)-E,0)**2) for q in Z],2)
    v,fa,_,_=measure.marching_cubes(f,0)
    v=np.c_[lo+v[:,1]*h-50,50-(lo+v[:,0]*h),Z[0]+v[:,2]*.5+z]
    me=bpy.data.meshes.new('b');me.from_pydata(v.tolist(),[],fa[:,::-1].tolist());me.validate();ob=bpy.data.objects.new('b',me);bpy.context.collection.objects.link(ob)
    me.shade_smooth();me.materials.append(mat(col,tex));s=ob.modifiers.new('s','SMOOTH');s.iterations=6;s.factor=.5;return ob
def ball(cx,cy,rx,ry,z,col,rot=0,depth=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=(*P(cx,cy),z));o=bpy.context.object
    o.scale=(rx,ry,depth or min(rx,ry));o.rotation_euler.z=-math.radians(rot);bpy.ops.object.shade_smooth();o.data.materials.append(mat(col));return o
def tube_caps(subs,z,r,col):
    for pts,cl in subs:
        if not cl:
            for p in(pts[0],pts[-1]):ball(p[0],p[1],r,r,z,col,depth=r)
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True
    sc.render.film_transparent=True;sc.view_settings.view_transform='Standard'
    sc.render.resolution_x=sc.render.resolution_y=RES;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.45,.75,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
    cam=bpy.data.cameras.new('c');cam.type='ORTHO';cam.ortho_scale=VIEW;co=bpy.data.objects.new('c',cam);co.location=(0,0,200);sc.collection.objects.link(co);sc.camera=co
    def light(loc,size,energy,col):
        l=bpy.data.lights.new('l','AREA');l.size=size;l.energy=energy;l.color=col;o=bpy.data.objects.new('l',l);o.location=loc
        o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
    light((70,110,120),70,300000,(1,.95,.82));light((-120,10,90),90,80000,(.7,.75,1));light((-30,90,-90),90,160000,(.8,.85,1))
    return sc
def build(sh,plain):
    b=sh.get('body');front=False
    for e in sh['items']:
        k=e['t']
        if k=='body':
            front=True;d=sh.get('depth',1)
            puff(subpaths(e['d']),4*d,sh.get('bevel',5.5),0,e['fill'],None if plain else sh.get('tex'),sh.get('round',.9));continue
        if plain:continue
        z=(4*sh.get('depth',1)+sh.get('bevel',5.5)-.5+e.get('lift',0)) if front else -1.5
        if k in('circle','ellipse'):
            rx,ry=e['rx'],e['ry'];big=max(rx,ry)
            if front:ball(e['cx'],e['cy'],rx,ry,z,e['fill'],e.get('rot',0),depth=min(2.2,big*.6))
            else:ball(e['cx'],e['cy'],rx,ry,z,e['fill'],e.get('rot',0),depth=min(8,min(rx,ry)))
        elif k=='fill':
            subs=subpaths(e['d']);small=e.get('small',6)
            bv=min(1.6,small*.16)
            if not front and small>7:puff(subs,2,min(3,small*.25),z,e['fill'],round_=.5)
            else:curve(subs,True,z,.6 if front else 2.6,bv,e['fill'])
        elif k=='stroke':
            subs=subpaths(e['d']);r=e['w']/2
            curve(subs,False,z,0,0,e['stroke'],tube=r);tube_caps(subs,z,r,e['stroke'])
if __name__!='__main__':shapes={}
names=[n for n in only if n in shapes] or (list(shapes) if not only else [])
for n in names:
    for plain in((True,False) if shapes[n].get('plain',True) else (False,)):
        sc=scene();v=shapes[n].get('view');
        if v:sc.camera.data.ortho_scale=v[2];sc.camera.location=(v[0]-50,50-v[1],200)
        build(shapes[n],plain);sc.render.filepath=os.path.join(out,n+('-plain' if plain else '')+'.png')
        bpy.ops.render.render(write_still=True)
    print('done',n,flush=True)
