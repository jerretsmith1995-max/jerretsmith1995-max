// Keyboard/mouse, touch and gamepad -> one command struct per frame. The bot writes the same struct.
import { clamp, sat } from './util.js';
export function newCmd() { return { fwd: 0, back: 0, strafe: 0, stop: false, lookX: 0, lookY: 0, h: null, dh: 0, load: false, press: false, release: false, soft: false, toe: 0, any: false, restart: false, assist: 0 }; }

export class Input {
  constructor(ctx, state) {
    this.ctx = ctx; this.state = state; this.cmd = newCmd();
    this.set = { sensitivity: 1, invertY: false, motion: 1, hand: 1, replays: true };
    this.touch = { left: { active: false, ox: 0, oy: 0, x: 0, y: 0, id: -1 }, right: { active: false, ox: 0, oy: 0, x: 0, y: 0, id: -1, t: 0, still: 0, load: false }, charge: 0, used: false };
    this.keys = new Set(); this.mx = 0; this.my = 0; this.dh = 0; this.lmb = this.rmb = false; this.pressE = this.relE = this.anyE = this.restE = false; this.softE = false;
    this.locked = false; this.everLocked = false; this.refused = 0; this.wantUnlock = false; this.cx = 0; this.cy = 0; this.hasMouse = false; this.pad = {}; this.device = 'mouse';
    if (typeof window !== 'undefined' && window.addEventListener) this.bind();
  }
  get live() { const s = this.state; return !s.paused && s.mode !== 'menu' && s.mode !== 'over'; }
  setInput(k, v) {
    if (k === 'hand' || k === 'handedness') this.set.hand = v === 'L' || v === 'left' || v === -1 ? -1 : 1;
    else if (k === 'sensitivity') this.set.sensitivity = clamp(+v || 1, 0.1, 5);
    else if (k === 'invertY') this.set.invertY = !!v; else if (k === 'motion') this.set.motion = sat(+v); else this.set[k] = v;
  }
  lock() {
    const c = this.ctx.canvas; if (this.touch.used && !this.hasMouse) return; if (!c?.requestPointerLock || this.locked || (this.refused >= 3 && !this.everLocked)) return;
    this.wantUnlock = false;
    const bad = () => { this.refused++; };
    try { const p = c.requestPointerLock({ unadjustedMovement: true }); p?.catch?.((e) => { if (e?.name === 'NotSupportedError') { try { c.requestPointerLock()?.catch?.(bad); } catch { bad(); } } else bad(); }); } catch { bad(); }
  }
  unlock() { this.wantUnlock = true; if (this.locked) try { document.exitPointerLock(); } catch {} }
  bind() {
    const { canvas, events } = this.ctx, T = this.touch, w = window;
    const ui = (e) => e.target?.closest?.('button,a,input,select,textarea,[data-ui]');
    document.addEventListener('pointerlockchange', () => {
      this.locked = document.pointerLockElement === canvas; if (this.locked) { this.everLocked = true; return; }
      this.lmb = this.rmb = false; if (!this.wantUnlock && this.live) events.emit('pause', { source: 'game' });
    });
    w.addEventListener('blur', () => { this.keys.clear(); this.lmb = this.rmb = false; if (this.live && !this.ctx.headless && !this.botOn) events.emit('pause', { source: 'game' }); });
    document.addEventListener('visibilitychange', () => { if (document.hidden && this.live && !this.ctx.headless && !this.botOn) events.emit('pause', { source: 'game' }); });
    w.addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) { if (e.code === 'Space' || e.code.startsWith('Arrow')) if (this.live) e.preventDefault(); return; }
      if (e.code === 'Escape' || e.code === 'KeyP') { if (this.live) { this.unlock(); events.emit('pause', { source: 'game' }); } else if (this.state.paused) events.emit('resume', { source: 'game' }); return; }
      if (!this.live) { if (this.state.mode === 'over' && !this.state.paused && e.code === 'KeyR') this.restE = true; return; }
      if (/^(Space|Arrow|Tab)/.test(e.code)) e.preventDefault();
      this.device = 'mouse'; this.keys.add(e.code); this.anyE = true; if (e.code === 'KeyR') this.restE = true;
    });
    w.addEventListener('keyup', (e) => this.keys.delete(e.code));
    w.addEventListener('mousemove', (e) => {
      if (this.touchT && performance.now() - this.touchT < 800) return; // ignore emulated mouse after touch
      this.hasMouse = true; this.cx = e.clientX; this.cy = e.clientY; if (!this.live) return;
      const m = Math.hypot(e.movementX, e.movementY); if (m > 700) return; // browser warp glitch
      this.mx += e.movementX; this.my += e.movementY;
    });
    w.addEventListener('mousedown', (e) => {
      if ((this.touchT && performance.now() - this.touchT < 800) || !this.live || ui(e)) return; this.hasMouse = true; this.device = 'mouse'; this.anyE = true;
      if (!this.locked) this.lock(); if (e.button === 0) { this.lmb = true; this.pressE = true; } if (e.button === 2) this.rmb = true; e.preventDefault();
    });
    w.addEventListener('mouseup', (e) => { if (e.button === 0 && this.lmb) { this.lmb = false; this.relE = true; } if (e.button === 2) this.rmb = false; });
    w.addEventListener('contextmenu', (e) => { if (this.live) e.preventDefault(); });
    const rel = (e) => {
      if (e.pointerId === T.left.id) { T.left.active = false; T.left.id = -1; T.left.x = T.left.ox; T.left.y = T.left.oy; }
      if (e.pointerId === T.right.id) { const r = T.right; r.active = false; r.id = -1; if (r.load || r.t < 0.2) { if (!r.load) this.pressE = true; this.relE = true; this.softE = true; } r.load = false; }
    };
    w.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'mouse' || ui(e)) return; this.touchT = performance.now(); T.used = true; this.device = 'touch'; if (!this.live) return; this.anyE = true;
      const s = e.clientX < innerWidth * 0.45 ? T.left : T.right; if (s.active) return;
      s.active = true; s.id = e.pointerId; s.ox = s.x = e.clientX; s.oy = s.y = e.clientY; if (s === T.right) { s.t = 0; s.still = 0; s.load = false; }
    });
    w.addEventListener('pointermove', (e) => {
      if (e.pointerType === 'mouse') return; this.touchT = performance.now(); const L = T.left, R = T.right;
      if (e.pointerId === L.id) { L.x = e.clientX; L.y = e.clientY; const dx = L.x - L.ox, dy = L.y - L.oy, d = Math.hypot(dx, dy), m = 78; if (d > m) { L.ox += dx * (1 - m / d); L.oy += dy * (1 - m / d); } }
      else if (e.pointerId === R.id) { const dx = e.clientX - R.x, dy = e.clientY - R.y; R.x = e.clientX; R.y = e.clientY; const k = 2.1 * 500 / Math.min(innerWidth, innerHeight); this.mx += dx * k; this.my += dy * k; R.move = (R.move || 0) + Math.hypot(dx, dy); }
    });
    w.addEventListener('pointerup', rel); w.addEventListener('pointercancel', rel);
    canvas.addEventListener('touchstart', (e) => { if (this.live) e.preventDefault(); }, { passive: false });
  }
  poll(dt) { // dt real seconds
    const c = this.cmd, k = this.keys, T = this.touch, S = this.set, has = (...a) => a.some((x) => k.has(x)), live = this.live;
    c.fwd = has('KeyW', 'ArrowUp') ? 1 : 0; c.back = has('KeyS', 'ArrowDown') ? 1 : 0; c.strafe = (has('KeyD', 'ArrowRight') ? 1 : 0) - (has('KeyA', 'ArrowLeft') ? 1 : 0);
    c.stop = has('ShiftLeft', 'ShiftRight'); c.toe = this.rmb || has('Space') ? 1 : 0; c.h = null; c.dh = (has('KeyE') ? 1 : 0) - (has('KeyQ') ? 1 : 0); c.assist = 0;
    const g = 0.0021 * S.sensitivity; c.lookX = this.mx * g; c.lookY = -this.my * g; this.mx = this.my = 0;
    if (!this.locked && this.hasMouse && this.device === 'mouse' && live && !this.ctx.headless) { // no pointer lock: turn at the window edges
      const ex = this.cx / innerWidth * 2 - 1, ey = this.cy / innerHeight * 2 - 1, f = (x) => Math.sign(x) * sat((Math.abs(x) - 0.72) / 0.28) ** 1.5; c.lookX += f(ex) * 1.9 * dt * S.sensitivity; c.lookY -= f(ey) * 0.7 * dt * S.sensitivity;
    }
    c.load = this.lmb;
    if (T.left.active) { const x = clamp((T.left.x - T.left.ox) / 62, -1, 1), y = clamp((T.left.oy - T.left.y) / 62, -1, 1); c.strafe = Math.abs(x) > 0.16 ? x : 0; if (y > 0.15) c.fwd = sat(y * 1.25); else if (y < -0.35) c.back = 1; if (y < -0.85) c.stop = true; }
    if (T.right.active) {
      const r = T.right; r.t += dt; const sp = (r.move || 0) / Math.max(dt, 1e-3); r.move = 0; r.still = sp < 260 ? r.still + dt : 0;
      if (!r.load && r.t > 0.16 && r.still > 0.12) { r.load = true; this.pressE = true; } else if (r.load && sp > 900 && T.charge < 0.45) { r.load = false; c.cancel = true; }
      c.load ||= r.load; c.assist = 1;
    }
    this.gamepad(c, dt);
    if (S.invertY) c.lookY = -c.lookY;
    c.press = this.pressE; c.release = this.relE; c.soft = this.softE; c.any = this.anyE; c.restart = this.restE;
    this.pressE = this.relE = this.softE = this.anyE = this.restE = false;
    if (!live) { const r = c.restart; Object.assign(c, { fwd: 0, back: 0, strafe: 0, stop: false, lookX: 0, lookY: 0, h: null, dh: 0, load: false, press: false, release: false, toe: 0 }); c.restart = r; }
    return c;
  }
  gamepad(c, dt) {
    let p = null; try { for (const q of navigator.getGamepads?.() || []) if (q?.connected && q.axes.length >= 2) { p = q; break; } } catch { return; }
    if (!p) return; const o = this.pad, b = (i) => p.buttons[i]?.pressed || p.buttons[i]?.value > 0.4, dz = (x) => (Math.abs(x) < 0.14 ? 0 : Math.sign(x) * (Math.abs(x) - 0.14) / 0.86);
    const lx = dz(p.axes[0]), ly = dz(p.axes[1]), rx = dz(p.axes[2] || 0), ry = dz(p.axes[3] || 0), E = this.ctx.events;
    if (lx || ly || rx || ry || p.buttons.some((x) => x.pressed)) this.device = 'pad'; if (this.device !== 'pad') return;
    const edge = (n, v) => { const e = v && !o[n]; o[n] = v; return e; };
    if (edge('start', b(9))) { if (this.state.mode === 'menu' || this.state.mode === 'over') E.emit('start', { mode: 'match', source: 'game' }); else E.emit(this.state.paused ? 'resume' : 'pause', { source: 'game' }); }
    const A = edge('a', b(0)); if (A) { if (this.state.paused) E.emit('resume', { source: 'game' }); else if (!this.live) E.emit('start', { mode: 'match', source: 'game' }); else this.anyE = true; }
    if (edge('y', b(3) || b(8))) this.restE = true; if (edge('x', b(1) || b(2) || b(5))) this.anyE = true;
    if (lx) c.strafe = lx; if (ly < 0) c.fwd = sat(-ly * 1.15); else if (ly > 0.3) c.back = 1; if (b(6) || b(1)) c.stop = true; if (b(4)) c.toe = 1;
    const ax = Math.sign(rx) * Math.abs(rx) ** 1.7, ay = Math.sign(ry) * Math.abs(ry) ** 1.7, S = this.set.sensitivity * (c.load ? 0.6 : 1); c.lookX += ax * 2.3 * S * dt; c.lookY -= ay * 1.2 * S * dt;
    const rate = (rx - (o.rx || 0)) / Math.max(dt, 1e-3); o.rx = rx; o.h = clamp((o.h || 0) * Math.exp(-2 * dt) + rate * dt * 1.1, -1, 1); if (Math.abs(o.h) > 0.25) c.h = o.h; c.assist = Math.max(c.assist, 0.6);
    const rt = b(7); if (edge('rt', rt)) { this.pressE = true; this.anyE = true; o.held = true; } if (rt) c.load = true; else if (o.held) { o.held = false; this.relE = true; }
  }
}
