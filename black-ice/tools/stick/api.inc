// Included after a file defines: Hit scene(V p,int detail)
static V grad(V p,int det,D e){D a=scene(p+V(e,-e,-e),det).d,b=scene(p+V(-e,-e,e),det).d,c=scene(p+V(-e,e,-e),det).d,d=scene(p+V(e,e,e),det).d;return norm(V(a-b-c+d,-a-b+c+d,-a+b-c+d));}
static D ao(V p,V n,int det){ // hemispheric cones, several scales
  V t=norm(std::fabs(n.y)<.9?cross(n,V(0,1,0)):cross(n,V(1,0,0))),b=cross(n,t);D s=0,w=0,d0=min(0.0,scene(p+n*.0002,det).d);
  for(int i=0;i<7;i++){D a=i*1.0472;V d=i==6?n:norm(n*.55+(t*std::cos(a)+b*std::sin(a))*.83);D cw=i==6?1:.6;D m=1;
    for(int k=0;k<6;k++){D r=.0009*std::pow(2.05,k);D h=scene(p+n*.0002+d*r,det).d-d0;m=min(m,clampd(h/r*1.35+.12,0,1));}
    s+=m*cw;w+=cw;}
  return s/w;}
extern "C" {
void eval(const double*P,int n,int det,float*d,int*m,float*aux){
 #pragma omp parallel for schedule(dynamic,4096)
 for(int i=0;i<n;i++){Hit h=scene(V(P[3*i],P[3*i+1],P[3*i+2]),det);d[i]=h.d;m[i]=h.m;aux[i]=h.aux;}}
void grid(double ox,double oy,double oz,double s,int nx,int ny,int nz,int det,float*d){
 #pragma omp parallel for schedule(dynamic,1)
 for(int i=0;i<nx;i++)for(int j=0;j<ny;j++)for(int k=0;k<nz;k++)d[((size_t)i*ny+j)*nz+k]=scene(V(ox+i*s,oy+j*s,oz+k*s),det).d;}
// project texel positions onto the detailed surface along n; returns normal, ao, material, curvature, seam distance and hit position
void bake(const double*P,const double*N,int n,double range,float*oN,float*oAO,int*oM,float*oC,float*oS,float*oP){
 #pragma omp parallel for schedule(dynamic,512)
 for(int i=0;i<n;i++){V nn=norm(V(N[3*i],N[3*i+1],N[3*i+2]));V o=V(P[3*i],P[3*i+1],P[3*i+2]);D t=range;V p=o+nn*t;bool ok=false;
  for(int k=0;k<48;k++){D d=scene(p,1).d;if(d<2e-5){ok=true;break;}t-=d*.8;p=o+nn*t;if(t<-range)break;}
  if(!ok){p=o;D d=scene(p,1).d;p=p-grad(p,1,1e-4)*d;}
  Hit h=scene(p,1);V g=grad(p,1,1.2e-4);D e=.0022;V T=norm(cross(g,std::fabs(g.y)<.9?V(0,1,0):V(1,0,0))),B=cross(g,T);
  D c=(scene(p+T*e,0).d+scene(p-T*e,0).d+scene(p+B*e,0).d+scene(p-B*e,0).d-4*scene(p,0).d)/(e);
  oN[3*i]=g.x;oN[3*i+1]=g.y;oN[3*i+2]=g.z;oAO[i]=ao(p,g,0);oM[i]=h.m;oC[i]=c;oS[i]=h.aux;oP[3*i]=p.x;oP[3*i+1]=p.y;oP[3*i+2]=p.z;}}
// quick raymarched preview: cam pos, target, up, fov(deg), rgb per material
void render(const double*c,const double*tg,const double*up,double fov,int W,int H,const double*pal,int det,uint8_t*out){
 V o(c[0],c[1],c[2]),f=norm(V(tg[0],tg[1],tg[2])-o),r=norm(cross(f,V(up[0],up[1],up[2]))),u=cross(r,f);D k=std::tan(fov*M_PI/360);V L=norm(r*-.5+u*.8-f*.45);
 #pragma omp parallel for schedule(dynamic,4)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){V d=norm(f+r*((2*(x+.5)/W-1)*k*W/H)+u*((1-2*(y+.5)/H)*k));D t=max(0.0,len(o-V(tg[0],tg[1],tg[2]))-.3);bool hit=false;V p;
  for(int i=0;i<140;i++){p=o+d*t;D h=scene(p,det).d;if(h<8e-5){hit=true;break;}t+=h*.75;if(t>2)break;}
  D col[3]={.42,.5,.6};if(hit){Hit h=scene(p,det);V n=grad(p,det,1.5e-4);D a=ao(p,n,0);D nl=max(0.0,dot(n,L));D sh=1,tt=.002;for(int i=0;i<40&&nl>0;i++){D q=scene(p+n*.0004+L*tt,0).d;sh=min(sh,9*q/tt);if(sh<.01||tt>.3)break;tt+=max(q*.9,.0008);}sh=clampd(sh,0,1);
   V hv=norm(L-d);D sp=std::pow(max(0.0,dot(n,hv)),24)*.12*sh;D rim=std::pow(1-max(0.0,-dot(n,d)),4)*.12*a;for(int q=0;q<3;q++)col[q]=pal[h.m*3+q]*(nl*sh*2.1*(q==0?1.05:q==1?.98:.88)+a*(.32+.18*n.y)*(q==2?1.25:1))+sp+rim;}
  for(int q=0;q<3;q++)out[(y*W+x)*3+q]=(uint8_t)(255*std::pow(clampd(col[q]/(1+.15*col[q]),0,1),1/2.2));}}
}
