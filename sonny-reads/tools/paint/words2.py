import os
import json,re,subprocess,os,glob
S=os.environ['PAINT_WORK']+'/';F=os.environ['FLUENT']+'/'
src=open(os.environ['PAINT_ART']+'/../app.html').read()
W={};seg=src[src.index('const ABC={'):src.index('/* END-AUDIO-SOUNDS */')]
for w,e in re.findall(r"word:'([^']+)',e:'([^']+)'",seg):W[w]=e
for w,e in re.findall(r"[\{,](\w+):'([^'a-zA-Z]+)'",seg[seg.index('const PIX='):seg.index('const CHAINS')]):W.setdefault(w,e)
for b in re.findall(r"const (?:STOMP|RHYME|GUESS|STARTS)=(.*?);\n",seg,re.S):
    for w,e in re.findall(r"'([a-z][a-z-]*)','([^'a-zA-Z\-]+)'",b):W.setdefault(w,e)
gl={}
for f in glob.glob(F+'assets/*/metadata.json'):gl[json.load(open(f))['glyph'].replace('\ufe0f','')]=os.path.basename(os.path.dirname(f))
D={w:gl.get(e.replace('\ufe0f','')) for w,e in W.items()}
json.dump(dict(W=W,D=D),open(S+'paint/words.json','w'),ensure_ascii=False)
print(len(W),'missing',[(w,W[w]) for w in D if not D[w]]);print(' '.join(W))
open(S+'paint/sparse.txt','w').write('\n'.join(['/assets/*/metadata.json']+sorted({f'/assets/{d}/3D/*' for d in D.values() if d}|{f'/assets/{d}/Default/3D/*' for d in D.values() if d}|{f'/assets/{d}/3D/*' for d in('Owl','Red heart','Glowing star','Candle','Crescent moon','Sun with face','Footprints','Bone','Hibiscus','Sparkles','Trophy','Crystal ball','Flashlight','Books','Teddy bear','Person superhero','Sleeping face')}))+'\n')
