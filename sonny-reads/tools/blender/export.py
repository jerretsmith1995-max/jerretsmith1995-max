"""Shrinks the renders into the small WebP files the app loads. Usage: python tools/blender/export.py render_dir art"""
import sys,os,glob
from PIL import Image
src,out=sys.argv[1:3];os.makedirs(out,exist_ok=True)
size=lambda n:{'park':900,'strip':1000}.get(n,400 if n.startswith('grumble') else 320 if n in('bush','rock','mushroom','stump','pumpkin','egg') else 240 if n=='cookie' else 380)
for f in sorted(glob.glob(src+'/*.png')):
    n=os.path.basename(f)[:-4];im=Image.open(f);w=size(n)
    if n in('egg','cookie'):im=im.crop(im.getbbox())
    if n in('park','strip'):im=im.convert('RGB')
    im.resize((w,round(im.height*w/im.width)),Image.LANCZOS).save(f'{out}/{n}.webp',quality=82,method=6)
