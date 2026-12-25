// Pure sample synthesis: every function returns Float32Array(s) at SR, so it can be rendered and measured in Node.
export const SR = 44100;
const TAU = Math.PI * 2;
export function rng(seed) { let s = seed >>> 0 || 1; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const buf = (sec) => new Float32Array(Math.ceil(sec * SR));

export function normalise(x, peak = 0.7) { let m = 1e-9; for (let i = 0; i < x.length; i++) m = Math.max(m, Math.abs(x[i])); const g = peak / m; for (let i = 0; i < x.length; i++) x[i] *= g; return x; }
export function fades(x, inS, outS) {
  const a = Math.floor(inS * SR), b = Math.floor(outS * SR), n = x.length;
  for (let i = 0; i < a && i < n; i++) x[i] *= i / a;
  for (let i = 0; i < b && i < n; i++) x[n - 1 - i] *= i / b;
  return x;
}
// One decaying partial, by recurrence (no Math.sin per sample).
function partial(x, start, f, amp, t60, phase = 0, attack = 0) {
  if (f > SR * 0.45) return;
  const i0 = Math.floor(start * SR), w = TAU * f / SR, r = Math.pow(0.001, 1 / (t60 * SR)), k = 2 * r * Math.cos(w), r2 = r * r;
  let y1 = Math.sin(phase - w) / r, y2 = Math.sin(phase - 2 * w) / r2;
  const at = attack * SR, n = Math.min(x.length, i0 + Math.floor(t60 * 1.6 * SR));
  for (let i = i0; i < n; i++) { const y = k * y1 - r2 * y2; y2 = y1; y1 = y; const j = i - i0; x[i] += y * amp * (j < at ? j / at : 1); }
}
// Filtered noise burst with a one-pole high and low cut.
function burst(x, start, dur, amp, lo, hi, rnd, attack = 0.001) {
  const i0 = Math.floor(start * SR), n = Math.floor(dur * SR), a = 1 - Math.exp(-TAU * hi / SR), b = 1 - Math.exp(-TAU * lo / SR);
  let l = 0, h = 0; const at = attack * SR;
  for (let j = 0; j < n && i0 + j < x.length; j++) {
    l += a * ((rnd() * 2 - 1) - l); h += b * (l - h);
    x[i0 + j] += (l - h) * amp * Math.exp(-6.9 * j / n) * (j < at ? j / at : 1);
  }
}

// Flexural waves in an ice sheet are dispersive: group velocity goes as sqrt(f), so a crack far away
// arrives treble first and slides down: t = K / sqrt(f). K grows with distance. That is the "pew".
function chirp(x, start, K, amp, fHi, fLo, rnd, grain = 3) {
  for (let g = 0; g < grain; g++) {
    const k = K * (1 + (g ? (rnd() - 0.5) * 0.05 : 0)), a = amp * (g ? 0.45 : 1), t0 = k / Math.sqrt(fHi), t1 = k / Math.sqrt(fLo);
    const i0 = Math.floor(start * SR), n = Math.floor((t1 - t0) * SR), ph = rnd() * TAU;
    for (let i = 0; i < n && i0 + i < x.length; i++) {
      const t = t0 + i / SR, u = i / n, f = (k / t) * (k / t);
      const env = Math.min(1, i / 60) * Math.pow(1 - u, 1.6) * (0.35 + 0.65 * Math.min(1, 900 / f)) ;
      x[i0 + i] += Math.sin(ph - TAU * k * k / t) * a * env;
    }
  }
}
// Distant song: a run of dispersive chirps from one crack running across the lake. No thump.
export function iceSong(seed, sec = 4.5) {
  const x = buf(sec), rnd = rng(seed), n = 2 + Math.floor(rnd() * 4);
  let t = 0.05, K = 4 + rnd() * 5;
  for (let i = 0; i < n; i++) {
    const a = (0.45 + rnd() * 0.55) * (i ? 0.75 : 1);
    chirp(x, t, K, a, 4200 + rnd() * 3500, 130 + rnd() * 120, rnd);
    burst(x, t, 0.03, a * 0.25, 900, 5000, rnd);
    t += 0.12 + rnd() * rnd() * 1.1; K *= 0.8 + rnd() * 0.65;
    if (t > sec - 1) break;
  }
  partial(x, 0.05, 74 + rnd() * 30, 0.25, 1.4, 0, 0.02);
  return normalise(fades(x, 0.001, 0.4), 0.7);
}
// Close boom: sub-bass plate thump, a crack, a groan that sags in pitch, then chirps running off up the lake.
export function iceBoom(seed, sec = 6.5) {
  const x = buf(sec), rnd = rng(seed), f0 = 46 + rnd() * 14;
  let ph = 0, ph2 = 0, wob = 0;
  for (let i = 0; i < x.length; i++) {
    const t = i / SR, f = 26 + (f0 - 26) * Math.exp(-t * 2.6) + 60 * Math.exp(-t * 45);
    ph += TAU * f / SR;
    let s = Math.sin(ph) * Math.exp(-t * 1.9) * Math.min(1, t / 0.004); s = Math.tanh(s * 2.2) * 0.72; // overtones so small speakers hear it
    if ((i & 255) === 0) wob += (rnd() - 0.5) * 0.5 - wob * 0.06;
    const fg = (118 + wob * 6) * Math.exp(-t * 0.35) + 24; ph2 += TAU * fg / SR;
    const ge = Math.min(1, t / 0.12) * Math.exp(-t * 1.5);
    s += (Math.sin(ph2 + 1.8 * Math.sin(ph2 * 0.5)) * 0.22 + Math.sin(ph2 * 2.76) * 0.06) * ge;
    x[i] = s;
  }
  burst(x, 0, 0.05, 0.9, 500, 7000, rnd); burst(x, 0.012, 0.5, 0.5, 60, 700, rnd);
  let t = 0.05, K = 3 + rnd() * 2;
  for (let i = 0; i < 6 && t < 3.6; i++) { chirp(x, t, K, 0.34 * Math.pow(0.8, i), 6500, 110, rnd); burst(x, t, 0.025, 0.2 * Math.pow(0.8, i), 1200, 7000, rnd); t += 0.09 + rnd() * 0.55; K *= 1.1 + rnd() * 0.35; }
  return normalise(fades(x, 0.0005, 1.2), 0.85);
}

// Goalpost: bending modes of a 60 mm steel tube, f_n ~ 356/L^2 * ((2n+1)/3)^2 Hz, each split into a beating pair.
export function postPing(seed, L, sec = 5) {
  const x = buf(sec), rnd = rng(seed), f1 = 356 / (L * L);
  for (let n = 1; n < 14; n++) {
    const f = f1 * Math.pow((2 * n + 1) / 3.011, 2) / (1 + n * n * 0.0035); if (f < 180 || f > 11000) continue;
    const c = Math.log2(f / 2300), a = Math.exp(-c * c * 0.62) * (0.7 + rnd() * 0.5), t60 = 4.6 / (1 + f / 3400), ph = rnd() * TAU;
    partial(x, 0, f, a, t60, ph); partial(x, 0, f * (1 + 0.0008 + rnd() * 0.0012), a * 0.6, t60 * 0.9, ph + 1);
  }
  burst(x, 0, 0.014, 2.2, 1500, 12000, rnd, 0.0003); partial(x, 0, 190, 0.8, 0.09);
  return normalise(fades(x, 0.0003, 0.8), 0.8);
}
// Steel target plate: plate modes, lower and denser than the post.
export function gong(seed, sec = 3.6) {
  const x = buf(sec), rnd = rng(seed), f0 = 410 + rnd() * 30, R = [1, 1.73, 2.33, 2.81, 3.91, 4.11, 5.0, 6.3, 6.71, 8.4, 10.2];
  R.forEach((r, i) => { const f = f0 * r, a = 1 / (1 + i * 0.34), t60 = 3 / (1 + f / 1900); partial(x, 0, f, a, t60, rnd() * 6); partial(x, 0, f * 1.0021, a * 0.55, t60, rnd() * 6); });
  burst(x, 0, 0.02, 2.4, 700, 9000, rnd, 0.0004); partial(x, 0, 150, 1.1, 0.16);
  return normalise(fades(x, 0.0004, 0.7), 0.8);
}
// Low body for shots and heavy hits, layered under the samples.
export function thump(seed, f = 95, sec = 0.28) {
  const x = buf(sec), rnd = rng(seed); let ph = 0;
  for (let i = 0; i < x.length; i++) { const t = i / SR; ph += TAU * (f + f * 1.6 * Math.exp(-t * 70)) / SR; x[i] = Math.sin(ph) * Math.exp(-t * 17); }
  burst(x, 0, 0.04, 0.4, 100, 1400, rnd); return normalise(fades(x, 0.0005, 0.05), 0.8);
}
// Looped noise beds, crossfaded so the seam is silent.
export function noiseLoop(seed, sec, lo, hi, grit = 0) {
  const f = Math.floor(0.25 * SR), n = Math.floor(sec * SR), y = new Float32Array(n + f), rnd = rng(seed), a = 1 - Math.exp(-TAU * hi / SR), b = 1 - Math.exp(-TAU * lo / SR);
  let l = 0, l2 = 0, h = 0, e = 1;
  for (let i = 0; i < y.length; i++) { l += a * ((rnd() * 2 - 1) - l); l2 += a * (l - l2); h += b * (l2 - h); if (grit && (i & 127) === 0) e += (1 + (rnd() * rnd() * rnd()) * grit * 6 - e) * 0.35; y[i] = (l2 - h) * e; }
  return normalise(loopify(y, f), 0.6);
}
export function loopify(y, f) {
  const n = y.length - f, x = new Float32Array(n); x.set(y.subarray(0, n));
  for (let i = 0; i < f; i++) { const u = i / f; x[i] = y[i] * Math.sin(u * Math.PI / 2) + y[n + i] * Math.cos(u * Math.PI / 2); }
  return x;
}

// Open lake impulse: a faint slap off the snow banks, silence, then separate soft-edged echoes from the mountain walls.
export function lakeImpulse(sec = 6) {
  const L = buf(sec), R = buf(sec), rnd = rng(77);
  const echo = (t, amp, width, hi, pan) => {
    const gl = Math.cos((pan + 1) * Math.PI / 4), gr = Math.sin((pan + 1) * Math.PI / 4), n = Math.floor(width * 3 * SR), i0 = Math.floor(t * SR), a = 1 - Math.exp(-TAU * hi / SR);
    let l = 0, r = 0, l2 = 0, r2 = 0; const comp = amp * Math.sqrt(9000 / hi) * 1.6;
    for (let j = 0; j < n && i0 + j < L.length; j++) {
      const s = j / SR, env = comp * Math.min(1, s / (width * 0.18)) * Math.exp(-s / (width * 0.55));
      l += a * ((rnd() * 2 - 1) - l); r += a * ((rnd() * 2 - 1) - r); l2 += a * (l - l2); r2 += a * (r - r2);
      L[i0 + j] += (l2 * 0.8 + r2 * 0.2) * env * gl; R[i0 + j] += (r2 * 0.8 + l2 * 0.2) * env * gr;
    }
  };
  echo(0.035, 0.05, 0.02, 5000, -0.2); echo(0.09, 0.03, 0.03, 4000, 0.4);
  echo(0.74, 0.30, 0.10, 2600, -0.75); echo(1.02, 0.16, 0.14, 2200, -0.35); echo(1.63, 0.24, 0.20, 1700, 0.7);
  echo(2.35, 0.16, 0.30, 1200, 0.1); echo(3.2, 0.10, 0.45, 850, -0.5); echo(4.3, 0.055, 0.6, 600, 0.5);
  echo(0.4, 0.014, 2.4, 1500, 0); // the air itself
  fades(L, 0, 1); fades(R, 0, 1); return [L, R];
}
// A smooth, dark, wide hall for the score only.
export function hallImpulse(sec = 5.5) {
  const out = []; for (let c = 0; c < 2; c++) {
    const x = buf(sec), rnd = rng(501 + c); let l = 0, l2 = 0;
    for (let i = 0; i < x.length; i++) { const t = i / SR, a = 1 - Math.exp(-TAU * (500 + 5200 * Math.exp(-t * 0.9)) / SR); l += a * ((rnd() * 2 - 1) - l); l2 += a * (l - l2); x[i] = l2 * Math.min(1, t / 0.05) * Math.pow(0.001, t / sec * 1.15); }
    out.push(fades(x, 0.01, 0.5));
  } return out;
}

// Felt piano: soft hammer, few partials, slight inharmonicity, two strings beating.
export function feltNote(midi, sec = 5) {
  const x = buf(sec), rnd = rng(900 + midi), f0 = 440 * Math.pow(2, (midi - 69) / 12), B = 0.0003 * Math.pow(2, (midi - 60) / 14), bright = Math.min(1, 700 / f0);
  for (let n = 1; n < 12; n++) {
    const f = f0 * n * Math.sqrt(1 + B * n * n); if (f > 5200) break;
    const a = Math.pow(n, -1.55) * Math.exp(-f / 1500) * (n === 1 ? 1 : 0.9), t60 = (5.2 * Math.pow(0.5, (midi - 60) / 22)) / (1 + n * 0.42);
    partial(x, 0, f, a, t60, rnd() * 0.4, 0.007); partial(x, 0, f * 1.0006, a * 0.7, t60 * 1.35, rnd() * 0.4, 0.012);
  }
  burst(x, 0, 0.07, 0.05 + 0.04 * bright, 90, 900, rnd, 0.004);
  return normalise(fades(x, 0.002, 1.2), 0.6);
}
// Bowed glass: near-sine partials with slow independent swells. Used wide and high under the aurora.
export function glassTone(midi, sec = 9) {
  const x = buf(sec), rnd = rng(1300 + midi), f0 = 440 * Math.pow(2, (midi - 69) / 12);
  for (const [r, a] of [[1, 1], [2.003, 0.22], [2.997, 0.10], [4.02, 0.05], [1.0035, 0.6]]) {
    const w = TAU * f0 * r / SR, sw = 0.13 + rnd() * 0.3, p = rnd() * TAU, k = 2 * Math.cos(w); let y1 = Math.sin(-w), y2 = Math.sin(-2 * w);
    for (let i = 0; i < x.length; i++) { const y = k * y1 - y2; y2 = y1; y1 = y; const t = i / SR; if ((i & 63) === 0) partial.e = a * (0.65 + 0.35 * Math.sin(TAU * sw * t + p)); x[i] += y * partial.e; }
  }
  return normalise(fades(x, sec * 0.35, sec * 0.5), 0.5);
}
