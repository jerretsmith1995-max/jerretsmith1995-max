// Full-screen triangle passes. One shared scene; materials are swapped in, nothing is allocated per draw.
import * as THREE from 'three';

const VERT = `
in vec3 position; out vec2 vUv;
void main(){ vUv = position.xy*.5+.5; gl_Position = vec4(position.xy, 0., 1.); }`;
const HEAD = `precision highp float; precision highp int; precision highp sampler2D;\n`;

export function createPasses(renderer) {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const scene = new THREE.Scene(), cam = new THREE.Camera();
  scene.matrixWorldAutoUpdate = false; cam.matrixWorldAutoUpdate = false;
  const mesh = new THREE.Mesh(geo); mesh.frustumCulled = false; scene.add(mesh);
  const all = [];
  return {
    all,
    // uniforms: { name: value }; returns the material, with `u` as a shortcut to its uniforms. share: reuse another material's uniforms (shader variants)
    make(name, frag, uniforms = {}, { defines = {}, vert = VERT, blending = THREE.NoBlending, share = null } = {}) {
      const u = share ? share.u : {}; if (!share) for (const k in uniforms) u[k] = uniforms[k]?.isShared ? uniforms[k].ref : { value: uniforms[k] };
      const m = new THREE.RawShaderMaterial({ name: 'post:' + name, glslVersion: THREE.GLSL3, vertexShader: HEAD + vert, fragmentShader: HEAD + frag, uniforms: u, defines, depthTest: false, depthWrite: false, blending, transparent: false, toneMapped: false, fog: false });
      m.u = u; all.push(m); return m;
    },
    draw(material, target) {
      mesh.material = material;
      renderer.setRenderTarget(target);
      renderer.render(scene, cam);
    },
    compile(material, target = null) {
      const prev = mesh.material; mesh.material = material; renderer.setRenderTarget(target);
      try { renderer.compile(scene, cam); } finally { mesh.material = prev; renderer.setRenderTarget(null); }
    },
    dispose() { geo.dispose(); for (const m of all) m.dispose(); },
  };
}
export const shared = (ref) => ({ isShared: true, ref });
