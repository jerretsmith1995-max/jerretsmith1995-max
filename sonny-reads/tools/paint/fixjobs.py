import json,subprocess,os
from PIL import Image,ImageDraw
S=os.environ['PAINT_WORK']+'/paint/';F=os.environ['FLUENT']
def asset(p,n):
    o=S+f'in/x_{n}.png'
    if not os.path.exists(o):open(o,'wb').write(subprocess.check_output(['git','-C',F,'show','HEAD:assets/'+p]))
    return o
def pic(n,f):
    i=Image.new('RGBA',(1024,1024));f(ImageDraw.Draw(i));o=S+f'in/x_{n}.png';i.resize((512,512),3).save(o);return o
def tap(d):
    m=(176,190,210);h=(225,232,244);k=(110,122,150)
    d.rounded_rectangle((90,330,170,620),30,fill=k);d.rounded_rectangle((150,400,690,540),50,fill=m);d.rounded_rectangle((170,415,670,450),16,fill=h)
    d.pieslice((560,400,860,700),270,360,fill=m);d.rectangle((560,400,710,540),fill=m);d.rounded_rectangle((740,540,880,680),16,fill=m);d.rounded_rectangle((720,660,900,710),20,fill=k)
    d.rectangle((370,250,450,420),fill=k);d.rounded_rectangle((230,180,590,270),45,fill=(214,64,70));d.rounded_rectangle((260,192,560,216),12,fill=(245,130,130))
    d.polygon([(810,740),(755,850),(865,850)],fill=(90,190,240));d.ellipse((750,800,870,925),fill=(90,190,240))
def zipp(d):
    d.rounded_rectangle((180,60,844,970),60,fill=(200,52,62));d.polygon([(330,60),(694,60),(512,520)],fill=(60,48,100))
    import math
    for k in range(12):
        t=k/11;y=80+t*420
        for s in(-1,1):
            x=512+s*(182*(1-t)+16);d.rounded_rectangle((x-26,y-13,x+26,y+13),8,fill=(240,200,90))
    for k in range(10):
        y=640+k*32;d.rounded_rectangle((470,y-11,540 if k%2 else 530,y+11),8,fill=(240,200,90))
    d.rounded_rectangle((440,480,584,620),36,fill=(250,214,110));d.rounded_rectangle((474,590,550,820),36,fill=(235,185,70));d.rounded_rectangle((494,730,530,796),18,fill=(200,52,62))
def net(d):
    d.line((560,560,900,950),fill=(150,96,52),width=52)
    d.polygon([(120,330),(610,330),(500,640),(330,760),(200,640)],fill=(200,226,240))
    for k in range(-6,12):d.line((100+k*70,330,300+k*70,780),fill=(120,160,190),width=9);d.line((620-k*70,330,420-k*70,780),fill=(120,160,190),width=9)
    m=Image.new('L',(1024,1024));dm=ImageDraw.Draw(m);dm.polygon([(120,330),(610,330),(500,640),(330,760),(200,640)],fill=255);im=d._image;a=im.split()[3]
    p=im.load();q=m.load()
    for y in range(300,800):
        for x in range(0,1024):
            if not q[x,y] and not(x>540 and y>540):p[x,y]=(0,0,0,0)
    d.ellipse((90,210,640,450),outline=(240,170,60),width=40);d.line((570,440,700,720),fill=(150,96,52),width=52)
O='face, eyes, animal, creature, character, person, girl, text, letters, watermark, signature, photo, blurry, scary, deformed, frame, medallion, circle'
A='frame, medallion, circle, clothes, human, text, letters, watermark, signature, photo, blurry, extra limbs, scary, deformed'
N='/3D/'
J=[]
def job(n,src,prompt,st=.45,cs=.85,neg=O,seeds=(7,)):J.append(dict(name='w_'+n if n!='torchlight' else n,src=src,prompt=prompt+', single object centered',neg=neg,st=st,cs=cs,size=512,seeds=list(seeds),ip=.4))
job('alligator',asset('Crocodile/3D/crocodile_3d.png','croc'),'a friendly green alligator',.42,.9,A)
job('elephant',asset('Elephant/3D/elephant_3d.png','ele'),'a friendly grey elephant',.42,.9,A)
job('hippo',asset('Hippopotamus/3D/hippopotamus_3d.png','hip'),'a friendly grey hippo',.42,.9,A)
job('lion',asset('Lion/3D/lion_3d.png','lion'),'a friendly lion face with a big orange mane',.42,.9,A)
job('cat',asset('Cat/3D/cat_3d.png','cat'),'an orange tabby cat',.45,.9,A)
job('cow',asset('Cow/3D/cow_3d.png','cow'),'a black and white cow',.45,.9,A)
job('monkey',asset('Monkey/3D/monkey_3d.png','mon'),'a brown monkey with long tail',.45,.9,A)
job('crown',asset('Crown/3D/crown_3d.png','crown'),'a golden king crown with red gems')
job('daisy',asset('Blossom/3D/blossom_3d.png','bl'),'a big flower with yellow middle')
job('sunflower',asset('Sunflower/3D/sunflower_3d.png','sf'),'a yellow sunflower with green leaves')
job('tulip',asset('Tulip/3D/tulip_3d.png','tu'),'a red tulip flower with green leaves')
job('heart',asset('Red heart/3D/red_heart_3d.png','he'),'a glossy red heart')
job('log',asset('Wood/3D/wood_3d.png','wo'),'a cut wooden log with bark and tree rings',.42)
job('moon',asset('Crescent moon/3D/crescent_moon_3d.png','mo'),'a yellow crescent moon with craters',.42)
job('mug',asset('Hot beverage/3D/hot_beverage_3d.png','mu'),'a white mug of hot cocoa',.42)
job('nose',asset('Nose/Default/3D/nose_3d_default.png','no'),'a human nose',.36,.95,'eyes, mouth, animal, creature, text, watermark, frame')
job('nut',asset('Peanuts/3D/peanuts_3d.png','nu'),'two peanuts in shell',.42)
job('red',asset('Red square/3D/red_square_3d.png','re'),'a shiny red square toy block',.42)
job('taco',asset('Taco/3D/taco_3d.png','ta'),'a taco with lettuce and tomato',.42)
job('yo-yo',asset('Yo-yo/3D/yo-yo_3d.png','yo'),'a red yo-yo toy with string',.4)
job('shoe',asset('Running shoe/3D/running_shoe_3d.png','sh'),'a running shoe',.4)
job('torchlight',asset('Flashlight/3D/flashlight_3d.png','fl'),'a red flashlight',.42)
job('tap',pic('tap',tap),'a silver water tap faucet with red handle and one drop of water',.5,.9)
job('zip',pic('zip',zipp),'a big golden zipper half open on red cloth',.45,.9)
job('net',pic('net',net),'a butterfly catching net with a wooden handle',.45,.9)
N=json.load(open(S+'jobs3.json'))[0];N.update(src=S+'in/note.png',st=.45,cs=.85);J.append(N)
json.dump(J,open(S+'fix.json','w'));os.makedirs(S+'old',exist_ok=True)
for j in J:
    for f in (S+f"out/{j['name']}_s3.png",S+f"up/{j['name']}_s3.png"):
        if os.path.exists(f):os.rename(f,S+'old/'+f.split('/')[-2]+'_'+f.split('/')[-1])
