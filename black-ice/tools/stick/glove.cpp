// Vintage four-roll hockey glove closed on a stick shaft. Right hand.
// Frame: shaft axis = Z through the origin (+Z toward the blade, thumb side), +X out of the back of the hand, +Y wrist to knuckles.
#include "sdf.h"
enum { ROLL, NYLON, PALM, PIPE, STITCH, LINING, LACE, BIND, NM };
static inline void add(Hit&h,D d,int m,D aux=1){ if(d<h.d){h.d=d;h.m=m;h.aux=aux;} }
static inline void addS(Hit&h,D d,int m,D k){ D n=smin(h.d,d,k); if(d<h.d){h.m=m;h.aux=1;} h.d=n; }

// Pillowed leather pad: local x = height off its base, y = length, z = width. Piping round the base, puckers fading from the seam.
static void pad(Hit&h,const Fr&f,V p,V hs,D r,int det,D seed,bool pipe,int mat=ROLL,D bulge=.0035){
  V q=f.loc(p); D bd=max(std::fabs(q.x)-hs.x*2,max(std::fabs(q.y)-hs.y,std::fabs(q.z)-hs.z)); if(bd>h.d+.006&&bd>.006)return;
  D u=q.y/hs.y,v=q.z/hs.z; D dome=max(0.0,1-u*u)*max(0.0,1-v*v); V qq=q; if(q.x>0)qq.x=q.x/(1+bulge*std::sqrt(dome+1e-6)/hs.x);
  D d=rbox(qq,hs,r)*.93; D e=-rrect(q.y,q.z,hs.y,hs.z,r); // inset distance from the outline
  if(det){ D ph=std::fabs(u)>std::fabs(v)?q.z:q.y; D w=std::exp(-max(e,0.0)/.0045)*sstep(-hs.x,hs.x*.8,q.x);
    d+=w*.00030*std::sin(ph*800+seed*7+3*noise(q*120+V(seed)))+.0009*fbm(q*85+V(seed*3.1),3)+.00035*std::fabs(noise(V(q.y*330,q.z*110,seed)))*sstep(.3,1,std::fabs(u)); }
  add(h,d,mat,max(e,0.0));
  if(pipe){ D a=std::hypot(rrect(q.y,q.z,hs.y-.0002,hs.z-.0002,r),q.x+hs.x*.45); add(h,a-.0011,PIPE,0); }
}
// Finger bones: a-b centreline, dorsal reference
static Fr bone(V a,V b,V side,D off,D ext=0,D shift=0){ V y=norm(b-a),x=norm(cross(y,side)),z=cross(x,y); Fr f; f.o=(a+b)*.5+x*off+y*shift; f.x=x;f.y=y;f.z=z; return f; }

struct Finger{V m,p,d,t;D r;}; static Finger F[4]; static Fr FP[4][3]; static V FH[4][3];
static V T0(.017,-.045,.026),T1(-.007,-.037,.050),T2(-.0290,-.010,.0655),T3(-.0275,.0165,.0745); static const D TR=.0125; static Fr TP[2]; static V TH[2];
static bool inited=[]{
  D z[4]={.0385,.0130,-.0125,-.0370}, rr[4]={.0116,.0121,.0116,.0107}, up[4]={.0,.0028,.0005,-.0045}, sp[4]={.0015,.0005,-.0005,-.0018};
  for(int i=0;i<4;i++){ D s=rr[i]/.0118; Finger&f=F[i]; f.r=rr[i]; f.m=V(.0288,.0255+up[i],z[i]); f.p=V(.0005,.0368+up[i]*1.2,z[i]+sp[i]); f.d=V(-.0226,.0245+up[i],z[i]+sp[i]*1.3); f.t=V(-.0228,.0020+up[i]*1.5,z[i]+sp[i]);
    V sd(0,0,1);
    FP[i][0]=bone(f.m,f.p,sd,f.r*.72,0,.0030); FH[i][0]=V(.0082,.0185*s,.0121);
    FP[i][1]=bone(f.p,f.d,sd,f.r*.76,0,.0010); FH[i][1]=V(.0078,.0168*s,.0119);
    FP[i][2]=bone(f.d,f.t,sd,f.r*.66,0,.0035); FH[i][2]=V(.0070,.0165*s,.0114);
    if(FP[i][0].x.y<0&&0)FP[i][0].x=FP[i][0].x*-1; }
  V out=norm(V(-.75,-.62,.2)); // thumb dorsal direction, roughly away from the shaft
  V s1=norm(cross(out,norm(T2-T1))); TP[0]=bone(T1,T2,s1*-1,TR*.70,0,-.0035); TH[0]=V(.0085,.0225,.0150);
  V out2=norm(V(-1,-.05,.25)); V s2=norm(cross(out2,norm(T3-T2))); TP[1]=bone(T2,T3,s2*-1,TR*.68,0,.0060); TH[1]=V(.0080,.0200,.0146);
  if(dot(TP[0].x,out)<0){TP[0].x=TP[0].x*-1;TP[0].z=TP[0].z*-1;} if(dot(TP[1].x,out2)<0){TP[1].x=TP[1].x*-1;TP[1].z=TP[1].z*-1;}
  return true; }();

static const D WY=-.080; // wrist crease
Hit scene(V p,int det){
  Hit h{1,NYLON,1};
  // ---- hand core: metacarpal slab, thenar, finger bodies
  V q=p; q.x+=4.6*p.z*p.z; 
  D core=rbox(q-V(.0275,-.026,0),V(.0128,.052,.047),.012);
  core=smin(core,capsule(p,V(.015,-.055,.012),T1,.019,.0145),.014);
  core=smin(core,capsule(p,V(.013,-.050,-.030),V(.013,-.020,-.038),.013,.011),.012); // heel of the hand
  { D ex=(p.x-.0225)/.0285,ez=p.z/.040,rd=std::hypot(ex,ez); D wd=max((rd-1)*.0285,std::fabs(p.y+.085)-.022); core=smin(core,wd,.016); }
  D web=capsule(p,V(.013,-.026,.047),V(.022,.012,.043),.0100,.0100);
  core=smin(core,web,.012);
  D wr=det?.0011*fbm(p*70,3)+.0006*std::sin(p.y*700+4*noise(p*90))*std::exp(-std::pow((p.y+.072)/.012,2)):0;
  bool palmSide=q.x<.024; add(h,core+wr,palmSide?PALM:NYLON);
  for(int i=0;i<4;i++){const Finger&f=F[i]; D a=capsule(p,f.m,f.p,f.r,f.r),b=capsule(p,f.p,f.d,f.r,f.r),c=capsule(p,f.d,f.t,f.r,f.r*.93); D d=smin(smin(a,b,.004),c,.004);
    if(d<.02){ if(det){ d+=.0006*fbm(p*140+V(i*9),3); D g=std::fabs(p.z-f.p.z); // sidewall seam
        d+=.0007*std::exp(-std::pow((g-f.r*.72)/.0010,2))*0; }
      // palm leather on the inner side, nylon gusset between the pads
      V n=norm(p-f.p); bool inner=dot(p-V(.004,.006,p.z),p-V(.004,.006,p.z))<.0245*.0245; D hd=h.d; D nd=smin(h.d,d,.005); if(d<hd){h.m=inner?PALM:NYLON;h.aux=1;} h.d=nd; }
  }
  { D a=capsule(p,T1,T2,TR+.001,TR),b=capsule(p,T2,T3,TR,TR*.95); D d=smin(a,b,.004); if(d<.02){ if(det)d+=.0007*fbm(p*130+V(41),3); D hd=h.d; D nd=smin(h.d,d,.007); if(d<hd){h.m=PALM;h.aux=1;} h.d=nd; } }
  { D g=rrect(p.y,p.x,.0156+.0085,.0106+.0040,.010); D fl=smax(g,std::fabs(p.z)-.0455,.006); if(det)fl+=.0006*fbm(p*120,3); if(p.y>-.0)addS(h,fl,PALM,.005); }
  // stay clear of the shaft, squeezed on to it
  D shaft=rrect(p.y,p.x,.0156,.0106,.0066); h.d=smax(h.d,-shaft,.002);
  // ---- armour
  for(int i=0;i<4;i++)for(int k=0;k<3;k++)pad(h,FP[i][k],p,FH[i][k],k==2?.0060:.0064,det,i*3+k+1,true,ROLL,k==2?.002:.0035);
  for(int k=0;k<2;k++)pad(h,TP[k],p,TH[k],.0070,det,20+k,true,ROLL,.0035);
  { // four rolls across the back
    static const D ry[4]={.0085,-.0165,-.0415,-.0665}, rx[4]={.0425,.0445,.0445,.0420}, hz[4]={.0505,.0530,.0530,.0495}, tl[4]={.18,.04,-.02,-.10};
    for(int i=0;i<4;i++){ V c=q-V(rx[i],ry[i],0); D ca=std::cos(tl[i]),sa=std::sin(tl[i]); Fr f; f.o=V(rx[i],ry[i],-.0005); f.x=V(ca,sa,0); f.y=V(-sa,ca,0); f.z=V(0,0,1); pad(h,f,q,V(.0110,.0121,hz[i]),.0088,det,30+i,true,ROLL,.0035); } }
  { // side guard on the outer edge of the hand and at the thumb root
    Fr f; f.o=V(.0225,-.030,-.0500); f.x=norm(V(.25,0,-1)); f.y=V(0,1,0); f.z=cross(f.x,f.y); pad(h,f,p,V(.0065,.040,.0135),.0060,det,40,true,ROLL,.003);
    V a=T0*.55+T1*.45; Fr g; V y=norm(T1-V(.022,-.070,.020)); V x=norm(V(-.15,-.75,.62)); x=norm(x-y*dot(x,y)); g.o=(V(.022,-.070,.020)+T1)*.5+x*.0165+y*-.003; g.x=x;g.y=y;g.z=cross(x,y); pad(h,g,p,V(.0070,.0205,.0170),.0065,det,41,true,ROLL,.003); }
  // ---- cuff: lining shell, segmented pads, bound edge, laces on the palm side
  { V c=p-V(.0225,0,0); D t=clampd((WY-.004-p.y)/.100,-.2,1.12); D fl=t*t*.6+t*.4; D cx=.0315+.0215*fl, cz=.0420+.0225*fl; c.x-=.004*fl;
    D ang=std::atan2(c.z/cz,c.x/cx); D rad=std::hypot(c.x/cx,c.z/cz); D g=std::hypot(c.x/(cx*cx),c.z/(cz*cz)); D el=rad>1e-6?rad*(rad-1)/max(g,1e-6):-cx; // signed distance to the ellipse
    D yy=p.y; D L0=WY+.002,L1=WY-.098;
    if(yy<WY+.03&&el<.05&&el>-.06){
      D wob=det?.0014*fbm(p*45+V(3),3):.0; 
      D shell=max(std::fabs(el+.001+wob)-.0022,max(yy-(L0+.004),L1-yy)); D hd=h.d; h.d=smin(h.d,shell,.006); if(shell<hd){h.m=el<-.001?LINING:NYLON;h.aux=1;}
      // pads: rows along Y, wrapping round the back; gaps between
      static const D cy[3]={-.0150,-.0455,-.0790}, hy[3]={.0140,.0148,.0170}, th[3]={.0060,.0066,.0085};
      D s=ang*(cx+cz)*.5; // arc length from the dorsal centre
      for(int i=0;i<3;i++){ D lim=(i==2?2.18:1.98)*(cx+cz)*.5; Fr f; f.o=V(th[i]-.0012,WY+cy[i],0); f.x=V(1,0,0);f.y=V(0,1,0);f.z=V(0,0,1); D halfs=lim*.333-.0006;
        for(int k=-1;k<=1;k++){ D sc=k*lim*.667; pad(h,f,V(el,yy,s-sc),V(th[i],hy[i],halfs),.0058,det,50+i*3+k+1,true,ROLL,.003); } }
      D rim=std::hypot(el-.0005,yy-L1)-.0043; if(det)rim+=.00025*std::sin(s*1500)+.0004*fbm(p*150,2); add(h,rim,BIND,.002);
      // laces zig-zagging over the palm-side vent
      D sp=(ang>0?ang-M_PI:ang+M_PI)*(cx+cz)*.5; D ve=std::fabs(sp)-.0045; if(ve<.004&&yy<WY-.012){ h.d=smax(h.d,-(max(ve,-(el+.012))),.002); }
      if(std::fabs(sp)<.03&&yy<WY&&yy>L1){ for(int k=0;k<5;k++){ D y0=WY-.020-k*.016; for(int s2=-1;s2<=1;s2+=2){ V a(.0030,y0,-.016*s2),b(.0030,y0-.016,.016*s2); D l=capsule(V(el,yy,sp),a,b,.0017,.0017); if(det)l+=.0002*std::sin((sp*s2+yy)*2600); add(h,l,LACE,.001);} } }
    } }
  // ---- topstitching: pairs of thread rows on the palm and cuff rim
  if(det==1&&h.d<.004){
    if(h.m==PALM||h.m==NYLON){ // seam where palm leather meets the back
      D e=std::fabs(q.x-.0215); if(e<.003&&p.y<.02&&p.y>-.078){ D run=p.y+p.z; D st=std::hypot(q.x-.0195,h.d); D m=.5+.5*std::cos(run*2*M_PI/.0036); if(st<.0009&&m>.25){h.m=STITCH;h.d-=.0004*m;h.aux=0;} h.d+=.0005*std::exp(-std::pow((q.x-.0215)/.0006,2)); } }
  }
  if(det==2){ D s=rrect(p.y,p.x,.0150,.0100,.0066); add(h,max(s,std::fabs(p.z-.05)-.18),NM-1); }
  return h;
}
#include "api.inc"
