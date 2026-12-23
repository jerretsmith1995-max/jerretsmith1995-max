import cv2,numpy as np,sys
from concurrent.futures import ProcessPoolExecutor
C='red blue yellow orange green purple white black'.split()
S=np.load('pop/al.npy');dens=np.load('pop/dens.npy');emp=cv2.imread('pop/empty0.png')
# rough boxes (on a 250-wide picture) round everything that is not the empty scene, beside the dragon
BX=[[(122,140,248,258)],[(75,100,240,258)],[(152,122,245,258)],[(75,105,248,262)],[(125,160,248,262)],[(60,0,190,125),(100,100,248,262)],[(80,95,95,112),(128,125,248,258)],[(75,40,200,130),(100,100,248,258)],
 [(163,155,250,258)],[(75,100,250,280)],[(162,175,240,258)],[(75,0,185,130),(75,100,250,258)],[(162,165,238,252)],[(0,20,250,272)],[(145,125,250,262)],[(75,100,250,262)]]
def one(i):
    im=S[i];h=.5;a=cv2.resize(im,(512,768),interpolation=cv2.INTER_AREA);e=cv2.resize(emp,(512,768),interpolation=cv2.INTER_AREA);d=cv2.resize(dens,(512,768),interpolation=cv2.INTER_NEAREST)
    la,le=[cv2.GaussianBlur(cv2.cvtColor(x,cv2.COLOR_BGR2LAB),(0,0),1.5).astype(np.float32) for x in (a,e)]
    df=np.sqrt(((la-le)**2).sum(-1))
    box=np.zeros((768,512),bool);box[int(98*2.048):int(262*2.048),0:int(193*2.048)]=1
    for x0,y0,x1,y1 in BX[i]:box[int(y0*2.048):int(y1*2.048),int(x0*2.048):int(x1*2.048)]=1
    m=np.full((768,512),cv2.GC_BGD,np.uint8);good=d>=8
    m[box]=cv2.GC_PR_FGD;m[box&good&(df<9)]=cv2.GC_PR_BGD;m[box&good&(cv2.blur(df,(9,9))<5)]=cv2.GC_BGD;m[box&good&(df>32)]=cv2.GC_FGD
    m[box&(d<=4)&(np.arange(512)[None]<360)]=cv2.GC_FGD if i%2==0 else cv2.GC_PR_FGD
    b=np.zeros((1,65));f=np.zeros((1,65));cv2.grabCut(a,m,None,b,f,4,cv2.GC_INIT_WITH_MASK)
    o=((m==1)|(m==3)).astype(np.uint8);o=cv2.morphologyEx(o,cv2.MORPH_OPEN,np.ones((3,3),np.uint8));cv2.imwrite(f'pop/m{i}.png',o*255);return i
if __name__=='__main__':
    cv2.setNumThreads(1)
    with ProcessPoolExecutor(4) as p:list(p.map(one,range(16)))
    W=[]
    for i in range(16):
        a=cv2.resize(S[i],(512,768));m=cv2.imread(f'pop/m{i}.png',0)[...,None]/255.;W.append(cv2.resize((a*m+np.array([200,60,255])*(1-m)).astype(np.uint8)[:600],(245,287)))
    cv2.imwrite('shots/POP2.png',np.vstack([np.hstack(W[0::2]),np.hstack(W[1::2])]))
