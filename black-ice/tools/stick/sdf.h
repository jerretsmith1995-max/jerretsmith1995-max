// Tiny SDF toolkit shared by the glove and blade sculpts. Units: metres.
#pragma once
#include <cmath>
#include <algorithm>
#include <cstdint>
using std::min; using std::max;
typedef double D;
struct V { D x,y,z; V(D a=0,D b=0,D c=0):x(a),y(b),z(c){} };
inline V operator+(V a,V b){return V(a.x+b.x,a.y+b.y,a.z+b.z);} inline V operator-(V a,V b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
inline V operator*(V a,D s){return V(a.x*s,a.y*s,a.z*s);} inline D dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);} inline D len(V a){return std::sqrt(dot(a,a));}
inline V norm(V a){D l=len(a);return l>1e-12?a*(1/l):V(0,1,0);} inline D clampd(D x,D a,D b){return x<a?a:x>b?b:x;}
inline D sstep(D a,D b,D x){D t=clampd((x-a)/(b-a),0,1);return t*t*(3-2*t);} inline D mixd(D a,D b,D t){return a+(b-a)*t;}
inline D smin(D a,D b,D k){D h=max(k-std::fabs(a-b),0.0)/k;return min(a,b)-h*h*k*.25;}
inline D smax(D a,D b,D k){return -smin(-a,-b,k);}
inline D capsule(V p,V a,V b,D r1,D r2){V pa=p-a,ba=b-a;D h=clampd(dot(pa,ba)/dot(ba,ba),0,1);return len(pa-ba*h)-mixd(r1,r2,h);}
inline D rbox(V p,V h,D r){V q(std::fabs(p.x)-h.x+r,std::fabs(p.y)-h.y+r,std::fabs(p.z)-h.z+r);return len(V(max(q.x,0.0),max(q.y,0.0),max(q.z,0.0)))+min(max(q.x,max(q.y,q.z)),0.0)-r;}
inline D rrect(D x,D y,D hx,D hy,D r){D qx=std::fabs(x)-hx+r,qy=std::fabs(y)-hy+r;return std::hypot(max(qx,0.0),max(qy,0.0))+min(max(qx,qy),0.0)-r;}
struct Fr{V o,x,y,z; V loc(V p)const{V d=p-o;return V(dot(d,x),dot(d,y),dot(d,z));} };
// value noise
inline D hsh(int x,int y,int z){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*2147483647u;h=(h^(h>>13))*1274126177u;h^=h>>16;return (h&0xffffff)/16777215.0*2-1;}
inline D noise(V p){int x=(int)std::floor(p.x),y=(int)std::floor(p.y),z=(int)std::floor(p.z);D fx=p.x-x,fy=p.y-y,fz=p.z-z;fx=fx*fx*fx*(fx*(fx*6-15)+10);fy=fy*fy*fy*(fy*(fy*6-15)+10);fz=fz*fz*fz*(fz*(fz*6-15)+10);
 #define L(a,b,t) ((a)+((b)-(a))*(t))
 return L(L(L(hsh(x,y,z),hsh(x+1,y,z),fx),L(hsh(x,y+1,z),hsh(x+1,y+1,z),fx),fy),L(L(hsh(x,y,z+1),hsh(x+1,y,z+1),fx),L(hsh(x,y+1,z+1),hsh(x+1,y+1,z+1),fx),fy),fz);
 #undef L
}
inline D fbm(V p,int o){D s=0,a=.5;for(int i=0;i<o;i++){s+=a*noise(p);p=p*2.03+V(17.1,3.7,9.2);a*=.5;}return s;}
struct Hit{D d; int m; D aux; };  // aux: distance to nearest seam line, for wear/dirt
