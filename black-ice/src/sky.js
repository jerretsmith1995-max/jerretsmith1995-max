// Sky module: atmosphere, clouds, stars, moon, aurora, the key light and the image-based ambient. See CONTRACTS.md.
import * as THREE from 'three';
import { Physics, TW, TH, MW, MH } from './sky/physics.js';
import { halfTexture, target } from './sky/gpu.js';
import { createAtmo } from './sky/atmo.js';
import { Model } from './sky/model.js';
import { SkyView } from './sky/skyview.js';
import { Dome } from './sky/dome.js';
import { sstep } from './sky/curve.js';

export async function create(ctx) {
  const { renderer, scene } = ctx;
  const phys = new Physics(), tTex = halfTexture(phys.T, TW, TH), mTex = halfTexture(phys.M, MW, MH);
  const model = new Model(phys), view = new SkyView(tTex, mTex), atmo = createAtmo(view.target.texture);
  ctx.atmo = atmo;

  const env = ctx.env = {
    sunDir: new THREE.Vector3(), sunColor: new THREE.Color(), sunIntensity: 0, moonDir: new THREE.Vector3(), moonColor: new THREE.Color(.74, .86, 1), moonIntensity: 0,
    ambientColor: new THREE.Color(), night: 0, aurora: 0, exposure: 1, envMap: null, wind: new THREE.Vector3(1.6, 0, .9), sunElevation: 0,
  };

  const blank = (a) => { const t = new THREE.DataTexture(new Uint8Array([0, 0, 0, a]), 1, 1); t.needsUpdate = true; return t; };
  const v3 = () => ({ value: new THREE.Vector3() });
  const U = { uCloudA: { value: blank(255) }, uCloudB: { value: blank(255) }, uAurA: { value: blank(0) }, uAurB: { value: blank(0) }, uNoise: { value: blank(0) },
    uCloudMix: { value: 0 }, uAurMix: { value: 0 }, uStarK: { value: 0 }, uHalo: { value: 1 }, uSunE: v3(), uSunHi: v3(), uMoonE: v3(), uSunDiscCol: v3(), uGal: { value: new THREE.Matrix3() } };
  const dome = new Dome(atmo, U); scene.add(dome.mesh); scene.background = null;

  // One key light: the sun until it sets, then (through zero, blue hour has no shadows) the moon.
  const light = new THREE.DirectionalLight(0xffffff, 1); light.name = 'keyLight'; light.castShadow = true;
  const sh = light.shadow, sc = sh.camera, target0 = new THREE.Vector3(0, 0, -2), HALF = 28, TOP = 7;
  light.target.position.copy(target0); scene.add(light, light.target);
  let shadowDir = new THREE.Vector3(), shadowSize = 0;
  function aimLight(dir) {
    const size = ctx.quality.shadow || 2048;
    if (size !== shadowSize) { shadowSize = size; sh.mapSize.set(size, size); sh.map?.dispose(); sh.map = null; shadowDir.set(0, 0, 0); }
    if (shadowDir.dot(dir) > .9999997) return;                 // move in tiny discrete steps so texels do not crawl between them
    shadowDir.copy(dir); const y = Math.max(dir.y, .035), cy = Math.sqrt(1 - y * y);
    light.position.copy(target0).addScaledVector(shadowDir.set(dir.x, y, dir.z).normalize(), 80); shadowDir.copy(dir);
    const v = HALF * y + TOP * cy;                             // low sun squashes the rink into a thin strip: spend the texels there
    sc.left = -HALF; sc.right = HALF; sc.top = v; sc.bottom = -HALF * y - .6; sc.near = 20; sc.far = 80 + HALF * 1.5; sc.updateProjectionMatrix();
    sh.bias = -.00012; sh.normalBias = .02; sh.radius = 2.2; sh.needsUpdate = true;
  }

  // Image-based ambient: one cube face per frame, then one PMREM pass, only when the light has changed enough to matter.
  const pm = new THREE.PMREMGenerator(renderer); let cube = null, pmTarget = null, envStep = -1, envTod = -9, envLum = 1, envAge = 0, curLum = 1;
  const envSize = () => (ctx.quality.name === 'low' ? 64 : 128);
  function envWork(all) {
    if (envStep < 0) return;
    if (!cube || cube.width !== envSize()) { cube?.dispose(); pmTarget?.dispose(); pmTarget = null; cube = new THREE.WebGLCubeRenderTarget(envSize(), { type: THREE.HalfFloatType, generateMipmaps: false, depthBuffer: false }); envStep = 0; all = true; }
    do {
      if (envStep < 6) {
        const p = dome.envPass; p.uniforms.uFace.value = envStep;
        const old = renderer.getRenderTarget(), ac = renderer.autoClear; renderer.autoClear = false; renderer.setRenderTarget(cube, envStep); renderer.render(p.scene, ctx.camera); renderer.setRenderTarget(old); renderer.autoClear = ac;
        envStep++;
      } else {
        const t = pm.fromCubemap(cube.texture, pmTarget); pmTarget = t; envStep = -1; envLum = curLum; envAge = 0;
        env.envMap = t.texture; if (scene.environment !== t.texture) scene.environment = t.texture;
      }
    } while (all && envStep >= 0);
  }

  let lastTod = -1;
  function apply() { // push model state everywhere
    const m = model, u = atmo.uniforms;
    env.sunDir.copy(m.sunDir); env.sunColor.copy(m.sunCol); env.sunIntensity = m.sunI; env.sunElevation = m.sunEl;
    env.moonDir.copy(m.moonDir); env.moonColor.copy(m.moonCol); env.moonIntensity = m.moonI; env.night = m.night; env.aurora = m.aurora; env.exposure = m.exposure;
    env.ambientColor.setRGB(m.amb.x, m.amb.y, m.amb.z);
    curLum = m.amb.x * .3 + m.amb.y * .5 + m.amb.z * .2;
    u.uSkySun.value.copy(m.sunDir); u.uSkySunAz.value.set(m.sunDir.x, m.sunDir.z).normalize(); u.uSkyMoon.value.copy(m.moonDir);
    u.uSkyMoonCol.value.set(.0016, .0031, .0066).multiplyScalar(m.moonI / .16);
    u.uNightZen.value.set(.0010, .0022, .0052).multiplyScalar(m.nightK); u.uNightHor.value.set(.0034, .0052, .0082).multiplyScalar(m.nightK);
    u.uSkyAurora.value.set(.0010, .0062, .0034).multiplyScalar(m.aurora);
    for (let i = 0; i < 4; i++) u.uSunAlt.value[i].copy(m.sunAlt[i]);
    u.uAirSun.value.copy(m.sunAlt[1]).lerp(m.sunAlt[0], .5); u.uAirAmb.value.copy(m.amb).multiplyScalar(.95);
    u.uAirHaze.value.set(1.1e-4 + 1.5e-4 * sstep(.2, .6, m.tod), 9 + 5 * sstep(.2, .6, m.tod), .74, 1);
    U.uStarK.value = sstep(-6, -12, m.sunEl); U.uHalo.value = 1;
    U.uSunE.value.copy(m.sunAlt[0]); U.uSunHi.value.copy(m.sunAlt[1]);
    U.uMoonE.value.set(.74, .86, 1).multiplyScalar(.10 * sstep(0, .08, m.moonDir.y) * sstep(1, -8, m.sunEl) + .02 * sstep(0, .08, m.moonDir.y));
    U.uSunDiscCol.value.copy(m.sunAlt[0]).multiplyScalar(45);
    const g = dome.envPass.uniforms.uGround.value; g.copy(m.sunAlt[0]).multiplyScalar(Math.max(m.sunDir.y, 0) / Math.PI).add(m.amb).multiplyScalar(.8);
    if (m.sunI > 0) { light.color.copy(m.sunCol); light.intensity = m.sunI; aimLight(m.sunDir); }
    else { light.color.copy(m.moonCol); light.intensity = m.moonI; aimLight(m.moonDir); }
  }

  function update(dt) {
    const jump = Math.abs(ctx.tod - lastTod) > .02;
    if (Math.abs(ctx.tod - lastTod) > 1e-5) { lastTod = ctx.tod; model.update(ctx.tod); view.render(renderer, model); apply(); }
    envAge += ctx.time.realDt || dt;
    if (envStep < 0 && (Math.abs(ctx.tod - envTod) > .006 && envAge > .7 || jump)) { envStep = 0; envTod = ctx.tod; }
    envWork(jump || !pmTarget);
    scene.environmentIntensity = envLum > 0 ? Math.min(2, Math.max(.5, curLum / envLum)) : 1;
  }
  update(0);
  return { update, light, model, setCloudCover() {} };
}
