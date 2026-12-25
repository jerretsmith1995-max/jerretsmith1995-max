# Meshing, unwrapping, texel rasterising and export helpers for the viewmodel sculpts.
import numpy as np,base64,json,cv2
from numba import njit
def normalize(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def build(sdf,lo,hi,h,tris,keep=None,det=0,crease=None):
    from skimage.measure import marching_cubes; import trimesh,fast_simplification
    g=sdf.grid(lo,hi,h,det); v,f,_,_=marching_cubes(g,0,spacing=(h,)*3); v=v+np.array(lo)
    m=trimesh.Trimesh(v,f,process=False); c=m.split(only_watertight=False); c=sorted(c,key=lambda q:-len(q.faces)); m=trimesh.util.concatenate([q for q in c if len(q.faces)>400]); p=m.triangles_center[::500]; e=m.face_normals[::500]*.0004; fl=(sdf.eval(p+e)[0]<sdf.eval(p-e)[0]).mean()>.5
    if fl: m.invert()
    print('mc',len(m.faces),'comps',len(c),'flipped',fl)
    if keep is not None: # drop faces that can never be seen
        k=keep(m.triangles_center,m.face_normals); 
        fa=m.face_adjacency; k=k.astype(np.float32)
        for _ in range(4): # close pinholes
            s=k.copy(); n=np.ones(len(k)); np.add.at(s,fa[:,0],k[fa[:,1]]); np.add.at(s,fa[:,1],k[fa[:,0]]); np.add.at(n,fa[:,0],1); np.add.at(n,fa[:,1],1); k=(s/n>.3).astype(np.float32)
        m.update_faces(k>0); m.remove_unreferenced_vertices(); c=[q for q in m.split(only_watertight=False) if len(q.faces)>600]; m=trimesh.util.concatenate(c); print('kept',len(m.faces))
    v,f=fast_simplification.simplify(m.vertices.astype(np.float32),m.faces.astype(np.int32),target_count=tris,agg=3); print('tris',len(f)); return v.astype(np.float64),f
def unwrap(v,f,res,pad=6,cost=2.5,iters=2):
    import xatlas
    n=vnormals(v,f); a=xatlas.Atlas(); a.add_mesh(v.astype(np.float32),f.astype(np.uint32),n.astype(np.float32)); co=xatlas.ChartOptions(); co.max_iterations=iters; co.max_cost=cost; co.normal_deviation_weight=2.0; co.normal_seam_weight=1.0; po=xatlas.PackOptions(); po.resolution=res; po.padding=pad; po.bilinear=True; po.bruteForce=False
    a.generate(co,po); vm,fi,uv=a[0]; print('charts',a.chart_count,'util',a.utilization,'size',a.width,a.height); uv=uv*np.array([a.width,a.height])/max(a.width,a.height) if a.width!=a.height else uv; return v[vm],fi.astype(np.int64),uv.astype(np.float64)
def vnormals(v,f):
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); n=np.zeros_like(v); [np.add.at(n,f[:,i],fn) for i in range(3)]; return normalize(n)
@njit(cache=True)
def _rast(uv,f,W,H,tri,bary):
    for t in range(len(f)):
        a,b,c=uv[f[t,0]],uv[f[t,1]],uv[f[t,2]]; x0=int(np.floor(min(a[0],b[0],c[0])-1));x1=int(np.ceil(max(a[0],b[0],c[0])+1));y0=int(np.floor(min(a[1],b[1],c[1])-1));y1=int(np.ceil(max(a[1],b[1],c[1])+1))
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-12: continue
        for y in range(max(y0,0),min(y1,H)):
            for x in range(max(x0,0),min(x1,W)):
                px=x+.5;py=y+.5; l0=((b[1]-c[1])*(px-c[0])+(c[0]-b[0])*(py-c[1]))/den; l1=((c[1]-a[1])*(px-c[0])+(a[0]-c[0])*(py-c[1]))/den; l2=1-l0-l1; m=min(l0,l1,l2)
                if m>=-1e-9 or (m>bary[y,x,3] and m>-.6 and tri[y,x]<0):
                    if m<-1e-9:
                        l0=max(l0,0);l1=max(l1,0);l2=max(l2,0);s=l0+l1+l2;l0/=s;l1/=s;l2/=s
                    else: tri[y,x]=t
                    if tri[y,x]<0: tri[y,x]=-2-t
                    bary[y,x,0]=l0;bary[y,x,1]=l1;bary[y,x,2]=l2;bary[y,x,3]=min(m,0) if m<-1e-9 else 1
def texels(v,n,f,uv,W,H):
    """uv: v up (three.js), images are written top row first => row = (1-v)*H"""
    p=np.stack([uv[:,0]*W,(1-uv[:,1])*H],1); tri=-np.ones((H,W),np.int64); b=np.zeros((H,W,4)); b[...,3]=-9; _rast(p,f.astype(np.int64),W,H,tri,b)
    ys,xs=np.nonzero(tri!=-1); t=tri[ys,xs]; t=np.where(t<0,-2-t,t); w=b[ys,xs,:3]; P=np.einsum('ij,ijk->ik',w,v[f[t]]); N=normalize(np.einsum('ij,ijk->ik',w,n[f[t]]))
    return ys,xs,t,P,N
def tangents(v,f,uv,t,N):
    e1=v[f[:,1]]-v[f[:,0]];e2=v[f[:,2]]-v[f[:,0]];d1=uv[f[:,1]]-uv[f[:,0]];d2=uv[f[:,2]]-uv[f[:,0]]; det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]; det=np.where(abs(det)<1e-14,1e-14,det)
    fn=np.cross(e1,e2); L=np.maximum((fn**2).sum(1,keepdims=True),1e-24) # gradients of u and v on the face
    c2=np.cross(e2,fn)/L;c1=np.cross(fn,e1)/L; gu=c2*d1[:,:1]+c1*d2[:,:1]; gv=c2*d1[:,1:]+c1*d2[:,1:]
    T=gu[t];B=gv[t]; T=T-N*(T*N).sum(1,keepdims=True);B=B-N*(B*N).sum(1,keepdims=True); s=1/np.sqrt(np.maximum(np.maximum((T*T).sum(1),(B*B).sum(1)),1e-20))[:,None]; return T*s,B*s
def to_tangent(n,T,B,N):
    M=np.stack([T,B,N],2); M=M+np.eye(3)*1e-6; r=np.linalg.solve(M,n[...,None])[...,0]; r[:,2]=np.maximum(r[:,2],.12); return normalize(r)
def dilate(img,mask,it=10):
    img=img.astype(np.float32).copy(); m=mask.astype(np.float32); k=np.ones((3,3),np.float32)
    if img.ndim==2: img=img[...,None]
    for _ in range(it):
        s=np.stack([cv2.filter2D(img[...,c]*m,-1,k,borderType=cv2.BORDER_CONSTANT) for c in range(img.shape[2])],-1); w=cv2.filter2D(m,-1,k,borderType=cv2.BORDER_CONSTANT); new=(m==0)&(w>0); img[new]=s[new]/w[new][:,None]; m[new]=1
    mean=img[m>0].mean(0); img[m==0]=mean; return img
def tex(path,gray=False,lin=True):
    a=cv2.imread(path)[...,::-1].astype(np.float32)/255; a=a**2.2 if lin else a; return a.mean(-1,keepdims=True) if gray else a
def sample(img,u,v): # bilinear wrap; u,v in tiles
    H,W=img.shape[:2]; x=(u%1)*W-.5;y=(v%1)*H-.5; x0=np.floor(x).astype(int);y0=np.floor(y).astype(int);fx=(x-x0)[:,None];fy=(y-y0)[:,None]; g=lambda i,j:img[j%H,i%W]
    return (g(x0,y0)*(1-fx)+g(x0+1,y0)*fx)*(1-fy)+(g(x0,y0+1)*(1-fx)+g(x0+1,y0+1)*fx)*fy
def triplanar(imgC,imgN,P,N,size,sharp=6,off=0.):
    w=np.abs(N)**sharp; w/=w.sum(1,keepdims=True); C=0; O=np.zeros_like(P)
    for a,(i,j) in enumerate(((2,1),(2,0),(1,0))):
        u=P[:,i]/size+off+a*.37; vv=P[:,j]/size+off*1.7+a*.21; C=C+w[:,a:a+1]*sample(imgC,u,vv)
        if imgN is not None: q=sample(imgN,u,vv)*2-1; O[:,i]+=w[:,a]*q[:,0]; O[:,j]-=w[:,a]*q[:,1]
    return C,O
def save(path,img,srgb,q):
    a=np.clip(img,0,1); a=a**(1/2.2) if srgb else a; a=(a*255+.5).astype(np.uint8); a=a[...,0] if a.shape[-1]==1 else a[...,::-1]; cv2.imwrite(path,a,[cv2.IMWRITE_WEBP_QUALITY,q])
def enc(a,itemSize,norm=False,**k): return dict(type={np.dtype(np.int16):'i16',np.dtype(np.uint16):'u16',np.dtype(np.int8):'i8',np.dtype(np.uint8):'u8',np.dtype(np.uint32):'u32',np.dtype(np.float32):'f32'}[a.dtype],itemSize=itemSize,normalized=norm,b64=base64.b64encode(a.tobytes()).decode(),**k)
def pack(v,n,uv,f,extra={}):
    # reorder for the vertex cache by first use
    order=np.full(len(v),-1); c=0; ff=f.reshape(-1); u,first=np.unique(ff,return_index=True); order=u[np.argsort(first)]; inv=np.zeros(len(v),int); inv[order]=np.arange(len(order)); f=inv[f]; v,n,uv=v[order],n[order],uv[order]
    lo,hi=v.min(0),v.max(0); sc=(hi-lo)/65535; q=np.round((v-lo)/sc).astype(np.uint16); ni=np.zeros((len(n),4),np.int8); ni[:,:3]=np.round(n*127)
    A=dict(position=enc(q,3,scale=sc.tolist(),offset=lo.tolist()),normal=enc(ni,4,True),uv=enc(np.round(np.clip(uv,0,1)*65535).astype(np.uint16),2,True))
    for k,(a,s,nm) in extra.items(): A[k]=enc(a[order],s,nm)
    return dict(attributes=A,index=enc(f.reshape(-1).astype(np.uint16 if len(v)<65536 else np.uint32),1))
