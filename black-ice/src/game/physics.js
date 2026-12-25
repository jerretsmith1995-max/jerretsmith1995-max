// Puck physics. No three.js import so it runs in plain node (tools/game/physics.test.mjs).
// Positions/velocities are any {x,y,z}. The puck is an oriented disc: contact extents come from its real support
// function, so it lands flat, stands on edge, and slips between post and pad only when it truly fits.
const { abs, sqrt, max, min, hypot, exp, sin, cos, PI } = Math;
export const SUB = 1 / 240;
export const TUNE = {
  g: 9.81, drag: 0.0034,             // a = -drag*|v|*v  (3 m/s^2 at 30 m/s)
  mu: 0.055, iceE: 0.3, iceMuHit: 0.12,
  postE: 0.62, postMu: 0.12,
  netK: 2600, netC: 62,
  carryW: 52, carryZ: 0.92, carryA: 330, loseDist: 0.27,
};
const smooth = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

export class PuckSim {
  constructor(RINK, PUCK, rand = Math.random) {
    this.R = PUCK.radius; this.H = PUCK.half; this.B = hypot(PUCK.radius, PUCK.half);
    this.rand = rand;
    this.p = { x: 0, y: PUCK.half, z: 0 }; this.v = { x: 0, y: 0, z: 0 };
    this.spin = 0; this.angle = 0; this.tilt = 0; this.tiltV = 0; this.az = 0; this.ux = 0; this.uy = 1; this.uz = 0;
    this.goalZ = RINK.goalZ;
    this.net = { halfWidth: RINK.goalWidth / 2, height: RINK.goalHeight, depthTop: 0.56, depthBottom: RINK.goalDepth, r: RINK.postRadius };
    this.banks = { halfWidth: RINK.halfWidth, zMin: RINK.zMin, zMax: RINK.zMax, cornerRadius: 4, height: 0.55 };
    this.hooks = {}; this.clear();
    this.carry = { on: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, lag: 0 };
    this._n = { x: 0, y: 0, z: 0 }; this._cv = { x: 0, y: 0, z: 0 }; this.prev = [];
  }
  clear() { this.inNet = false; this.scored = false; this.netTouched = false; this.onIce = true; this.held = null; this.hitCool = 0; this.maxPen = 0; }
  place(x, y, z) { this.p.x = x; this.p.y = y; this.p.z = z; this.v.x = this.v.y = this.v.z = 0; this.tilt = this.tiltV = this.spin = 0; this.clear(); this._up(); }
  _up() { const s = sin(this.tilt); this.ux = -sin(this.az) * s; this.uy = cos(this.tilt); this.uz = cos(this.az) * s; }
  quaternion(q) { // Q(axis az, tilt) * Qy(angle)
    const s = sin(this.tilt / 2), w = cos(this.tilt / 2), ax = cos(this.az) * s, az = sin(this.az) * s, sy = sin(this.angle / 2), cy = cos(this.angle / 2);
    const x = ax * cy - az * sy, y = w * sy, z = az * cy + ax * sy, ww = w * cy;
    if (q.set) q.set(x, y, z, ww); else { q.x = x; q.y = y; q.z = z; q.w = ww; } return q;
  }
  ext(nx, ny, nz) { const d = min(1, abs(nx * this.ux + ny * this.uy + nz * this.uz)); return this.H * d + this.R * sqrt(1 - d * d); }

  // Advance dt (seconds) in fixed 240 Hz pieces; the caller accumulates.
  // from/to: optional carry target path (blade cradle) interpolated over the call.
  advance(n, colliders, dt = SUB) {
    this._bodyVel(colliders, n * dt);
    for (let i = 0; i < n; i++) this.sub(dt, colliders, 1 - (n - i - 1) / n);
  }
  _bodyVel(cs, T) { // finite-difference collider velocities; tolerant of teleports
    const P = this.prev; this.bodyT = T;
    for (let i = 0; i < (cs ? cs.length : 0); i++) {
      const c = cs[i], a = c.type === 'box' ? c.center : c.a, q = P[i] || (P[i] = { x: a.x, y: a.y, z: a.z, vx: 0, vy: 0, vz: 0 });
      const k = T > 0 ? 1 / T : 0; q.vx = (a.x - q.x) * k; q.vy = (a.y - q.y) * k; q.vz = (a.z - q.z) * k;
      const s = hypot(q.vx, q.vy, q.vz); if (s > 14 || !(s >= 0)) { const f = s < 60 ? 14 / s : 0; q.vx = f ? q.vx * f : 0; q.vy = f ? q.vy * f : 0; q.vz = f ? q.vz * f : 0; }
      q.x = a.x; q.y = a.y; q.z = a.z;
    }
  }
  sub(dt, cs) {
    const p = this.p, v = this.v, T = TUNE, c = this.carry;
    if (this.held) return;
    this.hitCool = max(0, this.hitCool - dt);
    if (c.on) {
      const ex = c.x - p.x, ez = c.z - p.z, w = T.carryW, k = w * w, d = 2 * T.carryZ * w;
      let ax = k * ex + d * (c.vx - v.x), az = k * ez + d * (c.vz - v.z); const m = hypot(ax, az); if (m > T.carryA) { ax *= T.carryA / m; az *= T.carryA / m; }
      v.x += ax * dt; v.z += az * dt; c.lag = hypot(ex, ez);
      if (c.y > this.H + 0.002) { v.y += (k * (c.y - p.y) + d * (c.vy - v.y)) * dt; }
      c.x += c.vx * dt; c.y += c.vy * dt; c.z += c.vz * dt;
      if (c.lag > T.loseDist) { c.on = false; this.hooks.lose?.(c.lag); }
    }
    const sp = hypot(v.x, v.y, v.z), f = exp(-T.drag * sp * dt); v.x *= f; v.y *= f; v.z *= f;
    v.y -= T.g * dt;
    this._tilt(dt);
    this._march(dt, cs);
    this._ice(dt);
    if (this.inNet) this._inside(dt); 
    if (!Number.isFinite(p.x + p.y + p.z + v.x + v.y + v.z)) { this.place(0, this.H, 0); }
  }
  _tilt(dt) {
    this.angle += this.spin * dt; if (abs(this.angle) > 1e4) this.angle = 0;
    if (this.onIce) {
      const g = TUNE.g * (this.R * cos(this.tilt) - this.H * sin(this.tilt)) / 0.0019;
      this.tiltV -= g * dt; this.az += (this.tilt > 0.01 ? min(40, 2.5 / this.tilt) : 0) * dt * (this.spin < 0 ? -1 : 1) * min(1, this.tilt * 6);
      this.spin *= exp(-0.9 * dt);
    }
    this.tilt += this.tiltV * dt;
    if (this.tilt < 0) { this.tilt = -this.tilt; this.tiltV = -this.tiltV; if (this.onIce) { this.tiltV *= 0.55; if (this.tiltV < 0.9) { this.tilt = 0; this.tiltV = 0; } else this.hooks.rattle?.(min(1, this.tiltV / 12)); } else this.az += PI; }
    if (this.tilt > PI / 2) { this.tilt = PI - this.tilt; this.tiltV = -this.tiltV * (this.onIce ? 0.4 : 1); this.az += PI; }
    this._up();
  }
  kick(v) { this.tiltV += v; } // tumble
  _ice(dt) {
    const p = this.p, v = this.v, h = this.ext(0, 1, 0), T = TUNE, b = this.banks;
    // snow banks: a soft slope outside a rounded rectangle
    const sd = this.bankDist(p.x, p.z);
    if (sd > -this.R) {
      const top = b.height * smooth(-0.05, 0.7, sd) * (1 - smooth(1.6, 2.6, sd));
      if (p.y - h < top) {
        const s = hypot(v.x, v.z);
        if (!this.inSnow && s > 1) this.hooks.bank?.(min(1, s / 25));
        this.inSnow = true; const n = this._n, vn = v.x * n.x + v.z * n.z;
        if (vn > 0) { v.x -= n.x * vn * 1.12; v.z -= n.z * vn * 1.12; }
        const f = exp(-9 * dt); v.x *= f; v.z *= f;
        if (sd > 0.35) { p.y = top + h; if (v.y < 0) v.y = 0; }
        if (sd > -this.R && sd < 0.35) { p.x -= n.x * min(0.02, sd + this.R); p.z -= n.z * min(0.02, sd + this.R); }
      }
    } else this.inSnow = false;
    if (p.y <= h + 1e-5) {
      p.y = h;
      if (v.y < -0.35) {
        const hit = -v.y, J = T.iceMuHit * (1 + T.iceE) * hit, s = hypot(v.x, v.z);
        if (s > 1e-4) { const k = max(0, 1 - J / s); v.x *= k; v.z *= k; }
        v.y = hit * T.iceE * (0.7 + 0.5 * this.rand()); this.tiltV += (this.rand() - 0.3) * min(9, hit * 2.4) + (this.tilt > 0.15 ? hit : 0);
        if (hit > 0.7) this.hooks.ice?.(min(1, hit / 6)); this.onIce = false;
      } else { v.y = 0; this.onIce = true; }
    } else if (p.y > h + 0.004) this.onIce = false;
    if (this.onIce && !this.carry.on) {
      const s = hypot(v.x, v.z), dv = T.mu * T.g * dt * (this.netTouched ? 6 : 1);
      if (s <= dv) { v.x = v.z = 0; } else { v.x *= 1 - dv / s; v.z *= 1 - dv / s; }
    }
  }
  bankDist(x, z) {
    const b = this.banks, r = b.cornerRadius, cz = (b.zMin + b.zMax) / 2, qx = abs(x) - (b.halfWidth - r), qz = abs(z - cz) - ((b.zMax - b.zMin) / 2 - r), n = this._n;
    if (qx > 0 && qz > 0) { const l = hypot(qx, qz) || 1; n.x = qx / l * (x < 0 ? -1 : 1); n.z = qz / l * (z < cz ? -1 : 1); n.y = 0; return l - r; }
    if (qx > qz) { n.x = x < 0 ? -1 : 1; n.z = 0; } else { n.x = 0; n.z = z < cz ? -1 : 1; } n.y = 0;
    return max(qx, qz) - r;
  }

  // ---- continuous motion: advance by the distance to the nearest solid, resolve contacts, repeat
  _march(dt, cs) {
    let left = dt; const p = this.p, v = this.v;
    for (let it = 0; it < 28 && left > 1e-7; it++) {
      const sp = hypot(v.x, v.y, v.z); if (sp < 1e-6) { this._contacts(cs); return; }
      let d = this._clear(cs);
      const nearNet = abs(p.x) < this.net.halfWidth + 0.35 && p.z < this.goalZ + 0.3 && p.z > this.goalZ - this.net.depthBottom - 0.4 && p.y < this.net.height + 0.35;
      if (nearNet) d = min(d, 0.02);
      const s = min(left, max(d, 0.0055) / sp), z0 = p.z;
      p.x += v.x * s; p.y += v.y * s; p.z += v.z * s; left -= s;
      if (nearNet) this._mouth(z0);
      this._contacts(cs);
      if (nearNet && !this.inNet) this._outside();
      if (this.held) return;
    }
    if (left > 1e-7) { // slow leftovers in a crowded spot: finish with small steps so nothing is skipped
      const sp = hypot(v.x, v.y, v.z), n = min(16, Math.ceil(sp * left / 0.02)) || 1, s = left / n;
      for (let i = 0; i < n; i++) { const z0 = p.z; p.x += v.x * s; p.y += v.y * s; p.z += v.z * s; this._mouth(z0); this._contacts(cs); if (!this.inNet) this._outside(); }
    }
  }
  _mouth(z0) {
    const p = this.p, G = this.goalZ, n = this.net;
    if (!this.inNet) { if (z0 >= G && p.z < G && abs(p.x) < n.halfWidth && p.y < n.height) this.inNet = true; }
    else if (z0 < G && p.z >= G) this.inNet = false;
    // whole puck over the line, inside the frame, having come in through the mouth
    if (this.inNet && !this.scored && p.z + this.ext(0, 0, 1) < G && abs(p.x) < n.halfWidth && p.y < n.height + 0.02) { this.scored = true; this.hooks.goal?.(); }
  }
  _segDist(ax, ay, az, bx, by, bz) {
    const p = this.p, dx = bx - ax, dy = by - ay, dz = bz - az, L = dx * dx + dy * dy + dz * dz;
    let t = L > 0 ? ((p.x - ax) * dx + (p.y - ay) * dy + (p.z - az) * dz) / L : 0; t = min(1, max(0, t));
    const n = this._n; n.x = p.x - ax - dx * t; n.y = p.y - ay - dy * t; n.z = p.z - az - dz * t;
    const d = hypot(n.x, n.y, n.z); if (d > 1e-9) { n.x /= d; n.y /= d; n.z /= d; } else { n.x = 0; n.y = 0; n.z = 1; } return d;
  }
  _boxDist(c) { // signed distance puck centre -> oriented box, normal in _n
    const p = this.p, q = c.quaternion, h = c.half, dx = p.x - c.center.x, dy = p.y - c.center.y, dz = p.z - c.center.z;
    const X = -q.x, Y = -q.y, Z = -q.z, W = q.w; // conjugate
    let tx = 2 * (Y * dz - Z * dy), ty = 2 * (Z * dx - X * dz), tz = 2 * (X * dy - Y * dx);
    const lx = dx + W * tx + Y * tz - Z * ty, ly = dy + W * ty + Z * tx - X * tz, lz = dz + W * tz + X * ty - Y * tx;
    const cx = min(h.x, max(-h.x, lx)), cy = min(h.y, max(-h.y, ly)), cz = min(h.z, max(-h.z, lz));
    let nx = lx - cx, ny = ly - cy, nz = lz - cz, d = hypot(nx, ny, nz);
    if (d > 1e-9) { nx /= d; ny /= d; nz /= d; }
    else { const ax = h.x - abs(lx), ay = h.y - abs(ly), az = h.z - abs(lz); nx = ny = nz = 0; if (ax < ay && ax < az) { nx = lx < 0 ? -1 : 1; d = -ax; } else if (ay < az) { ny = ly < 0 ? -1 : 1; d = -ay; } else { nz = lz < 0 ? -1 : 1; d = -az; } }
    tx = 2 * (q.y * nz - q.z * ny); ty = 2 * (q.z * nx - q.x * nz); tz = 2 * (q.x * ny - q.y * nx);
    const n = this._n; n.x = nx + q.w * tx + q.y * tz - q.z * ty; n.y = ny + q.w * ty + q.z * tx - q.x * tz; n.z = nz + q.w * tz + q.x * ty - q.y * tx; return d;
  }
  _dist(c) { return c.type === 'box' ? this._boxDist(c) - (c.r || 0) : this._segDist(c.a.x, c.a.y, c.a.z, c.b.x, c.b.y, c.b.z) - c.r; }
  _clear(cs) {
    const p = this.p, n = this.net, G = this.goalZ, B = this.B + 0.001; let d = 1e9;
    if (p.z < G + 3 && p.z > G - 3) d = min(this._segDist(-n.halfWidth, 0, G, -n.halfWidth, n.height, G), this._segDist(n.halfWidth, 0, G, n.halfWidth, n.height, G), this._segDist(-n.halfWidth, n.height, G, n.halfWidth, n.height, G)) - n.r - B;
    else d = abs(p.z - G) - 1;
    if (cs) for (let i = 0; i < cs.length; i++) { const e = this._dist(cs[i]) - B; if (e < d) d = e; }
    return d;
  }
  _contacts(cs) {
    const n = this.net, G = this.goalZ;
    if (abs(this.p.z - G) < 0.2) {
      if (this._segDist(-n.halfWidth, 0, G, -n.halfWidth, n.height, G) < n.r + this.B) this._post('left');
      if (this._segDist(n.halfWidth, 0, G, n.halfWidth, n.height, G) < n.r + this.B) this._post('right');
      if (this._segDist(-n.halfWidth, n.height, G, n.halfWidth, n.height, G) < n.r + this.B) this._post('bar');
    }
    if (cs) for (let i = 0; i < cs.length; i++) { const c = cs[i], d = this._dist(c); if (d < this.B) this._body(c, this.prev[i], d); if (this.held) return; }
  }
  _post(which) {
    const n = this._n, p = this.p, m = this.net, hw = m.halfWidth, G = this.goalZ;
    const d = which === 'bar' ? this._segDist(-hw, m.height, G, hw, m.height, G) : this._segDist(which === 'left' ? -hw : hw, 0, G, which === 'left' ? -hw : hw, m.height, G);
    const pen = m.r + this.ext(n.x, n.y, n.z) - d; if (pen <= 0) return;
    p.x += n.x * pen; p.y += n.y * pen; p.z += n.z * pen;
    const J = this._bounce(n, TUNE.postE, TUNE.postMu, 0, 0, 0);
    if (J > 0.6) { this.kick((this.rand() - 0.5) * min(26, J)); this.spin += (this.rand() - 0.5) * J * 3; this.hooks.post?.(which, J); }
  }
  _bounce(n, e, mu, bx, by, bz) { // returns approach speed (0 if separating)
    const v = this.v, rx = v.x - bx, ry = v.y - by, rz = v.z - bz, vn = rx * n.x + ry * n.y + rz * n.z; if (vn >= 0) return 0;
    const j = -(1 + e) * vn; let tx = rx - vn * n.x, ty = ry - vn * n.y, tz = rz - vn * n.z; const t = hypot(tx, ty, tz), k = t > 1e-6 ? min(1, mu * j / t) : 0;
    v.x += j * n.x - tx * k; v.y += j * n.y - ty * k; v.z += j * n.z - tz * k; return -vn;
  }
  _body(c, bv, d) {
    const n = this._n, p = this.p, pen = (c.type === 'box' ? c.r || 0 : c.r) + this.ext(n.x, n.y, n.z) - (c.type === 'box' ? d + (c.r || 0) : d + c.r);
    if (pen <= 0) return;
    const m = min(pen, 0.05); p.x += n.x * m; p.y += n.y * m; p.z += n.z * m; // big overlaps (goalie moved onto puck) resolve over several steps
    const e = c.restitution ?? 0.25, J = this._bounce(n, e, 0.3, bv ? bv.vx : 0, bv ? bv.vy : 0, bv ? bv.vz : 0);
    if (J > 0.4) { if (J > 4) this.kick((this.rand() - 0.5) * min(30, J)); this.spin *= 0.6; this.hooks.body?.(c, J); }
  }
  // Outside of the netting: a soft wall. Puck must never enter except through the mouth.
  _outside() {
    const p = this.p, n = this.net, G = this.goalZ, r = 0.03;
    const sx = abs(p.x) - n.halfWidth - r, sy = p.y - n.height - r, by = min(1, max(0, p.y / n.height)), back = G - (n.depthBottom + (n.depthTop - n.depthBottom) * by), sb = back - r - p.z, sf = p.z - G;
    if (sx >= 0 || sy >= 0 || sb >= 0 || sf >= 0) return;
    const v = this.v; let nx = 0, ny = 0, nz = 0;
    if (sx > sb && sx > sy) { nx = p.x < 0 ? -1 : 1; p.x += nx * -sx; } else if (sy > sb) { ny = 1; p.y -= sy; } else { nz = -1; p.z += sb; }
    const vn = v.x * nx + v.y * ny + v.z * nz; if (vn < 0) { if (vn < -1) this.hooks.net?.(-vn, false); v.x -= nx * vn * 1.12; v.y -= ny * vn * 1.12; v.z -= nz * vn * 1.12; v.x *= 0.8; v.z *= 0.8; }
  }
  // Inside: springy cloth that bulges, soaks up the speed and lets the puck fall.
  _inside(dt) {
    const p = this.p, n = this.net, G = this.goalZ, r = 0.025, sl = (n.depthBottom - n.depthTop) / n.height, L = hypot(1, sl), by = max(0, p.y);
    const back = G - n.depthBottom + sl * by;
    this._web((back + r - p.z) / L, 0, -sl / L, 1 / L, dt);
    if (p.z < G - 0.08) { this._web(p.x + r - n.halfWidth, -1, 0, 0, dt); this._web(-p.x + r - n.halfWidth, 1, 0, 0, dt); this._web(p.y + r - n.height, 0, -1, 0, dt); }
    if (this.netTouched) { const f = exp(-2.2 * dt); this.v.x *= f; this.v.z *= f; }
    if (this.scored && p.z > G - this.R - 0.02 && this.v.z > 0) this.v.z *= -0.1; // a goal stays in
  }
  _web(pen, nx, ny, nz, dt) {
    if (pen <= 0) return; const v = this.v, p = this.p, vn = v.x * nx + v.y * ny + v.z * nz; this.maxPen = max(this.maxPen, pen);
    if (vn < -0.8 && this.hitCool <= 0) { this.hooks.net?.(-vn, true); this.hitCool = 0.12; if (vn < -5) { const k = 0.62 * vn; v.x -= nx * k; v.y -= ny * k; v.z -= nz * k; const t = 0.55; v.x *= t; v.y *= t; v.z *= t; this.kick((this.rand() - 0.4) * 14); } }
    this.netTouched = true;
    const a = TUNE.netK * pen - TUNE.netC * (v.x * nx + v.y * ny + v.z * nz) * 0.7; const dv = max(0, a) * dt; v.x += nx * dv; v.y += ny * dv; v.z += nz * dv;
    if (pen > 0.32) { const m = pen - 0.32; p.x += nx * m; p.y += ny * m; p.z += nz * m; const w = v.x * nx + v.y * ny + v.z * nz; if (w < 0) { v.x -= w * nx; v.y -= w * ny; v.z -= w * nz; } }
  }
}

// Launch velocity that passes from `a` through (x,y,z) at `speed`, allowing for gravity and drag.
export function solveShot(a, x, y, z, speed, out, base = 0) {
  const dx = x - a.x, dz = z - a.z, D = hypot(dx, dz) || 1e-3, k = TUNE.drag;
  let t = (exp(k * min(D, 60)) - 1) / (k * speed), vy = (y - a.y) / t + 0.5 * TUNE.g * t;
  for (let i = 0; i < 3; i++) {
    const vh = sqrt(max(4, speed * speed - vy * vy)); let hx = 0, hy = a.y, ux = vh, uy = vy, T = 0; const dt = 1 / 240;
    while (hx < D && T < 3) { const s = hypot(ux, uy), f = exp(-k * s * dt); ux *= f; uy = uy * f - TUNE.g * dt; const r = min(1, (D - hx) / (ux * dt)); hx += ux * dt; hy += uy * dt * r; T += dt * r; }
    vy += (y - hy) / T;
  }
  vy = min(vy, speed * 0.6); const vh = sqrt(max(4, speed * speed - vy * vy));
  out.x = dx / D * vh; out.y = vy; out.z = dz / D * vh; return out;
}
// Free-flight estimate of where the puck meets the plane z = Z (ice bounce ignored, height floored).
export function predict(p, v, Z, out) {
  if (v.z > -0.5 || p.z < Z) { out.t = Infinity; return out; }
  const k = TUNE.drag, s = hypot(v.x, v.y, v.z); let D = p.z - Z; const f = -v.z / s, t = (exp(k * D / f) - 1) / (k * s);
  out.t = t; out.x = p.x + v.x / -v.z * D; out.y = max(0.013, p.y + v.y * t * (1 - k * s * t * 0.5) - 0.5 * TUNE.g * t * t); return out;
}
