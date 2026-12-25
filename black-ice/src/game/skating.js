// Edge-based skating: momentum rotates onto the blades' heading with limited grip instead of steering like a car.
import { clamp, lerp, sat, sstep, damp, wrap, Spring } from './util.js';
export const SKATE = { top: 9.45, accel: 6.6, grip: 9.4, maxTurn: 4.2, bleed: 0.085, glideA: 0.13, glideB: 0.0125, stop: 11.5, plow: 5.5, back: 2.8, margin: 0.55 };
const { hypot, abs, sin, cos, PI, exp, atan2, sign, min, max } = Math;

export class Skater {
  constructor(ctx, sim, EYE) {
    const V = ctx.THREE.Vector3; this.ctx = ctx; this.sim = sim; this.EYE = EYE;
    // public (contract) state
    this.pub = { position: new V(0, 0, 13), velocity: new V(), yaw: 0, pitch: 0, lean: 0, bob: 0, sway: 0, stride: 0, eye: EYE, hand: 1, stopping: 0, speed: 0, push: 0, crossover: 0 };
    this.leanS = new Spring(7.5, 0.85); this.dip = new Spring(15, 0.55); this.edge = 0; this.stop = 0; this.stopSide = 1; this.foot = 1; this.stumble = 0; this.act = 0; this.turn = 0;
    this.fl = { x: 0, z: 0, d: 0 }; this.fr = { x: 0, z: 0, d: 0 }; this.pos = new V(); this.dir = new V(); this.carveT = 0; this.sprayT = 0;
  }
  reset(x, z, yaw, speed) { const p = this.pub; p.position.set(x, 0, z); p.yaw = yaw; p.velocity.set(-sin(yaw) * speed, 0, -cos(yaw) * speed); p.stride = 0; p.stopping = 0; p.speed = speed; this.stop = this.stumble = this.turn = this.edge = 0; this.leanS.set(0); this.dip.set(0); this.fl.d = this.fr.d = 9; }
  update(dt, c) {
    if (dt <= 0) return; const p = this.pub, v = p.velocity, S = SKATE, ev = this.ctx.events, ice = this.ctx.mods.ice;
    const fx = -sin(p.yaw), fz = -cos(p.yaw), rx = cos(p.yaw), rz = -sin(p.yaw); let sp = hypot(v.x, v.z);
    const vf = v.x * fx + v.z * fz, k = 1 - this.stumble * 0.75;
    // --- braking
    const braking = c.stop || (c.back > 0.1 && vf > 0.7), hard = braking && (c.stop || this.stop > 0.01 || sp > 3) && sp > 0.5;
    if (hard && this.stop < 0.05 && sp > 1.6) { this.stopSide = c.strafe ? sign(c.strafe) : -this.stopSide; ev.emit('stop', { intensity: sat(sp / S.top), pos: this.pos.copy(p.position) }); this.dip.v -= 0.5 * sat(sp / 7); this.stopV = sp; }
    this.stop = hard ? min(1, this.stop + dt / 0.11) : max(0, this.stop - dt / 0.22); p.stopping = this.stop * this.stopSide;
    if (braking && sp > 0) { const a = (hard ? S.stop * this.stop : S.plow) * (0.93 + 0.07 * sin(this.ctx.time.elapsed * 95)); const n = max(0, sp - a * dt); v.x *= n / sp; v.z *= n / sp; if (sp > 0.6 && n <= 0.6 && hard) this.dip.v -= 0.18; sp = n; }
    // --- edges: rotate the momentum toward where the skates point
    let w = 0; const st = braking ? c.strafe * 0.35 : c.strafe, drive = !braking && (c.fwd > 0.05 || abs(st) > 0.05), away = c.back > 0.1 && !braking;
    const lead = c.fwd + (abs(st) > 0.05 && sp > 1.5 ? 0.5 : 0); let dx = fx * lead + rx * st, dz = fz * lead + rz * st; const dl = hypot(dx, dz);
    if (away) { dx = -fx + rx * st; dz = -fz + rz * st; }
    if (sp > 0.25) {
      let grip = 0, da = 0; const cur = atan2(-v.x, -v.z);
      if (drive && dl > 0.01) { da = wrap(atan2(-dx, -dz) - cur); grip = S.grip; }
      else if (!away) { da = wrap(p.yaw - cur); grip = abs(da) < 1.25 ? S.grip * (braking ? 0.15 : 0.28) : 0; }
      this.edge = damp(this.edge, sat(abs(da) * 4), 9, dt);
      const wmax = min(S.maxTurn, grip * k * this.edge / max(sp, 0.8)); w = clamp(da * 9, -wmax, wmax);
      const a = w * dt, ca = cos(a), sa = sin(a), nx = v.x * ca + v.z * sa, nz = -v.x * sa + v.z * ca;
      let n = sp - abs(w) * sp * S.bleed * dt; if (drive && abs(da) > 1.75) n = max(0, n - S.grip * 0.85 * dt); // scrubbing round to go the other way
      n = max(0, n - (S.glideA + S.glideB * sp * sp) * dt); v.x = nx * n / sp; v.z = nz * n / sp; sp = n;
    }
    this.turn = damp(this.turn, w, 12, dt); const lat = this.turn * sp; // m/s^2, + = left
    // --- stride
    const mag = min(1, max(c.fwd, abs(st))); p.crossover = damp(p.crossover, drive ? sat((abs(lat) - 3) / 4) * sign(lat) : 0, 8, dt);
    this.act = damp(this.act, drive ? mag : 0, 7, dt);
    if (drive && dl > 0.01) {
      const cad = lerp(2.75, 1.75, sat(sp / 7)) + abs(p.crossover) * 0.5, ph0 = p.stride; p.stride += PI * cad * dt;
      if (Math.floor(ph0 / PI) !== Math.floor(p.stride / PI) || ph0 === 0) { this.foot = -this.foot; ev.emit('stride', { speed: sp, foot: this.foot }); }
      const ph = (p.stride % PI) / PI; p.push = ph < 0.72 ? sin(ph / 0.72 * PI) ** 1.4 : 0; const mean = 0.41;
      const top = S.top * lerp(0.55, 1, mag), a = S.accel * max(0, 1 - (sp / top) ** 1.7) * mag * k * (0.45 + 0.55 * p.push / mean) * (1 + 0.18 * abs(p.crossover));
      const q = dt * a / dl; if (sp < 1.2) { v.x += dx * q; v.z += dz * q; } else { const m = (sp + a * dt) / sp; v.x *= m; v.z *= m; }
      if (p.stride > PI * 200) p.stride -= PI * 200;
    } else { p.push = damp(p.push, 0, 10, dt); if (p.stride % PI > 0.05) p.stride += PI * 0.9 * dt; else p.stride = Math.round(p.stride / PI) * PI % (2 * PI); if (away) { const l = hypot(dx, dz) || 1, b = -(v.x * fx + v.z * fz); if (b < S.back) { v.x += dx / l * 3 * dt; v.z += dz / l * 3 * dt; } } }
    // --- move and collide
    p.position.x += v.x * dt; p.position.z += v.z * dt; this.collide(); sp = p.speed = hypot(v.x, v.z);
    this.stumble = max(0, this.stumble - dt / 0.7);
    // --- body feel
    p.lean = this.leanS.to(clamp(Math.atan(lat / 9.81) * 0.8, -0.6, 0.6) + this.stop * this.stopSide * 0.1 * sat(sp / 4), dt);
    const amp = this.act * lerp(0.55, 1, sat(sp / 6)), s2 = sin(p.stride % PI);
    p.bob = -0.03 * amp * s2 * s2 + this.dip.to(-this.stumble * 0.16 - this.stop * 0.05 * sat(sp / 4), dt) * 1; p.sway = damp(p.sway, amp * 0.045 * cos(p.stride), 14, dt);
    p.eye = damp(p.eye, this.EYE - 0.15 * sat(0.35 + sp / 6) - 0.05 * (c.load ? 1 : 0) - 0.05 * c.toe, 4, dt);
    // --- marks and snow
    if (sp > 0.3) {
      const ux = v.x / sp, uz = v.z / sp, a = this.stop, sx = a > 0.3 ? -uz : ux, sz = a > 0.3 ? ux : uz, out = p.push * this.act * 0.32; // skates turn sideways in a stop
      this.track(ice, this.fl, p.position.x - rx * (0.14 + (this.foot < 0 ? out : 0)) + ux * a * 0.12, p.position.z - rz * (0.14 + (this.foot < 0 ? out : 0)) + uz * a * 0.12, sx, sz, a, lat, sp);
      this.track(ice, this.fr, p.position.x + rx * (0.14 + (this.foot > 0 ? out : 0)) - ux * a * 0.12, p.position.z + rz * (0.14 + (this.foot > 0 ? out : 0)) - uz * a * 0.12, sx, sz, a, lat, sp);
      if (a > 0.3 && sp > 0.8) { this.pos.set(p.position.x + ux * 0.25, 0.02, p.position.z + uz * 0.25); this.dir.set(ux, 0.45, uz); ice?.spray?.(this.pos, this.dir, sat(sp / 7) * a, 'stop'); }
      else if (abs(lat) > 4.5) { this.sprayT += dt * abs(lat); if (this.sprayT > 0.35) { this.sprayT = 0; const o = -sign(lat); this.pos.set(p.position.x + rx * o * 0.2, 0.01, p.position.z + rz * o * 0.2); this.dir.set(rx * o + ux * 0.4, 0.25, rz * o + uz * 0.4); ice?.spray?.(this.pos, this.dir, sat((abs(lat) - 4) / 7) * 0.5, 'carve'); } }
    }
    this.carveT = max(0, this.carveT - dt); if (abs(lat) > 5 && this.carveT <= 0) { this.carveT = 0.3; ev.emit('carve', { intensity: sat(abs(lat) / S.grip), pos: this.pos.copy(p.position) }); }
  }
  track(ice, f, x, z, dx, dz, stop, lat, sp) {
    const d = hypot(x - f.x, z - f.z); if (d < (stop > 0.3 ? 0.03 : 0.05)) return; f.x = x; f.z = z; if (d > 1.5) return;
    if (stop > 0.3) ice?.addTrack?.(x, z, dx, dz, 0.2 * stop, 0.9 * sat(sp / 5)); else ice?.addTrack?.(x, z, dx, dz, 0.012 + 0.02 * sat(abs(lat) / 9), 0.35 + 0.5 * sat(abs(lat) / 9));
  }
  collide() {
    const p = this.pub, q = p.position, v = p.velocity, n = this.sim._n; let hit = 0;
    const push = (nx, nz, d) => { q.x += nx * d; q.z += nz * d; const vn = v.x * nx + v.z * nz; if (vn < 0) { v.x -= nx * vn * 1.05; v.z -= nz * vn * 1.05; hit = max(hit, -vn); } };
    const sd = this.sim.bankDist(q.x, q.z) + SKATE.margin; if (sd > 0) { const nx = -n.x, nz = -n.z, vn = v.x * nx + v.z * nz; push(nx, nz, min(sd, 0.4)); if (vn < -2.2) { v.x *= 0.55; v.z *= 0.55; } }
    const N = this.sim.net, G = this.sim.goalZ, hx = N.halfWidth + 0.38, z0 = G - N.depthBottom - 0.38, z1 = G + 0.34;
    if (abs(q.x) < hx && q.z > z0 && q.z < z1) { const a = hx - abs(q.x), b = q.z - z0, c = z1 - q.z; if (a < b && a < c) push(sign(q.x) || 1, 0, a); else if (b < c) push(0, -1, b); else push(0, 1, c); }
    const g = this.goalie?.(); if (g) { const dx = q.x - g.x, dz = q.z - g.z, d = hypot(dx, dz), R = 0.72; if (d < R && d > 1e-4) push(dx / d, dz / d, R - d); }
    if (hit > 2.2 && this.stumble < 0.2) { this.stumble = sat(hit / 7 + 0.2); this.dip.v -= 0.7 * this.stumble; this.ctx.events.emit('stop', { intensity: sat(hit / 9), pos: this.pos.copy(q), bump: true }); this.dir.set(-v.x, 0.6, -v.z); this.ctx.mods.ice?.spray?.(this.pos, this.dir, 0.4, 'stop'); }
  }
}
