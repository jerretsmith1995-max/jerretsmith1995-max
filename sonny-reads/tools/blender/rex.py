"""A T. rex, head and shoulders, sculpted from smooth distance shapes and rendered in Cycles.
python rex.py OUT WIDTH SAMPLES GRID JAW_DEGREES [LID 0..1] [LOOK]     one frame, transparent background"""
import sys,math,numpy as np,bpy,mathutils
from skimage.measure import marching_cubes
OUT,W,SPP,H,JAW=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])
LID=float(sys.argv[6]) if len(sys.argv)>6 else 0
rng=np.random.default_rng(4)
lo=np.array([-3.2,-1.75,-4.4]);hi=np.array([2.75,1.75,1.45])
ax=[np.arange(lo[i],hi[i],H,dtype=np.float32) for i in range(3)]
X,Y,Z=np.meshgrid(*ax,indexing='ij');A=np.abs(Y)                       # built once, mirrored left to right
def ell(c,r,x=None,y=None,z=None):
    x=X if x is None else x;y=A if y is None else y;z=Z if z is None else z
    a,b,d=(x-c[0])/r[0],(y-c[1])/r[1],(z-c[2])/r[2];k=np.sqrt(a*a+b*b+d*d)+1e-6
    q=np.sqrt((a/r[0])**2+(b/r[1])**2+(d/r[2])**2)+1e-6;return k*(k-1)/q
def cap(p,q,r1,r2,x=None,y=None,z=None):
    x=X if x is None else x;y=A if y is None else y;z=Z if z is None else z
    p,q=np.array(p,float),np.array(q,float);d=q-p;L=d@d
    t=np.clip(((x-p[0])*d[0]+(y-p[1])*d[1]+(z-p[2])*d[2])/L,0,1)
    return np.sqrt((x-p[0]-t*d[0])**2+(y-p[1]-t*d[1])**2+(z-p[2]-t*d[2])**2)-(r1+(r2-r1)*t)
def U(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def S(a,b,k):
    h=np.clip(.5-.5*(a+b)/k,0,1);return a+(-b-a)*h+k*h*(1-h)              # a without b
th=math.radians(JAW);c,s=math.cos(th),math.sin(th)
JX,JZ=X*c-Z*s,X*s+Z*c                                                     # where each point sits when the jaw is shut
# --- skull
sk=ell((-.1,0,.55),(.78,.70,.60))
sk=U(sk,ell((-.02,.40,.22),(.50,.36,.52)),.18)                            # jaw muscle
sk=U(sk,ell((.95,0,.50),(1.10,.50,.45)),.22)
sk=U(sk,ell((1.78,0,.38),(.76,.345,.345)),.25)                              # snout
sk=U(sk,cap((.50,.42,.10),(2.05,.265,.11),.150,.145),.12)                    # upper lip
sk=U(sk,cap((2.05,.265,.11),(2.36,0,.16),.145,.150),.12);sk=U(sk,cap((.10,.54,.34),(1.05,.45,.27),.10,.05),.10)   # and the cheekbone
sk=U(sk,ell((.90,.36,1.00),(.17,.085,.13)),.07)                           # horn in front of the eye
sk=U(sk,cap((-.04,.52,1.00),(.80,.50,.93),.13,.135),.09)                     # brow
sk=U(sk,cap((.80,.50,.93),(1.16,.33,.80),.135,.07),.12)
sk=U(sk,ell((2.10,.22,.57),(.20,.12,.13)),.09)
for x,z,r in [(1.02,.95,.05),(1.13,.95,.065),(1.29,.93,.05),(1.42,.91,.07),(1.60,.88,.055),(1.75,.85,.06),(1.92,.82,.045)]:
    sk=U(sk,ell((x,.05,z),(r*1.15,r,r)),.05)                              # bumps down the nose
sk=S(sk,ell((1.20,.56,.58),(.36,.15,.15)),.14)                            # hollow before the eye
sk=S(sk,ell((-.12,.82,.66),(.16,.13,.20)),.14)
sk=S(sk,ell((2.24,.36,.60),(.115,.10,.05)),.03)                          # nostril
mouth=ell((1.15,0,-.02),(1.22,.33,.26));sk=S(sk,mouth,.05)
eye=(.53,.485,.72);R=.142
sk=S(sk,ell(eye,(R*1.12,R*1.5,R*1.02)),.05)
lid=ell(eye,(R*1.24,)*3);open_=ell((eye[0]+.03,eye[1]+.17,eye[2]-.035-.04*LID),(R*1.16,R*1.3,R*.60*(1-LID)+.004))
lid=S(lid,open_,.025);sk=U(sk,lid,.045)
for i in range(3): sk=np.minimum(sk,U(sk,cap((eye[0]-.26+.03*i,.565,eye[2]-.14-.075*i),(eye[0]+.24-.02*i,.525,eye[2]-.20-.07*i),.014,.012),.05))
# --- lower jaw, built shut and then swung open
J=dict(x=JX,z=JZ)
jw=cap((.02,.40,-.02),(1.05,.35,-.20),.27,.19,**J)
jw=U(jw,cap((1.05,.35,-.20),(1.98,.17,-.17),.19,.15,**J),.10);jw=U(jw,cap((1.98,.17,-.17),(2.17,0,-.16),.15,.15,**J),.10)
jw=U(jw,ell((1.05,0,-.31),(1.12,.36,.13),**J),.14)
jw=S(jw,ell((1.20,0,.04),(.98,.27,.24),**J),.06)
# corner of the mouth: a stretch of skin that follows the jaw
hx,hz=math.cos(-th/2),math.sin(-th/2)
web=ell((.34*hx,.41,.10+.34*hz),(.27,.10,.20+.0075*JAW))
head=U(U(sk,jw,.06),web,.12)
# --- neck, chest and the famous little arms
nk=cap((-.35,0,.45),(-1.05,0,-.12),.58,.74);nk=U(nk,cap((-1.05,0,-.12),(-1.30,0,-1.15),.74,.98),.30)
nk=U(nk,cap((-1.30,0,-1.15),(-1.35,0,-3.2),.98,1.35),.35)
nk=U(nk,cap((.30*c+.16*s,0,-.30-.55*s),(-.72,0,-1.20),.24,.50),.32)         # throat
nk=U(nk,cap((-.30,.40,.10),(-.86,.66,-1.35),.22,.30),.16)                 # neck muscles
nk=U(nk,cap((-.62,.52,.55),(-1.30,.78,-.90),.16,.30),.20)
nk=U(nk,ell((.02,0,-.62-.30*s),(.40,.20,.34)),.30)                         # loose skin under the jaw
fold=np.zeros_like(X)
for q in range(7):                                                        # soft creases where the neck bends
    d0=np.abs((X+.55+.05*q)*.55+(Z+.42+.24*q)*.83+.05*np.sin(5*A+q)+.12*A);fold+=np.exp(-(d0/.035)**2)
nk+=.030*fold*np.exp(-((A-.55)/.45)**2)
for q in range(9):                                                        # knobbly ridge down the back
    t=q/8;nk=U(nk,ell((-.62-.98*t+.10*t*t,.07,.92-1.55*t*t-.35*t),(.12,.06,.09)),.06)
nk=U(nk,ell((-.72,.90,-2.45),(.46,.36,.50)),.25)
nk=U(nk,cap((-.60,1.04,-2.55),(-.18,1.12,-2.92),.20,.14),.12);nk=U(nk,cap((-.18,1.12,-2.92),(.30,1.04,-2.62),.135,.095),.05)
nk=U(nk,cap((.30,1.04,-2.62),(.50,1.11,-2.52),.075,.06),.03);nk=U(nk,cap((.30,1.02,-2.62),(.50,.94,-2.54),.075,.06),.03)
D=U(head,nk,.24)
# wrinkles and lumps that are too big for the skin texture
D+=.010*np.sin(9*X+3*np.sin(4*Z))*np.sin(8*Z+2.5*np.sin(5*X))*np.sin(7*A+1)
v,f,n,_=marching_cubes(D,0,spacing=(H,)*3);v=v+lo
# how pink (inside the mouth) and where each point sat before the jaw opened
def at(F): 
    from scipy.ndimage import map_coordinates as m
    return m(F,((v-lo)/H).T,order=1,mode='nearest')
ws=1/(1+np.exp((at(jw)-at(np.minimum(sk,nk)))/.05));rest=v.copy()
rest[:,0]=v[:,0]*(1-ws)+at(JX)*ws;rest[:,2]=v[:,2]*(1-ws)+at(JZ)*ws
inn=np.maximum(np.clip(1-(at(mouth)-.0)/.02,0,1)*(1-ws),np.clip(1-at(ell((1.20,0,.04),(.98,.27,.24),**J))/.02,0,1)*ws)
inn*=(v[:,0]>-.1)&(np.abs(v[:,1])<.40)
print('mesh',len(v),len(f),flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def mesh(name,v,f,mat,attrs={}):
    m=bpy.data.meshes.new(name);m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,np.float32).ravel())
    m.loops.add(len(f)*3);m.loops.foreach_set('vertex_index',np.asarray(f,np.int32).ravel());m.polygons.add(len(f))
    m.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32));m.update();m.validate()
    m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    for k,(typ,d) in attrs.items(): m.attributes.new(k,typ,'POINT').data.foreach_set('vector' if typ=='FLOAT_VECTOR' else 'value',np.asarray(d,np.float32).ravel())
    o=bpy.data.objects.new(name,m);sc.collection.objects.link(o);m.materials.append(mat);return o
class N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF']
    def __call__(s,typ,ins={},**kw):
        n=s.t.nodes.new('ShaderNode'+typ)
        for k,x in kw.items(): setattr(n,k,x)
        for k,x in ins.items(): s.put(n.inputs[k],x)
        return n
    def put(s,i,x):
        if isinstance(x,bpy.types.NodeSocket): s.t.links.new(x,i)
        elif isinstance(x,bpy.types.Node): s.t.links.new(x.outputs[0],i)
        else: i.default_value=x
    def math(s,op,a,b=0,clamp=False): return s('Math',{0:a,1:b},operation=op,use_clamp=clamp).outputs[0]
    def ramp(s,x,stops):
        n=s('ValToRGB',{0:x});e=n.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for q,(p,col) in zip(e,stops): q.position=p;q.color=(*col,1) if len(col)==3 else col
        return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s('Mix',data_type='RGBA',blend_type=mode);s.put(n.inputs[0],f);s.put(n.inputs[6],(*a,1) if isinstance(a,tuple) else a);s.put(n.inputs[7],(*b,1) if isinstance(b,tuple) else b);return n.outputs[2]
g3=lambda v:(v,v,v)
def skin():
    m=N('skin');P=m('Attribute',attribute_name='rest').outputs['Vector'];sep=m('SeparateXYZ',{0:P})
    x,z=sep.outputs[0],sep.outputs[2]
    warp=m('VectorMath',{0:P,1:m('VectorMath',{0:m('TexNoise',{'Vector':P,'Scale':5,'Detail':2}).outputs[1],1:(.05,.05,.05)},operation='MULTIPLY').outputs[0]},operation='ADD').outputs[0]
    edge=lambda sc_:m('TexVoronoi',{'Vector':warp,'Scale':sc_},feature='DISTANCE_TO_EDGE').outputs[0]
    big=m.ramp(edge(16),[(0,g3(0)),(.07,g3(.70)),(.30,g3(1))]);small=m.ramp(edge(40),[(0,g3(0)),(.10,g3(.75)),(.4,g3(1))])
    where=m.ramp(m('TexNoise',{'Vector':P,'Scale':1.6,'Detail':1}).outputs[0],[(.50,g3(0)),(.63,g3(1))])      # patches of big scales among small ones
    scales=m.mix(where,small,big);pores=m('TexNoise',{'Vector':P,'Scale':60,'Detail':4}).outputs[0]
    # colour: moss and bark, dark stripes over the back, sandy throat
    base=m.mix(m.ramp(m('TexNoise',{'Vector':P,'Scale':2.2,'Detail':6,'Roughness':.62}).outputs[0],[(.32,g3(0)),(.68,g3(1))]),(.046,.074,.024),(.185,.150,.050))
    wv=m('TexWave',{'Vector':P,'Scale':1.05,'Distortion':5.5,'Detail':3,'Detail Scale':1.6},bands_direction='DIAGONAL').outputs[1]
    up=m.ramp(m('SeparateXYZ',{0:m('NewGeometry').outputs['Normal']}).outputs[2],[(.36,g3(0)),(.72,g3(1))]) if 0 else None
    nz=m('SeparateXYZ',{0:m('NewGeometry').outputs['Normal']}).outputs[2]
    top=m('MapRange',{0:nz,1:-.25,2:.55}).outputs[0];stripe=m.math('MULTIPLY',m.ramp(wv,[(.44,g3(0)),(.58,g3(1))]),top)
    col=m.mix(m.math('MULTIPLY',stripe,.90),base,(.010,.012,.010))
    under=m('Attribute',attribute_name='under').outputs['Fac'];col=m.mix(under,col,(.46,.315,.165))
    col=m.mix(m.math('MULTIPLY',m('Attribute',attribute_name='warm').outputs['Fac'],.80),col,(.38,.075,.020))
    col=m.mix(m.ramp(scales,[(0,g3(.72)),(.55,g3(0))]),col,(.012,.014,.008))
    lit=m.ramp(m('NewGeometry').outputs['Pointiness'],[(.47,g3(0)),(.56,g3(1))]);col=m.mix(m.math('MULTIPLY',lit,.30),col,(.44,.34,.18))
    pink=m('Attribute',attribute_name='pink').outputs['Fac'];col=m.mix(pink,col,(.36,.055,.060))
    m.put(m.b.inputs['Base Color'],col);m.put(m.b.inputs['Roughness'],m.mix(pink,m.mix(scales,g3(.75),g3(.40)),g3(.18)))
    b1=m('Bump',{'Height':scales,'Strength':.95,'Distance':.017});b2=m('Bump',{'Height':pores,'Strength':.30,'Distance':.010,'Normal':b1.outputs[0]})
    m.put(m.b.inputs['Normal'],b2.outputs[0]);m.b.inputs['Subsurface Weight'].default_value=.10;m.b.inputs['Subsurface Radius'].default_value=(.09,.04,.02);m.b.inputs['Specular IOR Level'].default_value=.55
    return m.m
def plain(name,col,rough,sss=0,coat=0,bump=0):
    m=N(name);m.b.inputs['Base Color'].default_value=(*col,1);m.b.inputs['Roughness'].default_value=rough;m.b.inputs['Subsurface Weight'].default_value=sss;m.b.inputs['Subsurface Radius'].default_value=(.08,.04,.03);m.b.inputs['Coat Weight'].default_value=coat;m.b.inputs['Coat Roughness'].default_value=.08
    if bump: m.put(m.b.inputs['Normal'],m('Bump',{'Height':m('TexNoise',{'Scale':bump,'Detail':4}).outputs[0],'Strength':.4,'Distance':.02}).outputs[0])
    return m.m
def tooth():
    m=N('tooth');z=m('Attribute',attribute_name='t').outputs['Fac'];m.put(m.b.inputs['Base Color'],m.ramp(z,[(0,(.20,.10,.045)),(.30,(.62,.47,.27)),(.8,(.84,.75,.56)),(1,(.90,.85,.70))]));m.b.inputs['Roughness'].default_value=.22;m.b.inputs['Subsurface Weight'].default_value=.12;m.b.inputs['Subsurface Radius'].default_value=(.05,.04,.03);return m.m
sm=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
rx,ry,rz=rest[:,0],np.abs(rest[:,1]),rest[:,2]
nrm=n if (n[np.argmax(v[:,2])][2]>0) else -n
# pale underneath: under the jaw, down the throat and chest
under=np.where(rx>-.2,sm(-.12,-.34,rz)*sm(.1,-.5,nrm[:,2])+0,0);chest=sm(-1.45,-.35,rx+.18*np.minimum(rz,0)*0)*sm(.75,.15,ry)*sm(-.2,-.9,rz);under=np.clip(np.maximum(under,chest*sm(.1,.6,nrm[:,0]))*.9,0,1)
warm=np.maximum(np.exp(-(((rx-.55)/.50)**2+((rz-1.0)/.17)**2+((ry-.42)/.3)**2)),.85*np.exp(-(((rx-1.5)/.62)**2+((rz-.90)/.11)**2)))                       # rusty brows
SK,TO=skin(),tooth()
if (np.cross(v[f[:200,1]]-v[f[:200,0]],v[f[:200,2]]-v[f[:200,0]])*nrm[f[:200,0]]).sum()<0: f=f[:,::-1]
mesh('rex',v,f,SK,{'rest':('FLOAT_VECTOR',rest),'pink':('FLOAT',inn),'under':('FLOAT',under),'warm':('FLOAT',warm)})
# --- teeth: curved cones set along the lip, each one a little different
def cone(base,axis,back,ln,r,n=12,k=16):
    axis=np.array(axis,float);axis/=np.linalg.norm(axis);back=np.array(back,float);u=np.cross(axis,back);u/=np.linalg.norm(u);w=np.cross(u,axis);V=[];T=[]
    for i in range(n+1):
        t=i/n;p=np.array(base)+axis*ln*t+back*ln*.30*t*t;q=r*(1-t**1.7)**.8+.002
        for j in range(k): a=2*math.pi*j/k;V.append(p+u*math.cos(a)*q*.72+w*math.sin(a)*q);T.append(t)
    F=[]
    for i in range(n):
        for j in range(k): a,b=i*k+j,i*k+(j+1)%k;F+=[(a,b,b+k),(a,b+k,a+k)]
    return np.array(V),np.array(F),np.array(T)
def row(pts,sign,lens):
    pts=np.array(pts,float);seg=np.linalg.norm(np.diff(pts,axis=0),axis=1);cum=np.r_[0,np.cumsum(seg)];vs,fs,ts=[],[],[];d=.07;i=0
    while d<cum[-1]:
        p=np.array([np.interp(d,cum,pts[:,a]) for a in range(3)]);t=d/cum[-1];L=np.interp(t,*lens)*rng.uniform(.72,1.12);r=.036+.12*L
        q=np.array([np.interp(min(d+.05,cum[-1]),cum,pts[:,a]) for a in range(3)])-p;q/=np.linalg.norm(q)+1e-9
        for side in (1,-1):
            m_=np.array([1,side,1]);V,F,T=cone(p*m_,np.array([.02,.10,sign])*m_,-q*m_*np.array([1,1,0])+[0,0,1e-3],L*(1 if side>0 else rng.uniform(.9,1.1)),r)
            fs.append(F+sum(map(len,vs)));vs.append(V);ts.append(T)
        d+=r*2.35;i+=1
    return np.vstack(vs),np.vstack(fs),np.concatenate(ts)
up=row([(.62,.385,.055),(1.2,.345,.035),(1.75,.285,.045),(2.08,.225,.07),(2.30,.12,.09),(2.37,.02,.10)],-1,([0,.2,.45,.7,.85,1],[.10,.20,.33,.30,.22,.17]))
V,F,T=row([(.72,.335,-.06),(1.2,.315,-.08),(1.7,.225,-.07),(1.98,.14,-.06),(2.12,.03,-.05)],1,([0,.25,.6,.85,1],[.08,.17,.24,.22,.16]))
back=lambda P:np.c_[P[:,0]*c+P[:,2]*s,P[:,1],-P[:,0]*s+P[:,2]*c]                              # swing with the jaw
mesh('up',up[0],up[1],TO,{'t':('FLOAT',up[2])});mesh('dn',back(V),F,TO,{'t':('FLOAT',T)})
# gums and tongue
def grid(F_,mat,name):
    q=marching_cubes(F_,0,spacing=(H,)*3);return mesh(name,q[0]+lo,q[1][:,::-1],mat)
tg=ell((.95,0,-.10),(.86,.205,.085),**J);tg=U(tg,ell((1.62,0,-.03),(.26,.17,.055),**J),.10);tg=S(tg,cap((.5,0,.03),(1.75,0,.045),.018,.012,**J),.05)
grid(tg,plain('tongue',(.52,.10,.11),.25,.25,.5,45),'tongue')
# --- eyes: wet, amber, looking our way
E_=N('eye');gz=mathutils.Vector((.62,-1,.02)).normalized()
def eyeball(side):
    g=mathutils.Vector((.80,side*1.0,-.02)).normalized() if side<0 else mathutils.Vector((.6,1,.03)).normalized()
    m=N('eye%d'%side);co=m('NewGeometry').outputs['Position'];ce=(eye[0],eye[1]*side,eye[2])
    d=m('VectorMath',{0:m('VectorMath',{0:co,1:ce},operation='SUBTRACT').outputs[0]},operation='NORMALIZE').outputs[0]
    a=m.math('ARCCOSINE',m('VectorMath',{0:d,1:tuple(g)},operation='DOT_PRODUCT').outputs['Value'])
    sx=mathutils.Vector((-g.y,g.x,0)).normalized();dot=lambda q:m('VectorMath',{0:d,1:tuple(q)},operation='DOT_PRODUCT').outputs['Value']
    slit=m.math('SQRT',m.math('ADD',m.math('POWER',m.math('MULTIPLY',m.math('ABSOLUTE',dot(sx)),1/.105),2),m.math('POWER',m.math('MULTIPLY',m.math('ABSOLUTE',dot((0,0,1))),1/.42),2)))
    fib=m('TexNoise',{'Vector':d,'Scale':38,'Detail':5}).outputs[0]
    iris=m.mix(fib,(.95,.34,.015),(.42,.07,.005));iris=m.mix(m.ramp(a,[(.16,g3(0)),(.40,g3(1))]),(1,.62,.07),iris)
    col=m.mix(m.ramp(slit,[(.88,g3(0)),(.98,g3(1))]),(.002,.002,.002),iris);col=m.mix(m.ramp(a,[(.60,g3(0)),(.78,g3(1))]),col,(.03,.010,.006))
    m.put(m.b.inputs['Base Color'],col);m.b.inputs['Roughness'].default_value=.25;m.b.inputs['Coat Weight'].default_value=1;m.b.inputs['Coat Roughness'].default_value=.01
    m.put(m.b.inputs['Emission Color'],col);m.b.inputs['Emission Strength'].default_value=.22
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=R*1.07,location=ce);o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(m.m)
eyeball(-1);eyeball(1)
CL=plain('claw',(.05,.04,.035),.3)
for sd in (1,-1):
    for y,z,dy in ((1.12,-2.51,.05),(.93,-2.53,-.05)):
        V,F,T=cone((.49,y*sd,z),(1,dy*sd,.0),(0,0,-1),.24,.062);mesh('claw',V,F,CL)
# --- light: warm evening key, gold rim behind, violet from the other side
def area(p,t,size,e,col):
    l=bpy.data.lights.new('a','AREA');l.size=size;l.energy=e;l.color=col;o=bpy.data.objects.new('a',l);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(mathutils.Vector(t)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
area((3.6,-5.2,4.6),(.6,0,.2),1.5,400,(1,.80,.58))
area((-3.8,3.4,3.6),(0,0,.3),1.4,3000,(1,.46,.17))
area((4.2,4.2,1.4),(1,0,.1),1.4,900,(1,.60,.30))
area((-4.8,-4.0,.6),(-.8,0,-1.2),2.0,400,(.30,.42,1))
area((3.4,-3.0,-3.4),(.8,0,-.6),2.6,38,(.75,.55,.95))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.20,.16,.36,1);w.node_tree.nodes['Background'].inputs[1].default_value=.22
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co
tgt=mathutils.Vector((.42,0,-.80));co.location=tgt+mathutils.Vector((1.0,-1,-.10)).normalized()*11;co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler()
cam.sensor_fit='HORIZONTAL';cam.lens=36*11/3.85
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.render.film_transparent=True
sc.render.resolution_x=W;sc.render.resolution_y=int(W*1.25);sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='8'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.threads_mode='FIXED';sc.render.threads=4
sc.render.filepath=OUT;bpy.ops.render.render(write_still=True)
