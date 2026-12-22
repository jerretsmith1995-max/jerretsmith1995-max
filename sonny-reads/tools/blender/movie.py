"""The opening movie: the T. rex of rex.py walks, breathes in, roars and blinks.
python movie.py OUT_DIR WIDTH SAMPLES GRID THREADS FIRST STEP [LAST]      frames FIRST, FIRST+STEP, ... as OUT_DIR/00.png
Every frame is sculpted again (the jaw, throat and eyelids really move), then the neck, head and arms are posed."""
import sys,os,math,time,numpy as np
OUTD,WIDE,SAMP,GRID,THREADS,FIRST,STEP=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4],int(sys.argv[5]),int(sys.argv[6]),int(sys.argv[7])
FPS=15;COUNT=45;LAST=int(sys.argv[8]) if len(sys.argv)>8 else COUNT
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rex.py')).read()
def swap(a,b):
    global src
    assert a in src,a;src=src.replace(a,b,1)
swap("    m=bpy.data.meshes.new(name);","    v=POSE(np.asarray(v,float),name);m=bpy.data.meshes.new(name);")
swap("(-.72,0,-1.20),.24,.50),.32)","(-.72,0,-1.20),.24+THROAT*.7,.50+THROAT),.32)")
swap("co=m('NewGeometry').outputs['Position'];ce=","ce=")
swap("d=m('VectorMath',{0:m('VectorMath',{0:co,1:ce},operation='SUBTRACT').outputs[0]},operation='NORMALIZE').outputs[0]",
     "d=m('VectorMath',{0:m('Attribute',attribute_name='dir').outputs['Vector']},operation='NORMALIZE').outputs[0]")
swap("bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=R*1.07,location=ce);o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(m.m)",
     "V,F=BALL();mesh('ball',V*R*1.07+np.array(ce),F,m.m,{'dir':('FLOAT_VECTOR',V)})")
swap("sc.render.threads=4","sc.render.threads=THREADS")
swap("cam.lens=36*11/3.85","cam.lens=36*11/4.4")
swap("tgt=mathutils.Vector((.42,0,-.80))","tgt=mathutils.Vector((.62,.20,-.74))")
def BALL(n=64,k=32):
    V=[(math.sin(math.pi*i/k)*math.cos(2*math.pi*j/n),math.sin(math.pi*i/k)*math.sin(2*math.pi*j/n),math.cos(math.pi*i/k)) for i in range(k+1) for j in range(n)]
    F=[t for i in range(k) for j in range(n) for a,b in [(i*n+j,i*n+(j+1)%n)] for t in ((a,a+n,b+n),(a,b+n,b))];return np.array(V),np.array(F)
S01=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
def pose_at(t):
    """everything that moves, t in seconds"""
    walk=1-S01(.78,1.05,t);ph=2*math.pi*t/.95
    inn=S01(.88,1.18,t)*(1-S01(1.18,1.36,t));roar=S01(1.18,1.36,t)*(1-S01(2.16,2.48,t));shk=roar*math.sin(2*math.pi*3.1*(t-1.2))
    p={}
    p['jaw']=1.5+2.5*walk*(.5+.5*math.sin(2*ph))+5*inn+31*roar+2.2*roar*math.sin(2*math.pi*6*t)
    p['lid']=max(0,.30*roar,.98*math.exp(-((t-2.70)/.062)**2),.25*inn)
    p['neck']=2.6*walk*math.cos(2*ph)+9*inn-7.5*roar;p['nod']=-3.2*walk*math.cos(2*ph-.7)-9*inn+13*roar
    p['yaw']=3.2*walk*math.sin(ph)+4.6*shk;p['roll']=3.4*walk*math.sin(ph+.5)+3.0*roar*math.sin(2*math.pi*3.1*(t-1.2)-.8)
    p['throat']=.05*inn+.055*roar*(.6+.4*math.sin(2*math.pi*5*t))
    p['arm']=9*walk*math.sin(2*ph+1)+26*roar+7*shk-6*inn;p['wave']=.017*roar;p['rise']=.05*walk*math.cos(2*ph)+.05*inn;p['chest']=.05*inn;return p
def rot(P,piv,ang,ax1,ax2):
    a=np.radians(ang);c_,s_=np.cos(a),np.sin(a);u,w=P[:,ax1]-piv[ax1],P[:,ax2]-piv[ax2];P[:,ax1],P[:,ax2]=piv[ax1]+u*c_-w*s_,piv[ax2]+u*s_+w*c_
def make_pose(p,t):
    def POSE(V,name):
        P=V.copy();s=P[:,2]+.9*np.maximum(P[:,0],0)
        arm=S01(.62,.86,np.abs(P[:,1]))*S01(-.62,-.15,P[:,0])*S01(-2.05,-2.3,P[:,2])
        low=S01(-2.2,-1.0,s)*(1-arm);w1=np.maximum(low,0);w2=S01(-.75,.05,s)*(1-arm)
        rot(P,(-.62,0,-2.45),p['arm']*arm,0,2)
        if name=='rex' and p['wave']:                                   # loose skin shivers down the throat while he roars
            m_=S01(-.1,-.5,V[:,2])*S01(-2.9,-1.3,V[:,2])*S01(-1.5,-.5,V[:,0])*(1-S01(.45,1.05,V[:,0]))*(1-arm)
            P[:,0]+=p['wave']*m_*np.sin(9*V[:,2]+2*math.pi*7*t);P[:,1]*=1+p['wave']*1.3*m_*np.sin(11*V[:,2]+2*math.pi*7*t+1)
        if p['chest']: P[:,0]+=p['chest']*S01(-1.4,-2.2,V[:,2])*S01(-1.2,-.5,V[:,0])*(1-arm)
        rot(P,(-.40,0,.15),p['nod']*w2,0,2);rot(P,(-.40,0,.15),p['yaw']*w2,0,1);rot(P,(-.40,0,.35),p['roll']*w2,1,2)
        rot(P,(-1.25,0,-1.7),p['neck']*w1,0,2);rot(P,(-1.25,0,-1.7),.5*p['yaw']*w1,0,1);P[:,2]+=p['rise'];return P
    return POSE
code=compile(src,'rex','exec')
os.makedirs(OUTD,exist_ok=True)
for n in range(FIRST,min(LAST,COUNT),STEP):
    f=f'{OUTD}/{n:02d}.png'
    if os.path.exists(f): continue
    t0=time.time();t=n/FPS;p=pose_at(t);sys.argv=['rex.py',f+'.part.png',str(WIDE),SAMP,GRID,f"{p['jaw']:.3f}",f"{p['lid']:.3f}"]
    exec(code,dict(__name__='rex',POSE=make_pose(p,t),THROAT=p['throat'],THREADS=THREADS,BALL=BALL));os.rename(f+'.part.png',f);print(n,'took',round(time.time()-t0,1),flush=True)
