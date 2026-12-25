// Load-time GPU bakes: tileable noise, gradients, the methane column field, crack distance fields and micro scratches.
// Everything here is generated, so the lake ships with no texture downloads.
import * as THREE from 'three';

export const VS = `
out vec2 vUv;
void main(){ vUv = position.xy*.5+.5; gl_Position = vec4(position.xy,0.,1.); }`;
const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
tri.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9);
const quad = new THREE.Mesh(tri); quad.frustumCulled = false;
const qScene = new THREE.Scene(); qScene.add(quad);
export function fullscreen(renderer, material, target) {
  quad.material = material;
  const old = renderer.getRenderTarget();
  renderer.setRenderTarget(target); renderer.render(qScene, cam); renderer.setRenderTarget(old);
}
export function pass(fragmentShader, uniforms) {
  return new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader, uniforms, depthTest: false, depthWrite: false, toneMapped: false, fog: false });
}
export const rng = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

const NOISE = `
precision highp float; in vec2 vUv; layout(location=0) out vec4 o;
uint hu(uvec2 q){ q = q*uvec2(1597334673u,3812015801u); uint n=(q.x^q.y)*1597334673u; n^=n>>15; n*=2246822519u; return n^(n>>13); }
vec2 h2(vec2 p, float per, float seed){ p=mod(p,per); uint n=hu(uvec2(p+seed*173.)); return vec2(float(n&65535u),float(n>>16))/65535.; }
float gn(vec2 p,float per,float s){ vec2 i=floor(p),f=p-i,u=f*f*f*(f*(f*6.-15.)+10.);
  vec2 a=h2(i,per,s)*2.-1.,b=h2(i+vec2(1,0),per,s)*2.-1.,c=h2(i+vec2(0,1),per,s)*2.-1.,d=h2(i+1.,per,s)*2.-1.;
  return mix(mix(dot(a,f),dot(b,f-vec2(1,0)),u.x),mix(dot(c,f-vec2(0,1)),dot(d,f-1.),u.x),u.y); }
float fbm(vec2 p,float per,float s,int oct,float g){ float a=1.,v=0.; for(int i=0;i<7;i++){ if(i>=oct) break; v+=a*gn(p*per,per,s+float(i)); per*=2.; a*=g; } return v; }
vec2 worley(vec2 p,float per,float s){ p*=per; vec2 i=floor(p),f=p-i; float a=9.,b=9.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y),o=h2(i+g,per,s); float d=length(g+o-f); if(d<a){b=a;a=d;} else b=min(b,d);} return vec2(a,b); }
float dots(vec2 p,float per,float s){ p*=per; vec2 i=floor(p),f=p-i; float v=0.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y),o=h2(i+g,per,s),q=h2(i+g,per,s+9.); float r=.04+.22*pow(q.x,5.); float d=length(g+o-f); v=max(v,(1.-smoothstep(r*.5,r,d))*(.35+.65*q.y)*step(.35,q.y)); } return v; }
float fA(vec2 p){ return fbm(p,6.,1.,6,.5); }
float fB(vec2 p){ return fbm(p,14.,20.,5,.55); }
`;

export function bakeNoise(renderer) {
  const mk = (s, half) => new THREE.WebGLRenderTarget(s, s, {
    type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping,
    minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false,
    anisotropy: Math.min(8, renderer.capabilities.getMaxAnisotropy()),
  });
  const a = mk(1024), b = mk(1024, true);
  const m1 = pass(NOISE + `void main(){ vec2 p=vUv; vec2 w=worley(p+.012*vec2(fB(p),fB(p.yx+.3)),22.,3.);
    float web=1.-smoothstep(0.,.16,w.y-w.x);
    o=vec4(fA(p)*.62+.5, fB(p)*.62+.5, web, dots(p,34.,5.)); }`, {});
  const m2 = pass(NOISE + `void main(){ vec2 p=vUv; float e=1./1024.;
    o=vec4(fA(p+vec2(e,0))-fA(p-vec2(e,0)), fA(p+vec2(0,e))-fA(p-vec2(0,e)), fB(p+vec2(e,0))-fB(p-vec2(e,0)), fB(p+vec2(0,e))-fB(p-vec2(0,e)))/(2.*e); }`, {});
  fullscreen(renderer, m1, a); fullscreen(renderer, m2, b);
  m1.dispose(); m2.dispose();
  return { noise: a.texture, grad: b.texture };
}

// Instanced quads around segments/points; the nearest one wins through the depth test, giving an exact distance field.
function stampField(renderer, { size, tile, list, frag, clear, half = true, mip = false, blend = false }) {
  const rt = new THREE.WebGLRenderTarget(size, size, {
    type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping,
    minFilter: mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: mip, depthBuffer: !blend,
    anisotropy: mip ? Math.min(8, renderer.capabilities.getMaxAnisotropy()) : 1,
  });
  // list: {x0,z0,x1,z1,w, b:[4]}; duplicate across the tile border
  const A = [], B = [], W = [];
  for (const s of list) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
    const x0 = s.x0 + i * tile, x1 = s.x1 + i * tile, z0 = s.z0 + j * tile, z1 = s.z1 + j * tile;
    if (Math.max(x0, x1) + s.w < 0 || Math.min(x0, x1) - s.w > tile || Math.max(z0, z1) + s.w < 0 || Math.min(z0, z1) - s.w > tile) continue;
    A.push(x0, z0, x1, z1); B.push(...s.b); W.push(s.w);
  }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('sA', new THREE.InstancedBufferAttribute(new Float32Array(A), 4));
  g.setAttribute('sB', new THREE.InstancedBufferAttribute(new Float32Array(B), 4));
  g.setAttribute('sW', new THREE.InstancedBufferAttribute(new Float32Array(W), 1));
  g.instanceCount = W.length;
  const m = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, uniforms: { tile: { value: tile } }, toneMapped: false, side: THREE.DoubleSide, depthTest: !blend, depthWrite: !blend,
    vertexShader: `in vec4 sA,sB; in float sW; uniform float tile; out vec2 vP; flat out vec4 vA,vB; flat out float vW;
      void main(){ vec2 d=sA.zw-sA.xy; float l=length(d); d=l>1e-5?d/l:vec2(1,0); vec2 n=vec2(-d.y,d.x);
        vec2 c=(sA.xy+sA.zw)*.5; vP=c+d*position.x*(l*.5+sW)+n*position.y*sW; vA=sA; vB=sB; vW=sW; gl_Position=vec4(vP/tile*2.-1.,0.,1.); }`,
    fragmentShader: `precision highp float; in vec2 vP; flat in vec4 vA,vB; flat in float vW; layout(location=0) out vec4 o;
      void main(){ vec2 d=vA.zw-vA.xy; float l2=max(dot(d,d),1e-9); float t=clamp(dot(vP-vA.xy,d)/l2,0.,1.); vec2 q=vP-(vA.xy+d*t); float r=length(q); if(r>vW) discard; ${frag} }`,
  });
  if (blend) Object.assign(m, { transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; const sc = new THREE.Scene(); sc.add(mesh);
  const old = renderer.getRenderTarget(), oc = renderer.getClearColor(new THREE.Color()), oa = renderer.getClearAlpha();
  renderer.setRenderTarget(rt);
  const c = rt; const fill = pass(`precision highp float; layout(location=0) out vec4 o; void main(){ o=vec4(${clear}); }`, {});
  renderer.setClearColor(0, 0); renderer.clear();
  const ac = renderer.autoClear; renderer.autoClear = false;
  fullscreen(renderer, fill, c); renderer.setRenderTarget(rt); renderer.render(sc, cam);
  renderer.autoClear = ac; renderer.setClearColor(oc, oa); renderer.setRenderTarget(old);
  fill.dispose(); m.dispose(); g.dispose();
  return rt.texture;
}

// Stacked methane discs share a column. Each texel stores the offset to its column centre, the column radius and an id.
export const COL_TILE = 5;
export function bakeColumns(renderer) {
  const T = COL_TILE, R = rng(71), pts = [];
  for (const [n, a, b] of [[9, .3, .2], [34, .19, .12], [130, .11, .06], [420, .05, .018]]) for (let k = 0, made = 0; k < n * 60 && made < n; k++) {
    const r = a + (b - a) * R(), x = R() * T, z = R() * T;
    if (x < .02 || z < .02 || x > T - .02 || z > T - .02) continue;
    let ok = true;
    for (const p of pts) { let dx = Math.abs(p.x - x), dz = Math.abs(p.z - z); dx = Math.min(dx, T - dx); dz = Math.min(dz, T - dz); if (dx * dx + dz * dz < (r * 1.12 + p.r * 1.12 + .02) ** 2) { ok = false; break; } }
    if (ok) { pts.push({ x, z, r }); made++; }
  }
  const list = pts.map((p) => ({ x0: p.x, z0: p.z, x1: p.x, z1: p.z, w: p.r * 1.12 + .009, b: [p.r, R(), 0, 0] }));
  return stampField(renderer, { size: 1024, tile: T, list, clear: '0.,0.,-10.,0.', frag: 'gl_FragDepth=r/vW; o=vec4(vP-vA.xy,vB.x,vB.y);' });
}

function walk(R, x, z, a, len, step, curl, kink) {
  const pts = [[x, z]]; let c = (R() - .5) * curl;
  for (let s = 0; s < len; s += step) {
    c += (R() - .5) * curl * .35; c *= .94; a += c * step + (R() < kink ? (R() - .5) * .9 : 0) + (R() - .5) * .16 * Math.sqrt(step);
    x += Math.cos(a) * step; z += Math.sin(a) * step; pts.push([x, z, a]);
  }
  return pts;
}
const toSegs = (pts, w, fn) => pts.slice(1).map((p, i) => ({ x0: pts[i][0], z0: pts[i][1], x1: p[0], z1: p[1], w, b: fn(i / Math.max(1, pts.length - 2), p) }));
const mod = (v, t) => ((v % t) + t) % t;
function wrapSegs(list, T) { for (const s of list) { const dx = mod(s.x0, T) - s.x0, dz = mod(s.z0, T) - s.z0; s.x0 += dx; s.x1 += dx; s.z0 += dz; s.z1 += dz; } return list; }
// stop a walk where it runs into an existing crack, which gives real T junctions
function clip(pts, list, T, r) {
  for (let i = 3; i < pts.length; i++) for (const s of list) {
    let dx = Math.abs(mod(pts[i][0], T) - s.x0), dz = Math.abs(mod(pts[i][1], T) - s.z0); dx = Math.min(dx, T - dx); dz = Math.min(dz, T - dz);
    if (dx * dx + dz * dz < r * r) return pts.slice(0, i + 1);
  }
  return pts;
}

// R signed distance (m), G sheet depth (m), B strength, A id
export const CRACK_TILE = 64;
export function bakeCracks(renderer) {
  const T = CRACK_TILE, R = rng(2027), list = [];
  const add = (pts, depth, str, w = .7) => { const id = R(); list.push(...wrapSegs(toSegs(pts, w, (t) => { const e = Math.min(1, (1 - t) * 5, t * 12 + .5); return [depth * (.55 + .45 * e), str * e, id, 0]; }), T)); };
  const mains = [];
  for (let k = 0; k < 9; k++) { const p = walk(R, R() * T, R() * T, (k % 2 ? .35 : 1.75) + (R() - .5) * 1.1, 30 + R() * 45, .32, .05, .035); mains.push(p); add(p, .55 + R() * .4, 1); }
  for (let k = 0; k < 46; k++) {
    const m = mains[Math.floor(R() * mains.length)], j = 3 + Math.floor(R() * (m.length - 6)), q = m[j];
    let p = walk(R, q[0], q[1], q[2] + (R() < .5 ? 1 : -1) * (.45 + R() * 1.1), 3 + R() * 17, .22, .12, .05); p = clip(p, list, T, .16);
    if (p.length > 5) { add(p, .22 + R() * .42, .45 + R() * .5, .55); if (R() < .4) mains.push(p); }
  }
  for (let k = 0; k < 40; k++) { let p = walk(R, R() * T, R() * T, R() * 6.3, 1.5 + R() * 7, .16, .4, .06); p = clip(p, list, T, .14); if (p.length > 4) add(p, .12 + R() * .3, .35 + R() * .5, .4); }
  return stampField(renderer, { size: 2048, tile: T, list, clear: '9.,0.,0.,0.',
    frag: 'float sg=(d.x*(vP.y-vA.y)-d.y*(vP.x-vA.x))>=0.?1.:-1.; gl_FragDepth=r/vW; o=vec4(sg*r,vB.x,vB.y,vB.z);' });
}
export const HAIR_TILE = 8.2;
export function bakeHair(renderer) {
  const T = HAIR_TILE, R = rng(99), list = [];
  for (let k = 0; k < 150; k++) {
    let x = R() * T, z = R() * T, a = R() * 6.3;
    if (k > 30 && list.length) { const s = list[Math.floor(R() * list.length)]; x = s.x0; z = s.z0; a = Math.atan2(s.z1 - s.z0, s.x1 - s.x0) + (R() < .5 ? 1 : -1) * (.5 + R() * .9); }
    let p = walk(R, x, z, a, .3 + R() * R() * 4, .055, 1.1, .05); p = clip(p, list, T, .045);
    if (p.length < 4) continue;
    const id = R(), dep = .03 + R() * R() * .2, str = .3 + R() * .7;
    list.push(...wrapSegs(toSegs(p, .16, (t) => { const e = Math.min(1, (1 - t) * 4, t * 8 + .4); return [dep * (.4 + .6 * e), str * e, id, 0]; }), T));
  }
  return stampField(renderer, { size: 1024, tile: T, list, clear: '9.,0.,0.,0.',
    frag: 'float sg=(d.x*(vP.y-vA.y)-d.y*(vP.x-vA.x))>=0.?1.:-1.; gl_FragDepth=r/vW; o=vec4(sg*r,vB.x,vB.y,vB.z);' });
}
// Fine wind and boot scratches. RG = direction (doubled angle) times strength, B = strength.
export const SCR_TILE = 3.7;
export function bakeScratches(renderer) {
  const T = SCR_TILE, R = rng(5), list = [];
  for (let k = 0; k < 900; k++) {
    const p = walk(R, R() * T, R() * T, R() * 6.3, .1 + R() * R() * 1.6, .12, .8, 0), s = .15 + R() * R() * .85;
    list.push(...wrapSegs(toSegs(p, .0055, (t, q) => { const a = q[2] || 0, e = Math.min(1, 6 * (1 - t), 6 * t + .3) * s; return [Math.cos(2 * a) * .5 + .5, Math.sin(2 * a) * .5 + .5, e, 0]; }), T));
  }
  return stampField(renderer, { size: 1024, tile: T, list, clear: '0.,0.,0.,0.', half: false, mip: true, blend: true,
    frag: 'float k=vB.z*clamp(1.4-r/.0036,0.,1.); o=vec4(vB.xy*k,k,k);' });
}
