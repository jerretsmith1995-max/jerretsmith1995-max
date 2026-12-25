// Planar reflection at y = 0: mirrored camera, oblique near plane, HDR target, then a vertically stretched blur chain.
// Blur levels alternate between two atlases (odd levels in A, even in B) so a pass never reads what it writes.
// Atlas alpha = y/(y+h): 0 where the reflected object touches the ice, 1 for sky, so contact reflections stay sharp.
import * as THREE from 'three';
import { fullscreen, pass } from './bake.js';

const LEVELS = 5, PAD = 2;
export function createReflection(ctx, ice) {
  const { renderer, scene } = ctx;
  const cam = new THREE.PerspectiveCamera();
  const matrix = new THREE.Matrix4(), inv = new THREE.Matrix4(), invVP = new THREE.Matrix4();
  const plane = new THREE.Plane(), clip = new THREE.Vector4(), q = new THREE.Vector4(), v = new THREE.Vector3(), n = new THREE.Vector3();
  const mirror = new THREE.Matrix4().makeScale(1, -1, 1);
  const depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
  const opts = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter };
  const sharp = new THREE.WebGLRenderTarget(4, 4, { ...opts, depthTexture });
  const atlas = [0, 1].map(() => new THREE.WebGLRenderTarget(4, 4, { ...opts, depthBuffer: false }));
  const rects = Array.from({ length: LEVELS + 1 }, () => new THREE.Vector4()); // scale.xy, offset.xy in atlas uv
  const px = Array.from({ length: LEVELS + 1 }, () => new THREE.Vector4());    // x,y,w,h in atlas pixels

  const G = 'precision highp float; in vec2 vUv; layout(location=0) out vec4 o; uniform sampler2D src; uniform vec4 rect; uniform vec2 lim, texel; vec4 S(vec2 u){ u=clamp(u,lim,1.-lim); return textureLod(src,u*rect.xy+rect.zw,0.); }';
  const first = pass(G + `uniform sampler2D dep; uniform mat4 invVP; uniform float h;
    vec4 T(vec2 u){ vec4 c=S(u); vec3 k=min(max(c.rgb,0.),vec3(48.)); if(!(k.r>=0.)) k=vec3(0.);
      float d=textureLod(dep,clamp(u,lim,1.-lim),0.).r; float a=1.;
      if(d<.99999){ vec4 p=invVP*vec4(vec3(u,d)*2.-1.,1.); float y=max(p.y/p.w,0.); a=y/(y+h); }
      return vec4(k,a); }
    void main(){ vec4 s=vec4(0); float w=0.; for(int j=-1;j<=1;j++) for(int i=0;i<2;i++){ float g=j==0?1.:.6; s+=g*T(vUv+texel*vec2(float(i)*2.-1.,float(j)*2.)*vec2(.75,1.)); w+=g; } o=s/w; }`,
    { src: { value: sharp.texture }, dep: { value: depthTexture }, rect: { value: new THREE.Vector4(1, 1, 0, 0) }, lim: { value: new THREE.Vector2() }, texel: { value: new THREE.Vector2() }, invVP: { value: invVP }, h: { value: 1.6 } });
  const down = pass(G + `void main(){ vec4 s=vec4(0); float w=0.; for(int j=-3;j<=3;j++) for(int i=-1;i<=1;i++){ float g=exp(-float(j*j)*.16-float(i*i)*.55); s+=g*S(vUv+texel*vec2(float(i)*1.25,float(j)*1.5)); w+=g; } o=s/w; }`,
    { src: { value: null }, rect: { value: null }, lim: { value: new THREE.Vector2() }, texel: { value: new THREE.Vector2() } });

  const api = {
    matrix, rects, textures: [sharp.texture, atlas[0].texture, atlas[1].texture], camera: cam, size: new THREE.Vector2(),
    resize(w, h) {
      const s = ctx.quality.reflection, W = Math.max(16, Math.round(w * s / 2) * 2), H = Math.max(16, Math.round(h * s / 2) * 2);
      if (W === sharp.width && H === sharp.height) return;
      sharp.setSize(W, H); api.size.set(W, H);
      for (const a of [0, 1]) { // stack this atlas' levels vertically
        let y = 0, aw = 0; const mine = [];
        for (let l = 1 + a; l <= LEVELS; l += 2) { const lw = Math.max(4, W >> l), lh = Math.max(4, H >> l); mine.push([l, lw, lh, y]); y += lh + PAD * 2; aw = Math.max(aw, lw); }
        atlas[a].setSize(aw, y);
        for (const [l, lw, lh, ly] of mine) { px[l].set(0, ly, lw, lh); rects[l].set(lw / aw, lh / y, 0, ly / y); }
      }
      rects[0].set(1, 1, 0, 0);
    },
    render(camera) {
      const h = camera.position.y; if (h <= 0.01) return;
      // mirrored view: V' = V * M, with handedness handled by flipping the projected x back via a proper camera basis
      cam.matrixWorld.multiplyMatrices(mirror, camera.matrixWorld);
      // reflect(M_world) has det -1; flip the camera's local x so it is a rotation again, and mirror x in uv through the matrix
      const e = cam.matrixWorld.elements; e[0] *= -1; e[1] *= -1; e[2] *= -1;
      cam.matrixAutoUpdate = false; cam.matrixWorldAutoUpdate = false;
      cam.matrix.copy(cam.matrixWorld); cam.matrix.decompose(cam.position, cam.quaternion, cam.scale);
      cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
      cam.near = camera.near; cam.far = camera.far; cam.layers.set(0);
      const p = cam.projectionMatrix.copy(camera.projectionMatrix), pe = p.elements;
      pe[8] *= -1; // jitter x flips with the view
      for (const i of [0, 4, 8, 12]) pe[i] /= 1.06; for (const i of [1, 5, 9, 13]) pe[i] /= 1.06; // overscan for distortion
      // oblique near plane at y = 0
      plane.set(n.set(0, 1, 0), 0.0).applyMatrix4(cam.matrixWorldInverse);
      clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant - .002);
      q.set((Math.sign(clip.x) + pe[8]) / pe[0], (Math.sign(clip.y) + pe[9]) / pe[5], -1, (1 + pe[10]) / pe[14]);
      clip.multiplyScalar(2 / clip.dot(q));
      pe[2] = clip.x; pe[6] = clip.y; pe[10] = clip.z + 1; pe[14] = clip.w;
      cam.projectionMatrixInverse.copy(p).invert();
      matrix.multiplyMatrices(p, cam.matrixWorldInverse); invVP.copy(matrix).invert();

      const rt = renderer.getRenderTarget(), sa = renderer.shadowMap.autoUpdate, vis = ice.visible;
      ice.visible = false; ctx.reflectionPass = true; renderer.shadowMap.autoUpdate = false;
      renderer.setRenderTarget(sharp); renderer.clear(); renderer.render(scene, cam);
      ice.visible = vis; ctx.reflectionPass = false; renderer.shadowMap.autoUpdate = sa;

      const ac = renderer.autoClear; renderer.autoClear = false;
      for (let l = 1; l <= LEVELS; l++) {
        const t = atlas[(l - 1) & 1], m = l === 1 ? first : down, r = px[l], sw = l === 1 ? sharp.width : px[l - 1].z, sh = l === 1 ? sharp.height : px[l - 1].w;
        const U = m.uniforms; if (l === 1) U.h.value = h; else { U.src.value = atlas[l & 1].texture; U.rect.value = rects[l - 1]; }
        U.texel.value.set(1 / sw, 1 / sh); U.lim.value.set(.5 / sw, .5 / sh);
        t.viewport.copy(r); t.scissor.copy(r); t.scissorTest = true;
        fullscreen(renderer, m, t);
      }
      renderer.autoClear = ac; renderer.setRenderTarget(rt);
    },
  };
  return api;
}
