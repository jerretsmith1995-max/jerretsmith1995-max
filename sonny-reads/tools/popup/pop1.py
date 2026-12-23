import cv2,numpy as np
B='../../book/';C='red blue yellow orange green purple white black'.split()
I=[cv2.imread(f'{B}dragon-{c}-{j}.webp') for c in C for j in (1,2)]
ref=I[0];g=lambda im:cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
# line up on the hills and horizon, right of the dragon and above the people
m=np.zeros(ref.shape[:2],np.uint8);m[20:470,20:1000]=255
A=[];
for n,im in enumerate(I):
    W=np.eye(2,3,dtype=np.float32)
    try:
        cc,W=cv2.findTransformECC(g(ref),g(im),W,cv2.MOTION_AFFINE,(3,60,1e-5),m,5)
    except Exception as e: cc=-1
    A.append(cv2.warpAffine(im,W,(1024,1536),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE));print(C[n//2],n%2+1,round(cc,3),W.round(3).tolist())
S=np.stack(A).astype(np.float32);np.save('pop/al.npy',S.astype(np.uint8))
L=np.stack([cv2.GaussianBlur(cv2.cvtColor(a,cv2.COLOR_BGR2LAB),(0,0),2).astype(np.float32) for a in A])
cnt=np.zeros((16,1536,1024),np.uint8)
for i in range(16):
    d=np.sqrt(((L-L[i])**2).sum(-1));cnt[i]=(d<11).sum(0)
best=cnt.argmax(0);dens=cnt.max(0)
sel=np.take_along_axis(L,best[None,...,None],0)[0];w=(np.sqrt(((L-sel)**2).sum(-1))<11)[...,None].astype(np.float32)
emp=(S*w).sum(0)/w.sum(0);cv2.imwrite('pop/empty0.png',emp.astype(np.uint8));cv2.imwrite('pop/dens.png',(dens*15).astype(np.uint8));np.save('pop/dens.npy',dens)
v=np.hstack([emp.astype(np.uint8),cv2.cvtColor((dens*15).astype(np.uint8),cv2.COLOR_GRAY2BGR)]);cv2.imwrite('shots/POP1.png',cv2.resize(v,None,fx=.55,fy=.55))
