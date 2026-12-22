"""Cuts single letter sounds out of real recorded words, so a t is a clean t and never "tuh".
Used by record.py. Each letter has a word and a way of cutting it:
 u  whispered start (p t c k h s f): stops the moment the voice starts
 v  voiced pop (b d g j): the pop and a sliver of the vowel
 c  can be held (m n l r v z w y): the letter itself, held a little longer
 V  short vowel, held a little longer     q  start, up to the voice of the vowel     x  the end of the word"""
import subprocess
import numpy as np
SR=44100
SOUND={'a':('at','V'),'b':('bat','v'),'c':('cat','u'),'d':('dad','v'),'e':('egg','V'),'f':('fan','u'),'g':('got','v'),'h':('hat','u'),'i':('it','V'),
 'j':('jam','v'),'k':('kit','u'),'l':('lap','c'),'m':('mat','c'),'n':('nap','c'),'o':('on','V'),'p':('pat','u'),'q':('quack','q'),'r':('rat','c'),
 's':('sat','u'),'t':('tap','u'),'u':('up','V'),'v':('van','c'),'w':('wet','c'),'x':('fox','x'),'y':('yes','c'),'z':('zip','c')}
def voiced(x,hop=.005,win=.03):
    """how strongly each moment hums (0 to 1), and how loud it is"""
    n,h=int(win*SR),int(hop*SR);v=[];e=[]
    for s in range(0,max(1,len(x)-n),h):
        f=x[s:s+n].astype(float);f-=f.mean();p=(f*f).sum()+1;e.append((p/n)**.5)
        lo,hi=int(SR/420),int(SR/65);ac=np.array([(f[:-k]*f[k:]).sum() for k in range(lo,hi,6)]);v.append(max(0,ac.max()/p))
    return np.array(v),np.array(e),hop
def slow(x,k):
    if k>=1:return x
    if k<.5:x=slow(x,.5);k=max(.6,k*2)
    raw=subprocess.run(['ffmpeg','-v','quiet','-f','s16le','-ar',str(SR),'-ac','1','-i','pipe:0','-af',f'atempo={k:.3f}','-f','s16le','-'],input=x.tobytes(),capture_output=True).stdout
    return np.frombuffer(raw,dtype=np.int16)
def cut(L,x,al):
    """x is the whole recording (not trimmed), al the ElevenLabs letter timings"""
    word,how=SOUND[L];st=al['character_start_times_seconds'];en=al['character_end_times_seconds']
    loud=np.where(np.abs(x.astype(int))>450)[0];t0=max(st[0],loud[0]/SR-.01) if len(loud) else st[0]
    v,e,h=voiced(x);peak=e.max()
    def hum(frm):
        i=int(frm/h)
        while i<len(v)-3 and not (v[i:i+3].min()>.72 and e[i]>.18*peak):i+=1
        return i*h+.012
    if how=='u':a,b=t0,max(t0+.045,min(hum(t0),st[1]+.005))
    elif how=='v':a,b=t0,max(t0+.06,st[1]+.045)
    elif how=='c':a,b=t0,max(t0+.07,st[1]+.01)
    elif how=='V':a,b=t0,max(t0+.09,st[1]-.01)
    elif how=='q':a,b=t0,st[2]+.02
    else:a,b=st[2]+.03,min(len(x)/SR,en[2]+.05)
    y=x[int(a*SR):int(b*SR)];want={'c':.42,'V':.32}.get(how) or (.34 if L in 'sf' else 0)
    if want and len(y)/SR<want:y=slow(y,len(y)/SR/want)
    y=y.astype(float);fi=int(.006*SR);fo=min(len(y)//3,int((.05 if how in 'cVv' or L in 'sf' else .02)*SR))
    y[:fi]*=np.linspace(0,1,fi);y[-fo:]*=np.linspace(1,0,fo)
    g=min(9,(24000 if how in 'cVvq' else 13000)/max(1,np.abs(y).max()))
    return np.concatenate([np.zeros(int(.03*SR)),y*g,np.zeros(int(.04*SR))]).astype(np.int16),(a,b)
