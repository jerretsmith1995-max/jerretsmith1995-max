import cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
from pop3 import lab,scene
from pop4 import sheet
S=np.load('pop/al.npy')
def trim(a):
    i,e,n,vote=a;a=cv2.resize(S[i],(512,768),interpolation=cv2.INTER_AREA);es=cv2.resize(e,(512,768),interpolation=cv2.INTER_AREA);n=cv2.resize(n.astype(np.uint8),(512,768),interpolation=cv2.INTER_NEAREST)
    o=(cv2.imread(f'pop/o{i}.png',0)>0);A,E=lab(a),lab(es);raw=cv2.cvtColor(a,cv2.COLOR_BGR2LAB).astype(np.float32)
    row=np.median(E[:,395:],1)[:,None];hill=(np.abs(A-row)*np.array([.6,1.5,1.5])).sum(-1)
    df=np.sqrt(((A-E)**2).sum(-1))
    gx=np.sqrt(sum(cv2.Sobel(raw[...,c],cv2.CV_32F,1,0)**2+cv2.Sobel(raw[...,c],cv2.CV_32F,0,1)**2 for c in range(3)))/4
    y=np.arange(768)[:,None]
    core=cv2.erode(vote.astype(np.uint8),np.ones((3,3),np.uint8))>0
    ok=o&~core&(((hill<40)&(gx<17)&(y<505))|((df<14)&(n>=1)))
    if i==11:ok&=~((y<250))
    sea=~o
    k=np.ones((3,3),np.uint8)
    for _ in range(140):
        g=(cv2.dilate(sea.astype(np.uint8),k)>0)&(ok|sea)
        if (g==sea).all():break
        sea=g
    o=(~sea).astype(np.uint8);o=cv2.morphologyEx(o,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
    c,l,st,_=cv2.connectedComponentsWithStats(o,connectivity=4)
    for j in range(1,c):
        if st[j][4]<70 or (st[j][4]<900 and hill[l==j].mean()<34):o[l==j]=0
    c,l,st,_=cv2.connectedComponentsWithStats(1-o,connectivity=4)
    for j in range(1,c):
        if st[j][4]<120:o[l==j]=1
    cv2.imwrite(f'pop/p{i}.png',o*255);return i
if __name__=='__main__':
    cv2.setNumThreads(1)
    v=sum((cv2.imread(f'pop/o{i}.png',0)>0).astype(int) for i in range(0,16,2))>=7;v[:,395:]=0;v[510:]=0
    e,n=scene('o',5);e2=cv2.imread('pop/empty2.png');e2[n>0]=e[n>0]
    core1=np.zeros_like(v)
    with ProcessPoolExecutor(4) as p:list(p.map(trim,[(i,e2,n,core1) for i in range(16)]))
    sheet('p','CUT')
