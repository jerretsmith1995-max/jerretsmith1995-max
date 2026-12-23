import cv2,numpy as np
from pop3 import scene
from scipy.ndimage import distance_transform_edt as edt
C='red blue yellow orange green purple white black'.split();S=np.load('pop/al.npy');OUT='../../book/'
o=cv2.imread('pop/o11.png',0);p=cv2.imread('pop/p11.png',0);p[250:380,310:450]=o[250:380,310:450];cv2.imwrite('pop/p11.png',p)
DEF=[(0,490),(560,490),(640,502),(760,512),(860,545),(940,606),(1130,606)]
SEAM={4:[(0,490),(600,505),(700,520),(860,530),(940,522),(985,530),(995,606),(1130,606)],6:[(0,505),(600,505),(700,530),(860,538),(1130,540)],
1:[(0,516),(640,516),(760,510),(860,560),(940,606),(1130,606)],3:[(0,540),(1130,540)],5:[(0,480),(600,480),(700,500),(800,520),(860,540),(940,548),(985,560),(995,606),(1130,606)],
7:[(0,480),(760,480),(800,490),(850,445),(930,440),(960,470),(990,510),(1130,520)],9:[(0,480),(760,500),(860,450),(940,440),(1010,425),(1030,380),(1050,290),(1064,60),(1130,0)],
11:[(0,440),(600,440),(700,420),(790,422),(850,460),(940,470),(1130,470)],13:[(0,480),(600,480),(700,520),(900,535),(1040,535),(1078,330),(1085,0),(1130,0)],15:[(0,500),(1130,500)]}
FRONT={3:[(335,770),(440,780),(470,860),(540,840),(545,880),(470,920),(450,960),(445,1040),(430,1065),(340,1065),(330,1010),(250,1010),(250,930),(330,890)]}
BR={1:[(325,600),(345,585),(410,590),(408,520),(400,430),(560,430),(560,585),(520,600),(520,665),(330,665)],
3:[(335,575),(400,520),(560,520),(590,600),(640,690),(690,780),(720,840),(830,850),(830,900),(640,905),(600,860),(560,760),(440,650),(340,625)],
5:[(380,470),(372,540),(385,600),(460,610),(520,560),(540,455),(640,420),(800,250),(800,0),(250,0),(250,300),(330,440)],
7:[(350,590),(345,610),(430,610),(440,540),(430,480),(520,400),(690,420),(800,430),(830,380),(800,100),(250,100),(300,400),(385,440),(385,520),(360,560)],
9:[(335,590),(345,575),(420,570),(520,560),(620,640),(620,760),(540,790),(500,780),(430,640),(340,640)],
11:[(310,640),(330,600),(372,545),(370,490),(360,400),(300,150),(300,50),(760,50),(760,400),(600,520),(520,530),(480,600),(420,690),(340,680)],
13:[(370,590),(372,560),(390,500),(440,420),(420,60),(900,60),(900,400),(800,420),(640,450),(540,590),(420,620)],
15:[(325,590),(350,575),(395,570),(425,640),(445,720),(470,800),(500,880),(560,890),(1024,890),(1024,1130),(430,1130),(440,1000),(430,860),(400,700),(330,625)]}
poly=lambda q:cv2.fillPoly(np.zeros((1152,1024),np.uint8),[np.array(q,np.int32)],1)>0
def sdf(m):return np.clip(128+(edt(m)-edt(~m))*4,0,255) if m.any() else np.zeros(m.shape)      # 4 levels a pixel
D=lambda m,n:cv2.dilate(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n)))>0
def edge(x,m):                                                  # no paper edge where two layers of one painting touch
    s=sdf(x);s[m&~x]=np.minimum(s[m&~x],20);near=D(m&~x,13)&~m&~D(x,3)&(edt(~x)>edt(~(m&~x)));s[near]=np.minimum(s[near],20);return s
if __name__=='__main__':
    V=[]
    for i in range(16):
        m=cv2.GaussianBlur(cv2.resize(cv2.imread(f'pop/p{i}.png',0),(1024,1536),interpolation=cv2.INTER_CUBIC),(0,0),1.6)[:1152]>128
        if i not in(3,9,11,13):                                                # specks: a firefly is not a cut-out
            c,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8))
            for j in range(1,c):
                if st[j][4]<1500 and i not in(5,7):m[l==j]=0
        if i in(3,9,11,13):
            near=D(poly(BR[i]),121);c,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8))
            for j in range(1,c):
                if st[j][4]<1500 and not near[l==j].any():m[l==j]=0
        ys,xs=zip(*SEAM.get(i,DEF));left=np.arange(1024)[None]<np.interp(np.arange(1152),ys,xs)[:,None]
        b=poly(BR[i])&m if i in BR else np.zeros_like(m);f=poly(FRONT[i]) if i in FRONT else np.zeros_like(m)
        if i in(5,7,11,13):b|=m&(np.arange(1152)[:,None]<402)                    # loose bits up in the sky belong to the burp
        if i==11:m[605:690,480:562]&=False;b&=m
        P=m&~b&(~left|f);R=m&~b&left&~f;R2=R|(D(R,29)&m&(P|b));B2=b|(D(b,15)&m&P) if i in BR else b
        pan=np.hstack([cv2.resize(edge(x,m).astype(np.float32),(512,576),interpolation=cv2.INTER_AREA) for x in(R2,P,B2)]).astype(np.uint8)
        n=f'dragon-{C[i//2]}-{i%2+1}';cv2.imwrite(f'pop/{n}m.png',pan)
        cv2.imwrite(OUT+n+'m.webp',pan,[cv2.IMWRITE_WEBP_QUALITY,82]);cv2.imwrite(OUT+n+'.webp',S[i],[cv2.IMWRITE_WEBP_QUALITY,86]) if 0 else None
        c=S[i][:1152].astype(np.float32);k=c*.25+30
        for l,t in((R,(60,60,255)),(P,(80,220,60)),(b,(255,170,40))):k[l]=c[l]*.65+np.array(t)*.35
        V.append(cv2.resize(k.astype(np.uint8),(245,276)))
    cv2.imwrite('shots/LAY.png',np.vstack([np.hstack(V[0::2]),np.hstack(V[1::2])]))
    e,n=scene('p',7);old=cv2.imread('pop/empty2.png');hole=n<1;hole[1130:]=0;E=old.copy();E[~hole]=e[~hole]
    fx=np.zeros((1536,1024),np.uint8);[cv2.ellipse(fx,q,(a,b),0,0,360,255,-1) for q,a,b in(((833,700),52,26),((498,780),14,14),((472,816),12,12),((506,733),12,12),((447,816),14,14),((836,830),30,34),((567,882),38,60),((863,945),52,42),((569,945),52,42),((364,596),22,26),((418,640),16,60))]
    E=cv2.inpaint(E,fx,5,cv2.INPAINT_TELEA)
    G=E[905:1130,868:1012];T=np.hstack([G,G[:,::-1]]*5)[:,:1024];h=cv2.GaussianBlur(D(hole[905:1130],9).astype(np.float32),(0,0),5)[...,None]
    top=np.clip((np.arange(225)-12)/22,0,1)[:,None,None];h=h*top;E[905:1130]=(T*h+E[905:1130]*(1-h)).astype(np.uint8)
    cv2.imwrite(OUT+'dragon-scene.webp',E,[cv2.IMWRITE_WEBP_QUALITY,84]);cv2.imwrite('shots/SC.png',cv2.resize(E[:1200],None,fx=.55,fy=.55))
