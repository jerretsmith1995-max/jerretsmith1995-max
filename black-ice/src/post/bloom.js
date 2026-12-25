// Progressive bloom: 13-tap downsample (Karis-weighted first step), 9-tap tent upsample, energy conserving, no threshold.
import * as THREE from 'three';
import { COMMON } from './common.glsl.js';

const DOWN = COMMON + `
uniform sampler2D tSrc; uniform vec2 uTexel; in vec2 vUv; out vec4 o;
vec3 s(float x, float y){ return
#ifdef FIRST
  sane(texture(tSrc, vUv + vec2(x,y)*uTexel).rgb); }
#else
  texture(tSrc, vUv + vec2(x,y)*uTexel).rgb; }
#endif
#ifdef FIRST
vec4 box(vec3 a, vec3 b, vec3 c, vec3 d, float w){ vec3 m = (a+b+c+d)*.25; float k = w/(1. + luma(m)*uKaris); return vec4(m*k, k); }
#endif
void main(){
  vec3 a=s(-2.,2.), b=s(0.,2.), c=s(2.,2.), d=s(-2.,0.), e=s(0.,0.), f=s(2.,0.), g=s(-2.,-2.), h=s(0.,-2.), i=s(2.,-2.);
  vec3 j=s(-1.,1.), k=s(1.,1.), l=s(-1.,-1.), m=s(1.,-1.);
#ifdef FIRST
  vec4 r = box(j,k,l,m,.5) + box(a,b,d,e,.125) + box(b,c,e,f,.125) + box(d,e,g,h,.125) + box(e,f,h,i,.125);
  o = vec4(r.rgb/max(r.a, 1e-4), 1.);
#else
  o = vec4(e*.125 + (a+c+g+i)*.03125 + (b+d+f+h)*.0625 + (j+k+l+m)*.125, 1.);
#endif
}`;
const UP = `
uniform sampler2D tSrc, tLow; uniform vec2 uTexel; uniform float uMix; in vec2 vUv; out vec4 o;
void main(){
  vec2 t = uTexel; vec3 c = texture(tLow, vUv).rgb*4.;
  c += (texture(tLow, vUv+vec2(t.x,0.)).rgb + texture(tLow, vUv-vec2(t.x,0.)).rgb + texture(tLow, vUv+vec2(0.,t.y)).rgb + texture(tLow, vUv-vec2(0.,t.y)).rgb)*2.;
  c += texture(tLow, vUv+t).rgb + texture(tLow, vUv-t).rgb + texture(tLow, vUv+vec2(t.x,-t.y)).rgb + texture(tLow, vUv+vec2(-t.x,t.y)).rgb;
  o = vec4(mix(texture(tSrc, vUv).rgb, c/16., uMix), 1.);
}`;

export function createBloom(passes, rt) {
  const first = passes.make('bloom-first', DOWN.replace('in vec2 vUv', 'uniform float uKaris; in vec2 vUv'), { tSrc: null, uTexel: new THREE.Vector2(), uKaris: 1 }, { defines: { FIRST: 1 } });
  const down = passes.make('bloom-down', DOWN, { tSrc: null, uTexel: new THREE.Vector2() });
  const up = passes.make('bloom-up', UP, { tSrc: null, tLow: null, uTexel: new THREE.Vector2(), uMix: .5 });
  let downs = [], ups = [];
  // Share of energy each octave hands to the wider ones: a tight core, then a long faint veil.
  const MIX = [.62, .60, .58, .56, .54, .52, .5];
  return {
    get mips() { return downs; },
    get wide() { return (ups[Math.min(3, ups.length - 1)] || downs[0]).texture; },
    get texture() { return (ups[0] || downs[0]).texture; },
    resize(w, h, shift, levels) {
      this.dispose();
      let x = Math.max(2, w >> shift), y = Math.max(2, h >> shift);
      for (let i = 0; i < levels && Math.min(x, y) >= 4; i++) {
        downs.push(rt(x, y, 'bloomD' + i)); x = Math.max(2, x >> 1); y = Math.max(2, y >> 1);
      }
      for (let i = 0; i < downs.length - 1; i++) ups.push(rt(downs[i].width, downs[i].height, 'bloomU' + i));
    },
    render(src, w, h, exposure) {
      first.u.tSrc.value = src; first.u.uKaris.value = exposure; first.u.uTexel.value.set(.5 / downs[0].width, .5 / downs[0].height);
      passes.draw(first, downs[0]);
      for (let i = 1; i < downs.length; i++) {
        down.u.tSrc.value = downs[i - 1].texture; down.u.uTexel.value.set(1 / downs[i - 1].width, 1 / downs[i - 1].height);
        passes.draw(down, downs[i]);
      }
      for (let i = ups.length - 1; i >= 0; i--) {
        const low = i === ups.length - 1 ? downs[i + 1] : ups[i + 1];
        up.u.tSrc.value = downs[i].texture; up.u.tLow.value = low.texture; up.u.uTexel.value.set(1 / low.width, 1 / low.height); up.u.uMix.value = MIX[i] ?? .5;
        passes.draw(up, ups[i]);
      }
    },
    dispose() { for (const t of [...downs, ...ups]) t.dispose(); downs = []; ups = []; },
  };
}
