import os
import sys
from up import *
O=S+'paint/out/';A=os.environ['PAINT_ART']+'/'
def sv(i,n,q=80):i.save(A+n+'.webp',quality=q,method=6);print(n,i.size,os.path.getsize(A+n+'.webp')//1024,'KB',flush=True)
for n,f in dict(meadow='meadow_s11',sky='sky_s11',valley='valley_s11',forest='forest_s3',workshop='workshop_s11',nest='nest_s3',kitchen='kitchen_s11').items():
    i=up(Image.open(O+f'bg_{f}.png'));sv(i.resize((1080,1620),3),'bg-'+n)
h=Image.open(O+'bg_shelf_s27.png').convert('RGB');sv(up(h.crop((30,0,612,674))).resize((1080,1250),3),'bg-home')
pl=up(h.crop((60,674,600,714)));sv(pl.resize((1080,80),3),'plank',86)
