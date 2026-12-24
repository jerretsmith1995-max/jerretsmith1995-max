# the opening T. rex as a moving painting. One frame is painted; its paint is carried along with his real movement
# (optical flow of the film) and touched up a little every third frame, so nothing jumps. python rexpaint.py keys|sheet
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cut import *
OLD=os.environ['PAINT_WORK']+'/art_orig/';K=S+'rexkeys/';os.makedirs(K,exist_ok=True);BG=(62,56,104)
sh=[Image.open(OLD+f'movie-{k}.webp').convert('RGBA') for k in range(3)]
def src(f):
    q=f%15;i=sh[f//15].crop((q%5*560,q//5*700,q%5*560+560,q//5*700+700)).resize((576,704),3);o=Image.new('RGB',i.size,BG);o.paste(i,(0,0),i);return np.array(o),np.array(i.split()[3])
SRC=[src(f) for f in range(45)];gray=[cv2.createCLAHE(3,(8,8)).apply(cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)) for a,_ in SRC]
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);dis.setFinestScale(1)
gy,gx=np.mgrid[0:704,0:576].astype(np.float32)
def step(a,b):return dis.calc(gray[b],gray[a],None)                     # where each point of b was in a
def track(a,b):
    """follow a to b one frame at a time"""
    d=1 if b>a else -1;mx,my=gx.copy(),gy.copy()
    for f in range(b,a,-d):
        fl=cv2.GaussianBlur(step(f-d,f),(0,0),1.5);ux,uy=cv2.remap(fl[...,0],mx,my,1,borderMode=cv2.BORDER_REPLICATE),cv2.remap(fl[...,1],mx,my,1,borderMode=cv2.BORDER_REPLICATE);mx+=ux;my+=uy
    return mx,my
def carry(img,a,b):
    mx,my=track(a,b);w=cv2.remap(img,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);s=cv2.remap(SRC[a][0],mx,my,1)
    e=cv2.GaussianBlur(np.abs(s.astype(np.float32)-SRC[b][0]).mean(2),(0,0),3);return w,np.clip((e-16)/18,0,1)[...,None]          # paint, and where the film disagrees
def clean(img,f):a=SRC[f][1][...,None]/255.;return (img*a+np.array(BG)*(1-a)).astype(np.uint8)
KEYS=list(range(0,45,3))+[44]
if __name__=='__main__' and sys.argv[1]=='keys':
    from t1 import *
    p=make('lineart',.55);p.set_ip_adapter_scale(.4)
    def paint(img,f,st):
        l=Image.fromarray(cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(SRC[f][0],cv2.COLOR_RGB2GRAY),(0,0),1.2),30,90)).convert('RGB')
        with torch.autocast('cpu',dtype=torch.bfloat16):
            return np.array(p(prompt='mighty friendly green T. rex dinosaur, side view, one eye, storybook character, detailed painted scales, warm rim light, hand painted anime storybook illustration, ink line art, plain dark purple background',negative_prompt='two eyes, photo, photorealistic, blurry, text, watermark, scary, blood, extra limbs, deformed',image=Image.fromarray(img),control_image=l,strength=st,num_inference_steps=9,guidance_scale=1.6,controlnet_conditioning_scale=.75,ip_adapter_image=ref,generator=torch.Generator().manual_seed(11)).images[0])
    st0=clean(np.array(Image.open(K+'../out/rex27_45.png').convert('RGB')).astype(np.float32),27);Image.fromarray(st0).save(K+'27.png')
    for order in ([k for k in KEYS if k<27][::-1],[k for k in KEYS if k>27]):
        prev,pf=st0,27
        for f in order:
            o=K+f'{f:02d}.png'
            if os.path.exists(o):prev=np.array(Image.open(o));pf=f;continue
            t=time.time();w,e=carry(prev,pf,f);film=SRC[f][0].astype(np.float32);inp=clean(w*(1-e*.8)+film*e*.8,f);r=paint(inp,f,.34)
            m,sd=[(x.reshape(-1,3).mean(0),x.reshape(-1,3).std(0)) for x in (st0.astype(np.float32),)][0];q=r.astype(np.float32);q=(q-q.reshape(-1,3).mean(0))/(q.reshape(-1,3).std(0)+1)*sd*1.0+m
            prev=clean((q*.5+r*.5).clip(0,255),f);pf=f;Image.fromarray(prev).save(o);print(f,round(time.time()-t,1),flush=True)
if __name__=='__main__' and sys.argv[1]=='sheet':
    cv2.setNumThreads(1);from multiprocessing import Pool
    key={k:np.array(Image.open(K+f'{k:02d}.png').convert('RGB')).astype(np.float32) for k in KEYS};lo=lambda x,m,s:cv2.GaussianBlur(x*m,(0,0),s)/(cv2.GaussianBlur(m.astype(np.float32),(0,0),s)[...,None]+1e-3)
    def fix(k):                                              # the broad colours always come from the first painted frame
        if k==27:return key[k]
        w,_=carry(key[27],27,k);m=(SRC[k][1]>200).astype(np.float32)[...,None];d=lo(w,m,22)-lo(key[k],m,22);return (key[k]+d*.88).clip(0,255)
    def frame(f):
        a=max(k for k in KEYS if k<=f);b=min(k for k in KEYS if k>=f)
        if f in DIRECT:r=DIRECT[f]
        elif a==b:r=FX[a]
        else:
            t=(f-a)/(b-a);A1,ea=carry(FX[a],a,f);B1,eb=carry(FX[b],b,f);wa=(1-t)*(1.02-ea);wb=t*(1.02-eb);r=(A1*wa+B1*wb)/(wa+wb)
        al=SRC[f][1].astype(np.float32);al=cv2.GaussianBlur(cv2.erode(al,np.ones((3,3))),(0,0),.6)
        o=np.dstack([r.clip(0,255),al]).astype(np.uint8);return np.array(Image.fromarray(o).resize((560,700),3))
    # the four paintings nearest the first one are the good ones; the rest of the film borrows their paint, so his skin never changes
    BASE=[18,21,24,27,33,36]
    with Pool(4) as P:FX=dict(zip(BASE,P.map(fix,BASE)))
    def near(img,a,b):
        fl=cv2.GaussianBlur(dis.calc(gray[b],gray[a],None),(0,0),2);mx,my=gx+fl[...,0],gy+fl[...,1];return cv2.remap(img,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    h=cv2.cvtColor(FX[18].clip(0,255).astype(np.uint8),cv2.COLOR_RGB2HSV);r=FX[18];m=((r[...,0]>r[...,1]*1.35)&(r[...,0]>70)).astype(np.uint8);m[:, :250]=0;m[:,390:]=0;m[:110]=0;m[185:]=0;m=cv2.dilate(m,np.ones((9,9)))
    FX[18]=cv2.inpaint(r.clip(0,255).astype(np.uint8),m,5,cv2.INPAINT_TELEA).astype(np.float32)
    FX[30]=near(FX[27],27,30);FX[33]=near(FX[27],27,33)
    global DIRECT;DIRECT={}
    for f in range(45):
        if f<18 or f>35:DIRECT[f]=near(FX[18],18,f)
    for k in KEYS:
        if k in DIRECT:FX[k]=DIRECT[k]
    with Pool(4) as P:F=P.map(frame,range(45))
    for k in range(3):
        o=np.zeros((2100,2800,4),np.uint8)
        for q in range(15):y,x=q//5*700,q%5*560;o[y:y+700,x:x+560]=F[k*15+q]
        Image.fromarray(o).save(A+f'movie-{k}.webp',quality=82,method=5,alpha_quality=88)
