import numpy as np,sys,json; from lib import *; from meshlib import *
s=Sdf('glove'); T=B+'/tex/'; OUT=os.environ.get('OUT',H+'/../../assets/stick/'); RES=int(sys.argv[1]) if len(sys.argv)>1 else 2048; TR=int(sys.argv[2]) if len(sys.argv)>2 else 19000
WY=-.080
def keep(c,n):
    q=np.hypot(np.maximum(abs(c[:,1])-.0156,0),np.maximum(abs(c[:,0])-.0106,0)); hidden=(q<.0016)&(abs(c[:,2])<.040)&((c[:,0]*n[:,0]+c[:,1]*n[:,1])<0)
    # deep inside the cuff
    t=np.clip((WY-.004-c[:,1])/.1,-.2,1.12); fl=t*t*.6+t*.4; cx=.0315+.0215*fl; cz=.042+.0225*fl; r=np.hypot((c[:,0]-.0225-.004*fl)/cx,c[:,2]/cz); inside=(r<.955)&(c[:,1]<WY+.03)&(c[:,1]>WY-.062)&(c[:,0]*0==0)
    d,_,_=s.eval(c+n*.004); return ~(hidden|inside|(d<.0002))
v,f=build(s,(-.052,-.196,-.092),(.082,.068,.096),.0008,TR,keep)
d,_,_=s.eval(v); e=1e-4; G=np.stack([s.eval(v+np.eye(3)[i]*.0006)[0]-s.eval(v-np.eye(3)[i]*.0006)[0] for i in range(3)],1); G=normalize(G); v=v-G*np.clip(d,-.0006,.0006)[:,None]
v,f,uv=unwrap(v,f,RES,8); fn=vnormals(v,f)
# shared normals across uv seams
key=np.round(v*1e6).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.reshape(-1); acc=np.zeros((inv.max()+1,3)); a0=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(acc,inv[f[:,i]],a0) for i in range(3)]; n=normalize(acc[inv])
ys,xs,t,P,N=texels(v,n,f,uv,RES,RES); print('texels',len(P)/RES**2)
g,ao,m,cu,se,hp=s.bake(P,N,.0022); g=g.astype(np.float64); hp=hp.astype(np.float64)
rng=np.random.default_rng(1)
def fb(p,o=4,seed=0):
    r=0;a=1;st=0
    for i in range(o):
        L=48; vol=np.random.default_rng(seed*31+i).random((L,L,L)).astype(np.float32); q=p*2.0**i+i*3.3; i0=np.floor(q).astype(int); fr=q-i0; fr=fr*fr*(3-2*fr); x=0
        for c in range(8):
            o3=np.array([c&1,c>>1&1,c>>2&1]); w=np.prod(np.where(o3,fr,1-fr),1); j=(i0+o3)%L; x=x+w*vol[j[:,0],j[:,1],j[:,2]]
        r=r+a*x; st+=a; a*=.5
    return r/st
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
n1=fb(hp*28,4,1); n2=fb(hp*110,4,2); n3=fb(hp*420,3,3); n4=fb(hp*1500,2,4)
def leather(name,size,tint,contrast,ns,off,diff='Diffuse'):
    C,O=triplanar(tex(T+f'{name}_{diff}.jpg'),tex(T+f'{name}_nor_gl.jpg',lin=False),hp,g,size,off=off); R=triplanar(tex(T+f'{name}_Rough.jpg',True,False),None,hp,g,size,off=off)[0][:,0]
    l=C/np.maximum(C.mean(0),1e-4); return np.array(tint)*np.clip(l,0,4)**contrast,O*ns,R
col=np.zeros((len(P),3));rough=np.full(len(P),.8);on=np.zeros((len(P),3))
def put(mask,r):
    col[mask]=r[0][mask]; on[mask]=r[1][mask]; rough[mask]=r[2][mask]
# materials: ROLL NYLON PALM PIPE STITCH LINING LACE BIND
A=leather('fabric_leather_02',.40,(.205,.098,.040),.95,.75,.13); put(m==0,A)
Pm=leather('leather_red_03',.30,(.30,.195,.105),1.1,.5,.4,'coll2'); put(m==2,Pm)
Bd=leather('brown_leather',.22,(.060,.030,.016),.8,.9,.3); put((m==7),Bd)
# ballistic nylon: basket weave from world position, projected on the dominant plane
w=np.abs(g); ax=w.argmax(1); a=np.where(ax==0,hp[:,2],np.where(ax==1,hp[:,0],hp[:,2])); b=np.where(ax==0,hp[:,1],np.where(ax==1,hp[:,2],hp[:,0])); pz=.00125; i=np.floor(a/pz);j=np.floor(b/pz);u=a/pz-i-.5;vv=b/pz-j-.5; over=((i+j)%2==0)
hgt=np.where(over,np.cos(u*2.6)*(.75+.25*np.cos(vv*3)),np.cos(vv*2.6)*(.75+.25*np.cos(u*3))); du=np.where(over,np.sin(u*2.6),0)*.55; dv=np.where(over,0,np.sin(vv*2.6))*.55
e1=np.zeros_like(g);e2=np.zeros_like(g); r_=np.arange(len(g)); e1[r_,np.where(ax==1,0,2)]=1; e2[r_,np.where(ax==0,1,np.where(ax==1,2,0))]=1
ny=(np.array((.030,.030,.034))*(.45+.75*np.clip(hgt,0,1))[:,None]*(.8+.5*n2)[:,None],e1*du[:,None]+e2*dv[:,None],.62+.2*n2); put((m==1),ny); put(m==5,(ny[0]*.55,ny[1]*.6,np.full(len(P),.95)))
# piping, thread and laces: twisted cotton
for k,c in ((3,(.50,.42,.30)),(4,(.62,.55,.42)),(6,(.55,.50,.42))): put(m==k,(np.array(c)*(.55+.75*n4)[:,None],np.stack([n4-.5,fb(hp*1300+9,1,7)-.5,fb(hp*1300+4,1,8)-.5],1)*.7,np.full(len(P),.88)))
lea=(m==0)|(m==2)|(m==7)
# edge wear: polished, lighter, desaturated on the high spots; grime in the seams and where the palm grips
wear=ss(.10,.42,-0+cu*1.0)*ss(.42,.72,n1*.55+n2*.6); scuff=ss(.60,.74,n2*.5+n3*.5)*ss(.45,.62,n1); 
pale=np.array((.40,.27,.155)); k=np.clip(wear*.75+scuff*.40,0,.85)*(m==0); col=col*(1-k[:,None])+pale*(.6+.6*n3)[:,None]*k[:,None]; rough=rough+.12*k
dirt=np.exp(-se/.0028)*(m==0)*.55*(.5+n2); col*=(1-np.clip(dirt,0,.75))[:,None]
cav=ss(.0,.75,ao); col*=(.38+.62*cav)[:,None]; col[m==0]*=(.72+.55*n1[m==0])[:,None]
near=np.hypot(np.maximum(abs(hp[:,1])-.0156,0),np.maximum(abs(hp[:,0])-.0106,0)); grime=(m==2)*np.clip(ss(.017,.002,near)*.6+.45*ss(.45,.7,n1)+.35*ss(.5,.66,n2),0,.88); col=col*(1-grime[:,None])+np.array((.055,.036,.022))*grime[:,None]; rough-=grime*.22
shine=ss(.5,.7,n1)*(m==0); rough=np.where(m==0,.40+.42*(rough-.35)+.10*n2-.10*shine,rough); rough=np.where(m==2,.62+.3*(rough-.5),rough)
# ice crystals and dried snow caught in the seams near the fingers and on the cuff edge
sn=ss(.60,.70,n3*.55+n4*.45+.10*(1-ao)+.10*ss(.55,.7,n1))*ss(.95,.45,ao)*ss(.50,.66,n1); sn=np.clip(sn,0,1)*.8; col=col*(1-sn[:,None])+np.array((.72,.77,.82))*sn[:,None]; rough=rough*(1-sn)+.55*sn
gn=normalize(g+on-g*(on*g).sum(1,keepdims=True)); TT,BB=tangents(v,f,uv,t,N); tn=to_tangent(gn,TT,BB,N)
mask=np.zeros((RES,RES),bool); mask[ys,xs]=True
def im(a,c): z=np.zeros((RES,RES,c),np.float32); z[ys,xs]=a.reshape(len(a),c); return dilate(z,mask,8)
IC=im(col,3); IN=im(tn*.5+.5,3); IO=im(np.stack([.08+.92*ao,np.clip(rough,.2,1),np.zeros(len(P))],1),3)
save(OUT+'glove_c.webp',IC,True,82); save(OUT+'glove_n.webp',IN,False,84); half=cv2.resize(IO,(RES//2,RES//2),interpolation=cv2.INTER_AREA); save(OUT+'glove_o.webp',half,False,80)
json.dump(pack(v,n,uv,f),open(B+'/glove.json','w')); print('verts',len(v),[os.path.getsize(OUT+f'glove_{k}.webp')//1024 for k in 'cno'],os.path.getsize(B+'/glove.json')//1024)
