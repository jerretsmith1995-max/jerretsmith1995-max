// Sky-view table: radiance in every direction for the current sun height, marched through the CPU-built tables.
import { physGlsl } from './physics.js';
import { Pass, target } from './gpu.js';
import * as THREE from 'three';
export class SkyView {
  constructor(trans, multi) {
    this.target = target(256, 192);
    this.pass = new Pass(/* glsl */`${physGlsl}
uniform sampler2D uT, uM; uniform float uMu, uGain, uRef, uComp; uniform vec3 uTint;
void main() {
  vec2 p = clamp((vUv - 0.5 / vec2(256.0, 192.0)) / (1.0 - 1.0 / vec2(256.0, 192.0)), 0.0, 1.0);
  float az = p.x * p.x * PI_;
  float w = vUv.y * 2.0 - 1.0, k = clamp((abs(w) - 1.0 / 192.0) / (1.0 - 2.0 / 192.0), 0.0, 1.0);
  float el = sign(w) * max(k * k, 1e-7) * PI_ * 0.5;
  float y = sin(el), dx = cos(el) * cos(az), sx = sqrt(1.0 - uMu * uMu), r = R0 + 0.05;
  float c = clamp(dx * sx + y * uMu, -1.0, 1.0), disc = r * r * (y * y - 1.0) + R0 * R0;
  bool hit = y < 0.0 && disc > 0.0;
  float tm = hit ? -r * y - sqrt(disc) : -r * y + sqrt(max(r * r * (y * y - 1.0) + RT * RT, 0.0));
  float pr = phaseR(c), pm = phaseM(c); vec3 T = vec3(1.0), L = vec3(0.0);
  const int N = 48;
  for (int i = 0; i < N; i++) {
    float a = float(i) / float(N), b = float(i + 1) / float(N), t0 = a * a * tm, t1 = b * b * tm, t = 0.5 * (t0 + t1);
    float rr = sqrt(r * r + t * t + 2.0 * r * y * t), h = max(rr - R0, 0.0), ms = clamp((r * uMu + t * c) / rr, -1.0, 1.0);
    vec4 d = airDensity(h); vec3 sr = B_RAY * d.x; float sm = B_MIE * d.y + B_STRAT * d.w;
    vec3 e = max(sr + B_MIEX * d.y + B_OZO * d.z + B_STRAT * d.w, vec3(1e-9)), st = exp(-e * (t1 - t0));
    L += T * (1.0 - st) / e * ((sr * pr + sm * pm) * sunTrans(uT, rr, ms) + (sr + sm) * texture(uM, multiUv(h, ms)).rgb);
    T *= st;
  }
  if (hit) { float mg = clamp((r * uMu + tm * c) / R0, -1.0, 1.0); L += T * (sunTrans(uT, R0 + 0.01, mg) * max(mg, 0.0) + texture(uM, multiUv(0.05, mg)).rgb * 2.0) * 0.6 / PI_; }
  L *= uGain * mix(vec3(1.0), uTint, smoothstep(0.0, 0.55, y));
  float lum = dot(L, vec3(0.25, 0.55, 0.20)) + 1e-9;                 // graduated-filter style range compression: keeps the horizon coloured and the zenith readable
  L *= pow(lum / uRef, -uComp) * smoothstep(0.0, 1e-3, lum / uRef);
  outColor = vec4(min(L, vec3(6e4)), 1.0);
}`, { uT: { value: trans }, uM: { value: multi }, uMu: { value: 0 }, uGain: { value: 1 }, uRef: { value: 1 }, uComp: { value: .2 }, uTint: { value: new THREE.Vector3(1, 1, 1) } });
  }
  render(renderer, m) { const u = this.pass.uniforms; u.uMu.value = m.sunDir.y; u.uGain.value = m.gain; u.uTint.value.copy(m.tint); u.uRef.value = m.skyRef; u.uComp.value = m.comp; this.pass.render(renderer, this.target); }
}
