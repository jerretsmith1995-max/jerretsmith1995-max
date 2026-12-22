"""Works out the real pen path of every letter, for tracing (parts/strokes.js).

Usage: python tools/strokes.py glyph_dir out.js [sheet.png]
glyph_dir holds l_a.png .. u_Z.png: each letter drawn 500 x 500 in the app's font (Andika Bold).
Each stroke below is written in school order. A point after ~ is reached along the middle of the
letter; other points by a straight line. Numbers are on a 376 grid over the middle of the picture.
"""
import sys,json,math,heapq,numpy as np
from PIL import Image,ImageDraw
from skimage.morphology import skeletonize
S={
'a':['248,118 ~205,110 ~116,210 ~146,264 ~249,192 250,122 250,192 260,262 266,274'],
'b':['125,42 125,303 125,200 ~218,165 ~258,235 ~190,319 ~133,308'],
'c':['255,110 ~243,114 ~208,110 ~137,190 ~205,266 ~247,259 256,254'],
'd':['251,176 ~177,164 ~115,245 ~165,318 ~250,279 252,42 252,279 260,314'],
'e':['129,183 242,183 ~195,109 ~128,190 ~198,266 ~254,257 262,249'],
'f':['258,60 ~249,62 ~225,60 ~183,170 183,332','130,171 245,171'],
'g':['246,80 ~200,69 ~122,160 ~160,219 ~248,188 249,85 249,188 ~183,308 ~131,298 121,294'],
'h':['122,42 122,328 122,203 ~222,167 ~254,250 254,328'],
'i':['188,152 188,328','188,75'],
'j':['192,105 192,270 ~140,355 ~112,350 102,346','192,30'],
'k':['132,42 132,328','250,150 180,232 258,326'],
'l':['188,42 188,328'],
'm':['75,102 79,150 79,278 79,150 ~163,117 ~189,150 189,278 189,150 ~275,117 ~299,180 299,278'],
'n':['119,108 123,156 124,278 123,156 ~220,117 ~255,190 255,278'],
'o':['215,114 ~188,110 ~123,190 ~187,266 ~252,188 ~215,114'],
'p':['122,56 125,104 125,318 125,104 ~218,68 ~260,138 ~203,220 ~127,206'],
'q':['243,74 ~190,67 ~120,155 ~167,220 ~247,195 248,85 248,304 252,316'],
'r':['142,108 147,158 147,278 147,158 ~230,119 ~254,143'],
's':['248,113 ~239,117 ~195,110 ~140,150 ~190,185 ~242,225 ~188,266 ~133,254 123,250'],
't':['173,78 173,240 ~207,293 ~244,286 250,279','120,141 245,141'],
'u':['123,105 124,180 ~157,262 ~250,222 250,105 250,222 259,262 264,273'],
'v':['118,98 180,265 196,265 258,98'],
'w':['75,98 121,265 133,265 180,115 196,115 243,265 253,265 302,98'],
'x':['118,98 258,280','258,98 118,280'],
'y':['120,55 183,212','257,55 205,210 191,228 ~185,262 ~148,301 ~107,301 98,298'],
'z':['120,112 230,112 142,263 260,263'],
'A':['180,70 90,312','192,70 283,312','122,239 250,239'],
'B':['115,60 115,308','122,69 ~180,68 ~249,112 ~213,179 ~264,240 ~180,303 ~122,303'],
'C':['277,81 ~269,84 ~208,70 ~102,190 ~198,306 ~273,288 281,281'],
'D':['105,60 105,308','112,69 ~180,68 ~278,185 ~170,301 ~112,301'],
'E':['132,62 132,308','140,72 262,72','140,182 245,182','140,304 265,304'],
'F':['133,62 133,314','140,72 262,72','140,185 248,185'],
'G':['278,81 ~270,84 ~205,70 ~94,190 ~195,306 ~268,288 277,274 277,200 208,200'],
'H':['103,65 103,312','268,65 268,312','108,185 262,185'],
'I':['186,72 186,304','128,70 245,70','128,307 245,307'],
'J':['225,62 225,200 ~160,303 ~119,295 110,290'],
'K':['111,62 111,312','254,62 158,186 262,312'],
'L':['139,62 139,304 266,304'],
'M':['80,70 69,312','92,70 180,295 192,295 280,70 292,90 303,312'],
'N':['98,65 97,312','104,72 268,302 273,280 273,65'],
'O':['215,76 ~185,71 ~92,190 ~185,306 ~280,188 ~215,76'],
'P':['125,62 125,312','132,72 ~190,71 ~265,137 ~180,208 ~127,207'],
'Q':['215,56 ~182,50 ~87,170 ~190,286 ~235,282 ~275,165 ~215,56','222,262 245,296 290,321 312,316'],
'R':['116,62 116,312','122,71 ~185,71 ~250,130 ~198,198 ~120,196','196,200 266,312'],
'S':['258,75 ~250,80 ~190,70 ~125,128 ~190,183 ~256,240 ~180,306 ~112,292 103,287'],
'T':['187,72 187,312','98,72 275,72'],
'U':['106,62 106,200 ~187,305 ~265,200 265,62'],
'V':['86,65 178,300 194,300 288,65'],
'W':['28,65 93,303 107,303 179,74 191,74 263,303 277,303 344,65'],
'X':['105,62 272,312','268,62 100,312'],
'Y':['98,62 187,190 187,312','276,62 187,190'],
'Z':['106,73 238,73 126,303 276,303'],
}
K=400/376;xy=lambda t:tuple(50+float(v)*K for v in t.split(','))
def route(sk,a,b):
    near=lambda p:tuple(sk[np.argmin(((sk-np.array(p[::-1]))**2).sum(1))]);s,e=near(a),near(b);P=set(map(tuple,sk));q=[(0,s)];D={s:0};F={}
    while q:
        d,u=heapq.heappop(q)
        if u==e:break
        if d>D[u]:continue
        for i in(-1,0,1):
            for j in(-1,0,1):
                v=(u[0]+i,u[1]+j)
                if v in P and v!=u and d+math.hypot(i,j)<D.get(v,1e9):D[v]=d+math.hypot(i,j);F[v]=u;heapq.heappush(q,(D[v],v))
    r=[e]
    while r[-1]!=s:r.append(F[r[-1]])
    return [(float(c),float(y)) for y,c in r[::-1]]
def even(p,step):
    L=[0]
    for a,b in zip(p,p[1:]):L.append(L[-1]+math.dist(a,b))
    n=max(1,round(L[-1]/step));return [(float(np.interp(L[-1]*i/n,L,[q[0] for q in p])),float(np.interp(L[-1]*i/n,L,[q[1] for q in p]))) for i in range(n+1)]
out={};bad=[]
for L,strokes in S.items():
    m=np.array(Image.open(f"{sys.argv[1]}/{'l_' if L.islower() else 'u_'}{L}.png").convert('L'))<128;sk=np.argwhere(skeletonize(m));res=[]
    for s in strokes:
        pts=[]
        for w in s.split():
            p=xy(w.lstrip('~'))
            if w[0]=='~':
                r=route(sk,pts[-1],p);r=r if len(r)<5 else [tuple(np.mean(r[max(0,i-9):i+10],0)) for i in range(0,len(r),4)]+[r[-1]]
                pts+=[q for q in r if math.dist(q,pts[-1])>1]
            else:pts.append(p)
        if len(pts)>1:pts=even(pts,11)
        off=sum(not m[min(499,max(0,round(y))),min(499,max(0,round(x)))] for x,y in pts)
        if off:bad.append((L,off,len(pts)))
        res.append([round(v/500,3) for p in pts for v in p])
    out[L]=res
open(sys.argv[2],'w').write('/* pen path of every stroke in school order, as x,y,x,y... fractions of the tracing square */\nconst STROKES='+json.dumps(out,separators=(',',':')).replace('0.','.')+';\n')
print(len(out),'letters; points outside the letter:',bad)
if len(sys.argv)>3:
    W=Image.new('RGB',(13*150,4*150),'white');cols=[(220,30,30),(20,120,40),(30,60,220),(200,120,0)]
    for i,(L,rs) in enumerate(out.items()):
        im=Image.open(f"{sys.argv[1]}/{'l_' if L.islower() else 'u_'}{L}.png").convert('L');a=np.array(im);r=np.full((500,500,3),255,np.uint8);r[a<128]=(205,215,235);im=Image.fromarray(r);d=ImageDraw.Draw(im)
        for k,f in enumerate(rs):
            p=[(f[j]*500,f[j+1]*500) for j in range(0,len(f),2)]
            if len(p)>1:d.line(p,fill=cols[k],width=8)
            x,y=p[0];d.ellipse((x-13,y-13,x+13,y+13),fill=cols[k])
            if len(p)>1:x,y=p[-1];d.rectangle((x-9,y-9,x+9,y+9),fill=(0,0,0))
        W.paste(im.resize((150,150)),((i%13)*150,(i//13)*150))
    W.save(sys.argv[3])
