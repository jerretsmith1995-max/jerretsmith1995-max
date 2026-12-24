import os
# sharpen the big paintings with Real-ESRGAN (anime, 6 blocks): python up.py in out width [quality]
import sys,torch,numpy as np,time,os
from torch import nn;import torch.nn.functional as F
from PIL import Image
S=os.environ['PAINT_WORK']+'/'
class RDB(nn.Module):
    def __init__(s,f=64,g=32):
        super().__init__()
        for i in range(5):setattr(s,f'conv{i+1}',nn.Conv2d(f+i*g,g if i<4 else f,3,1,1))
    def forward(s,x):
        o=[x]
        for i in range(4):o.append(F.leaky_relu(getattr(s,f'conv{i+1}')(torch.cat(o,1)),.2))
        return s.conv5(torch.cat(o,1))*.2+x
class RRDB(nn.Module):
    def __init__(s):super().__init__();s.rdb1,s.rdb2,s.rdb3=RDB(),RDB(),RDB()
    def forward(s,x):return s.rdb3(s.rdb2(s.rdb1(x)))*.2+x
class Net(nn.Module):
    def __init__(s,n=6):
        super().__init__();c=lambda a,b:nn.Conv2d(a,b,3,1,1)
        s.conv_first=c(3,64);s.body=nn.Sequential(*[RRDB() for _ in range(n)]);s.conv_body=c(64,64);s.conv_up1=c(64,64);s.conv_up2=c(64,64);s.conv_hr=c(64,64);s.conv_last=c(64,3)
    def forward(s,x):
        l=lambda t:F.leaky_relu(t,.2);f=s.conv_first(x);f=f+s.conv_body(s.body(f));f=l(s.conv_up1(F.interpolate(f,scale_factor=2)));f=l(s.conv_up2(F.interpolate(f,scale_factor=2)));return s.conv_last(l(s.conv_hr(f)))
_n=None
def net():
    global _n
    if _n is None:
        _n=Net();w=torch.load(S+'esr/anime6b.pth',map_location='cpu',weights_only=True);_n.load_state_dict(w.get('params_ema',w));_n.eval().to(memory_format=torch.channels_last)
    return _n
def up(im,mix=1.):
    a=np.array(im.convert('RGB')).astype(np.float32)/255;H,W=a.shape[:2];T=320;P=12;out=np.zeros((H*2,W*2,3),np.float32)
    with torch.no_grad(),torch.autocast('cpu',dtype=torch.bfloat16):
        for y in range(0,H,T):
            for x in range(0,W,T):
                y0,x0=max(0,y-P),max(0,x-P);t=a[y0:min(H,y+T+P),x0:min(W,x+T+P)]
                o=net()(torch.from_numpy(t).permute(2,0,1)[None].to(memory_format=torch.channels_last)).float();o=F.interpolate(o,scale_factor=.5,mode='area')[0].permute(1,2,0).numpy()
                h,w=min(T,H-y),min(T,W-x);out[y*2:(y+h)*2,x*2:(x+w)*2]=o[(y-y0)*2:(y-y0+h)*2,(x-x0)*2:(x-x0+w)*2]
    return Image.fromarray((out.clip(0,1)*255).astype(np.uint8))
if __name__=='__main__':
    t=time.time();i=up(Image.open(sys.argv[1]));w=int(sys.argv[3]);i=i.resize((w,round(i.height*w/i.width)),3);i.save(sys.argv[2],quality=int(sys.argv[4]) if len(sys.argv)>4 else 82,method=6);print(sys.argv[2],i.size,os.path.getsize(sys.argv[2])//1024,'KB',round(time.time()-t,1),'s')
