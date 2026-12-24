import os
import json,glob,os
S=os.environ['PAINT_WORK']+'/paint/';F=os.environ['FLUENT']+'/assets/'
D=json.load(open(S+'words.json'))['D'];R=os.environ['PAINT_ART']+'/'
def src(d):
    g=sorted(glob.glob(f'{F}{d}/3D/*.png')) or sorted(glob.glob(f'{F}{d}/Default/3D/*.png'));return g[0]
P={}
A='alligator cat dinosaur elephant frog gorilla hippo iguana kangaroo lion octopus penguin robot snake volcano whale fox zebra hat bag cup pig dog log pen jet sun bed bus van web mug pot taco pizza cake bee tree fish moon spoon car star mouse house bear chair duck goat boat shoe sock sandwich monkey tent turtle tiger door cow cookie horse rainbow rocket rabbit nest leaf lemon ghost goose'.split()
for w in A:P[w]=f'a cute {w}'
P.update({'bat':'a cute smiling purple bat with open wings','jellyfish':'a cute pink glowing jellyfish','monster':'a cute little purple monster','ninja':'a cute cartoon ninja in dark blue mask','quack':'a cute mallard duck quacking','T-rex':'a cute green tyrannosaurus rex dinosaur, friendly smile','up':'a white rocket ship flying up with flames','yo-yo':'a shiny red yo-yo toy with string','bug':'a cute green caterpillar bug','pan':'a frying pan with a fried egg','man':'a friendly cartoon man with short hair and moustache','map':'a folded treasure map with mountains','cap':'a blue baseball cap','pin':'a red push pin','leg':'a cartoon bent leg','box':'a brown cardboard box','hen':'a cute white hen with red comb','nut':'peanuts in shell','fan':'a folding paper fan','can':'a tin can of tomato soup','wet':'splashing blue water drops','lip':'red smiling lips','sad':'a round yellow face crying a big tear, sad','mad':'a round red angry face, frowning','dad':'a friendly cartoon father with brown beard, smiling','hot':'a bright hot flame','fire':'a bright campfire flame','dragon':'a cute green dragon','clock':'a red alarm clock with bells','pumpkin':'a jack o lantern pumpkin smiling','foot':'a cartoon foot with toes','nose':'a cartoon nose','run':'a cartoon person running fast','mug':'a warm mug of cocoa','ten':'gold number 10 blocks'})
HUM={'man','dad','ninja','run','leg','foot','nose','lip','sad','mad'}
T={'hug':'two cute teddy bears hugging each other, full body','nap':'a cute puppy sleeping curled up under a blue blanket','tap':'a shiny silver kitchen water tap faucet with a drip of water','net':'a butterfly net with a wooden handle, single object','zip':'a big shiny metal zipper half open on red cloth, close up','red':'a big splat of bright red paint, single object'}
J=[];neg2='text, letters, watermark, signature, photo, blurry, extra limbs, scary, deformed'
for k in (0,2):J.append(dict(name=f'grumble{k}',src=S+f'in/grumble{k}.png',prompt='cute fluffy purple monster with curved yellow horns, big round white eyes, white teeth, '+('small closed smile' if k==0 else 'huge wide open mouth, pink tongue'),size=640,seeds=[11],st=.6))
X=[('egg',R+'egg.webp','a big smooth cream dinosaur egg with colorful painted spots',.6,.8),('cookie',R+'cookie.webp','a round golden chocolate chip cookie, plain smooth middle, seen from above',.5,.9),('bush',R+'bush.webp','a round leafy green bush with pink flowers',.65,.7),('rock',R+'rock.webp','a big mossy grey boulder rock',.6,.8),('mushroom',R+'mushroom.webp','big red toadstool mushrooms with white spots',.6,.8),('stump',R+'stump.webp','an old tree stump with rings and moss',.6,.8),('pumpkin3',R+'pumpkin.webp','a big round orange pumpkin',.6,.8),
('ic-foot',R+'ic-foot.webp','a big green dinosaur foot with claws',.6,.8),('ic-hat',R+'ic-hat.webp','a purple magician top hat with pink ribbon',.6,.8),('ic-orb',R+'ic-orb.webp','a glowing purple crystal ball on a gold stand, swirling mist inside',.6,.8),('ic-pencil',R+'ic-pencil.webp','a yellow wooden pencil with pink eraser',.6,.8),
('rexfly',R+'hero-fly.webp','a cute baby green tyrannosaurus rex flying with a yellow superhero cape, big friendly eye',.62,.75),('rexyay',R+'hero-yay.webp','a cute baby green tyrannosaurus rex cheering, open mouth smile, yellow superhero cape, big friendly eye',.62,.75),
('owl',src('Owl'),'a cute fluffy lavender owl with big golden eyes and a tiny moon necklace',.72,.6),('torchlight',src('Flashlight'),'a red flashlight',.6,.8),('trophy',src('Trophy'),'a gold trophy cup',.6,.8),('goldstar',src('Glowing star'),'a glowing gold star',.6,.8),('teddy',src('Teddy bear'),'a cute brown teddy bear',.6,.8),('candle',src('Candle'),'a glowing candle',.6,.8)]
for sd in(3,11):
    for n,f,d,st,cs in X:J.append(dict(name=n,src=f,prompt=d,st=st,cs=cs,size=576,seeds=[sd]))
for sd in(3,11):
    for w,d in P.items():J.append(dict(name='w_'+w,src=src(D[w]),prompt=d+', single object centered',st=.35 if w=='ten' else .55 if w in('sad','mad','spoon','pin') else .62,cs=.95 if w=='ten' else .7,size=512,seeds=[sd],**({'neg':neg2} if w in HUM else {})))
    for w,d in T.items():J.append(dict(name='w_'+w,src=S+'blank.png',prompt=d+', centered',st=1.0,cs=0.0,ip=.25,size=512,seeds=[sd]))
json.dump(J,open(S+'jobs2.json','w'));print(len(J),[w for w in D if w not in P and w not in T])
from PIL import Image,ImageDraw
i=Image.new('RGBA',(512,512));ImageDraw.Draw(i).ellipse((60,60,452,452),fill=(150,140,190,255));i.save(S+'blank.png')
