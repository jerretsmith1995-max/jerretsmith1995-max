# words and things painted on a plain ground: find the thing, give it a paper edge, save it for the app
import sys,glob;
from cut import *
import onnxruntime as ort
from up import up
R=os.environ['PAINT_WORK']+'/';_s=None
def mask(im):
    global _s
    if _s is None:o=ort.SessionOptions();o.intra_op_num_threads=4;_s=ort.InferenceSession(R+'u2/isnet-general-use.onnx',o)
    x=np.array(im.resize((1024,1024),2)).astype(np.float32)/255-.5;y=_s.run(None,{_s.get_inputs()[0].name:x.transpose(2,0,1)[None]})[0][0,0];y=(y-y.min())/(y.max()-y.min()+1e-6)
    return cv2.resize(y,im.size)
def thing(name,out,size=384,edge=.017):
    f=S+f'out/{name}.png';i=Image.open(f).convert('RGB');m=mask(i);u=S+f'up/{name}.png'
    if not os.path.exists(u):up(i).save(u)
    i=np.array(Image.open(u)).astype(np.float32);m=cv2.resize(m,(i.shape[1],i.shape[0]));b=(m>.5).astype(np.uint8)
    n,l,st,_=cv2.connectedComponentsWithStats(b)
    for k in range(1,n):
        if st[k,4]<st[1:,4].max()*(.3 if 'goldstar' in name else .02):b[l==k]=0
    b=cv2.erode(b,np.ones((3,3)));ys,xs=np.where(b);w,h=np.ptp(xs)+1,np.ptp(ys)+1;q=max(w,h);e=int(q*edge)+1;pad=e+8;cx,cy=(xs.min()+xs.max())//2,(ys.min()+ys.max())//2;hf=q//2+pad
    i=np.pad(i,((hf,hf),(hf,hf),(0,0)),'edge');b=np.pad(b,hf);c=slice(cy,cy+2*hf),slice(cx,cx+2*hf)
    Image.fromarray(paper(i[c],b[c].astype(np.float32),e,q/900)).resize((size,size),3).save(out,quality=84,method=6,alpha_quality=88);return b.mean()
if __name__=='__main__':
    os.makedirs(S+'cut',exist_ok=True)
    for p in sys.argv[1:]:
        for f in sorted(glob.glob(S+f'out/{p}.png')):
            n=os.path.basename(f)[:-4];o=S+f'cut/{n}.webp'
            if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(f):print(n,round(float(thing(n,o)),3),flush=True)
