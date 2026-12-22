"""The baby T. rex in a gold cape who flies Hero Zoom. Uses the head, skin and lights of rex.py.
python hero.py OUT WIDTH SAMPLES GRID JAW_DEGREES HEAD_PITCH CAMERA_ROLL      one frame, transparent background"""
import sys,os,math
argv=sys.argv;OUT,W,SPP,H,JAW,PITCH,ROLL=argv[1],int(argv[2]),int(argv[3]),float(argv[4]),float(argv[5]),float(argv[6]),float(argv[7])
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rex.py')).read()
cut=lambda a,b:src[src.index(a):src.index(b)]
exec(cut('import sys','OUT,W,SPP'));LID=0;rng=np.random.default_rng(7)
lo=np.array([-5.45,-1.75,-1.75]);hi=np.array([2.5,1.75,1.95]);ax=[np.arange(lo[i],hi[i],H,dtype=np.float32) for i in range(3)]
Xw,Y,Zw=np.meshgrid(*ax,indexing='ij');A=np.abs(Y)
ph=math.radians(PITCH);cp,sp=math.cos(ph),math.sin(ph);SQ=1.32                                 # a shorter snout makes it a baby
def w2l(x,z):
    a,b=x*cp+z*sp,-x*sp+z*cp;return np.where(a>0,a*SQ,a),b
def l2w(P):
    P=np.asarray(P,float);a=np.where(P[:,0]>0,P[:,0]/SQ,P[:,0]);return np.c_[a*cp-P[:,2]*sp,P[:,1],a*sp+P[:,2]*cp]
X,Z=w2l(Xw,Zw)
exec(cut('def ell(','# --- skull'))
def swap(t,*pairs):
    for a,b in pairs:
        assert a in t,a
        t=t.replace(a,b,1)
    return t
exec(swap(cut('# --- skull','# --- neck'),('eye=(.53,.485,.72);R=.142','eye=(.52,.47,.68);R=.275'),('R*.60*(1-LID)','R*.90*(1-LID)'),('(-.04,.52,1.00),(.80,.50,.93),.13,.135),.09)','(-.04,.50,1.00),(.80,.47,.98),.10,.09),.10)'),
    ('(.80,.50,.93),(1.16,.33,.80),.135,.07)','(.80,.47,.98),(1.14,.32,.86),.09,.05)'),('(.90,.36,1.00),(.17,.085,.13)','(.92,.36,.98),(.10,.06,.07)')))
hx_,hz_=X,Z;STUB=1.24;X,Z=np.where(Xw<-1,-1+(Xw+1)*STUB,Xw),Zw                                                                          # body is built in the open air
b=cap((-.30,0,.30),(-1.10,0,-.10),.56,.60);b=U(b,ell((-1.85,0,-.22),(1.10,.74,.76)),.30);b=U(b,ell((-1.6,0,-.46),(.85,.62,.62)),.25)
b=U(b,ell((-2.62,.28,-.20),(.62,.52,.62)),.25)
b=U(b,cap((-2.8,0,-.08),(-4.0,0,.12),.52,.25),.25);b=U(b,cap((-4.0,0,.12),(-5.1,0,.62),.25,.055),.15)
b=U(b,cap((-2.55,.50,-.42),(-3.18,.60,-.86),.42,.27),.18);b=U(b,cap((-3.18,.60,-.86),(-3.86,.60,-.72),.22,.125),.10)
b=U(b,cap((-3.86,.60,-.72),(-4.30,.60,-.98),.13,.12),.08)
for dy in (-.13,0,.13): b=U(b,cap((-4.26,.60,-.95),(-4.52,.60+dy,-1.12),.085,.065),.05)
b=U(b,cap((-1.02,.55,-.46),(-.74,.74,-.74),.17,.115),.12);b=U(b,cap((-.74,.74,-.74),(-.40,.74,-.74),.105,.08),.05)
for dy in (-.07,.07): b=U(b,cap((-.40,.74,-.74),(-.26,.74+dy,-.75),.06,.05),.03)
for q in range(8):
    t=q/7;b=U(b,ell((-1.2-1.9*t,.05,.56-.14*(2*t-1)**2-.10*t),(.12,.05,.075)),.06)
D=U(head,b,.22)
v,f,n,_=marching_cubes(D,0,spacing=(H,)*3);v=v+lo;lx,lz=w2l(v[:,0],v[:,2])
from scipy.ndimage import map_coordinates
at=lambda F:map_coordinates(F,((v-lo)/H).T,order=1,mode='nearest')
JX,JZ=hx_*c-hz_*s,hx_*s+hz_*c;J=dict(x=JX,z=JZ);jawin=ell((1.20,0,.04),(.98,.27,.24),**J)
ws=1/(1+np.exp((at(jw)-at(sk))/.05));inn=np.maximum(np.clip(1-at(mouth)/.02,0,1)*(1-ws),np.clip(1-at(jawin)/.02,0,1)*ws)*(lx>-.1)*(np.abs(v[:,1])<.40)
rest=v*np.array([1.25,1.25,1.25])
k=slice(src.index('bpy.ops.wm.read_factory'),src.index("SK,TO=skin(),tooth()"));exec(src[k].split('nrm=n if')[0])
nrm=n if n[np.argmax(v[:,2])][2]>0 else -n
under=np.clip(sm(.05,-.75,nrm[:,2])*sm(-3.9,-2.9,v[:,0])*(.35+.65*sm(.95,.2,np.abs(v[:,1]))),0,1)*.92
jz_=lx*s+lz*c;under=np.maximum(under*(lx<.2),np.where(lx>.0,sm(-.10,-.32,jz_)*sm(.2,-.4,nrm[:,2])*.9,0))
warm=np.exp(-(((lx-.55)/.42)**2+((lz-.95)/.16)**2+((np.abs(v[:,1])-.42)/.3)**2))
# a young one is brighter
sk_src=swap(cut('def skin()','def plain('),('(.046,.074,.024),(.185,.150,.050)','(.030,.150,.045),(.150,.290,.050)'),('(.46,.315,.165)','(.62,.47,.22)'),('edge(16)','edge(18)'))
exec(sk_src)
SK,TO=skin(),tooth()
if (np.cross(v[f[:200,1]]-v[f[:200,0]],v[f[:200,2]]-v[f[:200,0]])*nrm[f[:200,0]]).sum()<0: f=f[:,::-1]
mesh('rex',v,f,SK,{'rest':('FLOAT_VECTOR',rest),'pink':('FLOAT',inn),'under':('FLOAT',under),'warm':('FLOAT',warm)})
exec(cut('def cone(','up=row('))
up=row([(.62,.385,.055),(1.2,.345,.035),(1.75,.285,.045),(2.08,.225,.07),(2.30,.12,.09),(2.37,.02,.10)],-1,([0,.2,.45,.7,1],[.07,.12,.17,.16,.10]))
V,F,T=row([(.72,.335,-.06),(1.2,.315,-.08),(1.7,.225,-.07),(1.98,.14,-.06),(2.12,.03,-.05)],1,([0,.3,.7,1],[.06,.11,.13,.10]))
back=lambda P:np.c_[P[:,0]*c+P[:,2]*s,P[:,1],-P[:,0]*s+P[:,2]*c]
mesh('up',l2w(up[0]),up[1],TO,{'t':('FLOAT',up[2])});mesh('dn',l2w(back(V)),F,TO,{'t':('FLOAT',T)})
X,Z=hx_,hz_
exec(cut('def grid(','# --- eyes'))
def eyeball(side):                                                                             # one round amber eye each side, looking ahead and at us
    ce=l2w([(eye[0],eye[1]*side,eye[2])])[0];g=mathutils.Vector((.62,side,.05)).normalized()
    m=N('eye%d'%side);d=m('VectorMath',{0:m('VectorMath',{0:m('NewGeometry').outputs['Position'],1:tuple(ce)},operation='SUBTRACT').outputs[0]},operation='NORMALIZE').outputs[0]
    a=m.math('ARCCOSINE',m('VectorMath',{0:d,1:tuple(g)},operation='DOT_PRODUCT').outputs['Value'])
    iris=m.mix(m('TexNoise',{'Vector':d,'Scale':38,'Detail':5}).outputs[0],(1,.50,.04),(.60,.17,.01));iris=m.mix(m.ramp(a,[(.42,g3(0)),(.58,g3(1))]),(1,.75,.16),iris)
    col=m.mix(m.ramp(a,[(.40,g3(0)),(.42,g3(1))]),(.002,.002,.002),iris);col=m.mix(m.ramp(a,[(.72,g3(0)),(.82,g3(1))]),col,(.05,.02,.01))
    m.put(m.b.inputs['Base Color'],col);m.b.inputs['Roughness'].default_value=.25;m.b.inputs['Coat Weight'].default_value=1;m.b.inputs['Coat Roughness'].default_value=.01
    m.put(m.b.inputs['Emission Color'],col);m.b.inputs['Emission Strength'].default_value=.25
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=R*1.05,location=ce);o=bpy.context.object;o.scale=(1/1.12,1,1);bpy.ops.object.shade_smooth();o.data.materials.append(m.m)
eyeball(-1);eyeball(1)
CL=plain('claw',(.05,.04,.035),.3)
for sd in (1,-1):
    for dy in (-.07,.07): V,F,T=cone((-.28,(.74+dy)*sd,-.75),(1,dy*sd,-.1),(0,0,-1),.14,.045);mesh('claw',V,F,CL)
    for dy in (-.13,0,.13): V,F,T=cone((-1-3.49/STUB,(.60+dy)*sd,-1.10),(-1,dy*sd,-.6),(0,0,-1),.20,.062);mesh('claw',V,F,CL)
# --- the cape: gold satin, caught by the wind
nu,nt=70,150;V=[]
for i in range(nt):
    t=i/(nt-1)
    for j in range(nu):
        u=2*j/(nu-1)-1;wd=.66+.72*t**.8;z=.62-.62*abs(u)**2.2*(1-.55*t)+.62*t**1.1
        z+=t**.7*(.20*math.sin(7.0*t+1.7*u+.4)+.075*math.sin(9*u+5*t)+.04*math.sin(15*u-7*t+1))
        V.append((-.80-2.95*t-.10*abs(u)*(1-t),u*wd+.07*t*math.sin(8*t+2),z))
F=[]
for i in range(nt-1):
    for j in range(nu-1): a=i*nu+j;F+=[(a,a+1,a+nu+1),(a,a+nu+1,a+nu)]
cm=N('cape');co_=m_=cm('NewGeometry').outputs['Position'];cm.put(cm.b.inputs['Base Color'],cm.mix(cm('TexNoise',{'Vector':co_,'Scale':2.5}).outputs[0],(.92,.44,.008),(.78,.29,.004)))
cm.b.inputs['Roughness'].default_value=.38;cm.b.inputs['Sheen Weight'].default_value=.5;cm.b.inputs['Specular IOR Level'].default_value=.6
cm.put(cm.b.inputs['Normal'],cm('Bump',{'Height':cm('TexNoise',{'Vector':co_,'Scale':170,'Detail':1}).outputs[0],'Strength':.12,'Distance':.01}).outputs[0])
o=mesh('cape',np.array(V),np.array(F),cm.m);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.035;q=o.modifiers.new('u','SUBSURF');q.levels=q.render_levels=1
bpy.ops.mesh.primitive_torus_add(major_segments=90,minor_segments=20,major_radius=.665,minor_radius=.085,location=(-.82,0,.03),rotation=(0,math.radians(66),0));o=bpy.context.object;o.scale=(1.0,.98,1);bpy.ops.object.shade_smooth();o.data.materials.append(cm.m)
bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=20,radius=.15,location=(-.52,-.02,-.60));o=bpy.context.object;o.scale=(.6,1,1);bpy.ops.object.shade_smooth();o.data.materials.append(plain('clasp',(.80,.05,.05),.2,0,1))
# --- light and camera: sunny sky
exec(cut('def area(','area((3.6'))
area((1.6,-6.5,5.2),(-1.2,0,0),2.4,520,(1,.94,.84));area((-5.5,4.2,3.6),(-1.5,0,.2),1.8,900,(1,.80,.50));area((4.5,3.4,1.5),(0,0,.1),1.6,420,(.80,.92,1));area((-2,-4,-4.5),(-1.5,0,-.3),4,110,(.55,.78,1))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.62,.95,1);w.node_tree.nodes['Background'].inputs[1].default_value=.30
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co
tgt=mathutils.Vector((-1.12,0,.10));co.location=tgt+mathutils.Vector((.62,-1,.10)).normalized()*16;qr=(tgt-co.location).to_track_quat('-Z','Y');co.rotation_euler=(qr@mathutils.Quaternion((0,0,1),math.radians(ROLL))).to_euler()
SPAN=6.1;cam.sensor_fit='HORIZONTAL';cam.lens=36*16/SPAN
sc.view_settings.exposure=.40;exec(cut("sc.render.engine=",'bpy.ops.render.render').replace('int(W*1.25)','W'));bpy.ops.render.render(write_still=True)
