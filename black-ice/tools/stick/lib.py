import ctypes as C,numpy as np,subprocess,os
H=os.path.dirname(os.path.abspath(__file__)); B=os.environ.get('SCR','/tmp')
dp=np.ctypeslib.ndpointer(np.float64,flags='C'); fp=np.ctypeslib.ndpointer(np.float32,flags='C'); ip=np.ctypeslib.ndpointer(np.int32,flags='C'); up=np.ctypeslib.ndpointer(np.uint8,flags='C')
class Sdf:
    def __init__(s,name):
        so=f'{B}/{name}.so'; subprocess.check_call(['g++','-O3','-march=native','-ffast-math','-fopenmp','-shared','-fPIC',f'{H}/{name}.cpp','-o',so+'.tmp']); n=f'{B}/{name}_{os.getpid()}.so'; os.replace(so+'.tmp',n); s.l=C.CDLL(n); os.unlink(n)
        s.l.eval.argtypes=[dp,C.c_int,C.c_int,fp,ip,fp]; s.l.grid.argtypes=[C.c_double]*4+[C.c_int]*4+[fp]; s.l.bake.argtypes=[dp,dp,C.c_int,C.c_double,fp,fp,ip,fp,fp,fp]; s.l.render.argtypes=[dp,dp,dp,C.c_double,C.c_int,C.c_int,dp,C.c_int,up]
    def eval(s,P,det=0):
        P=np.ascontiguousarray(P,np.float64); n=len(P); d=np.empty(n,np.float32); m=np.empty(n,np.int32); a=np.empty(n,np.float32); s.l.eval(P,n,det,d,m,a); return d,m,a
    def grid(s,lo,hi,h,det=0):
        n=[int(np.ceil((b-a)/h))+1 for a,b in zip(lo,hi)]; d=np.empty(n,np.float32); s.l.grid(*lo,h,*n,det,d); return d
    def bake(s,P,N,r):
        P=np.ascontiguousarray(P,np.float64); N=np.ascontiguousarray(N,np.float64); n=len(P); o=[np.empty((n,3),np.float32),np.empty(n,np.float32),np.empty(n,np.int32),np.empty(n,np.float32),np.empty(n,np.float32),np.empty((n,3),np.float32)]; s.l.bake(P,N,n,r,*o); return o
    def render(s,cam,tgt,up_,fov,W,H,pal,det=1):
        o=np.empty((H,W,3),np.uint8); f=lambda v:np.array(v,np.float64); s.l.render(f(cam),f(tgt),f(up_),fov,W,H,np.ascontiguousarray(pal,np.float64),det,o); return o
