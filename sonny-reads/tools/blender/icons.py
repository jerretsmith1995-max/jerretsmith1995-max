"""Small 3D icons for the games list.   python icons.py OUT_DIR SIZE SAMPLES"""
import sys,math,bpy,mathutils
OUT,W,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);pi=math.pi
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;co.location=(1.4,-8,3.0);co.rotation_euler=(mathutils.Vector((0,0,0))-co.location).to_track_quat('-Z','Y').to_euler();cam.lens=100
    for p,s,e,c in (((3.5,-4,5),2.5,420,(1,.90,.78)),((-4,2.5,3),2,520,(1,.62,.42)),((-4,-4,0),3,120,(.55,.50,1)),((3,4,1),2,260,(.60,.65,1))):
        l=bpy.data.lights.new('a','AREA');l.size=s;l.energy=e;l.color=c;o=bpy.data.objects.new('a',l);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.30,.62,1);w.node_tree.nodes['Background'].inputs[1].default_value=.45
    r=sc.render;r.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;r.film_transparent=True;r.resolution_x=r.resolution_y=W;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.45
def mat(col,rough=.32,coat=.5,metal=0,trans=0,emit=0,sss=0):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];I=b.inputs;I['Base Color'].default_value=(*col,1);I['Roughness'].default_value=rough;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.08;I['Metallic'].default_value=metal;I['Transmission Weight'].default_value=trans;I['Subsurface Weight'].default_value=sss;I['Subsurface Radius'].default_value=(.2,.1,.06);I['Emission Color'].default_value=(*col,1);I['Emission Strength'].default_value=emit;return m
def fin(m,bev=0,par=None):
    o=bpy.context.object;o.data.materials.append(m)
    if bev: q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=5
    bpy.ops.object.shade_smooth_by_angle(angle=.7)
    if par: o.parent=par
    return o
cyl=lambda r,d,z,m,par=None,bev=.04,v=64,r2=None,x=0,y=0:(bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=d,location=(x,y,z)),fin(m,bev,par))[1]
def ball(r,loc,m,par=None,sc=(1,1,1)): bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=loc);o=fin(m,0,par);o.scale=sc;return o
def tor(R,r,z,m,par=None,sc=(1,1,1)): bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=80,minor_segments=24,location=(0,0,z));o=fin(m,0,par);o.scale=sc;return o
def empty(rot,loc=(0,0,0),s=1): e=bpy.data.objects.new('e',None);bpy.context.scene.collection.objects.link(e);e.rotation_euler=rot;e.location=loc;e.scale=(s,)*3;return e
def pencil():
    e=empty((math.radians(8),math.radians(38),0),(.08,0,-.02));Y=mat((.95,.47,.02));cyl(.27,1.45,.12,Y,e,.05,6)
    cyl(.05,.46,-.835,mat((.86,.62,.38),.6,.1),e,.0,64,.255);cyl(.004,.16,-1.0,mat((.05,.04,.10)),e,0,64,.085);cyl(.262,.22,.93,mat((.80,.82,.88),.2,.3,1),e,.02);cyl(.25,.26,1.14,mat((.95,.22,.30),.5,.2),e,.08)
def foot():
    M=mat((.22,.62,.26),.4,.5,sss=.3);e=empty((math.radians(62),0,math.radians(-14)),(0,0,-.08),1.02);ball(.62,(0,-.18,0),M,e,(1,1.12,.42));ball(.50,(0,.30,0),M,e,(1.25,.8,.48))
    C=mat((.96,.88,.70),.25)
    for x,y,r in ((-.52,.62,.23),(0,.80,.26),(.52,.62,.23)): ball(r,(x,y,.02),M,e,(1,1.2,.85));ball(r*.62,(x*1.1,y+r*1.05,.05),C,e,(.75,1.35,.6))
def hat():
    e=empty((math.radians(-14),math.radians(12),0),(0,0,-.12));K=mat((.055,.040,.13),.35,.7);cyl(.60,1.02,.20,K,e,.06,96,.68);tor(.80,.075,-.32,K,e,(1,1,.75));cyl(.82,.06,-.33,K,e,.02,96);tor(.607,.045,-.16,mat((.95,.20,.25),.35),e,(1,1,2.6))
    ball(.16,(.25,-.56,-.10),mat((1,.70,.10),.2,.6,.4),e,(1,.5,1))
def orb():
    e=empty((0,0,0),(0,0,-.05));G=mat((.95,.62,.14),.22,.5,.9);cyl(.62,.22,-.82,G,e,.05,96,.46);tor(.44,.09,-.66,G,e);b=ball(.70,(0,0,.08),mat((.50,.28,.98),.04,1,0,.25,.35),e)
    m=b.data.materials[0];t=m.node_tree;n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=2.6;n.inputs['Distortion'].default_value=2.2;r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.36;r.color_ramp.elements[0].color=(.10,.03,.42,1);r.color_ramp.elements[1].position=.66;r.color_ramp.elements[1].color=(.95,.50,1,1);t.links.new(n.outputs[0],r.inputs[0])
    for k in ('Base Color','Emission Color'): t.links.new(r.outputs[0],t.nodes['Principled BSDF'].inputs[k])
    for x,z,r_ in ((.62,.86,.06),(-.78,.62,.045),(.86,.40,.035)): ball(r_,(x,-.2,z),mat((1,.85,.4),.3,0,0,0,2.5),e)
for n,f in (('pencil',pencil),('foot',foot),('hat',hat),('orb',orb)): start();f();bpy.context.scene.render.filepath=f'{OUT}/ic-{n}.png';bpy.ops.render.render(write_still=True)
