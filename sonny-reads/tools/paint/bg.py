# big painted scenes: python bg.py  (portrait, nobody in them)
import os
import sys,json
from t1 import *
from PIL import ImageDraw,ImageFilter
B=os.environ['PAINT_ART']+'/../'
sc=Image.open(B+'book/dragon-scene.webp').convert('RGB');W,H=640,960;print(sc.size)
def crop(b):return sc.crop(b).resize((W,H),3)
def grad(top,bot):
    a=np.linspace(np.array(top),np.array(bot),H)[:,None,:].repeat(W,1);return Image.fromarray(np.clip(a+np.random.default_rng(1).normal(0,14,(H,W,1)),0,255).astype('uint8'))
full=sc.resize((W,int(W*sc.height/sc.width)),3).crop((0,0,W,H))
park=Image.open(B+'art/park.webp').convert('RGB');k=max(W/park.width,H/park.height);park=park.resize((int(park.width*k)+1,int(park.height*k)+1),3).crop((0,0,W,H))
# the bookshelf, blocked in by hand: wall, window with the valley, two planks
sh=grad((58,40,72),(74,46,44));d=ImageDraw.Draw(sh)
for y in range(0,H,46):d.line((0,y,W,y),fill=(48,32,52),width=3)
def plank(y,t=30):
    d.rectangle((0,y,W,y+t),fill=(168,106,62));d.rectangle((0,y,W,y+6),fill=(224,160,98));d.rectangle((0,y+t,W,y+t+26),fill=(44,26,36))
plank(676,36);plank(880,30)
d.rectangle((0,0,26,H),fill=(120,72,46));d.rectangle((W-26,0,W,H),fill=(120,72,46))
J=[('meadow',park,'moonlit meadow clearing at twilight, round green trees, wildflowers, fireflies, rolling hills, big soft moon, purple sky',.62,.45,[3,11,27]),
('sky',crop((0,0,1024,900)),'beautiful evening sky full of fluffy pink and golden clouds, high above the hills, stars, purple blue',.6,.2,[3,11,27]),
('valley',full,'twilight valley with river, mountains, flower meadow in front, fireflies, moon, purple and orange sky',.5,.35,[3,11]),
('forest',grad((26,24,70),(16,40,60)),'enchanted night forest clearing, giant trees with glowing mushrooms, fireflies, mysterious blue light, ferns',1.0,0,[3,11,27]),
('workshop',grad((90,60,70),(60,40,60)),'cozy wooden inventor workshop interior at night, shelves with gears, jars, warm lantern light, empty wooden table in front',1.0,0,[3,11,27]),
('nest',grad((70,50,110),(50,36,80)),'cozy magical cave with soft straw nest, glowing crystals, warm lantern light, purple rocks',1.0,0,[3,11,27]),
('kitchen',grad((110,70,60),(80,50,60)),'cozy cottage kitchen interior at night, window with moon, warm lamp, wooden table with checkered cloth in front, cookies jar',1.0,0,[3,11,27]),
('shelf',sh,'empty wooden bookshelf planks with nothing on them, dark purple wooden wall, warm lantern glow, wood grain, cozy bedroom at night',.62,.7,[3,11,27])]
only=sys.argv[1:]
p=make('lineart',.55)
N='people, person, child, boy, girl, animal, dragon, character, face, text, letters, watermark, photo, blurry, frame, border'
with torch.autocast('cpu',dtype=torch.bfloat16):
    for n,i,t,st,cs,seeds in J:
        if only and n not in only:continue
        i.save(S+f'paint/in/bg_{n}.png');g=cv2.cvtColor(np.array(i),cv2.COLOR_RGB2GRAY);l=Image.fromarray(cv2.dilate(cv2.Canny(cv2.GaussianBlur(g,(0,0),1.4),40,110),np.ones((2,2)))).convert('RGB') if cs else Image.new('RGB',(W,H))
        p.set_ip_adapter_scale(.35 if st==1 else .45)
        for sd in seeds:
            o=S+f'paint/out/bg_{n}_s{sd}.png'
            if os.path.exists(o):continue
            t0=time.time();im=p(prompt=t+', hand painted anime fantasy film background, richly painted, detailed, soft glowing light',negative_prompt=N,image=i,control_image=l,strength=st,num_inference_steps=8 if st==1 else 10,guidance_scale=1.7,controlnet_conditioning_scale=float(cs),ip_adapter_image=sc.crop((0,0,1024,1024)),generator=torch.Generator().manual_seed(sd)).images[0];im.save(o);print(n,sd,round(time.time()-t0),flush=True)
