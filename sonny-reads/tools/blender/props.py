"""The park at night and the hide and seek hiding places.
Usage: python tools/blender/props.py out_dir [bush rock mushroom stump pumpkin park strip]"""
import sys,os,random,math
out=os.path.abspath(sys.argv[1]);want=sys.argv[2:]
_a=sys.argv;sys.argv=['clay','/dev/stdin',out,'_none'];import io;sys.stdin=io.StringIO('{}')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy;from mathutils import Vector
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'clay.py')).read().replace('json.load(open(sys.argv[1]))','{}');exec(src)
R=random.Random(7)
def sph(x,y,z,rx,ry,rz,col,rough=.5,seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=(x,y,z));o=bpy.context.object;o.scale=(rx,ry,rz);bpy.ops.object.shade_smooth();o.data.materials.append(mat(col,rough=rough));return o
def cone(x,y,z,r1,r2,h,col,rough=.6,v=48,bevel=0):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r1,radius2=r2,depth=h,location=(x,y,z));o=bpy.context.object
    if bevel:b=o.modifiers.new('b','BEVEL');b.width=bevel;b.segments=5
    bpy.ops.object.shade_smooth();o.data.materials.append(mat(col,rough=rough));return o
def lumpy(o,strength,scale,seed=0):
    bpy.context.view_layer.objects.active=o;bpy.ops.object.transform_apply(location=False,scale=True)
    t=bpy.data.textures.new('t','CLOUDS');t.noise_scale=scale;d=o.modifiers.new('d','DISPLACE');d.texture=t;d.strength=strength;d.texture_coords='GLOBAL';return o
# hiding places: z is up, camera in front looking slightly down
def propscene():
    sc=scene();cam=sc.camera;cam.location=(0,-200,75);cam.rotation_euler=(Vector((0,0,38))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=116
    for o in list(sc.objects):
        if o.type=='LIGHT':bpy.data.objects.remove(o)
    for loc,size,en,col in(((70,-110,130),70,330000,(1,.95,.82)),((-120,-90,40),90,90000,(.7,.75,1)),((-20,110,100),90,170000,(.8,.85,1))):
        l=bpy.data.lights.new('l','AREA');l.size=size;l.energy=en;l.color=col;o=bpy.data.objects.new('l',l);o.location=loc;o.rotation_euler=(Vector((0,0,30))-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
    return sc
def bush():
    greens=['#3f9b68','#358a5c','#4aa873','#2f7d55']
    for i in range(70):
        a=R.uniform(0,math.pi);u=R.uniform(.25,1);x=math.cos(a)*38*u;z=8+math.sin(a)*46*u;y=-R.uniform(0,14)*(1-u*.6)
        lumpy(sph(x,y,z,*(R.uniform(10,14),)*3,R.choice(greens),.7,seg=48),5,4)
    for x,z in((-22,30),(8,44),(26,22),(-4,18),(-34,14),(20,40)):sph(x,-24,z,3.2,3.2,3.2,R.choice(['#ff6f7f','#ffc95c']),.25)
def rock():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,location=(0,0,18));o=bpy.context.object;o.scale=(46,30,36);bpy.ops.object.transform_apply(scale=True);bpy.ops.object.shade_smooth();o.data.materials.append(mat('#8b8fb5',rough=.7));lumpy(o,8,26)
    for x,z,r in((-20,50,10),(-6,54,12),(10,50,9),(-32,40,7)):lumpy(sph(x,-10,z,r,r*.9,r*.55,'#5fae72',.8),3,5)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,location=(38,-16,4));o=bpy.context.object;o.scale=(15,13,12);bpy.ops.object.transform_apply(scale=True);bpy.ops.object.shade_smooth();o.data.materials.append(mat('#777ba3',rough=.7));lumpy(o,6,12)
def mushroom():
    lumpy(cone(0,0,18,20,15,44,'#f3e6cf',bevel=5),2,14)
    c=sph(0,0,38,48,40,30,'#e8505b',.25);b=c.modifiers.new('b','BOOLEAN');bpy.ops.mesh.primitive_cube_add(size=120,location=(0,0,-24));k=bpy.context.object;k.hide_render=True;b.object=k
    for x,z in((-24,50),(4,58),(28,48),(-6,42),(-38,42),(16,43)):
        q=1-(x/48)**2-((z-38)/30)**2;y=-40*math.sqrt(max(.02,q));sph(x,y,z,6.5,3,6,'#fff4e2',.4)
    for x,h,r in((36,14,11),):
        cone(x,-22,h/2,5,4,h,'#f3e6cf');sph(x,-22,h,r,r,r*.75,'#e8505b',.25);sph(x-3,-32,h+3,2.4,1.2,2.2,'#fff4e2')
def stump():
    o=cone(0,0,22,38,31,48,'#9a6a43',rough=.8,bevel=3);lumpy(o,3,9)
    for r,c in((29,'#e9c793'),(22,'#cf9f66'),(20,'#e9c793'),(13,'#cf9f66'),(11,'#e9c793'),(4.5,'#cf9f66')):cone(0,0,46.5+(29-r)*.05,r,r,1.2,c,.7)
    for a in(200,250,300,345):x=math.cos(math.radians(a))*36;y=math.sin(math.radians(a))*30;o=sph(x,y,3,15,9,7,'#8a5c39',.8);o.rotation_euler.z=math.radians(a)
    o=sph(-20,-36,30,9,5,3,'#ffb35c',.4);sph(-12,-37,20,7,4,2.6,'#ffc978',.4);sph(25,-20,44,5,2,8,'#5fae72').rotation_euler.y=.5
def pumpkin():
    for i in range(10):
        a=i/10*math.tau+.31;o=sph(math.cos(a)*22,math.sin(a)*20,30,21,15,30,'#f28b35' if i%2 else '#ee7f28',.35);o.rotation_euler.z=a
    o=cone(2,0,64,6,3.5,20,'#5b8c4a',.6,bevel=1.5);o.rotation_euler.y=.3
    sph(20,-18,56,13,6,2.4,'#4aa05c').rotation_euler.y=.5
def world(sc,strip):
    for o in list(sc.objects):
        if o.type=='LIGHT':bpy.data.objects.remove(o)
    sc.render.film_transparent=False
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.15,.42,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=1.0
    def emit(col,k=1):
        m=bpy.data.materials.new('e');m.use_nodes=True;n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs[0].default_value=lin(col);e.inputs[1].default_value=k;m.node_tree.links.new(e.outputs[0],n.new('ShaderNodeOutputMaterial').inputs[0]);return m
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,900,150),rotation=(math.pi/2,0,0));sky=bpy.context.object;sky.scale=(3000,1400,1)
    m=emit('#000000');sky.data.materials.append(m);nt=m.node_tree;tc=nt.nodes.new('ShaderNodeNewGeometry');sp=nt.nodes.new('ShaderNodeSeparateXYZ');mr=nt.nodes.new('ShaderNodeMapRange');cr=nt.nodes.new('ShaderNodeValToRGB')
    mr.inputs[1].default_value=0;mr.inputs[2].default_value=430 if not strip else 330
    cr.color_ramp.elements[0].color=lin('#6a55a8');cr.color_ramp.elements[1].color=lin('#1a1744');e=cr.color_ramp.elements.new(.42);e.color=lin('#38307c')
    L=nt.links.new;L(tc.outputs['Position'],sp.inputs[0]);L(sp.outputs['Z'],mr.inputs[0]);L(mr.outputs[0],cr.inputs[0]);L(cr.outputs[0],nt.nodes['Emission'].inputs[0])
    st=emit('#fff6dc',1)
    for i in range(170):
        r=R.choice([1,1,1.4,2.2]);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r,location=(R.uniform(-520,520),880,R.uniform(60,560)));bpy.context.object.data.materials.append(st)
    mx,mz,mr_=(150,330,46) if not strip else (40,262,34)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=mr_,location=(mx,850,mz));o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(emit('#fff0bd',1))
    for dx,dz,r in((-16,12,10),(14,-14,13),(18,16,6),(-12,-20,6)):
        k=mr_/50;bpy.ops.mesh.primitive_uv_sphere_add(radius=r*k,location=(mx+dx*k,850-mr_,mz+dz*k));o=bpy.context.object;o.scale.y=.05;o.data.materials.append(emit('#f2dd9c',1))
    def ground(y,z,w,d,col,amp,sc_,seed):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=160,y_subdivisions=80,size=1,location=(0,y,z));o=bpy.context.object;o.scale=(w,d,1);bpy.ops.object.transform_apply(scale=True)
        t=bpy.data.textures.new('t','CLOUDS');t.noise_scale=sc_;q=o.modifiers.new('d','DISPLACE');q.texture=t;q.strength=amp;q.direction='Z';q.texture_coords='GLOBAL';bpy.ops.object.shade_smooth();o.data.materials.append(mat(col,rough=.95));return o
    for x,y,rx,rz,c in((-300,700,330,190,'#33527e'),(290,740,360,220,'#2f4a78'),(-40,620,300,110,'#336a72'),(420,560,300,120,'#2f6468'),(-430,520,280,120,'#35706c')):sph(x,y,-20,rx,160,rz,c,.95,96)
    ground(210,0,1700,760,'#3f8a63',14,120,1)
    def tree(x,y,s,kind):
        if kind:
            cone(x,y,18*s,5*s,4*s,36*s,'#7a5238')
            for k,(r,h) in enumerate(((30,44),(24,38),(17,34))):cone(x,y,(40+k*22)*s,r*s,2*s,h*s,'#2c7a62',.8,bevel=2*s)
        else:
            cone(x,y,22*s,6*s,4*s,44*s,'#7a5238')
            for dx,dy,dz,r in((0,0,66,26),(-17,-4,54,18),(18,-3,56,19),(3,-10,82,17)):lumpy(sph(x+dx*s,y+dy*s,dz*s,r*s,r*s,r*s,R.choice(['#3a9a6b','#43a676','#348b63']),.8),4*s,9*s)
    for t in ((-165,330,1.35,0),(-105,430,1.2,1),(-215,470,1.5,1),(175,360,1.25,1),(235,410,1.6,0),(110,500,1.1,0),(20,540,1,1),(-30,520,.9,0),(300,500,1.5,1),(-320,420,1.6,0)):tree(*t)
    if strip:
        for t in ((-330,250,1.3,1),(360,270,1.3,0),(430,300,1.5,1),(-420,300,1.6,0)):tree(*t)
    for i in range(46):
        x,y=R.uniform(-230,230),R.uniform(-60,300)
        if i%3:  # grass tufts
            for k in range(4):o=cone(x+k*2.2-3,y,6,1.4,.2,R.uniform(8,13),'#56a878',.9,v=8);o.rotation_euler.y=(k-1.5)*.22
        else:
            c=R.choice(['#ff9fb2','#ffd67a','#c8b6ff','#fff4e2']);cone(x,y,6,.7,.6,9,'#56a878',v=8)
            for k in range(5):a=k/5*math.tau;sph(x+math.cos(a)*2.4,y-.5,11+math.sin(a)*2.4,1.8,1,1.8,c,seg=12)
            sph(x,y-1.4,11,1.4,1,1.4,'#ffb84d',seg=12)
    sun=bpy.data.lights.new('s','SUN');sun.energy=3.4;sun.angle=.15;sun.color=(1,.93,.78);o=bpy.data.objects.new('s',sun);o.rotation_euler=(math.radians(48),0,math.radians(38));sc.collection.objects.link(o)
    for m in bpy.data.materials:
        b=m.node_tree.nodes.get('Principled BSDF')
        if b:b.inputs['Coat Weight'].default_value=0;b.inputs['Specular IOR Level'].default_value=.1
    cam=sc.camera;cam.data.type='PERSP'
    if strip:sc.render.resolution_x,sc.render.resolution_y=1200,640;cam.location=(0,-330,66);cam.data.lens=34;cam.rotation_euler=(math.radians(92.5),0,0)
    else:sc.render.resolution_x,sc.render.resolution_y=900,1380;cam.location=(0,-330,170);cam.data.lens=33;cam.rotation_euler=(math.radians(78.5),0,0)
    cam.data.clip_end=5000;sc.cycles.samples=int(os.environ.get('BGSPP','48'))
for n in want:
    R.seed(7)
    if n in('park','strip'):sc=scene();world(sc,n=='strip')
    else:sc=propscene();globals()[n]()
    sc.render.filepath=os.path.join(out,n+'.png');bpy.ops.render.render(write_still=True);print('done',n,flush=True)
