import os
# cuts painted pictures out and gives them the paper edge of the pop-up book
import sys
import numpy as np,cv2,os,json
from PIL import Image
S=os.environ['PAINT_WORK']+'/paint/';A=os.environ['PAINT_ART']+'/'
CREAM=np.array([255,246,224.])
def soft(m,s):return cv2.GaussianBlur(m.astype(np.float32),(0,0),s)
def paper(rgb,m,edge,k=1.0):
    """rgb HxWx3, m 0..1 mask: the picture on a slightly bigger piece of cream paper"""
    m=soft((m>.5).astype(np.float32),1.2*k);m=np.clip((m-.5)*3+.5,0,1)
    r=int(round(edge*k));b=cv2.dilate((m>.5).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
    b=np.clip((soft(b,1.6*k)-.5)*3+.5,0,1)
    n,l,st,_=cv2.connectedComponentsWithStats((b<.5).astype(np.uint8),connectivity=4)      # fill pinholes, keep real holes
    for i in range(1,n):
        if st[i,4]<260*k*k:b[l==i]=1
    sh=soft(m,2.2*k);pap=CREAM*(1-.16*np.clip(sh*1.5,0,1))[...,None]
    out=pap*(1-m[...,None])+rgb*m[...,None];return np.dstack([out,b*255]).clip(0,255).astype(np.uint8)
def frame(src,like=None,sz=640,pad=.06):
    i=Image.open(src).convert('RGBA');b=(Image.open(like).convert('RGBA') if like else i).getbbox();j=i.crop(b);k=sz*(1-2*pad)/max(j.size)
    w,h=int(j.width*k),int(j.height*k);ox,oy=(sz-w)//2,(sz-h)//2;a=Image.new('L',(sz,sz));a.paste(j.resize((w,h),3).split()[3],(ox,oy))
    return np.array(a)/255.,b,k,(ox,oy)
def creature(name,out,src=None,like=None,grow=4,edge=7,size=640,sz=640,mask=None):
    """back into the same place as the picture it replaces, so the app's living eyes still fit"""
    src=src or S+f'in/{name.split("_")[0]}.png';im=np.array(Image.open(S+f'out/{name}.png').convert('RGB')).astype(np.float32)
    if os.path.exists(S+f'up/{name}.png'):im=np.array(Image.open(S+f'up/{name}.png').convert('RGB')).astype(np.float32);sz*=2;grow*=2;edge*=2
    a,b,k,(ox,oy)=frame(src,like,sz);m=cv2.dilate((a>.5).astype(np.uint8),np.ones((2*grow+1,)*2)) if grow>0 else (a>.5)
    o=paper(im,m.astype(np.float32) if mask is None else mask(im,m),edge)
    P=int(sz*.2);big=np.zeros((sz+2*P,sz+2*P,4),np.uint8);big[P:-P,P:-P]=o
    W=768;K=size/W;s=K/k;M=np.float32([[s,0,(b[0]-(ox+P)/k)*K],[0,s,(b[1]-(oy+P)/k)*K]])
    pm=big.astype(np.float32);pm[...,:3]*=pm[...,3:]/255;r=cv2.warpAffine(pm,M,(size,size),flags=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC);al=r[...,3:].clip(1e-3,255);r[...,:3]=r[...,:3]*255/al
    Image.fromarray(r.clip(0,255).astype(np.uint8)).save(out,quality=84,method=6,alpha_quality=90)
if __name__=='__main__':
    os.makedirs(S+'cut',exist_ok=True)
    from multiprocessing import Pool
    with Pool(4) as P:P.starmap(creature,[(n,S+f'cut/{n}.webp') for n in sys.argv[1:]])
