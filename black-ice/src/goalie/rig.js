// Goalie skeleton and IK. A pose is a flat vector P of goal-space channels (see CH); solve(P) turns it into bone matrices.
// Goalie space: +Z out of the net toward the shooter, +Y up, +X the goalie's left (glove side). Right hand holds the stick.
// Every limb bone points down its own -Y with +Z forward, so an upright standing figure has identity rotations.
import * as THREE from 'three';

export const DIM = {
  hipX: 0.10, thigh: 0.445, shin: 0.43, ankle: 0.155,       // ankle joint above the ice, skate included
  spine: 0.13, chest: 0.19, neckY: 0.285, neck: 0.085,     // pelvis->spine, spine->chest, chest->neck base, neck->head
  shX: 0.195, shY: 0.225, uarm: 0.30, farm: 0.265,
  gripToHeel: 0.63, lie: 63 * Math.PI / 180, bladeLen: 0.385,
  wristFromGrip: 0.10,
};
export const BONES = ['pelvis', 'spine', 'chest', 'neck', 'head', 'uarmL', 'farmL', 'handL', 'pocket', 'uarmR', 'farmR', 'handR', 'stick',
  'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'hemF', 'hemB', 'hemL', 'hemR', 'cuffL', 'cuffR', 'dangler'];
export const B = Object.fromEntries(BONES.map((n, i) => [n, i]));

// channel layout: name -> [offset, size]
export const CH = {};
let n = 0; const add = (k, s) => { CH[k] = [n, s]; n += s; };
add('root', 3);                                   // world x, z, yaw
add('pel', 3); add('pelR', 3);                    // pelvis position, pitch/yaw/roll
add('spR', 3); add('hdR', 3);                     // spine pitch/yaw/roll relative to pelvis; head pitch/yaw/roll in goalie space
for (const s of ['L', 'R']) { add('ank' + s, 3); add('knee' + s, 3); add('foot' + s, 3); add('pad' + s, 2); } // foot yaw/pitch/roll, pad facing yaw/pitch
for (const s of ['L', 'R']) { add('hand' + s, 3); add('elb' + s, 3); add('fd' + s, 3); add('fn' + s, 3); }    // hand/grip, elbow hint, finger (paddle) direction, palm (face) normal
add('grab', 1);                                   // glove closed 0..1
add('jig', 11);                                   // hemF hemB hemL hemR swing, cuffL xz, cuffR xz, dangler, belly, spare
export const NP = n;

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);

export function stickFromBlade(heel, toeYaw = 0, lean = 0.2) { // heel [x,y,z] on the ice, toe direction yaw (0 = +X), lean back
  const d = V(Math.cos(toeYaw), 0, -Math.sin(toeYaw)), n0 = V(Math.sin(toeYaw), 0, Math.cos(toeYaw));
  const nn = n0.multiplyScalar(Math.cos(lean)).addScaledVector(Y, Math.sin(lean)), c = nn.clone().cross(d); // b=d, n=nn, c=n x b
  const a = Math.PI - DIM.lie, up = d.clone().multiplyScalar(Math.cos(a)).addScaledVector(c, Math.sin(a)); // shaft direction
  const g = V(...heel).addScaledVector(up, DIM.gripToHeel);
  return { hand: g.toArray(), fd: up.negate().toArray(), fn: nn.toArray() };
}

// Reference pose: set stance. Also the bind pose for the cloth. Everything else overrides parts of it.
const st = stickFromBlade([-0.155, 0.012, 0.50], 0.10, 0.17);
export const SET = {
  root: [0, 0, 0], pel: [0, 0.775, -0.17], pelR: [0.42, 0, 0], spR: [0.36, 0, 0], hdR: [0.10, 0, 0],
  ankL: [0.43, 0.155, 0], kneeL: [0.275, 0.55, 0.40], footL: [0.32, 0, -0.10], padL: [0.12, 0],
  ankR: [-0.43, 0.155, 0], kneeR: [-0.275, 0.55, 0.40], footR: [-0.32, 0, 0.10], padR: [-0.12, 0],
  handL: [0.53, 0.80, 0.24], elbL: [0.50, 0.86, -0.25], fdL: [0.62, 0.66, 0.40], fnL: [0.10, -0.25, 1],
  handR: st.hand, elbR: [-0.56, 0.95, -0.30], fdR: st.fd, fnR: st.fn,
  grab: [0], jig: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
};
export function poseVec(...over) {
  const p = new Float64Array(NP);
  for (const o of [SET, ...over]) for (const k in o) if (CH[k]) { const [i, s] = CH[k]; for (let j = 0; j < s; j++) p[i + j] = o[k][j]; }
  return p;
}

export class Rig {
  constructor() {
    this.m = BONES.map(() => new THREE.Matrix4());      // bone matrices in goalie space
    this.pos = BONES.map(() => V()); this.q = BONES.map(() => new THREE.Quaternion());
    this.t = Array.from({ length: 12 }, () => V()); this.tq = Array.from({ length: 4 }, () => new THREE.Quaternion());
    this.e = new THREE.Euler(0, 0, 0, 'YXZ'); this.mm = new THREE.Matrix4(); this.one = V(1, 1, 1);
  }
  euler(q, pitch, yaw, roll) { return q.setFromEuler(this.e.set(pitch, yaw, roll, 'YXZ')); }
  // orientation with -Y along dir and +Z as close as possible to fwd
  aim(q, dir, fwd) {
    const y = this.t[9].copy(dir).negate().normalize(), z = this.t[10].copy(fwd).addScaledVector(y, -fwd.dot(y));
    if (z.lengthSq() < 1e-6) z.set(0.01, 0.02, 1).addScaledVector(y, -(y.z + 0.01 * y.x + 0.02 * y.y));
    z.normalize(); const x = this.t[11].copy(y).cross(z);
    this.mm.makeBasis(x, y, z); return q.setFromRotationMatrix(this.mm);
  }
  // two-bone IK: middle joint on the circle nearest the hint. Writes mid, clamps end into reach.
  ik(a, end, hint, l1, l2, mid) {
    const d = this.t[6].copy(end).sub(a); let L = d.length(); const max = (l1 + l2) * 0.9985, min = Math.abs(l1 - l2) + 0.02;
    if (L < 1e-5) { d.set(0, -1, 0); L = min; } else d.multiplyScalar(1 / L);
    const c = Math.min(max, Math.max(min, L)); if (c !== L) { end.copy(a).addScaledVector(d, c); L = c; }
    const x = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
    const o = this.t[7].copy(a).addScaledVector(d, x), e = this.t[8].copy(hint).sub(o); e.addScaledVector(d, -e.dot(d));
    if (e.lengthSq() < 1e-7) e.set(0, 0, 1).addScaledVector(d, -d.z); e.normalize();
    mid.copy(o).addScaledVector(e, h);
  }
  set(i) { this.m[i].compose(this.pos[i], this.q[i], this.one); }
  solve(P) {
    const { pos, q, t, tq } = this, g = (k, v) => { const i = CH[k][0]; return v.set(P[i], P[i + 1], P[i + 2]); }, c = (k, j = 0) => P[CH[k][0] + j];
    // trunk
    g('pel', pos[B.pelvis]); this.euler(q[B.pelvis], c('pelR'), c('pelR', 1), c('pelR', 2));
    const sp = (b, parent, off, w) => { this.euler(q[b], c('spR') * w, c('spR', 1) * w, c('spR', 2) * w).premultiply(q[parent]); pos[b].copy(off).applyQuaternion(q[parent]).add(pos[parent]); };
    sp(B.spine, B.pelvis, t[0].set(0, DIM.spine, 0), 0.5); sp(B.chest, B.spine, t[0].set(0, DIM.chest, 0), 0.5);
    this.euler(q[B.head], c('hdR'), c('hdR', 1), c('hdR', 2));
    pos[B.neck].set(0, DIM.neckY, 0).applyQuaternion(q[B.chest]).add(pos[B.chest]);
    q[B.neck].copy(q[B.chest]).slerp(q[B.head], 0.55);
    pos[B.head].set(0, DIM.neck, 0.012).applyQuaternion(q[B.neck]).add(pos[B.neck]);
    pos[B.dangler].set(0, -0.045, 0.125).applyQuaternion(q[B.head]).add(pos[B.head]);
    tq[0].setFromAxisAngle(X, c('jig', 8)); q[B.dangler].copy(q[B.head]).multiply(tq[0]);
    // legs
    for (const s of ['L', 'R']) {
      const sg = s === 'L' ? 1 : -1, th = B['thigh' + s], sh = B['shin' + s], ft = B['foot' + s];
      pos[th].set(sg * DIM.hipX, -0.02, 0).applyQuaternion(q[B.pelvis]).add(pos[B.pelvis]);
      g('ank' + s, pos[ft]); g('knee' + s, t[1]);
      this.ik(pos[th], pos[ft], t[1], DIM.thigh, DIM.shin, pos[sh]);
      const py = c('pad' + s), pp = c('pad' + s, 1);
      t[2].set(Math.sin(py) * Math.cos(pp), Math.sin(pp), Math.cos(py) * Math.cos(pp));      // pad facing
      this.aim(q[sh], t[3].copy(pos[ft]).sub(pos[sh]), t[2]);
      // thigh forward: bisects the pad facing and the up axis so the pants do not twist in the butterfly
      t[4].copy(t[2]).multiplyScalar(0.5).addScaledVector(Y, 0.5); this.aim(q[th], t[3].copy(pos[sh]).sub(pos[th]), t[4]);
      this.euler(q[ft], c('foot' + s, 1), c('foot' + s), c('foot' + s, 2));
    }
    // arms
    for (const s of ['L', 'R']) {
      const sg = s === 'L' ? 1 : -1, ua = B['uarm' + s], fa = B['farm' + s], hd = B['hand' + s];
      g('fd' + s, t[0]); g('fn' + s, t[1]); g('hand' + s, t[2]); const wrist = t[5];
      if (s === 'R') {
        this.aim(q[B.stick], t[0], t[1]);
        tq[1].setFromAxisAngle(Z, -0.36); q[hd].copy(q[B.stick]).multiply(tq[1]);
        wrist.set(0, DIM.wristFromGrip, 0.012).applyQuaternion(q[hd]).add(t[2]);
      } else { this.aim(q[hd], t[0], t[1]); wrist.copy(t[2]); }
      pos[ua].set(sg * DIM.shX, DIM.shY, 0).applyQuaternion(q[B.chest]).add(pos[B.chest]);
      const reach = t[3].copy(wrist).sub(pos[ua]), rl = reach.length();       // clavicle follows long reaches
      pos[ua].addScaledVector(reach, 0.075 * THREE.MathUtils.smoothstep(rl, 0.42, 0.64) / Math.max(rl, 1e-4));
      g('elb' + s, t[4]); this.ik(pos[ua], wrist, t[4], DIM.uarm, DIM.farm, pos[fa]);
      if (s === 'R') { pos[hd].set(0, -DIM.wristFromGrip, -0.012).applyQuaternion(q[hd]).add(wrist); pos[B.stick].copy(pos[hd]); } else pos[hd].copy(wrist);
      const f = t[3].copy(wrist).sub(pos[fa]), u = t[1].copy(pos[fa]).sub(pos[ua]);
      t[4].copy(f).addScaledVector(Z, 0.02); this.aim(q[ua], u, t[4]);
      t[4].copy(u).negate().multiplyScalar(0.6).addScaledVector(t[2].copy(Z).applyQuaternion(q[hd]), 0.25); this.aim(q[fa], f, t[4]);
      const cf = B['cuff' + s], j = s === 'L' ? 4 : 6;                         // cuffs swing about the forearm end
      pos[cf].copy(pos[fa]).addScaledVector(f, 0.55); this.euler(tq[2], c('jig', j + 1), 0, c('jig', j)); q[cf].copy(tq[2]).multiply(q[fa]);
    }
    pos[B.pocket].set(0.045, -0.10, 0.02).applyQuaternion(q[B.handL]).add(pos[B.handL]);
    tq[0].setFromAxisAngle(t[0].set(0.55, 0.83, 0).normalize(), 0.95 * c('grab')); q[B.pocket].copy(q[B.handL]).multiply(tq[0]);
    // jersey hem: four paddles hinged at the waist
    for (let i = 0; i < 4; i++) {
      const b = B.hemF + i, a = c('jig', i);
      pos[b].set(i === 2 ? 0.17 : i === 3 ? -0.17 : 0, 0.10, i === 0 ? 0.12 : i === 1 ? -0.12 : 0).applyQuaternion(q[B.pelvis]).add(pos[B.pelvis]);
      tq[0].setFromAxisAngle(i < 2 ? X : Z, a); q[b].copy(q[B.pelvis]).multiply(tq[0]);
    }
    for (let i = 0; i < BONES.length; i++) this.set(i);
    return this;
  }
}
