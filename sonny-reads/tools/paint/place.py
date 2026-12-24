# puts every finished picture into the app: python place.py  (skips those already in place and newer)
import sys,os
from finish import *
OLD=os.environ['PAINT_WORK']+'/art_orig/';NM={'w_T-rex':'w-trex','w_yo-yo':'w-yoyo'};SKIP={'w_dragon','w_duck','w_rocket','w_star','w_fire','w_cookie','w_foot','w_hat'}
PROPS={'egg':'egg_s3','cookie':'cookie_s3','bush':'bush_s3','rock':'rock_s3','mushroom':'mushroom_s3','stump':'stump_s3','pumpkin':'pumpkin3_s3'}
THING={'ic-foot':'ic-foot_s3','ic-hat':'ic-hat_s3','ic-orb':'ic-orb_s3','ic-pencil':'ic-pencil_s3','rexfly':'rexfly_s3','rexyay':'rexyay_s3','torchlight':'torchlight_s7','goldstar':'goldstar_s3','note':'note_s5'}
new=lambda f,o:os.path.exists(f) and (not os.path.exists(o) or os.path.getmtime(f)>os.path.getmtime(o) or not os.path.exists(S+'placed/'+os.path.basename(o)))
def done(o):os.makedirs(S+'placed',exist_ok=True);open(S+'placed/'+os.path.basename(o),'w').close()
n=0
for f in sorted(glob.glob(S+'out/w_*_s[378].png')):
    k=os.path.basename(f)[:-7]
    if k in SKIP:continue
    o=A+NM.get(k,k.replace('_','-'))+'.webp'
    if new(f,o):thing(os.path.basename(f)[:-4],o,300);done(o);n+=1
for a,b in THING.items():
    o=A+a+'.webp';f=S+f'out/{b}.png'
    if new(f,o):thing(b,o,560 if a[:3]=='rex' else 360,edge=.012 if a[:3]=='rex' else .017);done(o);n+=1
def prop(a,b,k=2):
    """same canvas, same footing as the picture it replaces"""
    old=Image.open(OLD+a+'.webp').convert('RGBA');x0,y0,x1,y1=old.getbbox();c=S+f'cut/{b}.webp'
    if not os.path.exists(c):thing(b,c,640)
    i=Image.open(c).convert('RGBA');i=i.crop(i.getbbox());w,h=(x1-x0)*k,(y1-y0)*k;q=min(w/i.width,h/i.height) if a in('egg','cookie') else max(min(w/i.width,h/i.height),min(w/i.width,h*1.12/i.height))
    i=i.resize((round(i.width*q),round(i.height*q)),3);o=Image.new('RGBA',(old.width*k,old.height*k));o.paste(i,(round((x0+x1)/2*k-i.width/2),max(0,round(y1*k-i.height))))
    o.save(A+a+'.webp',quality=86,method=6,alpha_quality=90)
for a,b in PROPS.items():
    f=S+f'out/{b}.png'
    if os.path.exists(f) and not os.path.exists(S+'placed/'+a+'.webp'):prop(a,b);done(A+a+'.webp');n+=1
print('placed',n)
