// Boot, module loading and the frame loop. See CONTRACTS.md for how modules plug in.
import * as THREE from 'three';
import { RINK, PUCK, EYE, LAYER, QUALITY } from './config.js';
import { Assets } from './assets.js';

const params = new URLSearchParams(location.search);
const flag = (k) => params.has(k);
const canvas = document.getElementById('gl');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false });
renderer.toneMapping = THREE.NoToneMapping;           // post.js owns exposure + tone mapping
renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // post.js encodes sRGB itself
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.info.autoReset = false;

const coarse = matchMedia('(pointer: coarse)').matches;
let saved = null; try { saved = localStorage.getItem('blackice.quality'); } catch {}
const qName = params.get('q') || saved || (coarse ? 'low' : 'high');

const listeners = new Map();
const events = {
  on(type, fn) { (listeners.get(type) || listeners.set(type, new Set()).get(type)).add(fn); return () => listeners.get(type).delete(fn); },
  emit(type, data = {}) { for (const fn of listeners.get(type) || []) { try { fn(data); } catch (e) { console.error(`[event ${type}]`, e); } } },
};

const camera = new THREE.PerspectiveCamera(62, 1, 0.15, 45000);
camera.position.set(RINK.start.x, EYE, RINK.start.z);
camera.lookAt(0, 1, RINK.goalZ);
camera.layers.enable(LAYER.NO_REFLECT);

const ctx = {
  THREE, renderer, canvas, camera, events, params,
  scene: new THREE.Scene(),
  uiRoot: document.getElementById('ui'),
  quality: { ...(QUALITY[qName] || QUALITY.high) },
  RINK, PUCK, LAYER,
  assets: new Assets(renderer),
  time: { dt: 0, elapsed: 0, scale: 1, frame: 0 },
  size: { width: 1, height: 1, pixelRatio: 1 },
  tod: params.has('tod') ? +params.get('tod') : 0.12,
  env: null,      // filled by sky.js
  atmo: null,     // filled by sky.js
  mods: {},       // every module, by name
  headless: flag('manual'),
};
window.__game = ctx;

// Load order matters: sky first (env/atmo), post last.
const ORDER = ['sky', 'terrain', 'ice', 'props', 'goalie', 'stick', 'game', 'audio', 'ui', 'post'];
const only = params.get('only')?.split(',');
const skip = params.get('skip')?.split(',') || [];

async function loadModule(name) {
  const useReal = (!only || only.includes(name)) && !skip.includes(name);
  if (useReal) {
    try { return await (await import(`./${name}.js`)).create(ctx); }
    catch (e) { console.error(`[module ${name}] failed, using stub`, e); }
  }
  return (await import('./stubs/index.js'))[name](ctx);
}

function resize() {
  const w = innerWidth, h = innerHeight;
  const pr = params.has('pr') ? +params.get('pr') : Math.min(devicePixelRatio || 1, ctx.quality.pixelRatio);
  Object.assign(ctx.size, { width: w, height: h, pixelRatio: pr });
  renderer.setPixelRatio(pr); renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.updateProjectionMatrix();
  for (const m of Object.values(ctx.mods)) m.resize?.(Math.round(w * pr), Math.round(h * pr));
}
ctx.resize = resize;
ctx.setQuality = (name) => {
  Object.assign(ctx.quality, QUALITY[name]);
  try { localStorage.setItem('blackice.quality', name); } catch {}
  resize(); events.emit('quality', { name });
};

const UPDATE = ['game', 'goalie', 'stick', 'sky', 'terrain', 'props', 'ice', 'audio', 'ui'];
function step(realDt) {
  const dt = Math.min(realDt, 1 / 20) * ctx.time.scale;
  ctx.time.dt = dt; ctx.time.realDt = realDt; ctx.time.elapsed += dt; ctx.time.frame++;
  for (const n of UPDATE) ctx.mods[n].update?.(dt);
  if (camOverride) { camera.position.fromArray(camOverride, 0); camera.lookAt(camOverride[3], camOverride[4], camOverride[5]); }
  camera.updateMatrixWorld();
}
function render() {
  renderer.info.reset();
  ctx.mods.ice.preRender?.();     // planar reflection + track RT
  ctx.mods.post.render();
}
let camOverride = params.has('cam') ? params.get('cam').split(',').map(Number) : null;
ctx.setCam = (a) => { camOverride = a; };
ctx.step = (n = 1, dt = 1 / 60) => { for (let i = 0; i < n; i++) step(dt); };
ctx.render = render;

async function boot() {
  const t0 = performance.now();
  for (const [i, name] of ORDER.entries()) {
    events.emit('loading', { name, progress: i / ORDER.length });
    ctx.mods[name] = await loadModule(name);
  }
  // Give every fogged built-in material the shared aerial perspective.
  const seen = new Set();
  ctx.scene.traverse((o) => { for (const m of [].concat(o.material || [])) if (m.fog !== false && !m.isShaderMaterial && !m.isRawShaderMaterial && !seen.has(m)) { seen.add(m); ctx.atmo.apply(m); } });
  resize(); addEventListener('resize', resize);
  if (!ctx.headless) step(1 / 60);
  events.emit('loading', { name: 'done', progress: 1 });
  events.emit('ready', { ms: performance.now() - t0 });
  ctx.ready = true;
  if (ctx.headless) return;
  let last = performance.now();
  renderer.setAnimationLoop((now) => {
    const d = Math.max(0.0001, (now - last) / 1000); last = now;
    step(d); render();
  });
}
boot().catch((e) => { console.error('[boot]', e); events.emit('fatal', { error: e }); });
