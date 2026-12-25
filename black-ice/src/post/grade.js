// The "film stock": keyframed over tod, evaluated on the CPU into plain uniforms.
// key: log2 of the average exposed luminance the meter leans toward. wb: scene-linear white balance gains. slope/offset/power/sat: CDL after the AgX curve. sh/hi: split-tone tints. bloom, vig: optics.
import * as THREE from 'three';
const KEYS = [
  { t: 0,   ev: 0, key: -1.9, grain: 0.03, wb: [1.03, 1, .97],  power: 1.16, sat: 1.18, sh: [-.012, .000, .022], hi: [.016, .004, -.022], lift: .010, bloom: .050 },
  { t: .35, ev: 0, key: -2.1, grain: 0.032, wb: [1.02, 1, 1.00], power: 1.15, sat: 1.20, sh: [-.012, .000, .026], hi: [.016, .002, -.010], lift: .011, bloom: .055 },
  { t: .6,  ev: 0, key: -2.4, grain: 0.036, wb: [.98, 1, 1.03],  power: 1.12, sat: 1.10, sh: [-.012, .002, .022], hi: [.008, .004, -.004], lift: .012, bloom: .060 },
  { t: .85, ev: 0, key: -2.9, grain: 0.042, wb: [1.0, 1, 1.0],   power: 1.12, sat: 1.16, sh: [-.008, .002, .014], hi: [.008, .004, -.006], lift: .012, bloom: .070 },
  { t: 1,   ev: 0, key: -2.9, grain: 0.042, wb: [1.0, 1, 1.0],   power: 1.12, sat: 1.18, sh: [-.008, .002, .014], hi: [.008, .004, -.006], lift: .012, bloom: .070 },
];
export function createGrade() {
  const g = { ev: 0, wb: new THREE.Vector3(1, 1, 1), power: 1, sat: 1, sh: new THREE.Vector3(), hi: new THREE.Vector3(), lift: 0, bloom: .05, key: -2, grain: .03 };
  return Object.assign(g, {
    KEYS,
    update(tod) {
      const t = Math.min(1, Math.max(0, tod || 0)); let i = 0;
      while (i < KEYS.length - 2 && t > KEYS[i + 1].t) i++;
      const a = KEYS[i], b = KEYS[i + 1]; let k = (t - a.t) / (b.t - a.t); k = k * k * (3 - 2 * k);
      for (const f of ['ev', 'power', 'sat', 'lift', 'bloom', 'key', 'grain']) g[f] = a[f] + (b[f] - a[f]) * k;
      for (const f of ['wb', 'sh', 'hi']) g[f].set(a[f][0] + (b[f][0] - a[f][0]) * k, a[f][1] + (b[f][1] - a[f][1]) * k, a[f][2] + (b[f][2] - a[f][2]) * k);
      const l = g.wb.x * .2126 + g.wb.y * .7152 + g.wb.z * .0722; g.wb.multiplyScalar(1 / l);
      return g;
    },
  });
}
// AgX (Troy Sobotka; minimal fit by Benjamin Wrensch, MIT), then CDL and split tone on the display signal.
export const TONEMAP = `
uniform vec3 uWb, uSh, uHi; uniform float uPower, uSat, uLift;
vec3 agx(vec3 v){
  const mat3 M = mat3(.842479062253094,.0423282422610123,.0423756549057051, .0784335999999992,.878468636469772,.0784336, .0792237451477643,.0791661274605434,.879142973793104);
  v = clamp((log2(max(M*v, 1e-10)) + 12.47393)/16.5, 0., 1.);
  vec3 x2 = v*v, x4 = x2*x2;
  return clamp(15.5*x4*x2 - 40.14*x4*v + 31.96*x4 - 6.868*x2*v + .4298*x2 + .1191*v - .00232, 0., 1.);
}
vec3 film(vec3 c){
  c = agx(c*uWb);
  c = pow(c, vec3(uPower));
  float l = dot(c, vec3(.2126,.7152,.0722));
  c = l + (c-l)*uSat;
  const mat3 O = mat3(1.19687900512017,-.0528968517574562,-.0529716355144438, -.0980208811401368,1.15190312990417,-.0980434501171241, -.0990297440797205,-.0989611768448433,1.15107367264116);
  c = O*c;
  l = clamp(dot(c, vec3(.2126,.7152,.0722)), 0., 1.);
  c += uSh*(1.-l)*(1.-l)*smoothstep(0., .12, l) + uHi*l*l*(1.-l*l);
  return clamp(uLift*vec3(.75,.95,1.35) + c*(1.-uLift), 0., 1.);
}`;
