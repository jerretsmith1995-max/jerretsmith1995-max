# Grumble's closed and wide mouths on one and the same body, so only the mouth moves when he talks
import sys,os
from cut import *
O=S+'out/';L=lambda n:np.array(Image.open(O+f'grumble{n}_s11.png').convert('RGB'));k=640/316
b=L(1);g0=L(0);g2=L(2)
def poly(pts,s):
    m=np.zeros((640,640),np.uint8);cv2.fillPoly(m,[np.int32(np.array(pts)*k)],255);return cv2.GaussianBlur(m,(0,0),s)[...,None]/255.
if __name__=='__main__':
    hole=[(88,162),(230,162),(228,196),(210,222),(158,232),(108,222),(90,196)]
    m=(poly(hole,0.8)[...,0]>.4).astype(np.uint8);f=cv2.inpaint(b,m,9,cv2.INPAINT_TELEA).astype(np.float32)
    tex=b[int(236*k):int(262*k),int(110*k):int(206*k)].astype(np.float32);tex-=cv2.GaussianBlur(tex,(0,0),8);h,w=tex.shape[:2]
    T=np.tile(np.concatenate([tex,tex[::-1]]),(8,5,1))[:640,:640];a=poly(hole,2);f=f+T*a*.9
    v=g0.max(2);y=((g0[...,0]>170)&(g0[...,2]<150)).astype(np.uint8);y=cv2.GaussianBlur(cv2.dilate(y,np.ones((3,3))).astype(np.float32),(0,0),1)[...,None];G0=g0*(1-y)+(v[...,None]*np.array([1.03,.99,.9]))*y
    m0=poly([(88,160),(228,160),(226,178),(212,190),(158,195),(108,190),(92,180)],2.2);c=G0*m0+f*(1-m0)
    Image.fromarray(c.clip(0,255).astype(np.uint8)).save(O+'grumble0_m.png')
    lum=g2.mean(2);d=cv2.GaussianBlur(((lum<105)&(g2.max(2).astype(int)-g2.min(2)<70)).astype(np.float32),(0,0),1.5)[...,None];G2=g2*(1-d)+lum[...,None]*np.array([1.25,.45,.6])*d
    p=cv2.GaussianBlur(((g2[...,0]>110)&(g2[...,1]<100)&(np.indices((640,640))[0]>int(212*k))&(np.abs(np.indices((640,640))[1]-158*k)<36*k)).astype(np.float32),(0,0),1.5)[...,None];G2=G2*(1-p)+lum[...,None]*np.array([2.1,.95,1.15])*p
    m2=poly([(86,160),(222,160),(222,200),(206,240),(158,262),(110,244),(90,205)],2.5);c=G2*m2+b*(1-m2)
    Image.fromarray(c.clip(0,255).astype(np.uint8)).save(O+'grumble2_m.png')
