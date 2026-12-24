import os
import json,re,subprocess,os
S=os.environ['PAINT_WORK']+'/';F=os.environ['FLUENT']
src=open(os.environ['PAINT_ART']+'/../app.html').read()
W={}
seg=src[src.index('const ABC={'):src.index('/* END-AUDIO-SOUNDS */')]
for w,e in re.findall(r"word:'([^']+)',e:'([^']+)'",seg):W[w]=e
for w,e in re.findall(r"[\{,](\w+):'([^'a-zA-Z]+)'",seg[seg.index('const PIX='):seg.index('const CHAINS')]):W[w]=e
for b in re.findall(r"const (?:STOMP|RHYME|GUESS|STARTS)=(.*?);\n",seg,re.S):
    for w,e in re.findall(r"'([a-z][a-z-]*)','([^'a-zA-Z\-]+)'",b):W[w]=e
names=subprocess.run(['git','ls-tree','--name-only','HEAD:assets'],cwd=F,capture_output=True,text=True).stdout.split('\n')[:-1]
gl={}
p=subprocess.run(['git','grep','-h','--heading','-e','"glyph"','HEAD','--','assets/*/metadata.json'],cwd=F,capture_output=True,text=True)
p=subprocess.run(['git','grep','-e','"glyph"','HEAD','--','assets/*/metadata.json'],cwd=F,capture_output=True,text=True).stdout
for l in p.split('\n'):
    m=re.match(r'HEAD:assets/(.+?)/metadata\.json:.*"glyph": "(.+?)"',l)
    if m:gl[m[2].replace('\ufe0f','')]=m[1]
miss=[]
os.makedirs(S+'paint/w',exist_ok=True)
for w,e in W.items():
    d=gl.get(e.replace('\ufe0f',''))
    if not d:miss.append((w,e));continue
    f=subprocess.run(['git','ls-tree','-r','--name-only','HEAD','assets/'+d],cwd=F,capture_output=True,text=True).stdout.split('\n')
    g=[x for x in f if '3D/' in x and (('Default' in x) or '/Default/' not in ''.join(f))]
    if not g:miss.append((w,e,d));continue
    open(S+f'paint/w/{w}.png','wb').write(subprocess.run(['git','show','HEAD:'+g[0]],cwd=F,capture_output=True).stdout)
json.dump(W,open(S+'paint/words.json','w'),ensure_ascii=False);print(len(W),'missing',miss);print(' '.join(W))
