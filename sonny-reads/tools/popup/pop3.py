import cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
from pop2 import BX
S=np.load('pop/al.npy')
def lab(x):return cv2.GaussianBlur(cv2.cvtColor(x,cv2.COLOR_BGR2LAB),(0,0),1.5).astype(np.float32)
def scene(tag,grow):
    M=[cv2.dilate(cv2.resize(cv2.imread(f'pop/{tag}{i}.png',0),(1024,1536),interpolation=cv2.INTER_LINEAR),np.ones((grow,grow),np.uint8))>60 for i in range(16)]
    X=np.ma.array(S[:,:1130],mask=np.repeat(np.stack(M)[:,:1130,:,None],3,3));n=(~np.stack(M)).sum(0)
    med=np.ma.median(X,0).filled(0).astype(np.uint8);out=S[0].copy();out[:1130]=med;return out,n
def fill(e,hole):
    # hidden ground: rebuild at half size from the surrounding scene, then blend back in
    s=cv2.resize(e,(512,768),interpolation=cv2.INTER_AREA);h=cv2.dilate(cv2.resize(hole.astype(np.uint8),(512,768),interpolation=cv2.INTER_NEAREST),np.ones((7,7),np.uint8))
    top=600;L=cv2.cvtColor(s[:top],cv2.COLOR_BGR2LAB);d=np.zeros_like(L);cv2.xphoto.inpaint(L,((1-h[:top])*255).astype(np.uint8),d,cv2.xphoto.INPAINT_SHIFTMAP)
    r=cv2.resize(cv2.cvtColor(d,cv2.COLOR_LAB2BGR),(1024,1200),interpolation=cv2.INTER_CUBIC);w=cv2.GaussianBlur(cv2.resize(h[:top].astype(np.float32),(1024,1200)),(0,0),4)[...,None]
    o=e.copy();o[:1200]=(r*w+e[:1200]*(1-w)).astype(np.uint8);return o
def cut(a):
    i,emp,n=a;im=S[i];a=cv2.resize(im,(512,768),interpolation=cv2.INTER_AREA);e=cv2.resize(emp,(512,768),interpolation=cv2.INTER_AREA);n=cv2.resize(n.astype(np.uint8),(512,768),interpolation=cv2.INTER_NEAREST)
    df=np.sqrt(((lab(a)-lab(e))**2).sum(-1));old=cv2.imread(f'pop/m{i}.png',0)>0
    box=np.zeros((768,512),bool);box[200:536,0:395]=1
    for x0,y0,x1,y1 in BX[i]:box[int(y0*2.048):int(y1*2.048),int(x0*2.048):int(x1*2.048)]=1
    see=n>=2;sm=cv2.blur(df,(7,7));m=np.full((768,512),cv2.GC_BGD,np.uint8);k=box
    m[k&old]=cv2.GC_PR_FGD;m[k&~old]=cv2.GC_PR_BGD;m[k&see&(sm<9)]=cv2.GC_BGD;m[k&see&(df>26)]=cv2.GC_FGD;m[k&(n==0)]=cv2.GC_FGD
    b=np.zeros((1,65));f=np.zeros((1,65));cv2.grabCut(a,m,None,b,f,3,cv2.GC_INIT_WITH_MASK);o=((m==1)|(m==3)).astype(np.uint8)
    o=cv2.morphologyEx(o,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    c,l,st,_=cv2.connectedComponentsWithStats(o)
    for j in range(1,c):
        if st[j][4]<40:o[l==j]=0
    c,l,st,_=cv2.connectedComponentsWithStats(1-o,connectivity=4)                      # little holes are eyes and shine, not sky
    for j in range(1,c):
        if st[j][4]<260 and sm[l==j].mean()>7:o[l==j]=1
    cv2.imwrite(f'pop/n{i}.png',o*255);return i
if __name__=='__main__':
    cv2.setNumThreads(1);e,n=scene('m',9);cv2.imwrite('pop/empty1.png',e)
    with ProcessPoolExecutor(4) as p:list(p.map(cut,[(i,e,n) for i in range(16)]))
    e,n=scene('n',13);hole=(n<1);hole[1130:]=0;print('hidden',hole.mean());cv2.setNumThreads(4);e2=fill(e,hole);cv2.imwrite('pop/empty2.png',e2)
    W=[]
    for i in range(16):
        a=cv2.resize(S[i],(512,768));m=cv2.imread(f'pop/n{i}.png',0)[...,None]/255.;W.append(cv2.resize((a*m+np.array([200,60,255])*(1-m)).astype(np.uint8)[:600],(245,287)))
    cv2.imwrite('shots/POP2.png',np.vstack([np.hstack(W[0::2]),np.hstack(W[1::2])]));cv2.imwrite('shots/POP3.png',cv2.resize(np.hstack([e[:1200],e2[:1200]]),None,fx=.6,fy=.6))
