# the book's own dragons, cut out alone (nobody from the family) for Dragon Blast: a = cheeks full, b = letting go
import os
import sys
from cut import *
from concurrent.futures import ThreadPoolExecutor
B=os.environ['PAINT_ART']+'/../book/'
sc=np.array(Image.open(B+'dragon-scene.webp').convert('RGB').resize((1024,1536),3)).astype(np.float32)
# how far right the dragon goes (painting pixels), per height: head, belly, knees
LEFT=[[60,890],[0,800],[0,640],[130,520]]
Z={1:[[150,380],[300,385],[425,470],[478,560],[495,720],[490,765],[545,860],[602,900],[602,960],[596,1040],[420,1042],[345,1035],[330,1078],[240,1078],[200,1040],[90,1015],[58,960]]+LEFT,
'red':[[150,380],[300,385],[408,480],[410,535],[330,600],[350,660],[380,655],[412,690],[455,790],[540,830],[600,900],[598,1042],[350,1045],[340,1080],[240,1078],[90,1030],[58,960]]+LEFT,
'yellow':[[140,380],[300,380],[348,430],[378,490],[355,622],[378,585],[445,700],[432,790],[490,830],[545,900],[602,1000],[598,1042],[345,1042],[340,1080],[240,1078],[90,1030],[58,960]]+LEFT,
'orange':[[140,380],[240,390],[330,430],[375,490],[375,515],[332,560],[350,632],[405,586],[475,640],[484,780],[445,800],[462,860],[484,960],[515,1000],[512,1042],[345,1042],[340,1080],[240,1078],[90,1030],[58,960]]+LEFT,
'green':[[140,380],[300,420],[405,540],[400,570],[345,600],[355,672],[390,672],[412,658],[434,740],[452,790],[492,830],[512,920],[508,984],[430,985],[340,998],[320,1038],[230,1036],[70,1000],[52,960]]+LEFT,
'purple':[[110,420],[200,430],[300,470],[372,510],[372,540],[315,610],[345,690],[382,606],[405,700],[398,800],[424,830],[474,900],[466,1016],[288,1018],[284,1054],[190,1050],[60,1012],[40,960]]+LEFT,
'white':[[140,400],[300,430],[402,520],[402,560],[368,600],[380,665],[428,596],[504,700],[486,780],[504,900],[494,1026],[345,1030],[336,1068],[220,1068],[70,1012],[52,960]]+LEFT,
'black':[[120,400],[300,430],[428,530],[424,580],[370,590],[326,612],[348,690],[388,800],[402,850],[474,900],[466,980],[496,1042],[345,1042],[336,1078],[240,1078],[80,1022],[58,960]]+LEFT}
def zone(c,r):
    z=np.zeros((1536,1024),np.uint8);cv2.fillPoly(z,[np.array(Z[1 if r==1 else c])],1);return z
def pic(c,r):return np.array(Image.open(B+f'dragon-{c}-{r}.webp').convert('RGB').resize((1024,1536),3))
def cut1(a):
    c,r=a;im=pic(c,r);d=cv2.GaussianBlur(np.abs(im.astype(np.float32)-sc).max(2),(0,0),3)
    z=zone(c,r);g=np.full(z.shape,cv2.GC_BGD,np.uint8);g[z>0]=cv2.GC_PR_BGD;g[(z>0)&(d>38)]=cv2.GC_PR_FGD
    core=cv2.erode(((z>0)&(d>45)).astype(np.uint8),np.ones((9,9)));g[(core>0)&(d>95)]=cv2.GC_FGD
    x0=slice(330,1150),slice(0,720);b=np.zeros((1,65));f=np.zeros((1,65));sub=g[x0].copy();cv2.grabCut(im[x0][...,::-1].copy(),sub,None,b,f,3,cv2.GC_INIT_WITH_MASK)
    m=np.zeros(z.shape,np.uint8);m[x0]=((sub==1)|(sub==3)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((7,7)));n,l,st,_=cv2.connectedComponentsWithStats(m);m=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((11,11)))
    n,l,st,_=cv2.connectedComponentsWithStats(1-m,connectivity=4)
    for i in range(1,n):
        if st[i,4]<1500:m[l==i]=1
    m=(cv2.GaussianBlur(m.astype(np.float32),(0,0),2.2)>.5)
    return m
def see(c,r):
    d=cv2.GaussianBlur(np.abs(pic(c,r).astype(np.float32)-sc).max(2),(0,0),2);return cv2.morphologyEx((d<26).astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9)))
def done(c,r,im,m):
    if r==1 and c in('yellow','orange'):                  # someone stands by his knee there; the red one's knee, dyed
        k=cv2.cvtColor(pic('red',1),cv2.COLOR_RGB2LAB).astype(np.float32);t=cv2.cvtColor(im,cv2.COLOR_RGB2LAB).astype(np.float32);T=slice(870,960),slice(210,345);sk=np.zeros(k.shape[:2],bool)
        skin=(k[...,1]>158)[...,None].astype(np.float32);skin=cv2.GaussianBlur(skin,(0,0),1.5)[...,None]
        A,B2=k[T].reshape(-1,3),t[T].reshape(-1,3);k2=(k-A.mean(0))*(B2.std(0)/A.std(0)).clip(.6,1.5)+B2.mean(0);k=k2*skin+k*(1-skin)
        k=cv2.cvtColor(k.clip(0,255).astype(np.uint8),cv2.COLOR_LAB2RGB).astype(np.float32);g=np.zeros(k.shape[:2],np.float32);cv2.fillPoly(g,[np.array([[540,780],[536,850],[526,900],[500,960],[470,1005],[440,1060],[640,1060],[640,780]])],1.);g=cv2.GaussianBlur(g,(0,0),3)[...,None];im=(im*(1-g)+k*g).astype(np.uint8)
    if r==2:m=m&(1-see('purple' if c=='blue' else c,2))
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)))
    if c=='blue' and r==2:                               # in his own picture Sonny sits in front of him, so he borrows the purple dragon's pose in blue
        h=cv2.cvtColor(im,cv2.COLOR_RGB2HSV).astype(np.int32);pu=(h[...,0]>118)&(h[...,0]<162);h[...,0]=np.where(pu,108-(h[...,0]-138)//5,h[...,0]);h[...,2]=np.where(pu,np.minimum(255,h[...,2]*1.12+6),h[...,2]);im=cv2.cvtColor(h.clip(0,255).astype(np.uint8),cv2.COLOR_HSV2RGB)
    q=np.pad(im,((0,0),(40,40),(0,0)),'edge')[380:1130,:700].astype(np.float32);k=np.pad(m,((0,0),(40,40)))[380:1130,:700].astype(np.float32)
    o=Image.fromarray(paper(q,k,8)).resize((504,540),3);o.save(S+f'cut/dragon-{c}-{r}.webp',quality=84,method=6);return o
if __name__=='__main__':
    C='red blue yellow orange green purple white black'.split();T=[(c,r) for r in(1,2) for c in C]
    with ThreadPoolExecutor(4) as ex:M=dict(zip(T,ex.map(lambda t:cut1(('purple',2) if t==('blue',2) else t),T)))
    v=(sum(M[c,1].astype(int) for c in C)>=4)&(sum(see(c,1).astype(int) for c in C)<4)
    O=[done(c,r,pic('purple' if (c,r)==('blue',2) else c,r),v if r==1 else M[c,r]) for c,r in T]
    W=Image.new('RGB',(8*245,540),(60,70,110))
    for i,o in enumerate(O):p=o.resize((245,262));W.paste(p,(i%8*245,i//8*270),p)
    W.save(S+'../shots/D4.png')
