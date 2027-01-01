"""Records a stage book (beats with several speakers). Every storyteller reads the narration; each character has one voice,
recorded once and shared. A direction that ends in # keeps its first take, whatever the listener heard. Usage:
  python3 tools/cast.py book/<book>/book.json book/<book>/acting.json voices.json cast.json cache_dir book/<book>/voice [--dry]
cast.json maps speaker letters to voice ids. Each beat becomes one clip per storyteller with word times and who speaks when."""
import sys,os,json,re
here=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,here)
book,act,vids,castf,cache,out=[a for a in sys.argv[1:] if not a.startswith('--')]
src=open(os.path.join(here,'record.py')).read();src=src[:src.index('old=json.load')]
keep=sys.argv;sys.argv=[keep[0],act,act,vids,cache,out]+[a for a in keep[1:] if a=='--dry'];R={'__name__':'record','__file__':__file__};exec(compile(src,'record.py','exec'),R);sys.argv=keep
P=json.load(open(book))['pages'];D=json.load(open(act));V=json.load(open(vids));CAST=json.load(open(castf));dry='--dry' in keep
bare=lambda t:re.sub(r'\s+',' ',re.sub(r'\[.*?\]','',t)).strip()
jobs=[]                                                                # (key, [(speaker, directed, shown)])
for p in P:
    for i,b in enumerate(p['beats']):
        k=f"{p['id']}-{i}";d=D['b:'+k];assert len(d)==len(b['v']),k
        for a,(w,s) in zip(d,b['v']):assert bare(a)==s,(k,bare(a),s)
        jobs.append(('b:'+k,[(w,a,s) for a,(w,s) in zip(d,b['v'])]))
        if b.get('do'):jobs.append(('d:'+k,[('n','[playful, inviting] '+b['do'],None)]))
        if b.get('gold') and 'g:'+k in D:jobs.append(('g:'+k,[(b.get('who','n'),D['g:'+k],None)]))
voice=lambda w,f:V[f] if w=='n' else CAST[w]
todo=list(dict.fromkeys((voice(w,f),a) for f in V for _,S in jobs for w,a,_ in S))
if dry:
    by={}
    for v,a in todo:R['tts'](v,a.rstrip('#'));by[v]=by.get(v,0)+len(a)
    print('lines',len(todo),'characters to send:',R['spent'][0],by);sys.exit()
with R['ThreadPoolExecutor'](3) as ex:list(ex.map(lambda t:R['tts'](t[0],t[1].rstrip('#')),todo))
np,SR,gap=R['np'],R['SR'],R['gap'];made={};idx={}
for v,a in todo:
    if a[-1]=='#':r=R['tts'](v,a[:-1]);x,s0=R['trim'](R['pcm'](R['base64'].b64decode(r['audio_base64'])))
    else:r,x,s0=R['best'](v,a,len(bare(a).split())==1)
    made[v,a]=(r,R['level'](x),s0)
for f in V:
    parts=[gap(.2)];at=len(parts[0]);d={'bits':{},'times':{},'who':{}}
    for key,S in jobs:
        a0=at;T=[];who=[]
        for j,(w,a,s) in enumerate(S):
            r,x,s0=made[voice(w,f),a]
            if j:g=gap(.28);parts.append(g);at+=len(g)
            o=(at-a0)/SR
            if s:T+=[t and [round(t[0]+o,2),round(t[1]+o,2)] for t in R['times'](s,r,s0,len(x)/SR)]
            if w!='n':who.append([w,round(o,2),round(o+len(x)/SR,2)])
            parts.append(x);at+=len(x)
        d['bits'][key]=[round(a0/SR,2),round(at/SR,2)]
        if T:d['times'][key]=T
        if who:d['who'][key]=who
        parts.append(gap(.35));at+=int(.35*SR)
    os.makedirs(os.path.join(out,f),exist_ok=True)
    R['subprocess'].run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','pipe:0','-b:a','64k',os.path.join(out,f,'bits.mp3')],input=np.concatenate(parts).tobytes(),check=True)
    idx[f]=d;print(f,len(d['bits']),'clips',round(at/SR),'s',flush=True)
json.dump(idx,open(os.path.join(out,'index.json'),'w'),separators=(',',':'));print('sent',R['spent'][0],'characters')
