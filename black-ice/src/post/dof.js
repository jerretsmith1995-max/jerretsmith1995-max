// Thin-lens depth of field, half res, circular aperture. Only runs while a focus distance is set (replays, title).
import * as THREE from 'three';
import { COMMON, DEPTH } from './common.glsl.js';
const COC = `
uniform float uFocus, uAperture, uMaxCoc; // CoC radius in full-res pixels; negative = in front of the focus plane
float coc(float z){ return clamp(uAperture*(z-uFocus)/max(z, .05), -uMaxCoc, uMaxCoc); }
`;
const PRE = COMMON + DEPTH + COC + `
uniform sampler2D tSrc; uniform float uCap; in vec2 vUv; out vec4 o;
void main(){
  vec2 e = .5/uRes; vec3 s = vec3(0.); float w = 0., cm = 0.;
  for (int i=0; i<4; i++){ vec2 uv = vUv + e*vec2(float(i&1)*2.-1., float(i>>1)*2.-1.); vec3 c = texture(tSrc, uv).rgb; c *= min(1., uCap/max(luma(c), 1e-4));
    float k = coc(distAt(uv)); if (i==0 || k < cm) cm = k; s += c; w += 1.; }
  o = vec4(s/w, cm*.5);
}`;
const TILE = `
uniform sampler2D tSrc; uniform vec2 uTexel; in vec2 vUv; out vec4 o;
void main(){ float m = 0.;
  for (int y=0; y<4; y++) for (int x=0; x<4; x++) m = max(m, abs(textureLod(tSrc, vUv + (vec2(float(x),float(y))*2.-3.)*uTexel, 0.).a));
  o = vec4(m); }`;
const DILATE = `
uniform sampler2D tSrc; uniform vec2 uTexel; in vec2 vUv; out vec4 o;
void main(){ float m = 0.;
  for (int y=-2; y<=2; y++) for (int x=-2; x<=2; x++) { float t = textureLod(tSrc, vUv + vec2(float(x),float(y))*uTexel, 0.).r; m = max(m, t - max(0., length(vec2(float(x),float(y)))-1.5)*8. > 0. ? t : 0.); }
  o = vec4(m); }`;
const GATHER = COMMON + `
uniform sampler2D tSrc, tTile; uniform vec2 uTexel; uniform int uTaps; in vec2 vUv; out vec4 o;
void main(){
  vec4 c = texture(tSrc, vUv); float R = textureLod(tTile, vUv, 0.).r;
  if (R < .4) { o = vec4(c.rgb, 0.); return; }
  R = max(R, 1.); vec3 sum = c.rgb; float n = 1., nearC = 0., cc = abs(c.a), N = float(uTaps);
  for (int i=0; i<96; i++){ if (i >= uTaps) break;
    float r = sqrt((float(i)+.5)/N)*R, a = float(i)*2.39996323; vec4 s = textureLod(tSrc, vUv + vec2(cos(a), sin(a))*r*uTexel, 0.);
    float z = abs(s.a); if (s.a > c.a) z = min(z, cc*2.);
    float m = smoothstep(r-.75, r+.75, z); sum += mix(sum/n, s.rgb, m); n += 1.; if (s.a < -.4) nearC += m;
  }
  o = vec4(sum/n, clamp(nearC/N*2.2, 0., 1.));
}`;
const COMP = COMMON + DEPTH + COC + `
uniform sampler2D tSrc, tBlur; uniform vec2 uTexel; in vec2 vUv; out vec4 o;
void main(){
  vec3 c = texture(tSrc, vUv).rgb; vec2 t = uTexel*.5;
  vec4 b = (texture(tBlur, vUv+t)+texture(tBlur, vUv-t)+texture(tBlur, vUv+vec2(t.x,-t.y))+texture(tBlur, vUv+vec2(-t.x,t.y)))*.25;
  float k = max(smoothstep(.6, 2.2, abs(coc(distAt(vUv)))), b.a);
  o = vec4(mix(c, b.rgb, k), 1.);
}`;
export function createDOF(passes, rt, F) {
  const L = { uFocus: { isShared: true, ref: { value: 10 } }, uAperture: { isShared: true, ref: { value: 0 } }, uMaxCoc: { isShared: true, ref: { value: 1 } } };
  const pre = passes.make('dof-pre', PRE, { ...F, ...L, tSrc: null, uCap: 40 }), tile = passes.make('dof-tile', TILE, { tSrc: null, uTexel: new THREE.Vector2() });
  const dil = passes.make('dof-dilate', DILATE, { tSrc: null, uTexel: new THREE.Vector2() }), gather = passes.make('dof-gather', GATHER, { tSrc: null, tTile: null, uTexel: new THREE.Vector2(), uTaps: 40 });
  const comp = passes.make('dof-comp', COMP, { ...F, ...L, tSrc: null, tBlur: null, uTexel: new THREE.Vector2() });
  let a = null, b = null, t0 = null, t1 = null, w = 0, h = 0;
  return {
    materials: [pre, tile, dil, gather, comp],
    resize(W, H) { this.dispose(); w = Math.ceil(W / 2); h = Math.ceil(H / 2); },
    render(src, dst, H, focus, stop, exposure, taps) {
      if (!a) { a = rt(w, h, 'dof0'); b = rt(w, h, 'dof1'); const n = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }; t0 = rt(Math.ceil(w / 8), Math.ceil(h / 8), 'dofT0', n); t1 = rt(t0.width, t0.height, 'dofT1'); }
      const f = Math.max(.3, focus), F50 = .05, A = F50 / 2 * stop; // a 50 mm f/2 on full frame
      L.uFocus.ref.value = f; L.uAperture.ref.value = .5 * A * F50 / (f - F50) / .024 * H; L.uMaxCoc.ref.value = H * .017;
      pre.u.tSrc.value = src; pre.u.uCap.value = 30 / exposure; passes.draw(pre, a);
      tile.u.tSrc.value = a.texture; tile.u.uTexel.value.set(1 / w, 1 / h); passes.draw(tile, t0);
      dil.u.tSrc.value = t0.texture; dil.u.uTexel.value.set(1 / t0.width, 1 / t0.height); passes.draw(dil, t1);
      gather.u.tSrc.value = a.texture; gather.u.tTile.value = t1.texture; gather.u.uTexel.value.set(1 / w, 1 / h); gather.u.uTaps.value = taps; passes.draw(gather, b);
      comp.u.tSrc.value = src; comp.u.tBlur.value = b.texture; comp.u.uTexel.value.set(1 / w, 1 / h); passes.draw(comp, dst);
    },
    release() { for (const t of [a, b, t0, t1]) t?.dispose(); a = b = t0 = t1 = null; },
    dispose() { this.release(); },
  };
}
