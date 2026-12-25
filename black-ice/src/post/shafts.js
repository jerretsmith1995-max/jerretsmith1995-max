// Light shafts: bright sky near the sun, masked by depth, smeared radially at quarter res.
import * as THREE from 'three';
import { COMMON, DEPTH } from './common.glsl.js';
const MASK = COMMON + DEPTH + `
uniform sampler2D tSrc; uniform vec2 uSun; uniform float uAspect, uCap; in vec2 vUv; out vec4 o;
void main(){
  vec2 e = 1./uRes; float s = 0.;
  s += step(9000., distAt(vUv+e*vec2(-1.,-1.))) + step(9000., distAt(vUv+e*vec2(1.,-1.))) + step(9000., distAt(vUv+e*vec2(-1.,1.))) + step(9000., distAt(vUv+e*vec2(1.,1.)));
  vec2 d = (vUv-uSun)*vec2(uAspect,1.); vec3 c = sane(texture(tSrc, vUv).rgb); c *= min(1., uCap/max(luma(c), 1e-4));
  o = vec4(c*s*.25*exp(-dot(d,d)*7.), 1.);
}`;
const RADIAL = COMMON + `
uniform sampler2D tSrc; uniform vec2 uSun; uniform float uLen; in vec2 vUv; out vec4 o;
void main(){
  vec2 st = (uSun-vUv)*uLen/8.; vec3 s = vec3(0.); float w = 0., k = 1.;
  for (int i=0; i<8; i++){ s += texture(tSrc, vUv+st*float(i)).rgb*k; w += k; k *= .93; }
  o = vec4(s/w, 1.);
}`;
export function createShafts(passes, rt, F) {
  const sun = new THREE.Vector2();
  const mask = passes.make('shaft-mask', MASK, { ...F, tSrc: null, uSun: sun, uAspect: 1, uCap: 10 });
  const radial = passes.make('shaft-radial', RADIAL, { tSrc: null, uSun: sun, uLen: .7 });
  let a = null, b = null;
  return {
    get texture() { return b.texture; },
    resize(w, h) { this.dispose(); w = Math.max(2, w >> 2); h = Math.max(2, h >> 2); a = rt(w, h, 'shaft0'); b = rt(w, h, 'shaft1'); },
    render(src, sx, sy, aspect, exposure) {
      sun.set(sx, sy); mask.u.tSrc.value = src; mask.u.uAspect.value = aspect; mask.u.uCap.value = 3 / exposure; passes.draw(mask, b);
      radial.u.tSrc.value = b.texture; radial.u.uLen.value = .75; passes.draw(radial, a);
      radial.u.tSrc.value = a.texture; radial.u.uLen.value = .75 / 8; passes.draw(radial, b);
    },
    dispose() { a?.dispose(); b?.dispose(); a = b = null; },
  };
}
