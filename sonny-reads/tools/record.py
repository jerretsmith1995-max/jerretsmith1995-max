"""Records everything the story friends say, with acting, using ElevenLabs v4.

Usage:  node tools/manifest.js > manifest.json
        python3 tools/record.py manifest.json tools/acting.json voices.json cache_dir audio [--only hero] [--dry]
voices.json maps hero/monster/dragon/luna to ElevenLabs voice ids. The key is sent by the environment
(or set XI_API_KEY). Every take is kept in cache_dir, so only new or changed lines cost characters.

acting.json holds the directions in [square brackets]; a line without one gets the friend's own tag.
"b... b... bat!" is put together from clean single letter sounds (sounds.py), so the phonics is always right.
Each take is listened to with Whisper; a take with wrong words is recorded again.
Output, for each friend: bits.mp3 (words, letter sounds), abc.mp3, say.mp3, book.mp3 and audio/index.json
with where each clip sits: [start, end, file]."""
import json,sys,os,re,base64,hashlib,time,subprocess,urllib.request,urllib.error,difflib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from sounds import SOUND,cut
A=[a for a in sys.argv[1:] if not a.startswith('--')]
man,act,vids,cache,out=json.load(open(A[0])),json.load(open(A[1])),json.load(open(A[2])),A[3],A[4]
only=sys.argv[sys.argv.index('--only')+1].split(',') if '--only' in sys.argv else list(vids)
if '--only' in sys.argv:out=[a for a in A if a!=sys.argv[sys.argv.index('--only')+1]][4]
SR=44100;FILES=['bits','abc','say','book'];SPEED=.86
os.makedirs(cache,exist_ok=True);spent=[0]
def tts(voice,text,take=0,model='eleven_v4',speed=SPEED):
    f=os.path.join(cache,hashlib.sha1(f'{voice}|{model}|{speed}|{text}|{take}'.encode()).hexdigest()+'.json')
    if os.path.exists(f):return json.load(open(f))
    spent[0]+=len(text)
    if '--dry' in sys.argv:return None
    if spent[0]>int(os.environ.get('MAX_CHARS','12000')):raise SystemExit('stopping: over the character limit for one run')
    body={'text':text,'model_id':model,'voice_settings':{'stability':.5,'similarity_boost':.8,'speed':speed,'use_speaker_boost':True}}
    if take:body['seed']=take*101
    hdr={'Content-Type':'application/json'}
    if os.environ.get('XI_API_KEY'):hdr['xi-api-key']=os.environ['XI_API_KEY']
    for n in range(7):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128',data=json.dumps(body).encode(),headers=hdr),timeout=120));break
        except urllib.error.HTTPError as e:
            m=e.read()[:300]
            if e.code in(429,500,502,503,504) and n<6:time.sleep(3*(n+1));continue
            raise RuntimeError(f'{e.code} {m}')
        except OSError:
            if n==6:raise
            time.sleep(3*(n+1))
    json.dump(r,open(f+'.t','w'));os.replace(f+'.t',f);return r
def pcm(b,sr=SR):return np.frombuffer(subprocess.run(['ffmpeg','-v','quiet','-i','pipe:0','-ac','1','-ar',str(sr),'-f','s16le','-'],input=b,capture_output=True).stdout,dtype=np.int16)
def trim(x):
    i=np.where(np.abs(x.astype(int))>420)[0]
    if not len(i):return x,0
    s=max(0,i[0]-int(.05*SR));return x[s:i[-1]+int(.12*SR)],s
def level(x,top=30000):
    """an even loudness; whispers stay a little softer"""
    y=x.astype(float);w=int(.05*SR);e=np.array([(y[i:i+w]**2).mean() for i in range(0,max(1,len(y)-w),w)])**.5
    e=e[e>300];r=np.percentile(e,75) if len(e) else 3000
    g=min(10**(9/20),max(.4,(4200/r)**.75));y*=g;p=np.abs(y).max()
    if p>top:y=np.tanh(y/top*1.1)*top/np.tanh(1.1) if p<top*1.8 else y*top/p
    f=int(.008*SR);y[:f]*=np.linspace(0,1,f);y[-f*3:]*=np.linspace(1,0,f*3);return y.astype(np.int16)
def times(shown,r,s0,dur):
    """when each shown word is said. The acting notes in [brackets] are skipped."""
    al=r['alignment'];W=[];cur='';a=0;inb=False
    for c,s,e in zip(al['characters'],al['character_start_times_seconds'],al['character_end_times_seconds']):
        if c=='[':inb=True
        if not inb:
            if c.isspace():
                if cur:W.append((cur,a,b))
                cur=''
            else:
                if not cur:a=s
                cur+=c;b=e
        if c==']':inb=False
    if cur:W.append((cur,a,b))
    n=lambda t:re.sub(r"[^a-z']",'',t.lower());K=[w for w in W if n(w[0])];res=[];k=0
    for t in shown.split(' '):
        if not n(t):res.append(None);continue
        if k<len(K) and n(K[k][0])==n(t):res.append([round(max(0,K[k][1]-s0/SR),2),round(min(dur,K[k][2]-s0/SR),2)]);k+=1
        else:raise RuntimeError(f'words differ: {t!r} {K[k:k+1]} in {shown!r}')
    return res
WM=None
def heard(x):
    global WM
    if WM is None:
        from faster_whisper import WhisperModel
        WM=WhisperModel('base.en',device='cpu',compute_type='int8',cpu_threads=4)
    y=np.concatenate([np.zeros(6400),np.interp(np.arange(0,len(x),SR/16000),np.arange(len(x)),x/32768),np.zeros(8000)]).astype(np.float32)
    return ' '.join(s.text for s in WM.transcribe(y,beam_size=1,language='en',condition_on_previous_text=False)[0]).strip()
SAME={'i':'eye','10':'ten','aye':'eye','tacko':'taco','dada':'dada','data':'dada','1':'one','2':'two','3':'three','4':'four','5':'five'}
norm=lambda t:[SAME.get(w,w) for w in re.sub(r'[^a-z0-9 ]','',re.sub(r'\[.*?\]','',t).lower().replace('-',' ')).split()]
def close(want,got):
    a,b=norm(want),norm(got)
    return difflib.SequenceMatcher(None,''.join(a),''.join(b)).ratio()
def best(voice,text,word=False):
    """up to three takes; the first that says the right words wins"""
    got=[]
    for take in range(3):
        r=tts(voice,text,take);x,s0=trim(pcm(base64.b64decode(r['audio_base64'])));d=len(x)/SR;L=len(' '.join(norm(text)))
        ok=(.25<d<1.9 if word else .35+L*.025<d<2.6+L*.19);h=heard(x);c=close(text,h)
        got.append((c+(.0 if ok else -.6),-take,r,x,s0,h,d))
        if ok and c>=(.6 if word else .82):break
    g=max(got,key=lambda t:t[:2])
    if g[0]<(.5 if word else .75):print('check:',text,'| heard:',g[5],'|',round(g[6],1),'s',flush=True)
    return g[2],g[3],g[4]
gap=lambda s:np.zeros(int(s*SR),dtype=np.int16)
old=json.load(open(os.path.join(out,'index.json'))) if os.path.exists(os.path.join(out,'index.json')) else {}
for k in only:
    v,tag,C=vids[k],act['tags'][k],{}
    direct=lambda key,text:(lambda a:a.get(k) if isinstance(a,dict) else a)(act['lines'].get(key)) or f'{tag} {text}'
    plain={}                                                           # key: (text to send, text shown)
    for w in man['words']:plain['w:'+w]=(w[0].upper()+w[1:]+'.',None)
    for n,l in man.get('lines',{}).get(k,{}).items():plain['l:'+n]=(direct(n,l),None)
    for key,l in man['extra'].items():
        if key[:4] not in('abc:','feed','park'):plain[key]=(direct(key,l),l if key[:2]=='b:' else None)
    L26=man.get('sounds','')
    for L in L26:
        w=man['abc'][L];plain['~is:'+L]=('[delighted] X is at the end of fox.' if L=='x' else f'[delighted] {L.upper()} is for {w}!',None)
    if L26:
        plain['~feed']=('[hungry, playful] Feed me the letter for...',None);plain['~feedx']=('[hungry, playful] Feed me the letter at the end of...',None);plain['~park']=('[curious] Where is...',None)
    if '--dry' in sys.argv:
        for t,_ in plain.values():tts(v,t)
        for L in L26:tts(v,SOUND[L][0].capitalize()+'.',0,'eleven_multilingual_v2',1)
        for w in man.get('split',[]):tts(v,w.capitalize()+'.',0,'eleven_multilingual_v2',1)
        continue
    with ThreadPoolExecutor(3) as ex:list(ex.map(lambda t:tts(v,t[0]),plain.values()))
    if '--fetch' in sys.argv:
        for L in L26:tts(v,SOUND[L][0].capitalize()+'.',0,'eleven_multilingual_v2',1)
        for w in man.get('split',[]):tts(v,w.capitalize()+'.',0,'eleven_multilingual_v2',1)
        print(k,'fetched',spent[0]);continue
    split={};tm={}
    for key,(t,shown) in plain.items():
        r,x,s0=best(v,t,key[:2]=='w:');C[key]=level(x)
        if shown:tm[key]=times(shown,r,s0,len(x)/SR)
    for L in L26:
        r=tts(v,SOUND[L][0].capitalize()+'.',0,'eleven_multilingual_v2',1);C['p:'+L]=cut(L,pcm(base64.b64decode(r['audio_base64'])),r['alignment'])[0]
    for w in man.get('split',[]):
        r=tts(v,w.capitalize()+'.',0,'eleven_multilingual_v2',1);x,s0=trim(pcm(base64.b64decode(r['audio_base64'])));al=r['alignment'];ch=[c.lower() for c in al['characters']]
        i=next(n for n,c in enumerate(ch) if c in 'aeiou');lo,hi=(.07,.15) if ch[0] in 'bcdghkpt' else (.12,.3)
        C['g:'+w]=level(x);split['g:'+w]=min(hi,max(lo,al['character_start_times_seconds'][i]-s0/SR))
    for L in L26:
        w='w:'+man['abc'][L].lower();s=C['p:'+L]
        again=[C[w],gap(.28),s] if L=='x' else [s,gap(.3),s,gap(.3),C[w]]
        C['abc:'+L]=np.concatenate([C.pop('~is:'+L),gap(.3)]+again)
        C['feed:'+L]=np.concatenate([C['~feedx' if L=='x' else '~feed'],gap(.15)]+again)
        C['park:'+L]=np.concatenate([C['~park'],gap(.12)]+again)
    for q in('~feed','~feedx','~park'):C.pop(q,None)
    parts=[[gap(.2)] for _ in FILES];at=[len(p[0]) for p in parts];d={'bits':{},'split':{},'times':tm}
    for key,x in C.items():
        n=1 if key[:4] in('abc:','feed','park') else 3 if key[:2]=='b:' else 0 if key[0] in 'wpg' and key[1]==':' else 2
        if len(man['words'])<100:n=0                                    # the family book keeps to one file
        a=at[n]/SR;d['bits'][key]=[round(a,2),round(a+len(x)/SR,2)]+([n] if n else [])
        if key in split:d['split'][key]=round(a+split[key],3)
        parts[n]+=[x,gap(.35)];at[n]+=len(x)+int(.35*SR)
    os.makedirs(os.path.join(out,k),exist_ok=True)
    for n,p in enumerate(parts):
        if len(p)>1:subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','pipe:0','-b:a','64k',os.path.join(out,k,FILES[n]+'.mp3')],input=np.concatenate(p).tobytes(),check=True)
    json.dump(d,open(os.path.join(cache,f'{k}-{len(man["words"])}.json'),'w'))
    print(k,len(C),'clips,',[round(a/SR) for a in at],'seconds',flush=True)
if '--fetch' in sys.argv:sys.exit()
if '--dry' in sys.argv:print('characters to send:',spent[0]);sys.exit()
idx={}
for k in vids:
    f=os.path.join(cache,f'{k}-{len(man["words"])}.json')
    if os.path.exists(f):idx[k]=json.load(open(f))
json.dump(idx,open(os.path.join(out,'index.json'),'w'),separators=(',',':'));print('sent',spent[0],'characters')
