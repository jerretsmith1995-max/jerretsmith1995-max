"""Records every line the story friends say, in all three voices, with ElevenLabs.

Usage:  node tools/manifest.js > manifest.json
        python3 tools/record.py manifest.json voices.json cache_dir audio
voices.json maps hero/monster/dragon to ElevenLabs voice ids. The API key is
sent by the environment; set XI_API_KEY to send one yourself.

Lines already in audio/ are kept as they are and new ones are added to the end of
bits.mp3 without re-compressing it, so only new lines cost characters.
Output: audio/<friend>/<page>.mp3, audio/<friend>/bits.mp3 and audio/index.json
(word timings for each page, where each short clip sits inside bits.mp3, and
for "guess my word" clips the moment the first sound ends).
"""
import json,sys,os,re,base64,hashlib,time,subprocess,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from sounds import SOUND,cut
man,vids,cache,out=json.load(open(sys.argv[1])),json.load(open(sys.argv[2])),sys.argv[3],sys.argv[4]
SR=44100;MODEL='eleven_multilingual_v2'
os.makedirs(cache,exist_ok=True)
idx_path=os.path.join(out,'index.json')
old=json.load(open(idx_path)) if os.path.exists(idx_path) else {}
def tts(voice,text,tag=''):
    key=hashlib.sha1(f'{voice}|{MODEL}|True|{text}|{tag}'.encode()).hexdigest()
    f=os.path.join(cache,key+'.json')
    if os.path.exists(f):return json.load(open(f))
    url=f'https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_64'
    body=json.dumps({'text':text,'model_id':MODEL,'voice_settings':{'stability':.5,'similarity_boost':.8,'style':0,'use_speaker_boost':True}}).encode()
    hdr={'Content-Type':'application/json'}
    if os.environ.get('XI_API_KEY'):hdr['xi-api-key']=os.environ['XI_API_KEY']
    for n in range(6):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(url,data=body,headers=hdr),timeout=120));break
        except urllib.error.HTTPError as e:
            msg=e.read()[:300]
            if e.code in(429,500,502,503,504) and n<5:time.sleep(3*(n+1));continue
            raise RuntimeError(f'{e.code} {msg}')
        except Exception:
            if n<5:time.sleep(3*(n+1));continue
            raise
    json.dump(r,open(f,'w'));return r
def pcm(mp3):
    raw=subprocess.run(['ffmpeg','-v','quiet','-i','pipe:0','-ac','1','-ar',str(SR),'-f','s16le','-'],input=mp3,capture_output=True).stdout
    return np.frombuffer(raw,dtype=np.int16)
def trim(x):
    idx=np.where(np.abs(x.astype(np.int32))>500)[0]
    if not len(idx):return x,0
    pad=int(.06*SR);s=max(0,idx[0]-pad);return x[s:idx[-1]+pad],s
def word_times(text,al):
    ch,st,en=al['characters'],al['character_start_times_seconds'],al['character_end_times_seconds']
    res=[];pos=0;same=''.join(ch)==text
    for tok in text.split(' '):
        a,b=pos,pos+len(tok)-1;pos+=len(tok)+1
        if not re.sub(r"[^A-Za-z'-]",'',tok):res.append(None);continue
        if same:res.append([round(st[a],2),round(en[b],2)])
        else:
            T=en[-1];L=len(text);res.append([round(T*a/L,2),round(T*(b+1)/L,2)])
    return res,same
old_pcm={k:pcm(open(os.path.join(out,k,'bits.mp3'),'rb').read()) for k in vids if k in old and os.path.exists(os.path.join(out,k,'bits.mp3'))}
jobs=[]
for k,v in vids.items():
    os.makedirs(os.path.join(out,k),exist_ok=True)
    for p in man.get('pages',[]):jobs.append((k,v,'page',p['id'],p['text']))
    for w in man['words']:jobs.append((k,v,'bit','w:'+w,w[0].upper()+w[1:]+'.'))
    for s in man.get('says',[]):jobs.append((k,v,'bit','s:'+s,s))
    for n,l in man.get('lines',{}).get(k,{}).items():jobs.append((k,v,'bit','l:'+n,l))
    for key,l in man.get('extra',{}).items():jobs.append((k,v,'bit',key,l))
    for L in man.get('sounds',''):jobs.append((k,v,'bit','p:'+L,SOUND[L][0].capitalize()+'.'))
    for w in man.get('split',[]):jobs.append((k,v,'bit','g:'+w,w[0].upper()+w[1:]+'.'))
limit=lambda key,text:2.2 if key[0] in 'wg' else 1.6+len(text)*.16
new_count=[0]
def run(j):
    k,v,kind,key,text=j
    o=old.get(k,{})
    if kind=='page':
        if key in o.get('pages',{}) and os.path.exists(os.path.join(out,k,key+'.mp3')):return j,('reuse',o['pages'][key])
        new_count[0]+=1;return j,('new',tts(v,text))
    if not key.startswith('g:') and key in o.get('bits',{}) and k in old_pcm:
        a,b=o['bits'][key];return j,(old_pcm[k][int(a*SR):int(b*SR)],o.get('times',{}).get(key))
    new_count[0]+=1
    if key.startswith('p:'):
        r=tts(v,text);return j,(cut(key[2],pcm(base64.b64decode(r['audio_base64'])),r['alignment'])[0],None)
    r=tts(v,text);x,s0=trim(pcm(base64.b64decode(r['audio_base64'])))
    for attempt in range(1,4):
        if .15<len(x)/SR<limit(key,text):break
        r=tts(v,text,f'retry{attempt}');x,s0=trim(pcm(base64.b64decode(r['audio_base64'])))
    split=None
    if key.startswith('b:'):  # picture book lines: when each word is said, from the start of the clip
        split=[w and [round(max(0,w[0]-s0/SR),2),round(w[1]-s0/SR,2)] for w in word_times(text,r['alignment'])[0]]
    if key.startswith('g:'):
        al=r['alignment'];ch=[c.lower() for c in al['characters']]
        i=next((n for n,c in enumerate(ch) if c in 'aeiou'),None)
        if i:
            split=al['character_start_times_seconds'][i]-s0/SR
            # stops (b, d, t...) are short bursts; s, f, m can be held a little
            lo,hi=(.07,.15) if ch[0] in 'bcdghkpt' else (.12,.3)
            split=min(hi,max(lo,split))
    return j,(x,split)
if set(old_pcm)==set(vids) and not man.get('pages'):
    todo=[j for j in jobs if j[3] not in old[j[0]]['bits']]
    print(len(todo),'new clips,',sum(len(j[4]) for j in todo),'characters',flush=True)
    if '--dry' in sys.argv:sys.exit()
    with ThreadPoolExecutor(3) as ex:fresh=list(ex.map(run,todo))
    for k in vids:
        mine=[(j,r) for j,r in fresh if j[0]==k]
        if not mine:continue
        gap=np.zeros(int(.45*SR),dtype=np.int16);parts=[gap];at=len(gap);spans={}
        for (k_,v,kind,key,text),(x,split) in mine:
            spans[key]=(at,at+len(x),split);parts+=[x,gap];at+=len(x)+len(gap)
            if len(x)/SR>limit(key,text):print('long:',k,key,round(len(x)/SR,1))
        add=np.concatenate(parts);f=os.path.join(out,k,'bits.mp3');tmp=os.path.join(cache,k);n0=len(old_pcm[k])
        subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','pipe:0','-b:a','64k',tmp+'.add.mp3'],input=add.tobytes(),check=True)
        open(tmp+'.txt','w').write(f"file '{os.path.abspath(f)}'\nfile '{os.path.abspath(tmp)}.add.mp3'\n")
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',tmp+'.txt','-c','copy',tmp+'.new.mp3'],check=True)
        y=pcm(open(tmp+'.new.mp3','rb').read());m=n0-3000
        assert np.abs(y[:m].astype(int)-old_pcm[k][:m].astype(int)).max()<=2,'old clips moved'
        # line the new clips up by ear: where does the first one start in the joined file?
        first=lambda a:int(np.where(np.abs(a.astype(int))>500)[0][0]);shift=n0-2000+first(y[n0-2000:])-first(add)
        d=old[k]
        for key,(a,b,split) in spans.items():
            t0=(a+shift)/SR;d['bits'][key]=[round(t0,2),round((b+shift)/SR,2)]
            if key.startswith('b:'):d.setdefault('times',{})[key]=split
            elif split is not None:d['split'][key]=round(t0+split,3)
        os.replace(tmp+'.new.mp3',f)
    json.dump(old,open(idx_path,'w'),separators=(',',':'));print('added',len(fresh),'clips');sys.exit()
with ThreadPoolExecutor(3) as ex:results=list(ex.map(run,jobs))
bits={k:[] for k in vids};odd=[];index={}
for (k,v,kind,key,text),r in results:
    d=index.setdefault(k,{'pages':{},'bits':{},'split':{}})
    if kind=='page':
        if r[0]=='reuse':d['pages'][key]=r[1]
        else:
            open(os.path.join(out,k,key+'.mp3'),'wb').write(base64.b64decode(r[1]['audio_base64']))
            d['pages'][key],same=word_times(text,r[1]['alignment'])
            if not same:odd.append((k,key,'alignment text differs'))
    else:
        x,split=r;t0=sum(len(b) for b in bits[k])/SR
        d['bits'][key]=[round(t0,2),round(t0+len(x)/SR,2)]
        if key.startswith('b:'):d.setdefault('times',{})[key]=split
        elif split is not None:d['split'][key]=round(t0+split,3)
        elif key.startswith('g:'):odd.append((k,key,'no split'))
        if len(x)/SR>limit(key,text):odd.append((k,key,'long %.1fs'%(len(x)/SR)))
        bits[k]+=[x,np.zeros(int(.45*SR),dtype=np.int16)]
for k,parts in bits.items():
    subprocess.run(['ffmpeg','-v','quiet','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','pipe:0','-b:a','64k',os.path.join(out,k,'bits.mp3')],input=np.concatenate(parts).tobytes(),check=True)
json.dump(index,open(idx_path,'w'),separators=(',',':'))
print('done',len(results),'clips,',new_count[0],'newly recorded; check these:',odd)
