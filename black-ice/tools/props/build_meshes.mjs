// Simplifies downloaded Poly Haven glTF models, remaps their UVs into the props atlases and writes assets/props/models.json (meshPack format).
// usage: node build_meshes.mjs <dir with mod/> <out.json> <dir with node_modules/meshoptimizer>
import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { pathToFileURL } from 'url';
const [D, OUT, NM] = process.argv.slice(2);
const { MeshoptSimplifier: S } = await import(pathToFileURL(path.join(NM, 'node_modules/meshoptimizer/index.js')).href); await S.ready;
// name: [model, node filter, material filter, target tris, atlas x, y, size]
const JOBS = {
  barrel: ['barrel_stove', /./, /./, 2600, 0, 0, .5], boombox: ['boombox', /./, /^boombox$/, 2600, .5, 0, .5], boomspk: ['boombox', /./, /speakers/, 260, .5, .75, .25],
  thermos: ['modified_thermos', /./, /./, 2200, 0, .5, .5], lantern: ['wooden_lantern_01', /./, /^wooden_lantern_01$/, 2600, .5, .5, .5],
  axe: ['wooden_axe_02', /./, /./, 900, 0, 0, .5], crate: ['wooden_crate_02', /./, /./, 1800, .5, 0, .5],
  branchA: ['dry_branches_medium_01', /_a$/, /./, 900, 0, .5, .5], branchB: ['dry_branches_medium_01', /_b$/, /./, 700, 0, .5, .5], branchC: ['dry_branches_medium_01', /_c$/, /./, 600, 0, .5, .5],
  bootL: ['rubber_boots', /^rubber_boots_l$/, /./, 1100, .5, .5, .25], bootR: ['rubber_boots', /^rubber_boots_r$/, /./, 1100, .5, .5, .25],
  gloves: ['garden_gloves_01', /./, /./, 1500, .75, .5, .25], bulb: ['lightbulb_01', /./, /glass/, 150, 0, 0, 1],
};
const C = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }, N = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
const b64 = (a) => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');
const out = { meshes: {} };
for (const [name, [m, nf, mf, target, ax, ay, as]] of Object.entries(JOBS)) {
  const g = JSON.parse(fs.readFileSync(`${D}/mod/${m}/${m}.gltf`)), bin = fs.readFileSync(`${D}/mod/${m}/${g.buffers[0].uri}`);
  const acc = (i) => { const a = g.accessors[i], v = g.bufferViews[a.bufferView], T = C[a.componentType], n = N[a.type], st = v.byteStride || T.BYTES_PER_ELEMENT * n, o = new T(a.count * n), base = (v.byteOffset || 0) + (a.byteOffset || 0);
    const dv = new DataView(bin.buffer, bin.byteOffset); const rd = { 5121: 'getUint8', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[a.componentType];
    for (let k = 0; k < a.count; k++) for (let c = 0; c < n; c++) o[k * n + c] = dv[rd](base + k * st + c * T.BYTES_PER_ELEMENT, true); return o; };
  const P = [], Nn = [], U = [], I = [];
  for (const nd of g.nodes) { if (nd.mesh === undefined || !nf.test(nd.name)) continue; const single = JOBS[name][1].source !== '.'; const t = single ? [0, 0, 0] : nd.translation || [0, 0, 0];
    for (const p of g.meshes[nd.mesh].primitives) { if (!mf.test(g.materials[p.material].name)) continue; const b = P.length / 3, ps = acc(p.attributes.POSITION);
      for (let k = 0; k < ps.length; k++) P.push(ps[k] + t[k % 3]); Nn.push(...acc(p.attributes.NORMAL)); U.push(...acc(p.attributes.TEXCOORD_0)); for (const i of acc(p.indices)) I.push(i + b); } }
  const pos = new Float32Array(P), idx = new Uint32Array(I), att = new Float32Array(P.length / 3 * 5); for (let k = 0; k < P.length / 3; k++) { att.set([Nn[k * 3], Nn[k * 3 + 1], Nn[k * 3 + 2], U[k * 2], U[k * 2 + 1]], k * 5); }
  let [ix, err] = S.simplifyWithAttributes(idx, pos, 3, att, 5, [.4, .4, .4, 1, 1], null, target * 3, .02, []);
  if (ix.length > target * 4.2) [ix, err] = S.simplifyWithAttributes(idx, pos, 3, att, 5, [.1, .1, .1, .3, .3], null, target * 3, .06, []);
  if (ix.length > target * 4.2) { const r = S.simplifySloppy(idx, pos, 3, null, target * 3, .05); console.log('  sloppy', name, ix.length / 3, r[0].length / 3); if (name.startsWith('boot')) [ix, err] = r; }
  const map = new Map(), p2 = [], n2 = [], u2 = [], i2 = [];
  for (const i of ix) { let j = map.get(i); if (j === undefined) { j = map.size; map.set(i, j); p2.push(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]); n2.push(Nn[i * 3], Nn[i * 3 + 1], Nn[i * 3 + 2]); u2.push(U[i * 2], U[i * 2 + 1]); } i2.push(j); }
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; p2.forEach((v, k) => { lo[k % 3] = Math.min(lo[k % 3], v); hi[k % 3] = Math.max(hi[k % 3], v); });
  const sc = hi.map((h, k) => Math.max(h - lo[k], 1e-6) / 65535), pi = new Uint16Array(p2.map((v, k) => Math.round((v - lo[k % 3]) / sc[k % 3])));
  const ui = new Uint16Array(u2.map((v, k) => Math.round(Math.min(1, Math.max(0, (k % 2 ? ay : ax) + (Math.min(1, Math.max(0, v)) * (as - .002) + .001))) * 65535)));
  out.meshes[name] = { attributes: { position: { type: 'u16', itemSize: 3, scale: sc, offset: lo, b64: b64(pi) }, normal: { type: 'i8', itemSize: 3, normalized: true, b64: b64(new Int8Array(n2.map((v) => Math.round(v * 127)))) }, uv: { type: 'u16', itemSize: 2, normalized: true, b64: b64(ui) } }, index: { type: 'u16', b64: b64(new Uint16Array(i2)) } };
  console.log(name, idx.length / 3, '->', i2.length / 3, 'verts', map.size, 'err', err.toFixed(4));
}
fs.writeFileSync(OUT, JSON.stringify(out)); console.log(fs.statSync(OUT).size >> 10, 'KB');
