"""The jungle of the opening movie.
python jungle.py OUT WIDTH SAMPLES back|front      back = moonlit trees fading into mist, front = dark leaves with nothing behind them"""
import sys,math,numpy as np,bpy,mathutils
OUT,W,SPP,PART=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
rng=np.random.default_rng(11);U=rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def raw(name,V,F,mat):
    m=bpy.data.meshes.new(name);m.from_pydata([tuple(map(float,v)) for v in V],[],F);m.update()
    m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool));m.materials.append(mat);return m
def put(me,loc,rot=(0,0,0),s=1):
    o=bpy.data.objects.new(me.name,me);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;o.scale=(s,)*3 if np.isscalar(s) else s;return o
# --- materials: everything melts into the mist with distance; the mist glows round the moon
FOG0,FOG1=(6,42) if PART=='back' else (1e3,2e3)
def mat(name,col,col2,rough=.45,trans=.0,scale=6):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];N=t.nodes.new;L=t.links.new
    n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=6;mx=N('ShaderNodeMix');mx.data_type='RGBA'
    L(n.outputs[0],mx.inputs[0]);mx.inputs[6].default_value=(*col,1);mx.inputs[7].default_value=(*col2,1);L(mx.outputs[2],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=rough;bp=N('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.04;L(n.outputs[0],bp.inputs['Height']);L(bp.outputs[0],b.inputs['Normal'])
    surf=b.outputs[0]
    if trans:
        tr=N('ShaderNodeBsdfTranslucent');tr.inputs[0].default_value=(col2[0]*2.4,col2[1]*2.4,col2[2]*1.4,1) if PART=='back' else (.030,.105,.060,1);a=N('ShaderNodeMixShader');a.inputs[0].default_value=trans;L(surf,a.inputs[1]);L(tr.outputs[0],a.inputs[2]);surf=a.outputs[0]
    if PART=='back':
        cd=N('ShaderNodeCameraData');mr=N('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';L(cd.outputs['View Distance'],mr.inputs[0]);mr.inputs[1].default_value=FOG0;mr.inputs[2].default_value=FOG1;mr.inputs[4].default_value=.88
        em=N('ShaderNodeEmission');L(fogcol(t),em.inputs[0]);a=N('ShaderNodeMixShader');L(mr.outputs[0],a.inputs[0]);L(surf,a.inputs[1]);L(em.outputs[0],a.inputs[2]);surf=a.outputs[0]
    L(surf,t.nodes['Material Output'].inputs[0]);return m
MX,MY=.56,.70                                                           # where the moon sits in the picture
def fogcol(t):
    """screen-space sky: violet night, peach round the moon, paler and thicker towards the ground"""
    N,L=t.nodes.new,t.links.new;tc=N('ShaderNodeTexCoord');sp=N('ShaderNodeSeparateXYZ');L(tc.outputs['Window'],sp.inputs[0])
    r=N('ShaderNodeValToRGB');L(sp.outputs[1],r.inputs[0]);e=r.color_ramp.elements;e[0].position=.12;e[0].color=(.36,.17,.27,1);e[1].position=.95;e[1].color=(.022,.018,.085,1)
    q=e.new(.42);q.color=(.27,.115,.26,1);q=e.new(.66);q.color=(.090,.052,.20,1)
    d=N('ShaderNodeVectorMath');d.operation='SUBTRACT';L(tc.outputs['Window'],d.inputs[0]);d.inputs[1].default_value=(MX,MY,0);s=N('ShaderNodeVectorMath');s.operation='MULTIPLY';L(d.outputs[0],s.inputs[0]);s.inputs[1].default_value=(1,1.15,0)
    ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';L(s.outputs[0],ln.inputs[0]);g=N('ShaderNodeMapRange');g.interpolation_type='SMOOTHERSTEP';L(ln.outputs['Value'],g.inputs[0]);g.inputs[1].default_value=.55;g.inputs[2].default_value=.05;g.inputs[4].default_value=.80
    m=N('ShaderNodeMix');m.data_type='RGBA';L(g.outputs[0],m.inputs[0]);L(r.outputs[0],m.inputs[6]);m.inputs[7].default_value=(.80,.30,.17,1);return m.outputs[2]
BARK=mat('bark',(.030,.022,.020),(.085,.060,.045),.8,0,5);LEAF=mat('leaf',(.010,.040,.020),(.030,.105,.040),.33,.35,2.5);FERN=mat('fern',(.012,.055,.026),(.040,.130,.045),.4,.40,3);GROUND=mat('ground',(.018,.030,.016),(.050,.065,.030),.9,0,3)
# --- leaves
def frond(ln=2.6,n=34,wd=.62,droop=.55,lw=.085):
    V,F=[],[]
    for i in range(n):
        t=(i+1)/n;x=ln*t*(1-.12*t);z=ln*(.34*t-droop*t*t);w=wd*math.sin(math.pi*min(1,t*.93+.05))**.65
        for sd in (1,-1):
            k=len(V);a=.55+.5*t;d=np.array([math.cos(a),sd*math.sin(a),-.10]);p=np.array([x,0,z]);sag=U(.10,.30)
            for j,(q,h) in enumerate(((0,.35),(.3,1),(.65,.75),(1,.02))):
                c=p+d*w*q+np.array([0,0,-sag*w*q*q]);nn=np.array([-math.sin(a),sd*math.cos(a),0])*lw*h*.5;V+=[c-nn+(0,0,.012),c+nn-(0,0,.012)]
            for j in range(3): b=k+2*j;F.append((b,b+1,b+3,b+2))
    k=len(V)
    for i in range(16):
        t=i/15;x=ln*t*(1-.12*t);z=ln*(.34*t-droop*t*t);r=.028*(1-.8*t);V+=[(x,-r,z),(x,r,z),(x,0,z+r)]
        if i: b=k+3*(i-1);F+=[(b,b+1,b+4,b+3),(b+1,b+2,b+5,b+4),(b+2,b,b+3,b+5)]
    return V,F
def broad(ln=1.9,wd=.42,droop=.45,tear=.0):
    V,F=[],[];n,m=26,8
    for i in range(n+1):
        t=i/n;w=wd*math.sin(math.pi*t**.8)**.7*(1-.25*t)+.012
        for j in range(m+1):
            u=2*j/m-1;V.append((ln*(t-.10*t*t)+.10*abs(u)*w,u*w,ln*(.42*t-droop*t*t)+.32*w*abs(u)-.14*w*u*u+.025*math.sin(20*t+3*u)*abs(u)))
    for i in range(n):
        for j in range(m): a=i*(m+1)+j;F.append((a,a+1,a+m+2,a+m+1))
    return V,F
FR=[raw('fr%d'%i,*frond(U(2.3,2.9),34,U(.5,.75),U(.45,.75)),FERN) for i in range(5)];BR=[raw('br%d'%i,*broad(U(1.6,2.1),U(.30,.46),U(.35,.62)),LEAF) for i in range(5)]
def crown(x,y,z,s=1,n=13,kind=FR,up=(-.2,.75)):
    a0=U(0,6.28)
    for i in range(n): put(kind[rng.integers(5)],(x,y,z),(U(-.25,.25),-U(*up),a0+i*2.4+U(-.2,.2)),s*U(.8,1.2))
def trunk(x,y,r,h,lean=0,root=1.0):
    V,F=[],[];n,m=44,20;ph=U(0,6)
    for i in range(n+1):
        t=i/n;z=h*t-.3;cx=x+lean*t*t*h*.12+.10*r*math.sin(3*t+ph);rr=r*(1-.35*t)*(1+root*1.5*math.exp(-z*1.5/max(r*2.5,.4)))
        for j in range(m):
            a=2*math.pi*j/m;q=rr*(1+.10*math.sin(5*a+ph)+.05*math.sin(9*a+7*t+ph)+root*.5*math.exp(-z*1.1)*max(0,math.sin(4*a+ph)));V.append((cx+q*math.cos(a),y+q*math.sin(a),z))
    for i in range(n):
        for j in range(m): F.append((i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j))
    put(raw('trunk',V,F,BARK),(0,0,0));return x+lean*h*.12
def vine(p,q,sag,r=.03):
    V,F=[],[];p,q=np.array(p,float),np.array(q,float)
    for i in range(31):
        t=i/30;c=p+(q-p)*t-np.array([0,0,sag*4*t*(1-t)])
        for j in range(6): a=j*math.pi/3;V.append(c+np.array([r*math.cos(a),0,r*math.sin(a)]))
        if i: b=6*(i-1);F+=[(b+j,b+(j+1)%6,b+6+(j+1)%6,b+6+j) for j in range(6)]
    put(raw('vine',V,F,BARK),(0,0,0))
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;cam.sensor_fit='HORIZONTAL'
def sun(rot,e,col,ang=.03):
    l=bpy.data.lights.new('s','SUN');l.energy=e;l.color=col;l.angle=ang;o=bpy.data.objects.new('s',l);sc.collection.objects.link(o);o.rotation_euler=rot
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background']
if PART=='back':
    HT=8/7;co.location=(0,-9,2.5);co.rotation_euler=(math.radians(94),0,0);cam.lens=30
    t=w.node_tree;lp=t.nodes.new('ShaderNodeLightPath');b2=t.nodes.new('ShaderNodeBackground');t.links.new(fogcol(t),b2.inputs[0]);bg.inputs[0].default_value=(.16,.13,.40,1);bg.inputs[1].default_value=.55
    mx=t.nodes.new('ShaderNodeMixShader');t.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);t.links.new(bg.outputs[0],mx.inputs[1]);t.links.new(b2.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],t.nodes['World Output'].inputs[0])
    # moon: a glowing ball with soft seas
    f=co.matrix_basis if 0 else None;ax=36/30;d=70;mxw=(MX-.5)*ax*d;mzw=(MY-.5)*ax*HT*d;dv=mathutils.Euler(co.rotation_euler).to_matrix()@mathutils.Vector((mxw,mzw,-d))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=9.5,location=co.location+dv);mo=bpy.context.object;bpy.ops.object.shade_smooth()
    m=bpy.data.materials.new('moon');m.use_nodes=True;t=m.node_tree;e=t.nodes.new('ShaderNodeEmission');n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=.16;n.inputs['Detail'].default_value=7;tc=t.nodes.new('ShaderNodeTexCoord');t.links.new(tc.outputs['Object'],n.inputs[0])
    r=t.nodes.new('ShaderNodeValToRGB');t.links.new(n.outputs[0],r.inputs[0]);r.color_ramp.elements[0].position=.40;r.color_ramp.elements[0].color=(1.0,.58,.30,1);r.color_ramp.elements[1].position=.58;r.color_ramp.elements[1].color=(1.0,.83,.58,1);t.links.new(r.outputs[0],e.inputs[0]);e.inputs[1].default_value=1.15;t.links.new(e.outputs[0],t.nodes['Material Output'].inputs[0]);mo.data.materials.append(m)
    V,F=[],[];n=60
    for i in range(n+1):
        for j in range(n+1): x,y=-26+52*i/n,-8+58*j/n;V.append((x,y,.22*math.sin(x*.9+y*.4)+.16*math.sin(y*1.3)-.1-.35*math.exp(-(x/2.4)**2)+U(-.03,.03)))
    for i in range(n):
        for j in range(n): a=i*(n+1)+j;F.append((a,a+n+1,a+n+2,a+1))
    put(raw('ground',V,F,GROUND),(0,0,0))
    # trees: a clearing down the middle, thicker to the sides, rows and rows into the mist
    for y,k,gap in ((0,3,4.4),(4,4,4.2),(9,6,4.0),(15,8,4.2),(22,11,4.6),(30,15,4.0)):
        for i in range(k):
            sd=1 if i%2 else -1;x=sd*(gap+(i//2)*U(2.3,3.6)+U(0,1.3)+y*.05);r=U(.26,.62)*(1.15 if y<5 else 1)
            
            if y>5 and -.10<(x-.6)/(y+9)-.07<.17: x=(.30+U(0,.12))*(y+9)*(1 if i%2 else -1)      # never across the moon
            top=trunk(x,y+U(-1,1),r,U(15,18)+y*.95,-sd*U(-.2,.9))
            if y<16 and U()<.8: crown(x,y-.4,U(.2,.6),U(.8,1.2),9,FR if U()<.6 else BR)
    for x,y,h in ((-3.6,7,5.2),(4.6,12,7.6),(-6.6,13,8.8),(2.9,19,6.2),(-2.7,25,7.5),(7.2,6,6.4),(-8,4,7)):
        tx=trunk(x,y,.17,h,U(-1,1),.3);crown(tx,y,h-.45,1.15,17,FR,(-.35,.8))
    for i in range(80):
        y=U(-3,24);x=U(2.0,11)*(1 if i%2 else -1);crown(x*(1+y*.03),y,U(-.1,.15),U(.45,.95),8,FR if U()<.65 else BR,(.15,.95))
    for i in range(4): x=U(2.5,7)*(1 if i%2 else -1);y=U(1,12);vine((x-U(1,3),y,U(8,11)),(x+U(1,3),y,U(7,11)),U(1,3.4),U(.02,.05))
    for i in range(26): x=(1 if i%2 else -1)*U(2.6,8);put(BR[i%5] if i%3 else FR[i%5],(x,U(-1,8),U(6.8,9.5)),(U(-.5,.5),U(.5,1.4),U(0,6.28)),U(.9,1.7))
    sun((math.radians(-62),0,math.radians(8)),5.5,(1,.62,.36));sun((math.radians(48),math.radians(-18),0),.55,(.45,.55,1))
else:
    HT=.62;co.location=(0,-6,1.35);co.rotation_euler=(math.radians(90),0,0);cam.lens=36;sc.render.film_transparent=True;bg.inputs[0].default_value=(.13,.11,.34,1);bg.inputs[1].default_value=.38
    for sd in (1,-1):                                                      # tall at the sides, low in the middle
        for i in range(17): x=sd*U(1.1,3.7);crown(x,U(-1.2,1.0),U(-.9,-.45)+.16*abs(x),U(.55,.85),7,FR if i%3 else BR,(.35,1.25))
    for i in range(10): crown(U(-1.6,1.6),U(-1.2,.3),U(-1.05,-.8),U(.45,.6),7,FR if i%2 else BR,(.3,1.0))
    sun((math.radians(-58),0,math.radians(14)),7,(1,.52,.26));sun((math.radians(-40),math.radians(-40),0),1.6,(.6,.5,1));sun((math.radians(50),math.radians(20),0),.35,(.5,.6,1))
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=4
sc.render.resolution_x=W;sc.render.resolution_y=int(W*HT);im=sc.render.image_settings;im.file_format='PNG';im.color_mode='RGBA' if PART=='front' else 'RGB';im.color_depth='8'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.12 if PART=='back' else -.1;sc.render.filepath=OUT;bpy.ops.render.render(write_still=True)
