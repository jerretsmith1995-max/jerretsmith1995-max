// Full-screen pass helper plus target factory. Restores renderer state so it is safe to call from update().
import * as THREE from 'three';
const cam = new THREE.Camera(), tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
tri.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9);
export class Pass {
  constructor(fragmentShader, uniforms, defines = {}) {
    this.material = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, defines, depthTest: false, depthWrite: false, fog: false, blending: THREE.NoBlending,
      vertexShader: 'out vec2 vUv; void main(){ vUv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `precision highp float; precision highp sampler2D; in vec2 vUv; layout(location=0) out vec4 outColor;\n${fragmentShader}` });
    this.mesh = new THREE.Mesh(tri, this.material); this.mesh.frustumCulled = false; this.uniforms = uniforms;
    this.scene = new THREE.Scene(); this.scene.add(this.mesh); this.scene.matrixWorldAutoUpdate = false;
  }
  // rect: [x,y,w,h] in pixels, renders only that part (tiled, amortised updates)
  render(renderer, target, rect) {
    const old = renderer.getRenderTarget(), f = renderer.getActiveCubeFace(), m = renderer.getActiveMipmapLevel(), ac = renderer.autoClear, sh = renderer.shadowMap.autoUpdate;
    renderer.autoClear = false; renderer.shadowMap.autoUpdate = false;
    target.scissorTest = !!rect; if (rect) target.scissor.set(...rect); target.viewport.set(0, 0, target.width, target.height);
    renderer.setRenderTarget(target); renderer.render(this.scene, cam);
    renderer.setRenderTarget(old, f, m); renderer.autoClear = ac; renderer.shadowMap.autoUpdate = sh;
  }
}
export function target(w, h, o = {}) {
  const t = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, ...o });
  t.texture.colorSpace = THREE.NoColorSpace; return t;
}
export function halfTexture(data, w, h) {
  const a = new Uint16Array(data.length); for (let i = 0; i < a.length; i++) a[i] = THREE.DataUtils.toHalfFloat(Math.min(data[i], 65000));
  const t = new THREE.DataTexture(a, w, h, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
