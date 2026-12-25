// The camera: HDR MSAA scene target -> resolve (AO, shafts) -> focus and shutter -> lens -> film curve and grade -> finish.
// Everything after the scene pass is hand-written; see src/post/*.
import * as THREE from 'three';
import { createPasses, shared } from './post/pass.js';
import { createBloom } from './post/bloom.js';
import { createGrade } from './post/grade.js';
import { createAO } from './post/ao.js';
import { createShafts } from './post/shafts.js';
import { createDOF } from './post/dof.js';
import { createMotion } from './post/motion.js';
import { createGovernor } from './post/governor.js';
import { METER, RESOLVE, DISPLAY, DISPLAY_VERT, AA, FINISH, FROST } from './post/display.js';

const TIERS = {
  low:    { depth: false, ao: null,   motion: 0,  dof: 0,  shafts: false, bloomShift: 2, bloomLevels: 5, aa: false, ca: 0,    sharp: 0 },
  medium: { depth: true,  ao: [2, 3], motion: 7,  dof: 28, shafts: true,  bloomShift: 1, bloomLevels: 6, aa: true,  ca: .010, sharp: .10 },
  high:   { depth: true,  ao: [2, 4], motion: 10, dof: 44, shafts: true,  bloomShift: 1, bloomLevels: 7, aa: true,  ca: .012, sharp: .11 },
  ultra:  { depth: true,  ao: [3, 5], motion: 14, dof: 72, shafts: true,  bloomShift: 1, bloomLevels: 7, aa: true,  ca: .012, sharp: .11 },
};

export async function create(ctx) {
  const { renderer, scene, camera, params } = ctx, gl = renderer.getContext();
  const half = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
  const TYPE = half ? THREE.HalfFloatType : THREE.UnsignedByteType;
  const samplesFor = (fmt) => { try { return gl.getInternalformatParameter(gl.RENDERBUFFER, fmt, gl.SAMPLES)?.[0] || 0; } catch { return 0; } };
  const maxSamples = Math.min(samplesFor(half ? gl.RGBA16F : gl.RGBA8), samplesFor(gl.DEPTH_COMPONENT24));
  const NEAR = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
  const rt = (w, h, name, o = {}) => {
    const t = new THREE.WebGLRenderTarget(w, h, { type: TYPE, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, stencilBuffer: false, generateMipmaps: false, ...o });
    t.texture.name = 'post:' + name; targets.add(t); t.addEventListener('dispose', () => targets.delete(t)); return t;
  };
  const targets = new Set();

  // Camera state shared by every depth-reading pass.
  const F = { tDepth: shared({ value: null }), uDepthK: shared({ value: new THREE.Vector3() }), uProjK: shared({ value: new THREE.Vector4() }), uRes: shared({ value: new THREE.Vector2() }) };
  const passes = createPasses(renderer), bloom = createBloom(passes, rt), grade = createGrade();
  const ao = createAO(passes, rt, F), shafts = createShafts(passes, rt, F), dof = createDOF(passes, rt, F), motion = createMotion(passes, F);
  const sunU = shared({ value: new THREE.Vector4() }); // uv, 1/aspect, disc radius (0 = off screen)

  const meter = passes.make('meter', METER, { tSrc: null, tScene: null, tPrev: null, uExposure: 1, uKey: -2, uStrength: .35, uRange: .5, uAlpha: 1, uAlphaSun: 1, uSun: sunU, uSunLum: 60 });
  const resolve = passes.make('resolve', RESOLVE, { ...F, tSrc: null, tAo: null, tShaft: null, uExposure: 1, uAoK: 0, uShaftK: 0, uShaftDist: 1500, uShaftTint: new THREE.Vector3(1, 1, 1) });
  const displayU = { tHdr: null, tBloom: null, tWide: null, tFrost: null, tMeter: null, uExposure: 1, uBloom: .05, uAspect: 1, uVig: .28, uFrost: 0, uDither: 0, uSun: sunU, uSunTint: new THREE.Vector3(), uWb: grade.wb, uSh: grade.sh, uHi: grade.hi, uPower: 1, uSat: 1, uLift: 0 };
  const display = passes.make('display', DISPLAY, displayU, { vert: DISPLAY_VERT });
  const displayLow = passes.make('display-8bit', DISPLAY, null, { share: display, vert: DISPLAY_VERT, defines: { DITHER: 1 } });
  const aa = passes.make('fxaa', AA, { tLdr: null });
  const finishU = { tLdr: null, uOut: new THREE.Vector2(), uSeed: 0, uGrain: .03, uSharp: .1, uCa: 0, uGrainSize: 1 };
  const finish = passes.make('finish', FINISH, finishU), finishUp = passes.make('finish-up', FINISH, null, { share: finish, defines: { UPSCALE: 1 } }), finishLow = passes.make('finish-low', FINISH, null, { share: finish, defines: { CHEAP: 1 } });
  const frostMat = passes.make('frost', FROST);

  let outW = 0, outH = 0, W = 0, H = 0, scale = 1, tier = TIERS.high, key = '', sceneRT = null, hdrA = null, hdrB = null, ldrA = null, ldrB = null;
  const meterRT = [rt(1, 1, 'meter0', NEAR), rt(1, 1, 'meter1', NEAR)]; let mi = 0, snap = true;
  let frostRT = null, frost = 0;
  let focus = null, focusNow = 10, stop = 0;
  const v3 = new THREE.Vector3(), v4 = new THREE.Vector4();

  function freeTargets() { sceneRT?.depthTexture?.dispose(); for (const t of [sceneRT, hdrA, hdrB, ldrA, ldrB]) t?.dispose(); sceneRT = hdrA = hdrB = ldrA = ldrB = null; bloom.dispose(); ao.dispose(); shafts.dispose(); dof.dispose(); }
  function allocate(force) {
    if (!outW) return;
    const s = Math.min(1, scale), w = Math.max(16, Math.round(outW * s)), h = Math.max(16, Math.round(outH * s)), q = ctx.quality;
    const k = `${w}x${h}:${q.name}:${q.msaa}`; if (k === key && !force) return; key = k; W = w; H = h;
    Object.assign(ctx.size, { renderWidth: w, renderHeight: h, renderScale: s });
    freeTargets(); tier = TIERS[q.name] || TIERS.high;
    sceneRT = rt(W, H, 'scene', { depthBuffer: true, samples: Math.min(q.msaa || 0, maxSamples) });
    if (tier.depth) { const d = sceneRT.depthTexture = new THREE.DepthTexture(W, H, renderer.state.buffers.depth.getReversed?.() ? THREE.FloatType : THREE.UnsignedIntType); d.name = 'post:depth'; d.minFilter = d.magFilter = THREE.NearestFilter; }
    if (tier.depth) hdrA = rt(W, H, 'hdrA');
    ldrA = rt(W, H, 'ldrA', tier.depth ? {} : { type: THREE.UnsignedByteType }); if (tier.aa) ldrB = rt(W, H, 'ldrB');
    bloom.resize(W, H, tier.bloomShift, tier.bloomLevels);
    if (tier.ao) ao.resize(W, H); if (tier.shafts) shafts.resize(W, H); if (tier.dof) dof.resize(W, H);
    F.tDepth.ref.value = sceneRT.depthTexture; F.uRes.ref.value.set(W, H); motion.reset();
  }

  // ---- adaptive resolution
  let selfChange = false;
  const governor = createGovernor({
    enabled: !ctx.headless && params.get('gov') !== '0' && !params.has('pr'),
    getQuality: () => ctx.quality.name,
    setScale: (s) => { scale = s; allocate(); },
    setQuality: (n) => { selfChange = true; try { ctx.setQuality(n); } finally { selfChange = false; } console.info('[post] stepping quality down to', n); },
  });
  if (params.has('q')) governor.lock();
  ctx.events.on('quality', () => { if (!selfChange) governor.lock(); allocate(); });
  document.addEventListener('visibilitychange', () => governor.resetTimer());
  ctx.events.on('stop', (e) => { frost = Math.min(1, frost + .3 * Math.min(1, e?.intensity || 0)); });
  ctx.events.on('attemptStart', () => { snap = snap || focus !== null; motion.reset(); });

  // ---- context loss: three rebuilds GPU objects; only our history needs restarting
  let lost = false;
  ctx.canvas.addEventListener('webglcontextlost', () => { lost = true; });
  ctx.canvas.addEventListener('webglcontextrestored', () => { lost = false; key = ''; allocate(true); snap = true; frostRT?.dispose(); frostRT = null; motion.reset(); governor.resetTimer(); });

  const stats = { passes: 0, motion: false, dof: false, shafts: false };
  function readCamera() {
    const P = camera.projectionMatrix.elements, n = camera.near, f = camera.far, rev = renderer.state.buffers.depth.getReversed?.();
    F.uDepthK.ref.value.set(n * f, rev ? n : f, rev ? f - n : n - f);
    F.uProjK.ref.value.set(1 / P[0], 1 / P[5], P[8], P[9]);
  }
  function sunOnScreen(env) {
    const s = sunU.ref.value.set(0, 0, H / W, 0); if (!env.sunDir || !(env.sunIntensity > .001)) return false;
    v4.set(env.sunDir.x, env.sunDir.y, env.sunDir.z, 0).applyMatrix4(camera.matrixWorldInverse); if (v4.z > -.05) return false;
    const P = camera.projectionMatrix.elements; s.x = (-v4.x / v4.z * P[0] - P[8]) * .5 + .5; s.y = (-v4.y / v4.z * P[5] - P[9]) * .5 + .5;
    if (s.x > -.02 && s.x < 1.02 && s.y > -.02 && s.y < 1.02) s.w = .0040 * P[5] * .5; // a little inside the 0.53 degree disc
    return s.x > -.35 && s.x < 1.35 && s.y > -.35 && s.y < 1.35;
  }

  function render() {
    if (!sceneRT || lost) return;
    if (!ctx.headless) governor.tick(performance.now());
    const env = ctx.env || {}, auto = renderer.autoClear, t = ctx.time, dt = Math.min(.1, t.realDt || 1 / 60), steady = ctx.headless;
    renderer.setRenderTarget(sceneRT); renderer.render(scene, camera);
    renderer.autoClear = false;
    readCamera(); grade.update(ctx.tod);
    const exposure = Math.min(1e3, Math.max(1e-3, Number.isFinite(env.exposure) ? env.exposure : 1)) * 2 ** grade.ev;
    const low = !tier.depth, sunNear = sunOnScreen(env), S = sunU.ref.value, sunK = Math.min(1, (env.sunIntensity || 0) / 1.5);
    let hdr = sceneRT.texture; stats.motion = stats.dof = stats.shafts = false;
    if (!low) {
      const r = resolve.u; r.tSrc.value = hdr; r.uExposure.value = exposure; r.uAoK.value = 0; r.uShaftK.value = 0;
      if (tier.ao && post.ao > 0) { ao.render(H, tier.ao[0], tier.ao[1]); r.tAo.value = ao.texture; r.uAoK.value = post.ao; }
      // Shafts want last frame's half-res image: the bloom chain has not run yet and the lag is invisible at this blur.
      const haze = post.shafts * sunK * THREE.MathUtils.smoothstep(.45 - (env.sunDir?.y ?? 1), 0, .3);
      if (tier.shafts && sunNear && haze > .01) { shafts.render(hdr, S.x, S.y, W / H, exposure); r.tShaft.value = shafts.texture; r.uShaftK.value = haze; stats.shafts = true; }
      passes.draw(resolve, hdrA); hdr = hdrA.texture;
      let src = hdrA; const spare = () => { if (src === hdrA) return hdrB || (hdrB = rt(W, H, 'hdrB')); return hdrA; };
      const want = focus !== null && tier.dof ? 1 : 0; stop += (want - stop) * (steady ? 1 : 1 - Math.exp(-dt / .12)); if (want && stop < .02) focusNow = focus;
      if (focus !== null) focusNow = steady ? focus : Math.exp(Math.log(focusNow) + (Math.log(focus) - Math.log(focusNow)) * (1 - Math.exp(-dt / .14)));
      if (stop > .02 && tier.dof) { const d = spare(); dof.render(src.texture, d, H, focusNow, stop * post.aperture, exposure, tier.dof); src = d; stats.dof = true; } else if (!want && stop <= .02) { stop = 0; }
      const moving = motion.begin(camera, t.frame);
      if (tier.motion && moving && post.shutter > 0) { const d = spare(); motion.material.u.uShutter.value *= post.shutter; motion.render(src.texture, d, tier.motion, t.frame); src = d; stats.motion = true; }
      hdr = src.texture;
    }
    bloom.render(hdr, W, H, exposure);
    const m = meter.u; m.tSrc.value = bloom.mips[Math.min(low ? 2 : 3, bloom.mips.length - 1)].texture; m.tScene.value = sceneRT.texture; m.tPrev.value = meterRT[mi].texture;
    m.uExposure.value = exposure; m.uKey.value = grade.key; m.uAlpha.value = snap || steady ? 1 : 1 - Math.exp(-dt / 1.4); m.uAlphaSun.value = snap || steady ? 1 : 1 - Math.exp(-dt / .05);
    mi ^= 1; passes.draw(meter, meterRT[mi]); snap = false;

    const u = display.u; u.tHdr.value = hdr; u.tBloom.value = bloom.texture; u.tMeter.value = meterRT[mi].texture; u.uExposure.value = exposure;
    u.uBloom.value = grade.bloom * post.bloom; u.uAspect.value = W / H; u.uPower.value = grade.power; u.uSat.value = grade.sat; u.uLift.value = grade.lift; u.uDither.value = t.frame & 63;
    frost = steady && post.frost !== null ? post.frost : frost * Math.exp(-dt / 2.2); if (frost < .02) frost = 0;
    if (frost && !frostRT) { frostRT = rt(low ? 256 : 512, low ? 256 : 512, 'frost'); passes.draw(frostMat, frostRT); }
    u.uFrost.value = low ? 0 : frost * .8; u.tFrost.value = frostRT?.texture || bloom.texture; u.tWide.value = bloom.wide;
    if (env.sunColor) { const c = env.sunColor, mx = Math.max(c.r, c.g, c.b, 1e-3); v3.set(c.r / mx, c.g / mx, c.b / mx).lerp(ONE, .35); u.uSunTint.value.copy(v3).multiplyScalar(sunK * post.glare); }
    passes.draw(low ? displayLow : display, ldrA);

    let out = ldrA; if (tier.aa) { aa.u.tLdr.value = ldrA.texture; passes.draw(aa, ldrB); out = ldrB; }
    const f = finish.u; f.tLdr.value = out.texture; f.uSeed.value = t.frame & 0xffff; f.uGrain.value = grade.grain * post.grain; f.uGrainSize.value = Math.max(1, (outH / 1000) * .9);
    f.uCa.value = tier.ca * post.ca; f.uSharp.value = tier.sharp * (scale < 1 ? 1.5 : 1); f.uOut.value.set(outW, outH);
    passes.draw(low ? finishLow : W < outW ? finishUp : finish, null);
    renderer.autoClear = auto;
  }
  const ONE = new THREE.Vector3(1, 1, 1);

  const post = {
    render,
    // Distance in metres to hold sharp, or null for deep focus.
    setFocus(d) { focus = d === null || d === undefined || !Number.isFinite(d) ? null : THREE.MathUtils.clamp(d, .3, 2e3); },
    resize(w, h) { outW = Math.max(16, w); outH = Math.max(16, h); allocate(); governor.resetTimer(); },
    // Artist multipliers, live-tweakable from the console: __game.mods.post.ao = 0
    ao: .8, shafts: 1, bloom: 1, glare: 1, grain: 1, ca: 1, shutter: 1, aperture: 1, frost: null,
    grade, governor, stats, targets, passes,
    dispose() { freeTargets(); frostRT?.dispose(); meterRT.forEach((r) => r.dispose()); passes.dispose(); },
  };
  return post;
}
