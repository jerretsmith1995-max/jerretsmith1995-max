import cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
from pop2 import BX
from pop3 import lab,scene
S=np.load('pop/al.npy')
def cut(a):
    i,e,n,vote,src=a;a=cv2.resize(S[i],(512,768),interpolation=cv2.INTER_AREA);n=cv2.resize(n.astype(np.uint8),(512,768),interpolation=cv2.INTER_NEAREST);es=cv2.resize(e,(512,768),interpolation=cv2.INTER_AREA)
    A,E=lab(a),lab(es);df=np.sqrt(((A-E)**2).sum(-1));sm=cv2.blur(df,(7,7));old=cv2.imread(f'pop/{src}{i}.png',0)>0
    box=np.zeros((768,512),bool);box[200:536,0:395]=1
    for x0,y0,x1,y1 in BX[i]:box[int(y0*2.048):int(y1*2.048),int(x0*2.048):int(x1*2.048)]=1
    # hillside colour, judged against the hills at the same height
    row=np.median(E[:, 395:],1)[:,None];hill=(np.abs(A-row)*np.array([.7,1.6,1.6])).sum(-1);tex=cv2.blur(np.abs(cv2.Laplacian(A[...,0],cv2.CV_32F)),(9,9))
    hl=cv2.blur(hill,(5,5))<26
    see=n>=1;m=np.full((768,512),cv2.GC_BGD,np.uint8)
    m[box&old]=cv2.GC_PR_FGD;m[box&~old]=cv2.GC_PR_BGD;m[box&hl&~vote]=cv2.GC_PR_BGD
    m[box&see&(sm<10)]=cv2.GC_BGD;m[box&see&(df>30)]=cv2.GC_FGD
    core=cv2.erode(vote.astype(np.uint8),np.ones((5,5),np.uint8))>0;near=cv2.dilate(vote.astype(np.uint8),np.ones((9,9),np.uint8))>0
    m[core]=cv2.GC_FGD
    if i%2==0:
        left=np.zeros_like(box);left[:,:300]=1;m[left&~near&hl]=cv2.GC_BGD
    b=np.zeros((1,65));f=np.zeros((1,65));cv2.grabCut(a,m,None,b,f,3,cv2.GC_INIT_WITH_MASK);o=((m==1)|(m==3)).astype(np.uint8)
    o=cv2.morphologyEx(o,cv2.MORPH_OPEN,np.ones((3,3),np.uint8));o[core]=1
    for inv,lim in((0,60),(1,200)):
        c,l,st,_=cv2.connectedComponentsWithStats(1-o if inv else o,connectivity=4)
        for j in range(1,c):
            if st[j][4]<lim and(not inv or sm[l==j].mean()>9 or hill[l==j].mean()>30):o[l==j]=inv
    cv2.imwrite(f'pop/o{i}.png',o*255);return i
def sheet(tag,name):
    W=[]
    for i in range(16):
        a=cv2.resize(S[i],(512,768));m=cv2.imread(f'pop/{tag}{i}.png',0)[...,None]/255.;W.append((a*m+np.array([200,60,255])*(1-m)).astype(np.uint8)[190:560])
    for h in(0,1):cv2.imwrite(f'shots/{name}{h}.png',cv2.resize(np.vstack([np.hstack(W[h*8:h*8+4]),np.hstack(W[h*8+4:h*8+8])]),None,fx=.95,fy=.95))
if __name__=='__main__':
    cv2.setNumThreads(1)
    v=sum((cv2.imread(f'pop/n{i}.png',0)>0).astype(int) for i in range(0,16,2))>=6;v[:,395:]=0;v2=sum((cv2.imread(f'pop/n{i}.png',0)>0).astype(int) for i in range(1,16,2))>=8;v2[:,340:]=0
    e2=cv2.imread('pop/empty2.png');_,n=scene('n',7)
    with ProcessPoolExecutor(4) as p:list(p.map(cut,[(i,e2,n,v2 if i%2 else v,'n') for i in range(16)]))
    sheet('o','CUT')
