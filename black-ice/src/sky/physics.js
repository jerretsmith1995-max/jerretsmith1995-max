// CPU side of the atmosphere (Hillaire 2020 style). Transmittance and multiple-scattering tables never change, so they are
// built once in JS and uploaded; the sky-view table is marched on the GPU. Having them here too means ambient light, sun colour
// and exposure come from the same physics without any GPU readback. Lengths in km, height 0 = lake level (1320 m asl).
export const R0 = 6361.3, RT = 6461.3, LAKE = 1.32;
const RAY = [5.802e-3, 13.558e-3, 33.1e-3];     // Rayleigh scattering per km at sea level
const MIE = 1.9e-3, MIE_EXT = 2.1e-3, MIE_H = 1.3;  // very clean winter air
const OZO = [0.747e-3, 2.05e-3, 0.098e-3];     // ~345 DU, a normal boreal winter column: this is what makes blue hour blue
const STRAT = 0.8e-4;                            // stratospheric aerosol at ~19 km: the violet "purple light" after sunset
export const PHYS = { RAY, MIE, MIE_EXT, MIE_H, OZO, STRAT };
export const TW = 256, TH = 64, MW = 64, MH = 16;

const f = (x) => { const s = x.toExponential(9); return s; };
export const physGlsl = /* glsl */`
const float PI_ = 3.14159265359;
const float R0 = ${R0.toFixed(1)}, RT = ${RT.toFixed(1)};
const vec3 B_RAY = vec3(${RAY.map(f)}), B_OZO = vec3(${OZO.map(f)});
const float B_MIE = ${f(MIE)}, B_MIEX = ${f(MIE_EXT)}, B_STRAT = ${f(STRAT)};
// x rayleigh, y mie, z ozone, w stratospheric aerosol
vec4 airDensity(float h) { float a = h + ${LAKE}; float s = (a - 19.0) / 4.5;
  return vec4(exp(-a / 8.0), exp(-a / ${MIE_H.toFixed(2)}), max(0.0, 1.0 - abs(a - 25.0) / 15.0), exp(-s * s)); }
vec2 transUv(float r, float mu) { // Bruneton mapping, rays that miss the ground
  float H = sqrt(RT * RT - R0 * R0), rho = sqrt(max(r * r - R0 * R0, 0.0));
  float d = max(-r * mu + sqrt(max(r * r * (mu * mu - 1.0) + RT * RT, 0.0)), 0.0);
  float d0 = RT - r, d1 = rho + H;
  return vec2((d - d0) / max(d1 - d0, 1e-3), rho / H) * vec2(${(1 - 1 / TW).toFixed(6)}, ${(1 - 1 / TH).toFixed(6)}) + vec2(${(.5 / TW).toFixed(6)}, ${(.5 / TH).toFixed(6)});
}
vec3 transTo(sampler2D lut, float r, float mu) { return texture(lut, transUv(r, mu)).rgb; }
// Sunlight reaching radius r, with the planet's shadow (soft over the solar disc plus refraction smear).
vec3 sunTrans(sampler2D lut, float r, float mu) {
  float q = R0 / r, muH = -sqrt(max(1.0 - q * q, 0.0));
  return transTo(lut, r, max(mu, muH)) * smoothstep(-0.0048, 0.0048, mu - muH);
}
vec2 multiUv(float h, float mus) { float x = sign(mus) * sqrt(abs(mus)); return vec2((x * 0.5 + 0.5) * ${(1 - 1 / MW).toFixed(6)} + ${(.5 / MW).toFixed(6)}, sqrt(clamp(h / 100.0, 0.0, 1.0)) * ${(1 - 1 / MH).toFixed(6)} + ${(.5 / MH).toFixed(6)}); }
float phaseR(float c) { return 0.0596831 * (1.0 + c * c); }
float phaseHG(float c, float g) { float g2 = g * g; return 0.0795775 * (1.0 - g2) / pow(max(1.0 + g2 - 2.0 * g * c, 1e-4), 1.5); }
float phaseM(float c) { return mix(phaseHG(c, 0.78), phaseHG(c, 0.2), 0.12); }
`;

const dens = (h, o) => { const a = h + LAKE, s = (a - 19) / 4.5; o[0] = Math.exp(-a / 8); o[1] = Math.exp(-a / MIE_H); o[2] = Math.max(0, 1 - Math.abs(a - 25) / 15); o[3] = Math.exp(-s * s); return o; };
const ext = (d, i) => RAY[i] * d[0] + MIE_EXT * d[1] + OZO[i] * d[2] + STRAT * d[3];
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const HH = Math.sqrt(RT * RT - R0 * R0);

export class Physics {
  constructor() {
    const D = [0, 0, 0, 0];
    const T = this.T = new Float32Array(TW * TH * 4);
    for (let j = 0; j < TH; j++) for (let i = 0; i < TW; i++) {
      const rho = j / (TH - 1) * HH, r = Math.sqrt(rho * rho + R0 * R0), d0 = RT - r, d1 = rho + HH, d = d0 + i / (TW - 1) * (d1 - d0);
      const mu = d < 1e-6 ? 1 : clamp((HH * HH - rho * rho - d * d) / (2 * r * d), -1, 1);
      let a = 0, b = 0, c = 0; const n = 48;
      for (let k = 0; k < n; k++) {
        const u0 = k / n, u1 = (k + 1) / n, t0 = u0 * u0 * d, t1 = u1 * u1 * d, t = (t0 + t1) / 2, dt = t1 - t0; // denser near the start
        dens(Math.sqrt(r * r + t * t + 2 * r * mu * t) - R0, D); a += ext(D, 0) * dt; b += ext(D, 1) * dt; c += ext(D, 2) * dt;
      }
      const o = (j * TW + i) * 4; T[o] = Math.exp(-a); T[o + 1] = Math.exp(-b); T[o + 2] = Math.exp(-c); T[o + 3] = 1;
    }
    const M = this.M = new Float32Array(MW * MH * 4), N = 40, S = 14, s = [0, 0, 0];
    for (let j = 0; j < MH; j++) for (let i = 0; i < MW; i++) {
      const x = i / (MW - 1) * 2 - 1, mus = x * Math.abs(x), h = Math.max((j / (MH - 1)) ** 2 * 99.9, 0.02), r = R0 + h, sx = Math.sqrt(1 - mus * mus);
      const L = [0, 0, 0], F = [0, 0, 0];
      for (let k = 0; k < N; k++) {
        const y = 1 - 2 * (k + .5) / N, q = Math.sqrt(1 - y * y), ph = k * 2.399963, dx = q * Math.cos(ph);
        const g = this.march(r, y, dx, mus, sx, S, true, s);
        for (let c = 0; c < 3; c++) { L[c] += s[c] / N; F[c] += g[c] / N; }
      }
      const o = (j * MW + i) * 4; for (let c = 0; c < 3; c++) M[o + c] = L[c] / (1 - Math.min(F[c], .98)); M[o + 3] = 1;
    }
  }
  trans(r, mu, o) { // bilinear
    const rho = Math.sqrt(Math.max(r * r - R0 * R0, 0)), d = Math.max(-r * mu + Math.sqrt(Math.max(r * r * (mu * mu - 1) + RT * RT, 0)), 0), d0 = RT - r;
    const x = clamp((d - d0) / Math.max(rho + HH - d0, 1e-3), 0, 1) * (TW - 1), y = clamp(rho / HH, 0, 1) * (TH - 1);
    return this.bil(this.T, TW, TH, x, y, o);
  }
  bil(A, w, h, x, y, o) {
    const i = Math.min(x | 0, w - 2), j = Math.min(y | 0, h - 2), u = x - i, v = y - j, p = (j * w + i) * 4, q = p + w * 4;
    for (let c = 0; c < 3; c++) o[c] = (A[p + c] * (1 - u) + A[p + 4 + c] * u) * (1 - v) + (A[q + c] * (1 - u) + A[q + 4 + c] * u) * v;
    return o;
  }
  sun(h, mu, o = [0, 0, 0]) { // transmitted sunlight at height h km
    const r = R0 + Math.max(h, .01), q = R0 / r, muH = -Math.sqrt(Math.max(1 - q * q, 0)), k = sstep(-.0048, .0048, mu - muH);
    this.trans(r, Math.max(mu, muH), o); o[0] *= k; o[1] *= k; o[2] *= k; return o;
  }
  multi(h, mus, o) { return this.bil(this.M, MW, MH, (Math.sign(mus) * Math.sqrt(Math.abs(mus)) * .5 + .5) * (MW - 1), Math.sqrt(clamp(h / 100, 0, 1)) * (MH - 1), o); }
  // Radiance per unit solar irradiance along (y up, dx toward the sun's azimuth). iso: isotropic phase, for the multiple scattering table.
  march(r, y, dx, mus, sx, n, iso, L) {
    L[0] = L[1] = L[2] = 0; const F = [0, 0, 0], D = [0, 0, 0, 0], Ts = [0, 0, 0], Ms = [0, 0, 0]; let T0 = 1, T1 = 1, T2 = 1;
    const disc = r * r * (y * y - 1) + R0 * R0, hit = y < 0 && disc > 0, tm = hit ? -r * y - Math.sqrt(disc) : -r * y + Math.sqrt(Math.max(r * r * (y * y - 1) + RT * RT, 0));
    const c = dx * sx + y * mus, pr = iso ? .0795775 : .0596831 * (1 + c * c), g = .78, pm = iso ? .0795775 : .0795775 * (.88 * (1 - g * g) / Math.pow(1 + g * g - 2 * g * c, 1.5) + .12 * .96 / Math.pow(1.04 - .4 * c, 1.5));
    const TT = [T0, T1, T2];
    for (let k = 0; k < n; k++) {
      const a = k / n, b = (k + 1) / n, t0 = a * a * tm, t1 = b * b * tm, t = (t0 + t1) / 2, dt = t1 - t0;
      const rr = Math.sqrt(r * r + t * t + 2 * r * y * t), h = Math.max(rr - R0, 0), ms = clamp((r * mus + t * c) / rr, -1, 1);
      dens(h, D); this.sun(h, ms, Ts); if (!iso) this.multi(h, ms, Ms);
      for (let i = 0; i < 3; i++) {
        const sr = RAY[i] * D[0], sm = MIE * D[1] + STRAT * D[3], e = Math.max(ext(D, i), 1e-9), st = Math.exp(-e * dt), w = TT[i] * (1 - st) / e;
        L[i] += w * ((sr * pr + sm * pm) * Ts[i] + (iso ? 0 : (sr + sm) * Ms[i])); F[i] += w * (sr + sm); TT[i] *= st;
      }
    }
    if (hit) { const mg = clamp((r * mus + tm * c) / R0, -1, 1); this.sun(0, mg, Ts); for (let i = 0; i < 3; i++) L[i] += TT[i] * Ts[i] * Math.max(mg, 0) * .6 / Math.PI; }
    return F;
  }
  // Cosine-weighted mean sky radiance on an up-facing surface (= irradiance / pi), per unit solar irradiance.
  ambient(mus, o = [0, 0, 0]) {
    const sx = Math.sqrt(1 - mus * mus), s = [0, 0, 0], n = 40; o[0] = o[1] = o[2] = 0;
    for (let k = 0; k < n; k++) { const y = Math.sqrt((k + .5) / n), q = Math.sqrt(1 - y * y); this.march(R0 + .05, y, q * Math.cos(k * 2.399963), mus, sx, 20, false, s); for (let c = 0; c < 3; c++) o[c] += s[c] / n; }
    return o;
  }
}
