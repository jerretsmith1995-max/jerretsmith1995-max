// Exposure metering, the HDR resolve, lens optics + film curve, and the display-space finish.
import { COMMON, DEPTH } from './common.glsl.js';
import { TONEMAP } from './grade.js';

// 1x1: r = adapted auto-exposure in stops, g = how much of the sun disc is visible, b = metered level.
export const METER = COMMON + `
uniform sampler2D tSrc, tScene, tPrev; uniform float uExposure, uKey, uStrength, uRange, uAlpha, uAlphaSun; uniform vec4 uSun; uniform float uSunLum; in vec2 vUv; out vec4 o;
void main(){
  float s = 0., w = 0.;
  for (int y=0; y<9; y++) for (int x=0; x<16; x++){
    vec2 p = (vec2(float(x), float(y))+.5)/vec2(16., 9.);
    vec2 q = p - vec2(.5,.45); float k = .25 + exp(-dot(q,q)*5.);
    s += k*clamp(log2(max(luma(texture(tSrc, p).rgb)*uExposure, 1e-4)), -8., 3.); w += k;
  }
  float ev = s/w, target = clamp((uKey - ev)*uStrength, -uRange, uRange), sun = 0.;
  if (uSun.w > 0.) for (int i=0; i<16; i++){
    float r = sqrt((float(i)+.5)/16.)*uSun.w, a = float(i)*2.39996323; vec2 p = uSun.xy + vec2(cos(a)*uSun.z, sin(a))*r;
    if (p.x > 0. && p.y > 0. && p.x < 1. && p.y < 1.) sun += smoothstep(uSunLum*.15, uSunLum, luma(sane(textureLod(tScene, p, 0.).rgb)));
  }
  vec4 prev = texelFetch(tPrev, ivec2(0), 0); if (badf(prev.r) || badf(prev.g)) prev = vec4(0.);
  o = vec4(mix(prev.r, target, uAlpha), mix(prev.g, sun/16., uAlphaSun), ev, 1.);
}`;

// Full res: NaN and firefly repair, contact AO, light shafts.
export const RESOLVE = COMMON + DEPTH + `
uniform sampler2D tSrc, tAo, tShaft; uniform float uExposure, uAoK, uShaftK, uShaftDist; uniform vec3 uShaftTint; in vec2 vUv; out vec4 o;
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy), mx = ivec2(uRes)-1;
  vec3 c = texelFetch(tSrc, p, 0).rgb, a = texelFetch(tSrc, max(p-ivec2(1,0), ivec2(0)), 0).rgb, b = texelFetch(tSrc, min(p+ivec2(1,0), mx), 0).rgb, d = texelFetch(tSrc, max(p-ivec2(0,1), ivec2(0)), 0).rgb, e = texelFetch(tSrc, min(p+ivec2(0,1), mx), 0).rgb;
  a = sane(a); b = sane(b); d = sane(d); e = sane(e);
  if (bad3(c)) c = (a+b+d+e)*.25; c = clamp(c, 0., HDR_MAX);
  // A lone pixel may sparkle, but only so far beyond its brightest neighbour.
  float top = max(max(luma(a), luma(b)), max(luma(d), luma(e)))*6. + 3./uExposure, l = luma(c); if (l > top) c *= top/l;
  float z = distAt(vUv);
  if (uAoK > 0. && z < 60.) {
    vec2 hp = vUv*vec2(textureSize(tAo, 0)) - .5; ivec2 hb = ivec2(floor(hp)), hm = textureSize(tAo, 0)-1; vec2 f = hp-floor(hp); float s = 0., w = 0.;
    for (int i=0; i<4; i++){ ivec2 k = ivec2(i&1, i>>1); vec2 t = texelFetch(tAo, clamp(hb+k, ivec2(0), hm), 0).rg;
      float q = (k.x==1 ? f.x : 1.-f.x)*(k.y==1 ? f.y : 1.-f.y)/(1e-3 + abs(t.g-z)/z); s += t.r*q; w += q; }
    float ao = w > 0. ? s/w : 1.;
    // Occlusion belongs to skylight: ease off where direct light or a reflection dominates, and let bright albedo bounce.
    float k = uAoK*(1. - .65*smoothstep(.25, 1.6, luma(c)*uExposure));
    vec3 alb = clamp(c*uExposure*1.5, .04, .85), av = vec3(mix(1., ao, k));
    c *= max(av, ((av*(2.0404*alb-.3324) + (.6417-4.7951*alb))*av + (2.7552*alb+.6903))*av);
  }
  if (uShaftK > 0.) c += texture(tShaft, vUv).rgb*uShaftTint*uShaftK*(1.-exp(-z/uShaftDist));
  o = vec4(sane(c), 1.);
}`;

export const DISPLAY_VERT = `
in vec3 position; out vec2 vUv; flat out vec2 vMeter; uniform sampler2D tMeter; uniform float uExposure;
void main(){ vUv = position.xy*.5+.5; vec4 m = texelFetch(tMeter, ivec2(0), 0); vMeter = vec2(uExposure*exp2(m.r), m.g); gl_Position = vec4(position.xy, 0., 1.); }`;
export const DISPLAY = COMMON + TONEMAP + `
uniform sampler2D tHdr, tBloom, tWide, tFrost; uniform float uBloom, uAspect, uVig, uFrost, uDither; uniform vec4 uSun; uniform vec3 uSunTint; in vec2 vUv; flat in vec2 vMeter; out vec4 o;
// Seven straight blades: fourteen fine spikes of uneven length, a small core, and three barely-there internal reflections.
vec3 glare(vec2 uv){
  vec2 asp = vec2(uAspect, 1.), d = (uv-uSun.xy)*asp; float r = length(d) + 1e-4, a = atan(d.y, d.x);
  float len = .55 + .28*cos(a*3.+1.3) + .17*cos(a*5.-.6), sp = pow(abs(cos(a*7.+.35)), mix(18., 160., clamp(r*7., 0., 1.)));
  vec3 f = exp(-r*vec3(15.5,17.,18.5)/max(len, .15))*sp*.55*smoothstep(0., .02, r);
  f += vec3(1.,.96,.9)*(.0016/(r*r+.0022) + .035*exp(-r*5.));
  vec2 ax = (.5-uSun.xy)*asp;
  for (int i=0; i<3; i++){
    float k = i==0 ? .62 : i==1 ? 1.45 : 1.9, R = i==0 ? .018 : i==1 ? .035 : .085; vec2 g = (uv-uSun.xy)*asp - ax*k; 
    float t = atan(g.y, g.x)*7./6.2831853, m = cos((fract(t)-.5)*6.2831853/7.)*length(g), e = smoothstep(R, R*.86, m)*(.35+.65*smoothstep(R*.3, R, m));
    f += e*(i==0 ? vec3(.9,.6,.3) : i==1 ? vec3(.3,.75,.6) : vec3(.35,.4,.8))*.011;
  }
  return f;
}
void main(){
  vec3 c = sane(texture(tHdr, vUv).rgb), bl = texture(tBloom, vUv).rgb; c = mix(c, bl, uBloom);
  if (uFrost > 0.) { float f = texture(tFrost, vUv).r; f = smoothstep(1.-uFrost*.8, 1.12-uFrost*.45, f); vec3 wd = texture(tWide, vUv).rgb; c = mix(c, wd*1.08 + luma(wd)*.05, f*.62); }
  vec2 q = (vUv-.5)*vec2(uAspect, 1.); float r2 = dot(q,q)/(uAspect*uAspect*.25+.25), v = 1./(1.+uVig*r2); c *= v*v*vMeter.x;
  if (uSun.w > 0. && vMeter.y > .003) c += glare(vUv)*uSunTint*vMeter.y;
  c = film(c);
#ifdef DITHER
  c += (ign(gl_FragCoord.xy + uDither*3.7)-.5)/255.;
#endif
  o = vec4(c, dot(c, vec3(.299,.587,.114)));
}`;

// FXAA (after Timothy Lottes' quality preset): luma in alpha.
export const FXAA = `
vec4 fxaa(sampler2D t, vec2 uv, vec2 px){
  vec4 M = textureLod(t, uv, 0.); float m = M.a;
  float n = textureLod(t, uv+vec2(0.,px.y), 0.).a, s = textureLod(t, uv-vec2(0.,px.y), 0.).a, e = textureLod(t, uv+vec2(px.x,0.), 0.).a, w = textureLod(t, uv-vec2(px.x,0.), 0.).a;
  float hi = max(max(max(n,s),max(e,w)),m), lo = min(min(min(n,s),min(e,w)),m), rg = hi-lo;
  if (rg < max(.035, hi*.11)) return M;
  float nw = textureLod(t, uv+vec2(-px.x,px.y), 0.).a, ne = textureLod(t, uv+px, 0.).a, sw = textureLod(t, uv-px, 0.).a, se = textureLod(t, uv+vec2(px.x,-px.y), 0.).a;
  float eh = abs(nw+sw-2.*w) + 2.*abs(n+s-2.*m) + abs(ne+se-2.*e), ev = abs(nw+ne-2.*n) + 2.*abs(w+e-2.*m) + abs(sw+se-2.*s);
  bool hz = eh >= ev; float a = hz ? s : w, b = hz ? n : e, ga = abs(a-m), gb = abs(b-m), st = hz ? px.y : px.x;
  float sub = clamp(abs((2.*(n+s+e+w) + nw+ne+sw+se)/12. - m)/rg, 0., 1.); sub = smoothstep(0., 1., sub); sub = sub*sub*.6;
  if (ga >= gb) st = -st; float lm = .5*(m + (ga >= gb ? a : b)), gs = max(ga, gb)*.25; bool ml = m < lm;
  vec2 pc = uv, dr = hz ? vec2(px.x,0.) : vec2(0.,px.y); if (hz) pc.y += st*.5; else pc.x += st*.5;
  vec2 p0 = pc-dr, p1 = pc+dr; float d0 = 0., d1 = 0.; bool f0 = false, f1 = false; float k = 1.;
  for (int i=0; i<FXAA_STEPS; i++){
    if (!f0) { d0 = textureLod(t, p0, 0.).a - lm; f0 = abs(d0) >= gs; if (!f0) p0 -= dr*k; }
    if (!f1) { d1 = textureLod(t, p1, 0.).a - lm; f1 = abs(d1) >= gs; if (!f1) p1 += dr*k; }
    if (f0 && f1) break; k = i < 3 ? 1.5 : i < 6 ? 2. : 4.;
  }
  float l0 = hz ? uv.x-p0.x : uv.y-p0.y, l1 = hz ? p1.x-uv.x : p1.y-uv.y; bool nr = l0 < l1; float of = .5 - min(l0,l1)/(l0+l1);
  if (((nr ? d0 : d1) < 0.) == ml) of = 0.; of = max(of, sub);
  if (hz) uv.y += of*st; else uv.x += of*st;
  return textureLod(t, uv, 0.);
}`;
export const AA = COMMON + `#define FXAA_STEPS 9\n` + FXAA + `
uniform sampler2D tLdr; in vec2 vUv; out vec4 o; void main(){ o = fxaa(tLdr, vUv, 1./vec2(textureSize(tLdr, 0))); }`;

export const FINISH = COMMON + `#define FXAA_STEPS 6\n` + FXAA + `
uniform sampler2D tLdr; uniform vec2 uOut; uniform float uSeed, uGrain, uSharp, uCa, uGrainSize; in vec2 vUv; out vec4 o;
uvec3 pcg(uvec3 v){ v=v*1664525u+1013904223u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; v^=v>>16u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; return v; }
vec3 rnd(vec2 p){ uvec3 h = pcg(uvec3(uvec2(ivec2(p)+4096), uint(uSeed))); return (vec3(h & 0xffffu) + vec3(h >> 16u))/65535. - 1.; }
vec3 at(vec2 uv){ return textureLod(tLdr, uv, 0.).rgb; }
#ifdef UPSCALE
vec3 base(vec2 uv, vec2 sz){ // Catmull-Rom in five fetches, limited to the local range so it cannot ring
  vec2 p = uv*sz, c = floor(p-.5)+.5, f = p-c, w0 = f*(-.5+f*(1.-.5*f)), w1 = 1.+f*f*(-2.5+1.5*f), w2 = f*(.5+f*(2.-1.5*f)), w3 = f*f*(-.5+.5*f), w12 = w1+w2;
  vec2 a = (c-1.)/sz, m = (c+w2/w12)/sz, z = (c+2.)/sz;
  vec4 r = vec4(at(vec2(m.x,a.y)),1.)*w12.x*w0.y + vec4(at(vec2(a.x,m.y)),1.)*w0.x*w12.y + vec4(at(m),1.)*w12.x*w12.y + vec4(at(vec2(z.x,m.y)),1.)*w3.x*w12.y + vec4(at(vec2(m.x,z.y)),1.)*w12.x*w3.y;
  vec2 h = 1./sz; vec3 q = at(c*h), s = at((c+vec2(1.,0.))*h), t = at((c+vec2(0.,1.))*h), u = at((c+1.)*h);
  return clamp(r.rgb/r.a, min(min(q,s),min(t,u)), max(max(q,s),max(t,u)));
}
#endif
void main(){
  vec2 sz = vec2(textureSize(tLdr, 0)), px = 1./sz; vec3 c;
#ifdef CHEAP
  c = fxaa(tLdr, vUv, px).rgb;
#else
  #ifdef UPSCALE
  c = base(vUv, sz);
  #else
  c = at(vUv);
  #endif
  vec3 a = at(vUv+vec2(0.,px.y)), b = at(vUv-vec2(0.,px.y)), d = at(vUv+vec2(px.x,0.)), e = at(vUv-vec2(px.x,0.));
  // Contrast-adaptive sharpening (after AMD CAS): strong on texture, nothing where the range is already used up.
  vec3 mn = min(c, min(min(a,b),min(d,e))), mx = max(c, max(max(a,b),max(d,e)));
  float am = sqrt(clamp(min(mn.g, 1.-mx.g)/max(mx.g, 1e-3), 0., 1.)), w = -am*uSharp;
  c = clamp((c + (a+b+d+e)*w)/(1.+4.*w), 0., 1.);
  vec2 q = vUv-.5; float r2 = dot(q,q); 
  if (uCa > 0. && r2 > .06) { vec2 s = q*(r2-.06)*uCa; c.r += at(vUv+s).r - at(vUv).r; c.b += at(vUv-s).b - at(vUv).b; }
#endif
  float l = clamp(dot(c, vec3(.299,.587,.114)), 0., 1.), g = uGrain*(.30 + 1.15*sqrt(l*(1.-l)))*(1.-.45*l);
  // Grain is a touch larger than a pixel on dense screens; mostly shared between layers with a little colour.
  vec2 gp = gl_FragCoord.xy/uGrainSize, gf = fract(gp); vec3 n = rnd(gp); 
  if (uGrainSize > 1.05) { vec2 gi = floor(gp); n = mix(mix(rnd(gi), rnd(gi+vec2(1.,0.)), gf.x), mix(rnd(gi+vec2(0.,1.)), rnd(gi+1.), gf.x), gf.y)*1.35; }
  c += mix(vec3(n.g), n, .35)*g;
  c += rnd(gl_FragCoord.xy + 911.)/255.;
  o = vec4(c, 1.);
}`;

// Ice ferns creeping in from the rim, drawn once into a small texture.
export const FROST = COMMON + `
in vec2 vUv; out vec4 o;
float h2(vec2 p){ p = fract(p*vec2(.1031,.1030)); p += dot(p, p.yx+33.33); return fract((p.x+p.y)*p.x); }
float vn(vec2 p){ vec2 i = floor(p), f = p-i; f = f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1.,0.)),f.x), mix(h2(i+vec2(0.,1.)),h2(i+1.),f.x), f.y); }
void main(){
  vec2 q = (vUv-.5)*vec2(1.78,1.); float r = pow(pow(abs(vUv.x-.5)*2., 4.) + pow(abs(vUv.y-.5)*2., 4.), .25);
  vec2 p = q*5.; p += 1.1*vec2(vn(p*1.3+3.), vn(p*1.3+19.)); float a = atan(q.y, q.x), s = 0., k = .5;
  for (int i=0; i<5; i++){ float v = 1.-abs(vn(p)*2.-1.); s += k*v*v*v; k *= .62; p = mat2(1.62,1.18,-1.18,1.62)*p + 7.; }
  float fern = pow(1.-abs(fract(vn(vec2(a*9., r*2.))*4. + vn(q*24.)*.5)*2.-1.), 3.);
  o = vec4(clamp(smoothstep(.62, 1.05, r + (vn(q*3.)-.5)*.25)*(.45 + .5*s + .25*fern), 0., 1.));
}`;
