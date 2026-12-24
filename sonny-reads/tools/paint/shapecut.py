# words whose starting shape is known: cut along that shape instead of guessing
import sys,os
from finish import *
def frame_a(src,sz,pad=.06):
    i=Image.open(src).convert('RGBA');i=i.crop(i.getbbox());k=sz*(1-2*pad)/max(i.size);i=i.resize((int(i.width*k),int(i.height*k)),3);a=Image.new('L',(sz,sz));a.paste(i.split()[3],((sz-i.width)//2,(sz-i.height)//2));return np.array(a)/255.
NM={'w_T-rex':'w-trex','w_yo-yo':'w-yoyo'}
def shape(name,sd,src,size=300,edge=.017,grow=3):
    u=S+f'up/{name}_s{sd}.png'
    if not os.path.exists(u) or os.path.getmtime(u)<os.path.getmtime(S+f'out/{name}_s{sd}.png'):up(Image.open(S+f'out/{name}_s{sd}.png').convert('RGB')).save(u)
    i=np.array(Image.open(u).convert('RGB')).astype(np.float32);n=i.shape[0];b=(frame_a(src,n)>.5).astype(np.uint8);b=cv2.dilate(b,np.ones((2*grow+1,)*2))
    if name=='note':
        l=i.max(2,keepdims=True)/255;l=np.clip(l*1.5,0,1)**.6;i=np.array([255,206,92.])*(.45+.6*l)
    ys,xs=np.where(b);w,h=np.ptp(xs)+1,np.ptp(ys)+1;q=max(w,h);e=int(q*edge)+1;hf=q//2+e+8;cx,cy=(xs.min()+xs.max())//2,(ys.min()+ys.max())//2
    i=np.pad(i,((hf,hf),(hf,hf),(0,0)),'edge');b=np.pad(b,hf);c=slice(cy,cy+2*hf),slice(cx,cx+2*hf)
    o=A+NM.get(name,name.replace('_','-'))+'.webp';Image.fromarray(paper(i[c],b[c].astype(np.float32),e,q/900)).resize((size,size),3).save(o,quality=84,method=6,alpha_quality=88);print(name,sd,flush=True)
if __name__=='__main__':
    J={j['name']:j for f in ('jobs2','fix','fix2','fix3') for j in json.load(open(S+f+'.json'))}
    for n in sys.argv[1:]:
        j=J[n];sd=max(int(f.split('_s')[-1][:-4]) for f in glob.glob(S+f'out/{n}_s*.png')) if n!='note' else 5
        shape(n,sd,j['src'])
