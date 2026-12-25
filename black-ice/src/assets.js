// Small asset helpers. Everything is a same-origin file under ./assets.
import * as THREE from 'three';
const base = new URL('../assets/', import.meta.url).href;
export class Assets {
  constructor(renderer) { this.renderer = renderer; this.cache = new Map(); this.loader = new THREE.TextureLoader(); }
  url(p) { return base + p; }
  // opts: { srgb, repeat, aniso }
  texture(path, opts = {}) {
    const key = path + JSON.stringify(opts);
    if (!this.cache.has(key)) this.cache.set(key, this.loader.loadAsync(base + path).then((t) => {
      t.colorSpace = opts.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      if (opts.repeat !== false) t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = Math.min(opts.aniso ?? 8, this.renderer.capabilities.getMaxAnisotropy());
      return t;
    }));
    return this.cache.get(key);
  }
  async json(path) { const r = await fetch(base + path); if (!r.ok) throw new Error(path + ' ' + r.status); return r.json(); }
  async arrayBuffer(path) { const r = await fetch(base + path); if (!r.ok) throw new Error(path + ' ' + r.status); return r.arrayBuffer(); }
  // Raw RGBA bytes of a PNG with no colour conversion (for heightmaps and packed data).
  async pixels(path) {
    const r = await fetch(base + path); if (!r.ok) throw new Error(path + ' ' + r.status);
    const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const c = new OffscreenCanvas(bmp.width, bmp.height), g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(bmp, 0, 0);
    return { width: bmp.width, height: bmp.height, data: g.getImageData(0, 0, bmp.width, bmp.height).data };
  }
  // Mesh pack: JSON { meshes: { name: { attributes: { position: {type,itemSize,normalized,b64,scale?,offset?} }, index: {type,b64} } } }
  async meshPack(path) {
    const j = await this.json(path), out = {};
    const T = { f32: Float32Array, i16: Int16Array, u16: Uint16Array, u32: Uint32Array, u8: Uint8Array, i8: Int8Array };
    const dec = (d) => { const s = atob(d.b64), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return new T[d.type](u.buffer); };
    for (const [name, m] of Object.entries(j.meshes)) {
      const g = new THREE.BufferGeometry();
      for (const [k, d] of Object.entries(m.attributes)) {
        let a = dec(d);
        if (d.scale) { const f = new Float32Array(a.length); for (let i = 0; i < a.length; i++) f[i] = a[i] * d.scale[i % d.itemSize] + d.offset[i % d.itemSize]; a = f; }
        g.setAttribute(k, new THREE.BufferAttribute(a, d.itemSize, !!d.normalized && !d.scale));
      }
      if (m.index) g.setIndex(new THREE.BufferAttribute(dec(m.index), 1));
      if (!g.attributes.normal) g.computeVertexNormals();
      out[name] = g;
    }
    return out;
  }
}
