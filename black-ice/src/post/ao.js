// Half-res ground-truth ambient occlusion with a short radius: contact darkening only. Output r = visibility, g = view distance.
import * as THREE from 'three';
import { COMMON, DEPTH } from './common.glsl.js';

const GTAO = COMMON + DEPTH + `
uniform float uRadius, uFade, uMaxPx; uniform int uSlices, uSteps; in vec2 vUv; out vec4 o;
void main(){
  ivec2 ip = ivec2(gl_FragCoord.xy)*2; ivec2 mx = ivec2(uRes)-1; ip = min(ip, mx);
  float z = viewDist(texelFetch(tDepth, ip, 0).r);
  o = vec4(1., min(z, 6e4), 0., 1.);
  if (z > uFade || z < .3) return;
  vec2 px = 1./uRes, uv = (vec2(ip)+.5)*px;
  vec3 p = viewPos(uv, z);
  float zl = viewDist(texelFetch(tDepth, max(ip-ivec2(1,0), ivec2(0)), 0).r), zr = viewDist(texelFetch(tDepth, min(ip+ivec2(1,0), mx), 0).r);
  float zd = viewDist(texelFetch(tDepth, max(ip-ivec2(0,1), ivec2(0)), 0).r), zu = viewDist(texelFetch(tDepth, min(ip+ivec2(0,1), mx), 0).r);
  vec3 dx = abs(zl-z) < abs(zr-z) ? p - viewPos(uv-vec2(px.x,0.), zl) : viewPos(uv+vec2(px.x,0.), zr) - p;
  vec3 dy = abs(zd-z) < abs(zu-z) ? p - viewPos(uv-vec2(0.,px.y), zd) : viewPos(uv+vec2(0.,px.y), zu) - p;
  vec3 n = cross(dx, dy); float nl = length(n); if (nl < 1e-12) return; n /= nl;
  vec3 v = normalize(-p);
  float pxPerM = uRes.y/(2.*uProjK.y*z), rpx = min(uRadius*pxPerM, uMaxPx), R = rpx/pxPerM;
  if (rpx < 2.) return;
  float n1 = ign(gl_FragCoord.xy), n2 = fract(n1*7.31 + ign(gl_FragCoord.yx + 17.)), vis = 0.;
  for (int s=0; s<4; s++){ if (s >= uSlices) break;
    float phi = (float(s)+n1)*PI/float(uSlices); vec2 om = vec2(cos(phi), sin(phi));
    vec3 dir = vec3(om, 0.), ortho = dir - dot(dir, v)*v, ax = normalize(cross(ortho, v));
    vec3 pn = n - ax*dot(n, ax); float ln = max(length(pn), 1e-4);
    float cn = clamp(dot(pn, v)/ln, -1., 1.), g = sign(dot(ortho, pn))*acos(cn);
    float low0 = cos(g + PI*.5), low1 = cos(g - PI*.5), h0 = low0, h1 = low1;
    for (int i=0; i<6; i++){ if (i >= uSteps) break;
      float t = (float(i)+n2)/float(uSteps); t = t*t; vec2 off = om*(t*rpx + 1.)*px;
      vec2 ua = uv+off, ub = uv-off;
      vec3 a = viewPos(ua, distAt(ua)) - p, b = viewPos(ub, distAt(ub)) - p;
      float la = max(length(a), 1e-5), lb = max(length(b), 1e-5);
      h0 = max(h0, mix(low0, dot(a, v)/la, clamp(1.4 - 1.4*la/R, 0., 1.)));
      h1 = max(h1, mix(low1, dot(b, v)/lb, clamp(1.4 - 1.4*lb/R, 0., 1.)));
    }
    float a0 = -acos(clamp(h1, -1., 1.)), a1 = acos(clamp(h0, -1., 1.));
    a0 = g + max(a0-g, -PI*.5); a1 = g + min(a1-g, PI*.5);
    vis += ln*.25*((cn + 2.*a0*sin(g) - cos(2.*a0-g)) + (cn + 2.*a1*sin(g) - cos(2.*a1-g)));
  }
  vis = clamp(vis/float(uSlices), 0., 1.);
  float k = smoothstep(uFade, uFade*.5, z)*smoothstep(.3, .6, z);
  o.r = mix(1., vis, k);
}`;
const BLUR = COMMON + `
uniform sampler2D tAo; in vec2 vUv; out vec4 o;
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy), mx = textureSize(tAo, 0)-1; vec2 c = texelFetch(tAo, p, 0).rg; float s = 0., w = 0.;
  for (int y=-2; y<=2; y++) for (int x=-2; x<=2; x++){
    vec2 t = texelFetch(tAo, clamp(p+ivec2(x,y), ivec2(0), mx), 0).rg;
    float k = exp(-abs(t.g-c.g)/(c.g*.02+.01))*((abs(x)==2||abs(y)==2) ? .5 : 1.); s += t.r*k; w += k;
  }
  o = vec4(s/max(w, 1e-4), c.g, 0., 1.);
}`;
export function createAO(passes, rt, F) {
  const gtao = passes.make('gtao', GTAO, { ...F, uRadius: .38, uFade: 45, uMaxPx: 60, uSlices: 2, uSteps: 4 });
  const blur = passes.make('ao-blur', BLUR, { tAo: null });
  let a = null, b = null;
  const near = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
  return {
    get texture() { return b.texture; }, uniforms: gtao.u,
    resize(w, h) { this.dispose(); w = Math.ceil(w / 2); h = Math.ceil(h / 2); a = rt(w, h, 'ao0', near); b = rt(w, h, 'ao1', near); },
    render(H, slices, steps) { gtao.u.uSlices.value = slices; gtao.u.uSteps.value = steps; gtao.u.uMaxPx.value = H * .07; passes.draw(gtao, a); blur.u.tAo.value = a.texture; passes.draw(blur, b); },
    dispose() { a?.dispose(); b?.dispose(); a = b = null; },
  };
}
