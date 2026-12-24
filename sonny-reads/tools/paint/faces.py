# the four story friends' round pictures
import sys,os
from finish import *
def bg(n):return Image.open(A+f'bg-{n}.webp').convert('RGB').crop((200,500,800,1100)).resize((400,400)).convert('RGBA')
def cut(f,box,n,b):
    i=Image.open(f).convert('RGBA');W,H=i.size;i=i.crop([int(v*W) for v in box]).resize((400,400),3);o=bg(b);o.alpha_composite(i);o.convert('RGB').resize((300,300),3).save(A+n,quality=88)
h=Image.open(S+'up/f-hero_s3.png').convert('RGB');W=h.width;h.crop((int(.17*W),int(.12*W),int(.83*W),int(.78*W))).resize((300,300),3).save(A+'f-hero.webp',quality=88)
u=S+'up/owl_s3.png'
if not os.path.exists(u):up(Image.open(S+'out/owl_s3.png').convert('RGB')).save(u)
l=Image.open(u).convert('RGB');W=l.width;l.crop((int(.1*W),0,int(.86*W),int(.76*W))).resize((300,300),3).save(A+'f-luna.webp',quality=88)
cut(A+'grumble1.webp',(.14,.12,.86,.84),'f-monster.webp','nest')
d=Image.open(A+'dragon-orange-2.webp').size;print(d)
