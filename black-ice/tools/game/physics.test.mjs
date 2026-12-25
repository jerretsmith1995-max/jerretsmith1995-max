// node tools/game/physics.test.mjs : headless checks of the puck physics.
import { PuckSim, solveShot, SUB, TUNE } from '../../src/game/physics.js';
import { RINK, PUCK } from '../../src/config.js';
let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 2 ** 32; };
let fails = 0; const ok = (c, name, info = '') => { console.log((c ? 'ok   ' : 'FAIL ') + name + ' ' + info); if (!c) fails++; };
const G = RINK.goalZ, W = RINK.goalWidth / 2, H = RINK.goalHeight, r = RINK.postRadius;
const mk = () => { const s = new PuckSim(RINK, PUCK, rnd); s.ev = []; s.hooks = { post: (w, j) => s.ev.push(w), goal: () => s.ev.push('goal'), net: (i, inside) => s.ev.push(inside ? 'net' : 'outnet'), body: (c) => s.ev.push(c.part) }; return s; };
const run = (s, t, cs, each) => { for (let i = 0; i < t / SUB; i++) { s.advance(1, cs); each?.(s); } };
const set = (s, x, y, z, vx, vy, vz) => { s.place(x, y, z); s.v.x = vx; s.v.y = vy; s.v.z = vz; s.onIce = false; };
{ // 1. nothing tunnels through a thin box or posts at 40 m/s from random directions
  let bad = 0, n = 3000; const box = { type: 'box', center: { x: 0, y: .6, z: 0 }, half: { x: .5, y: .5, z: .015 }, quaternion: { x: 0, y: 0, z: 0, w: 1 }, part: 'pad', restitution: .2 };
  for (let i = 0; i < n; i++) { const s = mk(), z = 1 + rnd() * .3, tx = (rnd() - .5) * .9, ty = .2 + rnd() * .8; set(s, (rnd() - .5) * 2, .6, z, 0, 0, 0); const t = z / 40; s.v.x = (tx - s.p.x) / t; s.v.y = (ty - s.p.y) / t; s.v.z = -40; run(s, .06, [box]); if (!s.ev.includes('pad') || s.p.z < 0) bad++; }
  ok(bad === 0, 'thin box at 40+ m/s', `${n - bad}/${n}`);
}
{ let bad = 0, n = 4000; // aimed at a post axis: must always hit
  for (let i = 0; i < n; i++) { const s = mk(), w = i % 3, tx = w === 0 ? -W : w === 1 ? W : (rnd() - .5) * 1.6, ty = w === 2 ? H : .1 + rnd(), sx = (rnd() - .5) * 8, z = G + 2 + rnd() * 3, sp = 25 + rnd() * 15; set(s, sx, .5, z, 0, 0, 0); const dx = tx - sx, dy = ty - .5, dz = G - z, L = Math.hypot(dx, dy, dz); s.v.x = dx / L * sp; s.v.y = dy / L * sp + TUNE.g * L / sp / 2; s.v.z = dz / L * sp; s.tilt = rnd() * .3; run(s, .3); if (!s.ev.some((e) => ['left', 'right', 'bar'].includes(e))) bad++; }
  ok(bad === 0, 'post/bar centre hits', `${n - bad}/${n}`);
}
{ // 2. goals: aimed shots inside the frame count exactly once; outside never
  let miss = 0, dbl = 0, false_ = 0, pen = 0, out = 0; const n = 3000, v = {};
  for (let i = 0; i < n; i++) { const s = mk(), a = { x: (rnd() - .5) * 12, y: .013, z: G + 4 + rnd() * 14 }, tx = (rnd() - .5) * 1.6, ty = .03 + rnd() * 1.1; s.place(a.x, a.y, a.z); solveShot(a, tx, ty, G, 20 + rnd() * 20, v); Object.assign(s.v, v); s.onIce = false; run(s, 2.5); const g = s.ev.filter((e) => e === 'goal').length; if (!g && !s.ev.some((e) => ['left', 'right', 'bar'].includes(e))) miss++; if (g > 1) dbl++; pen = Math.max(pen, s.maxPen); if (g && !(s.p.z < G && Math.abs(s.p.x) < W + .3 && s.p.z > G - 1.4 && s.p.y < .2)) out++; }
  ok(!miss && !dbl && !out, 'aimed shots score once and stay in', `missed ${miss} double ${dbl} escaped ${out} max net bulge ${pen.toFixed(2)} m`);
  for (let i = 0; i < n; i++) { const s = mk(), side = rnd() < .5 ? -1 : 1, a = { x: (rnd() - .5) * 16, y: .013, z: G + 4 + rnd() * 14 }; const wide = rnd() < .5; const tx = wide ? side * (W + r + .06 + rnd()) : (rnd() - .5) * 1.8, ty = wide ? rnd() * 1.5 : H + r + .07 + rnd() * .5; s.place(a.x, a.y, a.z); solveShot(a, tx, ty, G, 22 + rnd() * 18, v); Object.assign(s.v, v); s.onIce = false; run(s, 1.5); if (s.ev.includes('goal')) false_++; }
  ok(!false_, 'wide/high shots never score', `${false_}/${n}`);
}
{ // 3. from behind, side net, on top: never
  let bad = 0, n = 4000; for (let i = 0; i < n; i++) { const s = mk(), k = i % 3; let x, y = .02 + rnd() * .9, z, tx = (rnd() - .5) * 1.7, ty = .02 + rnd() * 1.1, tz = G - .1 - rnd() * .8; if (k === 0) { x = (rnd() - .5) * 4; z = G - 2 - rnd() * 2; } else if (k === 1) { x = (rnd() < .5 ? -1 : 1) * (1.5 + rnd() * 3); z = G - .1 - rnd() * .8; } else { x = (rnd() - .5) * 2; y = 2 + rnd(); z = G - rnd(); } const L = Math.hypot(tx - x, ty - y, tz - z), sp = 5 + rnd() * 35; set(s, x, y, z, (tx - x) / L * sp, (ty - y) / L * sp, (tz - z) / L * sp); run(s, 1.5); if (s.ev.includes('goal')) bad++; }
  ok(bad === 0, 'no goals through the netting from outside', `${bad}/${n}`);
}
{ // 4. half over the line is not a goal
  const s = mk(); s.place(0, PUCK.half, G - .02); s.inNet = true; run(s, .5); ok(!s.scored, 'puck on the line is no goal'); const t = mk(); t.place(0, PUCK.half, G + .5); t.v.z = -1.2; run(t, 1.5); ok(t.scored, 'slow roller over the line is a goal');
}
{ // 5. post deflection speeds
  let e = 0, n = 0; for (let i = 0; i < 400; i++) { const s = mk(); set(s, W + (rnd() - .5) * .08, .5, G + 1, 0, 0, -32); run(s, .1); if (s.ev.includes('right')) { e += Math.hypot(s.v.x, s.v.y, s.v.z); n++; } } ok(e / n > 15 && e / n < 32, 'post ping keeps pace', `${(e / n).toFixed(1)} m/s after 32`);
}
{ // 6. glide, bounce, wobble settle
  const s = mk(); s.place(0, PUCK.half, 10); s.v.z = -10; run(s, 1); ok(s.v.z < -9 && s.v.z > -9.7, 'glide loss in 1 s from 10 m/s', s.v.z.toFixed(2)); set(s, 0, 1, 5, 0, 0, -2); s.tilt = .8; s.tiltV = 6; run(s, 2.5); ok(s.tilt < .02 || Math.abs(s.tilt - Math.PI / 2) < .1, 'tumbling puck settles', s.tilt.toFixed(3)); ok(s.p.y >= PUCK.half - 1e-6 && s.p.y < .05, 'rests on the ice', s.p.y.toFixed(4));
}
{ // 7. banks contain
  let bad = 0; for (let i = 0; i < 1500; i++) { const s = mk(), a = rnd() * 6.283, v = 5 + rnd() * 30; s.place(0, PUCK.half, 0); s.v.x = Math.cos(a) * v; s.v.z = Math.sin(a) * v; run(s, 4); if (s.bankDist(s.p.x, s.p.z) > .6) bad++; } ok(bad === 0, 'banks stop ice-level pucks', `${bad}`);
}
{ // 8. carry: skating 8.5 m/s with dekes of increasing violence
  for (const [f, amp, keep] of [[1, .3, true], [1.8, .4, true], [2.4, .45, true], [6, .75, false]]) {
    const s = mk(); s.place(0, PUCK.half, 18); let lost = -1, lag = 0; s.hooks.lose = () => { lost = t; }; const c = s.carry; s.v.z = -8.5; c.on = true; c.x = c.z = 0; c.y = PUCK.half; let t = 0;
    for (; t < 3.8 && lost < 0; t += 1 / 60) { const x1 = amp * Math.sin((t + 1 / 60) * 6.283 * f) * Math.min(1, t * 2), z1 = 18 - 8.5 * (t + 1 / 60); const x0 = c.tx || 0, z0 = c.tz ?? 18; c.x = x0; c.z = z0; c.vx = (x1 - x0) * 60; c.vz = (z1 - z0) * 60; c.vy = 0; c.tx = x1; c.tz = z1; for (let i = 0; i < 4; i++) { s.advance(1); if (t > .5) lag = Math.max(lag, c.lag); } }
    ok(keep ? lost < 0 : lost >= 0, `carry ${f} Hz +-${amp} m`, keep ? `max lag ${(lag * 100).toFixed(1)} cm` : `lost at ${lost.toFixed(2)} s`);
  }
}
{ const s = mk(), cs = [{ type: 'capsule', a: { x: 0, y: .3, z: G + 1 }, b: { x: 0, y: 1.2, z: G + 1 }, r: .2, part: 'chest', restitution: .15 }], t0 = performance.now(); let n = 0; for (let i = 0; i < 300; i++) { s.place(0.1, .5, G + 8); s.v.z = -38; run(s, .5, cs); n += 120; } ok(true, 'cost', `${((performance.now() - t0) / n * 4000).toFixed(1)} us per 60 Hz frame`); }
console.log(fails ? `${fails} FAILED` : 'all passed'); process.exit(fails ? 1 : 0);
