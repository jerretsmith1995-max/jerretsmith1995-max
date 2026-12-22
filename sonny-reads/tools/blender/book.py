"""The dragons for the book "The Dragons Who Burped Colors".
Everything else in it is here too: the family, the things that fly about, and the hillside.
Usage: python tools/blender/book.py out_dir name [frame ...]
name is a dragon's color, or one of PEOPLE, THINGS or LAYERS at the bottom.
Dragon frames 0-5: the tummy fills up. 6-8: the burp, mouth open. 9: asleep.
Also writes out_dir/<name>.json with where the eyes are, because the app draws the eyes itself
(they blink, look at his finger and close at bedtime)."""
import sys,os,math,json
out=os.path.abspath(sys.argv[1]);name=sys.argv[2];frames=[int(x) for x in sys.argv[3:]] or list(range(10))
_h=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(_h,'clay.py')).read().replace('json.load(open(sys.argv[1]))','{}').replace('sys.argv[2]','out').replace('sys.argv[3:]',"['_none']");exec(src)
from mathutils import Matrix
from bpy_extras.object_utils import world_to_camera_view
# x: right (the way he faces), y: away from the camera, z: up
C={ # body, tummy, horns and claws, wings
 'red':('#e2342f','#ffc27a','#ffe3b0','#ff7a4a'),'blue':('#2f7de8','#a9e0ff','#d8f3ff','#5fb8ff'),
 'yellow':('#ffd021','#fff3b8','#8a5a2c','#ffe77a'),'orange':('#ff8a1c','#ffd9a0','#4f9e43','#ffb45c'),
 'green':('#43b549','#d3f59a','#f2f0c4','#7ddc5c'),'purple':('#8e44d6','#e3b8ff','#ffd3f4','#b98af5'),
 'white':('#f2f5fb','#cfe6fb','#8fd0ff','#dcebff'),'black':('#33333f','#ff7a2e','#ff9a3d','#5a5a6e'),
 'pink':('#ff7fb6','#ffe0ee','#fff0f6','#ffb0d2'),'lightblue':('#9fd6ff','#eaf7ff','#ffffff','#c8e8ff'),'lightyellow':('#fff0a0','#fffbe2','#d9a860','#fff6c8')}
def sph(p,r,col,rot=(0,0,0),rough=.42,seg=48):
    r=(r,r,r) if isinstance(r,(int,float)) else r
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=p);o=bpy.context.object;o.scale=r;o.rotation_euler=rot
    bpy.ops.object.shade_smooth()
    if col:o.data.materials.append(mat(col,rough=rough))
    return o
def horn(p,d,r,L,col,bend=0,n=10,rough=.35,tip=.12):
    """a tapering curve from p in direction d"""
    cu=bpy.data.curves.new('h','CURVE');cu.dimensions='3D';cu.bevel_depth=1;cu.bevel_resolution=8;cu.use_fill_caps=True
    s=cu.splines.new('POLY');s.points.add(n-1);d=Vector(d).normalized();q=Vector(p)
    for i,pt in enumerate(s.points):
        t=i/(n-1);pt.co=(*q,1);pt.radius=r*(1-(1-tip)*t);d=(Matrix.Rotation(bend/n,3,'Y')@d);q=q+d*(L/n)
    o=bpy.data.objects.new('h',cu);bpy.context.collection.objects.link(o);cu.materials.append(mat(col,rough=rough));sph(q-d*(L/n),r*tip,col,seg=16);return o
def blob(parts,col,voxel=1.1,smooth=8,rough=.42):
    """melt a pile of balls into one soft clay body"""
    obs=[sph(*p[:2],None,*(p[2:3] or ((0,0,0),))) for p in parts]
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.transform_apply(location=False,scale=True,rotation=True);bpy.ops.object.join();o=bpy.context.object
    m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=voxel;m.use_smooth_shade=True
    s=o.modifiers.new('s','SMOOTH');s.iterations=smooth;s.factor=.6;o.data.materials.append(mat(col,rough=rough));return o
def tube(pts,rad,parts,n=14):
    """balls along a curve, to melt into the body"""
    P=[Vector(p) for p in pts]
    for i in range(n+1):
        t=i/n*(len(P)-1);k=min(int(t),len(P)-2);f=t-k;a,b,c,d=P[max(k-1,0)],P[k],P[k+1],P[min(k+2,len(P)-1)]
        q=.5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3);r=rad[0]+(rad[1]-rad[0])*i/n;parts.append((q,r))
def wing(root,flap,col,rim,side):
    """a bat wing: three fingers and the skin between them"""
    me=bpy.data.meshes.new('w');tips=[(-30,22),(-34,4),(-26,-10),(-12,-14)];v=[(0,0)]
    ring=[(2,7),(-12,19)]
    for a,b in zip(tips,tips[1:]):
        ring.append(a);ring.append(((a[0]+b[0])/2*.8,(a[1]+b[1])/2*.8))
    ring.append(tips[-1]);v+=ring;V=[(x,0,z) for x,z in v];F=[(0,i,i+1) for i in range(1,len(v)-1)]
    me.from_pydata(V,[],F);me.validate();o=bpy.data.objects.new('w',me);bpy.context.collection.objects.link(o)
    s=o.modifiers.new('u','SUBSURF');s.subdivision_type='SIMPLE';s.levels=s.render_levels=3;q=o.modifiers.new('t','SOLIDIFY');q.thickness=2.2;q.offset=0
    b=o.modifiers.new('b','BEVEL');b.width=.9;b.segments=4;o.data.materials.append(mat(col));me.shade_smooth()
    M=Matrix.Translation(root)@Matrix.Rotation(side*.5,4,'Z')@Matrix.Rotation(flap,4,'Y');o.matrix_world=M
    for t in tips[:3]:
        a=M@Vector((0,-1.4,0));e=M@Vector((t[0],-1.4,t[1]));horn(a,e-a,1.9,(e-a).length,rim,tip=.4)
def dragon(n,f):
    body,tum,hc,wc=C[n];S=dict(puff=0,jaw=0,tilt=0,lean=0,flap=.1,cheek=0)
    if f<=5:t=f/5;S.update(puff=t,tilt=.28*t,lean=-4*t,flap=.1+.55*t,cheek=t)
    elif f<9:S.update([dict(puff=.55,jaw=.62,tilt=-.12,lean=7,flap=-.35),dict(puff=.25,jaw=.8,tilt=-.2,lean=9,flap=-.55),dict(puff=.05,jaw=.4,tilt=-.08,lean=4,flap=-.1)][f-6])
    else:S.update(tilt=-.3,lean=2,flap=-.75)
    p=S['puff'];L=S['lean'];sq=-7 if f==9 else 0
    big={'orange':1.14,'green':1.08,'yellow':.9,'white':1.05}.get(n,1);tall={'yellow':7,'orange':-3,'blue':-1}.get(n,0)
    bw=(24+9*p)*big;bh=26+5*p+tall*.4;bz=27+3*p+sq*.4
    hx,hz=5+L,75+tall+2*p+sq;H=Matrix.Translation((hx,0,hz))@Matrix.Rotation(-S['tilt'],4,'Y');h=lambda x,y,z:H@Vector((x,y,z))
    R=(0,-S['tilt'],0)
    parts=[((0,0,bz),(bw,22+7*p,bh)),((3+L*.4,0,bz+20),(18+4*p,16+3*p,18)),((4+L*.8,0,62+tall*.7+sq),(13,12,14))]
    parts+=[(h(0,0,2),(24,22,20),R),(h(-2,0,9),(21,20,17),R),(h(15,0,-2),(19,16.5,11.5),R),(h(25,0,0),(11,13,9),R)]
    if S['cheek']:parts+=[(h(9,s*13,-5),(10+5*S['cheek'],7+6*S['cheek'],9+4*S['cheek']),R) for s in(-1,1)]
    tube([(-14,2,18),(-38,4,8),(-56,0,14),(-60,-4,32)],(13,4),parts)                         # tail
    for s in(-1,1):
        parts+=[((-3,s*17,14),(14,11,14)),((6,s*19-1,5),(13,9,6.5))]                             # legs
        ax=16+3*p+L*.5;tube([(8+L*.4,s*(17+3*p),47),(ax,s*(23+9*p),38+5*p),(ax+7-2*p,s*(20+13*p),38+10*p)],(6.2,5.2),parts,8) # arms
    blob(parts,body,rough=.6 if n in('white','black') else .4)
    # tummy: a lighter shell in front, with creases
    sph((5+5*p,-5-3*p,bz-1),(bw*.86,(20+6*p),bh*.86),tum,rough=.5)
    # jaw and the inside of the mouth
    J=H@Matrix.Translation((4,0,-6))@Matrix.Rotation(S['jaw'],4,'Y');j=lambda x,y,z:J@Vector((x,y,z));jr=(0,S['jaw']-S['tilt'],0)
    sph(j(14,0,-3.5),(18,14.5,6.5),body,jr)
    if S['jaw']:
        sph(j(12,0,.2),(17,12.6,4.6),'#7a1330',jr);sph(j(16,0,3),(11,7,3),'#ff7f96',jr);sph(h(10,0,-7),(21,13.5,6),'#5a0e24',R)
        for s in(-1,1):
            for x in(20,27):horn(h(x,s*(13-(x-20)*.55),-8),H.to_3x3()@Vector((0,0,-1)),2.6,6,'#fff8ea')
    else:
        for s in(-1,1):horn(h(24,s*11,-7),H.to_3x3()@Vector((.1,0,-1)),2.3,5.5,'#fff8ea')
    for s in(-1,1):sph(h(32,s*5.5,4),(2.2,2.4,1.9),'#3a1626' if n!='black' else '#12121a',R)
    for s in(-1,1):sph(h(17,s*16.5,-3),(4.4,2,3),{'black':'#ff9a5c','white':'#ffb9cf'}.get(n,'#ff8f8f'),R)
    # horns, ears and what makes each one different
    up=H.to_3x3()
    def pair(x,y,z,d,r,ln,bend,col=hc):
        for s in(-1,1):horn(h(x,s*y,z),up@Vector((d[0],s*d[1],d[2])),r,ln,col,bend)
    if n=='yellow':
        for a,ln in((-.5,20),(-.05,25),(.4,18)):horn(h(-2,0,22),up@Vector((math.sin(a)-.2,0,math.cos(a))),4,ln,'#ffe04a',-1.0,tip=.3);
        pair(-8,13,18,(-.6,.5,1),3.4,11,-.6)
    elif n=='orange':
        horn(h(0,0,24),up@Vector((-.1,0,1)),2.4,9,'#6b8f3a',.3,tip=.8)
        for s in(-1,1):sph(h(2+s*9,s*3,33),(10,5.5,2),'#57b84a',(0,-s*.5-S['tilt'],s*.3))
        pair(-9,14,16,(-.8,.5,.7),3.6,10,-.4,'#ffd9a0')
    elif n=='blue':
        for s in(-1,1):
            for a,ln in((.75,20),(.25,21),(-.25,16)):horn(h(-9,s*18,6),up@Vector((-math.cos(a),s*.55,math.sin(a))),4.2,ln,wc,0,tip=.35)
        for i,ln in enumerate((9,12,10)):horn(h(4-i*9,0,23-i*2),up@Vector((-.5,0,1)),4.4,ln,hc,-.4,tip=.3)
    elif n=='green':
        pair(-3,10,20,(-.15,.25,1),2.8,13,0,body)
        for s in(-1,1):sph(h(-5,s*13.4,34),4.8,'#c9f27a')
        for x,y,z,r in((-14,-13,16,4),(-17,-12,4,3),(-6,-19,14,2.6)):sph(h(x,y,z),r,'#2f8f3a')
        if S['jaw']<.1:sph(h(30,-6,-12),(2.4,2.2,5),'#b7f25a',rough=.1)
    elif n=='purple':
        pair(-6,11,19,(-.5,.35,1),4.4,18,1.5)
        for x,y,z,r in((-15,-14,14,3.6),(-3,-19.5,14,2.6),(-18,-13,3,2.6)):sph(h(x,y,z),r,'#d79bff')
    elif n=='white':
        for x,y,ln in((-2,0,18),(-9,9,14),(-9,-9,14),(6,8,10),(6,-8,10)):horn(h(x,y,20-abs(y)*.25),up@Vector((-.25,y*.03,1)),3.8,ln,hc,0,rough=.12,tip=.1)
    elif n=='black':
        pair(-7,11,18,(-.6,.4,1),5,21,.9)
        for x,y,z in((-16,-13,12),(-19,-10,2)):horn(h(x,y,z),up@Vector((.6,-.3,-.9)),1.5,8,'#ff7a2e',.6)
    else:pair(-7,11,19,(-.75,.35,.9),4.6,20,1.3)
    if n not in('blue','white','yellow'):
        for i,(x,z) in enumerate(((-17,72),(-20,56),(-25,40))):horn((x+L*(.8-i*.3),0,z+tall*.6+sq),(-1,0,.55),4.6,9,hc if n not in('orange','green') else wc,0,tip=.25)
    horn((-59,-4,31),(-.1,0,1),7,15,hc if n not in('orange','green') else wc,0,tip=.15)
    for s in(-1,1):
        for k in(-1,0,1):sph((17.5,s*19-1+k*4.6,3.2),(2.8,2.2,2.4),hc if n not in('orange',) else '#fff0d0',seg=20)
    wing(Vector((-12+L*.3,13,48)),S['flap']+.25,wc,body,-1);wing(Vector((-12+L*.3,-13,48)),S['flap'],wc,body,1)
    # eyes: big sockets are drawn by the app
    return [(h(11,-17.5,12),8.6),(h(22.5,-9.5,12.5),7.4)]
def setup():
    sc=scene();cam=sc.camera
    for o in list(sc.objects):
        if o.type=='LIGHT':bpy.data.objects.remove(o)
    cam.data.ortho_scale=150;cam.location=(62,-190,72);cam.rotation_euler=(Vector((-6,0,54))-cam.location).to_track_quat('-Z','Y').to_euler()
    for loc,size,en,col in(((120,-150,190),90,620000,(1,.93,.8)),((-170,-110,90),120,220000,(.72,.78,1)),((-60,150,150),90,420000,(1,.85,.95))):
        l=bpy.data.lights.new('l','AREA');l.size=size;l.energy=en;l.color=col;o=bpy.data.objects.new('l',l);o.location=loc;o.rotation_euler=(Vector((0,0,45))-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
    return sc
def person(who,pose):
    """clay family, turned a little to the left, towards the dragon. pose: calm, cheer, oh, full0-2, burp"""
    K=dict(dada=dict(skin='#f0c4a4',top='#3d4f8f',leg='#5b6b8f',h=1.0),sonny=dict(skin='#f6cdb0',top='#d9483b',leg='#2f6fd0',h=.72),
           momma=dict(skin='#f6cdb0',top='#2f8a8f',leg='#4a4a78',h=.95),meadow=dict(skin='#f9d6c0',top='#f6efe0',leg='#f6efe0',h=.5))[who]
    h=K['h'];up=pose in('cheer','oh','burp');puff={'full1':.5,'full2':1,'burp':.25}.get(pose,0);baby=who=='meadow'
    leg=0 if baby else 24*h;bz=leg+(17 if baby else 20*h);hr=21 if not baby else 20;hz=bz+(17 if baby else 21*h)+hr*.86
    top=[((0,-2*puff,bz),(14*h+5+9*puff,12*h+4+9*puff,(19*h+2 if not baby else 15)+4*puff))]
    for s in(-1,1):
        a=Vector((s*(13*h+3),0,bz+10*h))
        if up:e=Vector((s*(27*h+6),-4,bz+30*h+4));m=(a+e)/2+Vector((s*4,0,-3))
        elif who=='sonny' and s<0:e=a+Vector((-17,-8,4));m=(a+e)/2+Vector((0,0,-3))
        elif baby:e=a+Vector((s*11,-9,-1));m=(a+e)/2
        else:e=a+Vector((s*(7+7*puff),-5,-17*h));m=(a+e)/2+Vector((s*(3+5*puff),0,1))
        tube([a,m,e],(5.6*h+1.2,4.6*h+1),top,8);sph(e+(e-m).normalized()*3,(4.6*h+1.6,)*3,K['skin'])
    blob(top,K['top'],1.0)
    for s in(-1,1):
        if baby:
            pr=[];tube([(s*7,-4,7),(s*14,-14,6),(s*17,-22,6)],(7.5,6),pr,8);blob(pr,K['leg'],1.0);sph((s*17,-25,8),(5,4.5,6),K['skin'])
        else:
            horn((s*7.5*h,0,bz-8*h),(0,0,-1),6.6*h,leg-2+(6 if who=='sonny' else 0),K['leg'],tip=.92);sph((s*8*h,-4*h,4*h),(6.6*h,10*h,4.6*h),'#4a3226' if who!='sonny' else '#ffc93c')
    if who=='sonny':
        me=bpy.data.meshes.new('s');pts=[(math.sin(i*math.pi/5)*(8 if i%2==0 else 3.6),math.cos(i*math.pi/5)*(8 if i%2==0 else 3.6)) for i in range(10)]
        me.from_pydata([(x,0,z) for x,z in pts]+[(0,0,0)],[],[(10,i,(i+1)%10) for i in range(10)]);o=bpy.data.objects.new('s',me);bpy.context.collection.objects.link(o);o.location=(0,-14.6,bz+3);o.rotation_euler.x=-.12
        q=o.modifiers.new('t','SOLIDIFY');q.thickness=2.4;b=o.modifiers.new('b','BEVEL');b.width=.7;b.segments=3;me.materials.append(mat('#ffd23f'))
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=24,y_subdivisions=24,size=1);o=bpy.context.object
        for v in o.data.vertices:
            x,y=v.co.x,v.co.y;t=.5-y;v.co=((x*(22+34*t)+10*t),12+7*t+math.sin(x*14)*2.2*t,bz+15-40*t)
        q=o.modifiers.new('t','SOLIDIFY');q.thickness=1.6;o.data.materials.append(mat('#ffb82e',rough=.6));o.data.shade_smooth()
    # head
    sph((0,0,hz),(hr,hr*.93,hr*.95),K['skin'],rough=.5)
    for s in(-1,1):
        sph((s*hr*.98,1,hz-2),(3.4,3.6,4.8),K['skin']);sph((s*11.5,-hr*.8,hz-6.5),(3.8,2,2.5),'#f29a86')
    sph((0,-hr*.95,hz-3),(2.6,2.8,2.3),'#eeb596' if who=='dada' else '#f2bb9f')
    if who=='dada':
        pr=[];
        for i in range(27):
            a=math.pi*(-.06+1.12*i/26);x=math.cos(a)*hr*.93;z=hz-3-math.sin(a)*hr*.8;y=-hr*.35-math.sin(a)*hr*.42;pr.append(((x,y,z),(5.6,5.6,5.2)))
        for i in range(9):x=(i-4)*2.6;pr.append(((x,-hr*.94+abs(x)*.2,hz-7.2-abs(x)*.12),(2.7,2.3,1.9)))
        blob(pr,'#9a6b3e',.8,4,.75);pr=[]
        for i in range(60):
            a=i*2.399;u=(i+.5)/60;r=math.sqrt(1-(u)**2);x,z,y=math.cos(a)*r,u,math.sin(a)*r
            if y<-.35 and z<.62:continue
            pr.append(((x*hr*.97,y*hr*.95,hz+2+z*hr*.96),(6,6,5)))
        blob(pr,'#8a5e36',1,3,.75)
    elif who=='momma':
        pr=[]
        for i in range(90):
            a=i*2.399;u=(i+.5)/90;r=math.sqrt(1-u*u);x,z,y=math.cos(a)*r,u,math.sin(a)*r
            if y<-.3 and z<.66:continue
            pr.append(((x*hr,y*hr*.98,hz+2+z*hr),(6,6,5.6)))
        for s in(-1,1):tube([(s*17,-5,hz+10),(s*22,-2,hz-6),(s*22,-2,hz-24),(s*19,-3,hz-38)],(8,5.5),pr,16)
        for i in range(8):tube([((i-3.5)*5,16,hz+8),((i-3.5)*5.4,18,hz-14),((i-3.5)*4.6,16,hz-36)],(7,5),pr,9)
        blob(pr,'#b98247',1.1,14,.6)
    else:
        pr=[];n=70 if who=='sonny' else 46
        for i in range(n):
            a=i*2.399;u=(i+.5)/n;r=math.sqrt(1-u*u);x,z,y=math.cos(a)*r,u,math.sin(a)*r
            if y<-.3 and z<(.55 if who=='sonny' else .6):continue
            pr.append(((x*hr*.98,y*hr*.96,hz+3+z*hr*.95),((5.6,5.6,5) if who=='sonny' else (6.6,6.6,6.6))))
        if who=='sonny':tube([(-12,-15,hz+15),(-3,-19,hz+14),(9,-17,hz+13)],(5,3.4),pr,8)
        blob(pr,'#f2c14e' if who=='sonny' else '#f3d27c',.9,2 if baby else 4,.65)
    mz=hz-(10.5 if who!='dada' else 11.5);my=-hr*.86
    if pose in('oh','burp','cheer'):
        k={'oh':(4.6,5.4),'burp':(9.5,10.5),'cheer':(6.4,4.6)}[pose];sph((0,my-(5 if who=='dada' else 0),mz-(1 if pose!='burp' else 2)),(k[0],2.6,k[1]),'#6a1530');sph((0,my-(6.8 if who=='dada' else 1.8),mz-k[1]*.55-(1 if pose!='burp' else 2)),(k[0]*.6,1.6,k[1]*.35),'#ff7f96')
    else:
        q=[(math.sin(t)*6.2,my-1.2-(5.5 if who=='dada' else 0)+abs(t)*1.4,mz+3-math.cos(t)*4.6) for t in[(-1+i/6) for i in range(13)]]
        cu=bpy.data.curves.new('m','CURVE');cu.dimensions='3D';cu.bevel_depth=1.1;cu.bevel_resolution=5;cu.use_fill_caps=True;sp=cu.splines.new('POLY');sp.points.add(12)
        for a,b in zip(sp.points,q):a.co=(*b,1)
        o=bpy.data.objects.new('m',cu);bpy.context.collection.objects.link(o);cu.materials.append(mat('#7a2a30'))
    T=Matrix.Rotation(-.42,4,'Z')
    for o in list(bpy.context.scene.objects):
        if o.type in('MESH','CURVE'):o.matrix_world=T@(o.matrix_world if o.matrix_world!=Matrix() else Matrix.LocRotScale(o.location,o.rotation_euler,o.scale))
    return [(T@Vector((s*7.6,-hr*.88,hz+3)),3.5 if not baby else 3.3) for s in(-1,1)],hz,hr,T
def thing(n):
    if n=='flame':
        for r,z,c in((1,0,'#ff5a1f'),(.7,-3,'#ff9d2e'),(.4,-6,'#ffe27a')):
            pr=[((0,0,34),(22*r,16*r,22*r))];tube([(0,0,40),(-4,0,60),(4,0,78),(1,0,92)],(17*r,2),pr);tube([(9*r,0,38),(17*r,0,54),(15*r,0,66)],(9*r,1.5),pr,8);tube([(-9*r,0,38),(-18*r,0,50),(-16*r,0,60)],(9*r,1.5),pr,8);o=blob(pr,c,1.2,6,.4)
            o.location=(0,-16*(1-r)*1.5,z*(1-r));b=o.active_material.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=lin(c);b.inputs['Emission Strength'].default_value=.55
    elif n=='drop':
        pr=[((0,0,30),(24,20,24))];tube([(0,0,38),(0,0,58),(0,0,82)],(20,2),pr);blob(pr,'#3fa9ff',1.2,6,.08);sph((-9,-18,38),(5,2,8),'#e6f7ff',(0,.4,0))
    elif n in('banana','peel'):
        if n=='banana':
            pr=[];tube([(-40,0,58),(-26,0,26),(4,0,14),(34,0,28),(44,0,50)],(9,9),pr,26);pr=[(q,r*(1.35-.8*abs(i/26-.5)*1.4)) for i,(q,r) in enumerate(pr)];blob(pr,'#ffd42a',1.1,8,.4);sph((-41,0,62),(4.5,4.5,6),'#7a5a2a');sph((45,0,54),(4,4,4),'#5a4220')
        else:
            for a in(.2,1.45,2.7,3.95,5.2):
                pr=[];tube([(0,0,46),(math.cos(a)*18,math.sin(a)*14-3,38),(math.cos(a)*36,math.sin(a)*26-3,12),(math.cos(a)*48,math.sin(a)*32-3,5)],(9,4),pr,14);blob(pr,'#ffd42a',1.1,6,.45)
            sph((0,0,55),(5,5,12),'#8a6a2a')
    elif n=='fruit':
        o=sph((0,0,42),(38,38,36),'#ff8a14',rough=.45);lumpy2(o,1.6,3);horn((0,-4,76),(.1,0,1),3,9,'#6b8f3a',tip=.8);sph((14,-6,82),(15,8,3),'#4fae48',(0,-.3,0))
    elif n=='slime':
        pr=[((0,0,30),(34,28,24)),((-26,0,18),(18,18,14)),((28,-2,16),(17,17,13)),((6,-4,48),(16,14,14)),((-12,2,44),(14,12,12))];blob(pr,'#7be03a',1.3,8,.06)
        for x,z,r in((-14,44,5),(12,52,3.6),(24,26,4)):sph((x,-24,z),(r,2.5,r),'#e2ffb8')
    elif n=='puff':
        pr=[((0,0,40),(26,20,24)),((-24,0,34),(20,17,18)),((25,0,36),(19,17,18)),((-10,0,58),(18,16,16)),((14,0,58),(16,15,14))];blob(pr,'#a34be8',1.3,5,.7)
        for s in(-1,1):sph((s*9,-20,46),(4.4,2,5.6),'#4a1272')
        for i in range(5):sph(((i-2)*4,-20.5,31+(i%2)*3),(2.4,1.6,2.4),'#4a1272')
    elif n=='snow':
        o=sph((0,0,42),(36,36,35),'#ffffff',rough=.8);lumpy2(o,5,11)
        b=o.active_material.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=(.75,.85,1,1);b.inputs['Emission Strength'].default_value=.12
    elif n=='lava':
        pr=[((0,0,34),(32,28,28)),((-22,0,24),(16,16,14)),((22,0,22),(15,15,13)),((8,0,58),(12,12,14))];o=blob(pr,'#ff4a12',1.3,7,.2);b=o.active_material.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=lin('#ff5a10');b.inputs['Emission Strength'].default_value=.6
        for x,z,r in((-16,42,9),(10,34,11),(12,62,5),(-24,20,5)):sph((x,-24+abs(x)*.2,z),(r,4,r*.8),'#ffd23f')
        for x,z,r in((-4,16,8),(24,30,5),(-8,58,5)):sph((x,-25,z),(r,4,r*.6),'#4a2620')
    elif n in('marsh','toast'):
        horn((-6,0,30),(1,0,-.5),2.4,70,'#a9743f',tip=.9)
        for i,x in enumerate((-22,)):
            pr=[((x,0,38),(17,17,14)),((x,0,46),(17,17,13)),((x,0,30),(17,17,12))];o=blob(pr,'#fffaf0' if n=='marsh' else '#d98f45',1,6,.7)
        if n=='toast':sph((-26,-14,46),(8,5,6),'#8a4f1f');sph((-12,-15,34),(6,4,5),'#a5622a');sph((-22,0,60),(12,12,3),'#8a4f1f')
    elif n in('hat','hatburnt'):
        c='#e9b44c' if n=='hat' else '#3a2f2c';pr=[((0,0,34),(26,24,18)),((0,0,46),(22,20,14))];blob(pr,c,1.1,8,.8);sph((0,0,20),(50,42,5),c,rough=.8);sph((0,0,27),(28.5,26.5,5),'#c23b3b' if n=='hat' else '#1f1716')
        if n=='hatburnt':
            for x,z in((-14,60),(4,64),(16,56)):horn((x,-3,z-8),(x*.02,0,1),4,12,'#201816')
            for x,z in((-16,44),(10,40),(20,24),(-30,22)):sph((x,-22-(8 if z<30 else 0),z),(4,2,3),'#ff7a2e')
    elif n=='flower':
        horn((0,0,2),(0.05,0,1),2.8,46,'#4fae48',tip=.8)
        for s in(-1,1):sph((s*11,-2,20),(12,5,4),'#5cc254',(0,-s*.5,0))
        for i in range(6):a=i*math.tau/6;sph((2+math.cos(a)*14,-3,62+math.sin(a)*14),(9.5,4.5,9.5),'#ff7fb6')
        sph((2,-7,62),(8.5,5,8.5),'#ffd23f')
    elif n=='juice':
        cone2((0,0,34),17,22,56,'#ff9d1f');cone2((0,0,64),22.6,23.4,8,'#eaf4ff');sph((18,-6,70),(13,4,13),'#ffb340');sph((18,-9,70),(9.5,3,9.5),'#ffd98a');horn((-6,0,52),(-.25,0,1),2.6,46,'#ff5c6c',tip=1)
    elif n in('sandwich','badwich'):
        for z,c,r in((20,'#e2ac62',42),(28,'#6cc24a',45),(34,'#ffd23f' if n=='sandwich' else '#a34be8',42),(39,'#e5533d' if n=='sandwich' else '#7b2cc0',41)):
            o=sph((0,0,z),(r,30,6),c,rough=.6)
            if z==28:lumpy2(o,4,7)
        pr=[((0,0,50),(41,29,13))];blob(pr,'#eab869' if n=='sandwich' else '#b98ad8',1.2,6,.6)
        if n=='badwich':
            pr=[((0,-4,60),(30,24,7))];
            for x,d in((-26,22),(-10,30),(9,20),(24,28)):tube([(x,-24,54),(x,-31,44),(x,-32,54-d)],(5.5,5),pr,7)
            blob(pr,'#8a2fe0',1,5,.08)
    elif n=='snowman':
        for z,r in((22,26),(58,19),(86,14)):
            o=sph((0,0,z),(r,r,r*.94),'#ffffff',rough=.8);lumpy2(o,2.4,9);b=o.active_material.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=(.75,.85,1,1);b.inputs['Emission Strength'].default_value=.12
        horn((0,-13,85),(-.5,-1,0),3.2,15,'#ff8a1c');sph((0,-2,72),(17,16,4.4),'#e8505b');horn((10,-13,71),(.2,-.1,-1),4,18,'#e8505b',tip=.9)
        for z in(52,62):sph((-3,-19,z),2.4,'#2a2440')
        for s in(-1,1):horn((s*17,0,62),(s,0,.5),2.2,26,'#7a5232',tip=.6);sph((s*5-2,-13,91),2.3,'#2a2440')
    elif n in('cloud','cloud2'):
        R=[((0,0,30),(40,22,22)),((-34,0,24),(26,18,16)),((36,0,24),(28,18,16)),((-12,0,46),(24,18,20)),((16,0,48),(20,16,17))] if n=='cloud' else [((0,0,24),(44,18,14)),((-30,0,20),(22,16,11)),((32,0,28),(22,16,15)),((6,0,36),(20,15,14))]
        blob(R,'#f3e6ff',1.5,6,.9)
    elif n=='moon':
        sph((0,0,50),44,'#fff0bd',rough=.8);b=bpy.context.object.active_material.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=lin('#ffe9a8');b.inputs['Emission Strength'].default_value=.5
        for x,z,r in((-14,62,10),(16,40,12),(18,66,6),(-14,34,6)):sph((x,-math.sqrt(44**2-x*x-(z-50)**2)+.6,z),(r,2,r),'#f2dc98',rough=.9)
def lumpy2(o,k,sc):
    bpy.context.view_layer.objects.active=o;bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.ops.object.transform_apply(location=False,scale=True)
    t=bpy.data.textures.new('t','CLOUDS');t.noise_scale=sc;d=o.modifiers.new('d','DISPLACE');d.texture=t;d.strength=k;d.texture_coords='GLOBAL';u=o.modifiers.new('u','SUBSURF');u.levels=u.render_levels=1
def cone2(p,r1,r2,h,col):
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=r1,radius2=r2,depth=h,location=p);o=bpy.context.object;b=o.modifiers.new('b','BEVEL');b.width=2.5;b.segments=5;bpy.ops.object.shade_smooth();o.data.materials.append(mat(col,rough=.2))
def tree(x,y,z,k,kind,col):
    horn((x,y,z-3),(0,0,1),3.2*k,14*k,'#7a5232',tip=.8)
    if kind:
        for i in range(3):cone2((x,y,z+(12+i*9)*k),(13-i*3)*k,1.5*k,15*k,col)
    else:blob([((x,y,z+24*k),(12*k,)*3),((x-8*k,y,z+18*k),(9*k,)*3),((x+9*k,y,z+19*k),(9*k,)*3),((x+2*k,y,z+33*k),(9*k,)*3)],col,1.0,3,.8)
def layer(n):
    import random;R=random.Random(4)
    if n=='hills':
        for x,z,rx,rz,c in((-85,-26,95,62,'#5f9f9a'),(70,-34,110,78,'#6cab94'),(-5,-40,90,62,'#7dbb8c')):sph((x,60-abs(x)*.3,z),(rx,40,rz),c,rough=.95,seg=96)
        for x,z,k,kd in((-108,22,.8,1),(-92,30,1,1),(-72,32,.8,0),(-52,28,.9,1),(-38,16,.7,0),(98,38,.9,0),(112,32,1,1),(24,34,.75,1),(82,43,.75,1)):tree(x,12,z,k,kd,R.choice(['#3f8f72','#4d9f78','#3b8468']))
        # home, with the lights on
        x,y,z=54,8,43;bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z+8));o=bpy.context.object;o.scale=(26,16,18);o.data.materials.append(mat('#f6e3c5'));b=o.modifiers.new('b','BEVEL');b.width=.05;b.segments=3
        bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=23,radius2=3,depth=15,location=(x,y,z+24),rotation=(0,0,math.pi/4));o=bpy.context.object;o.scale=(1.1,.8,1);o.data.materials.append(mat('#d9604f'))
        for dx,dz,w,h_,c in((-7,9,6,6,'#ffe08a'),(7,9,6,6,'#ffe08a'),(0,4,6,11,'#7a4a8f')):
            bpy.ops.mesh.primitive_cube_add(size=1,location=(x+dx,y-8.4,z+dz));o=bpy.context.object;o.scale=(w,1,h_);m=mat(c);o.data.materials.append(m)
            if c=='#ffe08a':q=m.node_tree.nodes['Principled BSDF'];q.inputs['Emission Color'].default_value=lin(c);q.inputs['Emission Strength'].default_value=.9
    else:
        o=sph((0,0,-70),(190,60,96),'#6fc46a',rough=.95,seg=128);lumpy2(o,3.5,30)
        def top(x,y):return -70+96*math.sqrt(max(0,1-(x/190)**2-(y/60)**2))
        for i in range(150):
            x=R.uniform(-116,116);y=-R.uniform(2,57);z=top(x,y)
            if z<-60:continue
            for k in(-1,0,1):horn((x+k*1.4,y-1,z-1),(k*.35,0,1),.9,R.uniform(4,8),R.choice(['#4fa552','#5bb75c','#8bd87a']),k*.3,5,tip=.2)
        for i in range(26):
            x=R.uniform(-112,112);y=-R.uniform(8,57);z=top(x,y);c=R.choice(['#ff9ecb','#fff4e2','#ffd76a','#c9a6ff'])
            if z<-60:continue
            horn((x,y-1,z),(0,0,1),.7,5,'#4fa552',n=4)
            for a in range(5):sph((x+math.cos(a*1.2566)*2,y-2,z+6+math.sin(a*1.2566)*2),(1.5,1,1.5),c,seg=12)
            sph((x,y-3,z+6),1.2,'#ffc93c' if c!='#ffd76a' else '#ff8a3c',seg=12)
PEOPLE={'dada':('dada','calm'),'dadaoh':('dada','oh'),'dadafull1':('dada','full1'),'dadafull2':('dada','full2'),'dadaburp':('dada','burp'),'dadasnow':('dada','oh'),'dadaslime':('dada','oh'),
 'sonny':('sonny','calm'),'sonnyyay':('sonny','cheer'),'momma':('momma','calm'),'mommayay':('momma','cheer'),'meadow':('meadow','calm'),'meadowyay':('meadow','cheer')}
THINGS='flame drop banana peel fruit slime puff snow lava marsh toast hat hatburnt flower juice sandwich badwich snowman cloud cloud2 moon'.split()
LAYERS=['hills','ground']
def aim(sc,scale,at,h=0):
    c=sc.camera;c.data.ortho_scale=scale;c.location=(at[0],-260,at[2]+h);c.rotation_euler=(Vector(at)-c.location).to_track_quat('-Z','Y').to_euler()
if name in PEOPLE or name in THINGS or name in LAYERS:
    sc=setup();jf=os.path.join(out,name+'.json');eyes=[]
    if name in PEOPLE:
        eyes,hz,hr,T=person(*PEOPLE[name]);aim(sc,130,(0,0,58),40)
        if name=='dadasnow':
            for p,r in(((0,0,18),(34,28,24)),((0,0,44),(27,23,20))):o=sph(p,r,'#ffffff',rough=.8);lumpy2(o,3,9);b=o.active_material.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=(.75,.85,1,1);b.inputs['Emission Strength'].default_value=.12
            for z in(36,48,24):sph(T@Vector((0,-23-(6 if z<30 else 0),z)),2.6,'#2a2440')
            o=sph((0,0,hz+hr*.72),(18,17,9),'#ffffff',rough=.8);lumpy2(o,3,7)
        if name=='dadaslime':
            pr=[((0,0,hz+hr*.72),(24,24,13)),((0,0,20),(30,26,13)),((0,-4,8),(38,30,8))]
            for x,d in((-15,10),(-5,6),(9,13),(18,8)):q=T@Vector((x,-15+abs(x)*.35,hz+15));tube([q,q+Vector((0,-3,-d*.6)),q+Vector((0,-2,-d))],(5,3.6),pr,7)
            for s in(-1,1):tube([(s*16,-4,60),(s*18,-10,46),(s*17,-14,30)],(8,6),pr,9)
            blob(pr,'#7be03a',1.1,7,.06)
    elif name in THINGS:thing(name);aim(sc,112,(0,0,48),60)
    else:
        layer(name);aim(sc,240,(0,0,10 if name=='ground' else 40),30 if name=='ground' else 10);r=int(os.environ.get('RES','560'));sc.render.resolution_x=r;sc.render.resolution_y=int(r*.5)
        for o in list(sc.objects):
            if o.type=='LIGHT':o.data.energy*=1.5;o.data.size*=2;o.location*=1.8
    bpy.context.view_layer.update();W=sc.camera.data.ortho_scale
    if eyes:
        res=[]
        for p,r in eyes:v=world_to_camera_view(sc,sc.camera,p);res.append([round(v.x,4),round(1-v.y,4),round(r/W,4)])
        json.dump({'0':res},open(jf,'w'))
    sc.render.filepath=os.path.join(out,name+'.png');bpy.ops.render.render(write_still=True);print('done',name,flush=True)
if name in C:
    jf=os.path.join(out,name+'.json');E=json.load(open(jf)) if os.path.exists(jf) else {}
    for f in frames:
        sc=setup();eyes=dragon(name,f);bpy.context.view_layer.update();res=[]
        for p,r in eyes:
            v=world_to_camera_view(sc,sc.camera,p);res.append([round(v.x,4),round(1-v.y,4),round(r/150,4)])
        E[str(f)]=res;sc.render.filepath=os.path.join(out,f'{name}{f}.png');bpy.ops.render.render(write_still=True)
    json.dump(E,open(jf,'w'));print('done',name,flush=True)
