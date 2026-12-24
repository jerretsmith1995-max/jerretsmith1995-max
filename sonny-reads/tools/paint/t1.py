import os
import sys
from pipe import *
import numpy as np,cv2
R=os.environ['PAINT_ART']+'/'
red=Image.open(S+'paint/red.png');W,H=red.size;ref=red.crop((0,int(H*.28),int(W*.62),int(H*.28)+int(W*.62)));ref.save(S+'paint/ref.png')
def prep(f,sz=512,pad=.06,bg=(74,66,128),like=None):
    i=Image.open(f).convert('RGBA');b=(Image.open(like).convert('RGBA') if like else i).getbbox();i=i.crop(b);k=sz*(1-2*pad)/max(i.size);i=i.resize((int(i.width*k),int(i.height*k)),3)
    o=Image.new('RGBA',(sz,sz),bg+(255,));o.alpha_composite(i,((sz-i.width)//2,(sz-i.height)//2));a=Image.new('L',(sz,sz));a.paste(i.split()[3],((sz-i.width)//2,(sz-i.height)//2));return o.convert('RGB'),a
def line(rgb,a):
    g=cv2.cvtColor(np.array(rgb),cv2.COLOR_RGB2GRAY);d=cv2.GaussianBlur(g,(0,0),1)
    e=cv2.Canny(d,40,110)|cv2.Canny(np.array(a),50,150);e=cv2.dilate(e,np.ones((2,2)));return Image.fromarray(e).convert('RGB')
if __name__=='__main__':
    t=time.time();p=make('lineart',.55);print('load',time.time()-t,flush=True)
    T=[(R+'a.webp','a cute green alligator shaped like the letter a, teeth'),(S+'paint/in/duck.png','a cute mallard duck'),(R+'pumpkin.webp','a round orange pumpkin'),(R+'grumble1.webp','a cute fluffy purple monster with yellow horns, open mouth smile, big friendly eyes')]
    for st in (.55,):
        for f,d in T:
            t=time.time();rgb,a=prep(f);l=line(rgb,a)
            o=p(prompt=f'{d}, hand painted anime storybook illustration, ink line art, soft rim light, twilight, detailed texture, simple background',negative_prompt='text, watermark, photo, blurry',image=rgb,control_image=l,strength=st,num_inference_steps=9,guidance_scale=1.6,controlnet_conditioning_scale=.8,ip_adapter_image=ref,generator=torch.Generator().manual_seed(3)).images[0]
            n=os.path.basename(f)[:-5].rstrip('.');o.save(S+f'paint/out/{n}_{st}.png');rgb.save(S+f'paint/out/{n}_in.png');print(n,st,round(time.time()-t),flush=True)
