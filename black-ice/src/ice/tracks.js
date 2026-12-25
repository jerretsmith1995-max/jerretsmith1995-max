// Live skate tracks. Every cut is a segment in one instanced ring buffer that is stamped into two render targets:
// a persistent map of the whole rink, and a fine window that follows the player (redrawn when it moves).
// R cut depth, G scraped powder (both MAX blended), A loose snow (added).
import * as THREE from 'three';
import { rng } from './bake.js';

export const TRACK_AREA = { x: -12.6, z: -24.6, w: 25.2, h: 45.2 };
const OLD = 15000, LIVE = 18000, CAP = OLD + LIVE, WIN = 8;

export function createTracks(ctx) {
  const { renderer } = ctx, low = ctx.quality.name === 'low';
  const maxT = renderer.capabilities.maxTextureSize, aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const gw = Math.min(low ? 1024 : 2048, maxT), gh = Math.min(maxT, Math.round(gw * TRACK_AREA.h / TRACK_AREA.w / 4) * 4);
  const ws = ctx.quality.name === 'high' || ctx.quality.name === 'ultra' ? 2048 : 1024;
  const mk = (w, h) => new THREE.WebGLRenderTarget(w, h, { type: THREE.UnsignedByteType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false, anisotropy: aniso });
  const rink = mk(gw, gh), win = mk(ws, ws);

  const A = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4), B = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4);
  A.setUsage(THREE.DynamicDrawUsage); B.setUsage(THREE.DynamicDrawUsage);
  const geo = new THREE.InstancedBufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); geo.setIndex([0, 1, 2, 0, 2, 3]);
  geo.setAttribute('sA', A); geo.setAttribute('sB', B);
  // draw a sub-range by sliding a window over instance ids
  const mat = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, toneMapped: false, side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true,
    blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor,
    uniforms: { area: { value: new THREE.Vector4() }, texel: { value: .01 }, live: { value: 0 } },
    // sB = width, depth, snow, seed.  width < .06 blade cut | wider: scraped band | depth < 0: soft pile of snow
    vertexShader: `precision highp float; in vec4 sA,sB; uniform vec4 area; uniform float texel; out vec2 vL; flat out float vLen; flat out vec4 vB;
      void main(){ vec2 d=sA.zw-sA.xy; float l=length(d); d=l>1e-5?d/l:vec2(1,0); vec2 n=vec2(-d.y,d.x);
        float r=sB.y<0.?sB.x:(sB.x<.06?.02+texel*1.5:sB.x*.62+.02);
        vec2 q=vec2(position.x*(l*.5+r),position.y*r); vL=q; vLen=l*.5; vB=sB;
        vec2 c=(sA.xy+sA.zw)*.5+d*q.x+n*q.y; gl_Position=vec4((c-area.xy)/area.zw*2.-1.,0.,1.); if(l+sB.x<1e-6) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader: `precision highp float; in vec2 vL; flat in float vLen; flat in vec4 vB; uniform float texel; layout(location=0) out vec4 o;
      float h1(float n){ return fract(sin(n*12.9898)*43758.5453); }
      float n1(float x){ float i=floor(x),f=x-i; f=f*f*(3.-2.*f); return mix(h1(i),h1(i+1.),f); }
      float n2(vec2 p){ vec2 i=floor(p),f=p-i; f=f*f*(3.-2.*f); float a=i.x+i.y*57.; return mix(mix(h1(a),h1(a+1.),f.x),mix(h1(a+57.),h1(a+58.),f.x),f.y); }
      void main(){ float ax=max(abs(vL.x)-vLen,0.), r=length(vec2(ax,vL.y)), s=vB.w*91.;
        if(vB.y<0.){ float k=1.-r/vB.x; k*=.55+.9*n2(vL*38.+s); k=smoothstep(.1,.75,k); o=vec4(0,k*.35*vB.z,0,k*vB.z); return; }
        if(vB.x<.06){
          float hw=vB.x*.5, c=clamp((hw-r)/texel+.5,0.,1.)*min(1.,vB.x/texel);
          float wob=n1(vL.x*46.+s), e=.004+.011*wob*wob, side=vL.y>0.?1.:.55;
          float pw=clamp(1.-(r-hw)/max(e*side,texel*.8),0.,1.)*(.25+.75*n2(vL*vec2(120.,340.)+s))*min(1.,e*side*1.6/texel);
          o=vec4(c*vB.y, max(c*.55,pw*.8)*vB.y, 0, pw*vB.z*.25); return; }
        float k=1.-smoothstep(.75,1.,r/(vB.x*.55)); float g=n2(vec2(vL.x*5.+s,vL.y*170.+s)), g2=n2(vec2(vL.x*2.+s,vL.y*46.+s));
        float st=smoothstep(.45,.9,g*.6+g2*.5);
        o=vec4(k*st*vB.y*.7, k*vB.y*(.3+.7*st), 0, k*vB.z*(.2+.8*g2)*.5); }`,
  });
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; const sc = new THREE.Scene(); sc.add(mesh);
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), cc = new THREE.Color();

  let head = 0, wrapped = false, pendingFrom = 0, pending = 0, full = true, mipAge = 0, dirty = true;
  const center = new THREE.Vector2(1e6, 1e6), tails = Array.from({ length: 6 }, () => ({ x: 0, z: 0, t: -9, w: 0 })), wa = new THREE.Vector4();
  const areaR = new THREE.Vector4(TRACK_AREA.x, TRACK_AREA.z, TRACK_AREA.w, TRACK_AREA.h);

  const put = (i, x0, z0, x1, z1, w, d, sn, seed) => { const a = A.array, b = B.array, k = i * 4; a[k] = x0; a[k + 1] = z0; a[k + 2] = x1; a[k + 3] = z1; b[k] = w; b[k + 1] = d; b[k + 2] = sn; b[k + 3] = seed; };
  function push(x0, z0, x1, z1, w, d, sn) {
    const i = OLD + head; put(i, x0, z0, x1, z1, w, d, sn, (head * .61803) % 1);
    head++; if (pending < LIVE) pending++; if (head >= LIVE) { head = 0; wrapped = true; }
  }
  function old() { // a week of someone else's skating
    const R = rng(11); let i = 0;
    const arc = (x, z, a, len, curl, w, d, sn) => { let c = curl; for (let s = 0; s < len && i < OLD; s += .3) { const nx = x + Math.cos(a) * .3, nz = z + Math.sin(a) * .3; a += c * .3; c += (R() - .5) * .05; const e = Math.min(1, s / 1.2 + .1, (len - s) / 1.2 + .1); if (Math.abs(nx) < 12.3 && nz > -24.3 && nz < 20.3) put(i++, x, z, nx, nz, w, d * e, sn, R()); x = nx; z = nz; } };
    while (i < OLD - 700) {
      const near = R(), x = near < .4 ? (R() + R() - 1) * 9 : (R() - .5) * 23, z = near < .4 ? -16 + (R() + R() - 1) * 9 : -24 + R() * 44, a = R() * 6.283, d = .1 + R() * R() * .55, len = 1.5 + R() * R() * 11, curl = (R() - .5) * (R() < .3 ? .9 : .28);
      arc(x, z, a, len, curl, .0025 + R() * .003, d, .1); if (R() < .35) arc(x + Math.cos(a + 1.57) * .23, z + Math.sin(a + 1.57) * .23, a, len, curl, .003, d * .8, .1);
    }
    while (i < OLD - 20) { const x = (R() - .5) * 21, z = -22 + R() * 40, a = R() * 6.283; arc(x, z, a, .4 + R() * .9, (R() - .5) * 1.6, .1 + R() * .2, .1 + R() * .3, .1); }
    while (i < OLD) put(i++, 0, 0, 0, 0, 0, 0, 0, 0);
  }
  old();

  const range = (attr, from, n) => { attr.clearUpdateRanges(); attr.addUpdateRange(from * 4, n * 4); attr.needsUpdate = true; };
  function draw(rt, area, first, count, clear, texel) {
    if (count <= 0 && !clear) return;
    renderer.setRenderTarget(rt);
    if (clear) renderer.clear();
    mat.uniforms.area.value.copy(area); mat.uniforms.texel.value = texel;
    if (count > 0) { A.offset = 0; geo.instanceCount = count; setBase(first); renderer.render(sc, cam); }
  }
  // WebGL2 has no baseInstance, so partial draws copy the new segments into a small scratch geometry instead.
  const SMALL = 256, sA = new THREE.InstancedBufferAttribute(new Float32Array(SMALL * 4), 4), sB = new THREE.InstancedBufferAttribute(new Float32Array(SMALL * 4), 4);
  sA.setUsage(THREE.DynamicDrawUsage); sB.setUsage(THREE.DynamicDrawUsage);
  const geoS = new THREE.InstancedBufferGeometry(); geoS.setAttribute('position', geo.attributes.position); geoS.setIndex(geo.index); geoS.setAttribute('sA', sA); geoS.setAttribute('sB', sB);
  function setBase(first) { mesh.geometry = first < 0 ? geoS : geo; }

  const api = {
    textures: [rink.texture, win.texture], area: areaR, winArea: wa, texels: new THREE.Vector2(TRACK_AREA.w / gw, WIN / ws),
    push,
    cut(x, z, dx, dz, width = .004, depth = 1) {
      const l = Math.hypot(dx, dz); if (!(l > 1e-6)) return; dx /= l; dz /= l;
      const t = ctx.time.elapsed; let best = null, bd = 1.3, oldest = tails[0];
      for (const q of tails) {
        if (q.t < oldest.t) oldest = q;
        if (t - q.t > .2 || (q.w > .06) !== (width > .06)) continue;
        const ex = x - q.x, ez = z - q.z, d = Math.hypot(ex, ez), lat = Math.abs(ex * dz - ez * dx);
        if (d < bd && (lat < .035 + d * .35 || d < .02 || width > .06)) { bd = d; best = q; }
      }
      const wide = width > .06, sn = wide ? .35 : .5;
      if (!best) { oldest.x = x; oldest.z = z; oldest.t = t; oldest.w = width; push(x - dx * .015, z - dz * .015, x + dx * .015, z + dz * .015, width, depth * .6, sn); return; }
      best.t = t; if (bd < .025) return;
      push(best.x, best.z, x, z, width, depth, sn); best.x = x; best.z = z; best.w = width;
    },
    pile(x, z, r, amt) { push(x, z, x + .001, z, r, -1, amt); },
    clear() { head = 0; wrapped = false; pending = 0; full = true; },
    flush(camera) {
      if (!pending && !full && !needsWindow(camera)) { if (dirty && ++mipAge > 5) remip(); return; }
      const rt = renderer.getRenderTarget(), ac = renderer.autoClear; renderer.autoClear = false;
      renderer.getClearColor(cc); const ca = renderer.getClearAlpha(); renderer.setClearColor(0, 0);
      const first = OLD + ((head - pending) % LIVE + LIVE) % LIVE, moved = needsWindow(camera), n = pending;
      if (full) { A.clearUpdateRanges(); B.clearUpdateRanges(); A.needsUpdate = B.needsUpdate = true; }
      else if (n) { if (first + n <= CAP) { range(A, first, n); range(B, first, n); } else { A.clearUpdateRanges(); B.clearUpdateRanges(); A.needsUpdate = B.needsUpdate = true; } }
      if (moved) { const g = WIN / ws * 16; center.set(Math.round(aim.x / g) * g, Math.round(aim.y / g) * g); wa.set(center.x - WIN / 2, center.y - WIN / 2, WIN, WIN); }
      const live = wrapped ? CAP : OLD + head;
      const mip = full || mipAge++ > 5; rink.texture.generateMipmaps = mip; win.texture.generateMipmaps = mip || moved; dirty = !mip; if (mip) mipAge = 0;
      if (n && !(full && moved)) for (let o = 0; o < n; o += SMALL) {
        const c = Math.min(SMALL, n - o);
        for (let j = 0; j < c; j++) { const s = (OLD + (first - OLD + o + j) % LIVE) * 4; for (let k = 0; k < 4; k++) { sA.array[j * 4 + k] = A.array[s + k]; sB.array[j * 4 + k] = B.array[s + k]; } }
        sA.needsUpdate = sB.needsUpdate = true; geoS.instanceCount = c;
        if (!full) { renderer.setRenderTarget(rink); mat.uniforms.area.value.copy(areaR); mat.uniforms.texel.value = api.texels.x; mesh.geometry = geoS; renderer.render(sc, cam); }
        if (!moved) { renderer.setRenderTarget(win); mat.uniforms.area.value.copy(wa); mat.uniforms.texel.value = api.texels.y; mesh.geometry = geoS; renderer.render(sc, cam); }
      }
      if (full) draw(rink, areaR, 0, live, true, api.texels.x);
      if (moved || full) draw(win, wa, 0, live, true, api.texels.y);
      full = false; pending = 0;
      renderer.setClearColor(cc, ca); renderer.autoClear = ac; renderer.setRenderTarget(rt);
    },
  };
  function remip() { // refresh minified levels a few frames after the last cut
    const rt = renderer.getRenderTarget(), ac = renderer.autoClear; renderer.autoClear = false;
    geoS.instanceCount = 1; sA.array.fill(0); sB.array.fill(0); sA.needsUpdate = sB.needsUpdate = true; mesh.geometry = geoS;
    for (const t of [rink, win]) { t.texture.generateMipmaps = true; renderer.setRenderTarget(t); renderer.render(sc, cam); }
    renderer.autoClear = ac; renderer.setRenderTarget(rt); dirty = false; mipAge = 0;
  }
  const aim = new THREE.Vector2(), f = new THREE.Vector3();
  function needsWindow(camera) { // centre it where the player looks at the ice
    camera.getWorldDirection(f); const k = Math.min(2.4, Math.hypot(f.x, f.z) * 2.6) / Math.max(1e-3, Math.hypot(f.x, f.z));
    aim.set(camera.position.x + f.x * k, camera.position.z + f.z * k);
    return Math.max(Math.abs(aim.x - center.x), Math.abs(aim.y - center.y)) > 1.1;
  }
  return api;
}
