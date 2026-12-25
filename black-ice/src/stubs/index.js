// Minimal stand-ins so any one module can be developed alone (?only=ice,sky) and so a broken module never takes the game down.
import * as THREE from 'three';
import { RINK, PUCK, EYE } from '../config.js';

export function sky(ctx) {
  const env = ctx.env = {
    sunDir: new THREE.Vector3(0.35, 0.12, -1).normalize(), sunColor: new THREE.Color(1, .62, .32), sunIntensity: 4,
    moonDir: new THREE.Vector3(-.4, .5, -.6).normalize(), ambientColor: new THREE.Color(.35, .5, .8),
    night: 0, aurora: 0, exposure: 1, envMap: null,
  };
  const c = new THREE.Color(.45, .6, .85); ctx.scene.background = c;
  const l = new THREE.DirectionalLight(env.sunColor, env.sunIntensity); l.position.copy(env.sunDir).multiplyScalar(60); l.castShadow = true;
  Object.assign(l.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 140 }); l.shadow.mapSize.set(1024, 1024);
  ctx.scene.add(l, l.target, new THREE.HemisphereLight(0x9fc0ff, 0xaab4c0, 1.2)); l.target.position.set(0, 0, -6);
  ctx.atmo = { uniforms: {}, glsl: 'vec3 applyAtmosphere(vec3 c, vec3 worldPos, vec3 camPos){ float d=distance(worldPos,camPos); return mix(vec3(.5,.6,.8), c, exp(-d*.00006)); }', apply(m) { return m; } };
  return { update() { env.night = THREE.MathUtils.smoothstep(ctx.tod, .5, .85); env.aurora = THREE.MathUtils.smoothstep(ctx.tod, .75, .95); } };
}
export function terrain() { return { update() {}, heightAt: () => 0 }; }
export function ice(ctx) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x1b3040, roughness: .15 }));
  m.receiveShadow = true; ctx.scene.add(m);
  return { mesh: m, update() {}, preRender() {}, addTrack() {}, spray() {}, clearTracks() {} };
}
export function props(ctx) {
  const g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: 0xb01818, roughness: .4 }), r = RINK.postRadius;
  const bar = (len, x, y, rot) => { const b = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, 12), mat); b.position.set(x, y, 0); if (rot) b.rotation.z = Math.PI / 2; b.castShadow = true; g.add(b); };
  bar(RINK.goalHeight, -RINK.goalWidth / 2, RINK.goalHeight / 2); bar(RINK.goalHeight, RINK.goalWidth / 2, RINK.goalHeight / 2); bar(RINK.goalWidth, 0, RINK.goalHeight, 1);
  g.position.z = RINK.goalZ; ctx.scene.add(g);
  return { update() {}, netHit() {}, setTargets() {}, hitTarget() {} };
}
export function goalie(ctx) {
  const m = new THREE.Mesh(new THREE.CapsuleGeometry(.35, .8), new THREE.MeshStandardMaterial({ color: 0x224488 })); m.position.set(0, .75, RINK.goalZ + .9); m.castShadow = true; ctx.scene.add(m);
  return { object: m, update() { m.position.x = THREE.MathUtils.clamp((ctx.mods.game?.puck?.position.x || 0) * .12, -.6, .6); }, setVisible(v) { m.visible = v; }, setDifficulty() {}, reset() {}, onShot() {}, react() {},
    getColliders: () => [{ type: 'capsule', a: new THREE.Vector3(m.position.x, .35, m.position.z), b: new THREE.Vector3(m.position.x, 1.15, m.position.z), r: .35, part: 'body', restitution: .3 }], getPose: () => [m.position.x], setPose(p) { m.position.x = p[0]; } };
}
export function stick(ctx) { return { update() {}, setVisible() {} }; }
export function game(ctx) {
  const puck = { position: new THREE.Vector3(.3, PUCK.half, RINK.start.z - 1.6), velocity: new THREE.Vector3(), quaternion: new THREE.Quaternion(), controlled: true };
  const player = { position: new THREE.Vector3(RINK.start.x, 0, RINK.start.z), velocity: new THREE.Vector3(), yaw: 0, pitch: -.12, lean: 0, bob: 0, stride: 0, eye: EYE };
  const blade = { position: new THREE.Vector3(.35, .03, RINK.start.z - 1.7), yaw: 0, charge: 0, phase: 'carry', phaseT: 0, side: 1 };
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(PUCK.radius, PUCK.radius, PUCK.half * 2, 24), new THREE.MeshStandardMaterial({ color: 0x0a0a0a, roughness: .6 })); mesh.castShadow = true; ctx.scene.add(mesh);
  return { puck, player, blade, state: { mode: 'menu', round: 0, score: 0, shotsLeft: 5, goals: 0 }, start() {}, update() { mesh.position.copy(puck.position); } };
}
export function audio() { return { update() {}, unlock() {}, setVolume() {} }; }
export function ui() { return { update() {} }; }
export function post(ctx) { // direct to screen, simple exposure
  return { resize() {}, render() { const r = ctx.renderer; r.toneMapping = THREE.ACESFilmicToneMapping; r.outputColorSpace = THREE.SRGBColorSpace; r.setRenderTarget(null); r.render(ctx.scene, ctx.camera); r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; } };
}
