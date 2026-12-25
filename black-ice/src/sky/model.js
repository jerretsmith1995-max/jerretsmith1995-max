// tod -> everything on the CPU: sun/moon positions, light colours, ambient, exposure. Pure physics times a camera-like gain that
// follows the light down (real twilight spans ~5 decades; the scene and post only want about two).
import * as THREE from 'three';
import { curve, sstep } from './curve.js';

export const SUN_AZ = Math.atan2(0.35, 1);     // right of -Z
const D2R = Math.PI / 180;
const elev = curve([[0, 7], [.12, 4.7], [.25, 2.1], [.35, .15], [.45, -1.75], [.6, -4.8], [.75, -8.4], [.9, -13], [1, -16.5]]);
const moonEl = curve([[0, -8], [.35, -1.5], [.6, 11], [.85, 26], [1, 33]]);
const moonAz = curve([[0, 176], [.35, 172], [1, 150]]);          // behind the player, over the left shoulder; almost full, opposite the sun
const targetAmb = curve([[-20, .000002], [-13, .0002], [-10, .0022], [-8.4, .0085], [-6.5, .026], [-4.8, .050], [-3, .078], [-1.75, .10], [0, .115], [2, .16], [4.7, .205], [7, .24]]);
const exposure = curve([[0, .92], [.12, 1.0], [.25, 1.18], [.35, 1.5], [.45, 1.95], [.6, 3.4], [.75, 6.6], [.9, 9], [1, 9.5]]);
const lum = (c) => c[0] * .2126 + c[1] * .7152 + c[2] * .0722;

export class Model {
  constructor(phys) {
    this.phys = phys; this.tod = -1; this.sunEl = 0; this.gain = 1;
    const E = this.table = [], el = [];
    for (let e = -20; e <= 8.01; e += .5) { el.push(e); E.push(phys.ambient(Math.sin(e * D2R))); }
    const L = E.map((c, i) => [el[i], Math.log(targetAmb(el[i]) / Math.max(lum(c), 1e-12))]); this.logGain = curve(L);
    this.ch = [0, 1, 2].map((c) => curve(E.map((v, i) => [el[i], Math.log(Math.max(v[c], 1e-12))])));
    this.sunDir = new THREE.Vector3(); this.moonDir = new THREE.Vector3(); this.sunCol = new THREE.Color(); this.moonCol = new THREE.Color(.74, .86, 1);
    this.sunI = 0; this.moonI = 0; this.sky = new THREE.Vector3(); this.amb = new THREE.Vector3(); this.sunAlt = [0, 1, 2, 3].map(() => new THREE.Vector3());
    this.night = 0; this.aurora = 0; this.exposure = 1; this.nightAmb = new THREE.Vector3(); this.auroraAmb = new THREE.Vector3(); this.tint = new THREE.Vector3(); this.t = [0, 0, 0];
  }
  update(tod) {
    const e = this.sunEl = elev(tod), r = e * D2R, mu = Math.sin(r), t = this.t;
    this.tod = tod;
    this.sunDir.set(Math.sin(SUN_AZ) * Math.cos(r), mu, -Math.cos(SUN_AZ) * Math.cos(r));
    const me = moonEl(tod) * D2R, ma = moonAz(tod) * D2R; this.moonDir.set(-Math.sin(ma) * Math.cos(me), Math.sin(me), -Math.cos(ma) * Math.cos(me));
    const g = this.gain = Math.exp(this.logGain(e));
    // Camera white balance sits near daylight, so deep twilight goes properly blue.
    const tw = sstep(5, -4, e); this.tint.set(1 - .36 * tw, 1 + .03 * tw, 1 + .36 * tw);
    for (let c = 0; c < 3; c++) this.sky.setComponent(c, Math.exp(this.ch[c](e)) * g * this.tint.getComponent(c));
    this.comp = .16 + .16 * sstep(3, -5, e); this.skyRef = lum([this.sky.x, this.sky.y, this.sky.z]);
    const gs = g * (1 - .55 * sstep(-.5, -6, e));                // direct beams (cloud undersides, peaks)
    this.gs = gs;
    this.phys.sun(.03, mu, t); const mx = Math.max(t[0], t[1], t[2], 1e-9);
    this.sunCol.setRGB(t[0] / mx, t[1] / mx, t[2] / mx); this.sunI = mx * gs < 1e-3 ? 0 : mx * gs;
    for (let i = 0; i < 4; i++) { this.phys.sun(.03 + i * .7, mu, t); this.sunAlt[i].set(t[0], t[1], t[2]).multiplyScalar(gs); }
    this.night = sstep(.5, .85, tod); this.aurora = sstep(.7, .95, tod);
    this.moonI = .16 * sstep(.5, .85, tod) * sstep(0, .08, this.moonDir.y);
    this.exposure = exposure(tod);
    const n = sstep(-3, -11, e); this.nightK = n;
    this.nightAmb.set(.0035, .0060, .0125).multiplyScalar(n);
    this.auroraAmb.set(.0022, .0105, .0060).multiplyScalar(this.aurora);
    this.amb.copy(this.sky).add(this.nightAmb).add(this.auroraAmb);
  }
}
