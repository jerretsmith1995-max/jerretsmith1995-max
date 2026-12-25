// Synthetic content for exercising post.js alone: contact geometry, a viewmodel bar, lamps, a sun disc, sparkles, NaN and Inf patches.
// In shot.mjs: --eval 'import("/tools/post/testscene.js").then(m=>{m.add(__game)})'
import * as THREE from 'three';
export function add(ctx, { nan = false, sun = true } = {}) {
  const g = new THREE.Group(), std = (c, r = .8) => new THREE.MeshStandardMaterial({ color: c, roughness: r });
  const put = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; g.add(o); return o; };
  put(new THREE.PlaneGeometry(40, 60).rotateX(-Math.PI / 2), std(0xe8eef4), 0, .03, 0);
  for (let i = 0; i < 14; i++) put(new THREE.BoxGeometry(.4, .4, .4), std([0xb03020, 0x2050a0, 0xd0a020, 0x208050][i % 4]), -3 + (i % 7), .2 + (i > 6 ? .4 : 0), 6 - (i % 5) * 2.2);
  for (let i = 0; i < 9; i++) put(new THREE.SphereGeometry(.3, 32, 16), std(0xdddddd, .3), -4 + i, .3, 2 - i * 1.5);
  put(new THREE.BoxGeometry(60, 9, .5), std(0x1c2a20), -52, 4.5, -90);
  for (let i = 0; i < 40; i++) put(new THREE.ConeGeometry(1.6, 9 + (i * 7 % 5), 7), std(0x14201a), -80 + i * 4.3 + (i * 13 % 3), 4.5, -95 - (i * 29 % 17));
  for (let i = 0; i < 10; i++) { const l = new THREE.Mesh(new THREE.SphereGeometry(.05, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .62, .25).multiplyScalar(40) })); l.position.set(-9 + i * 2, 2.6 - Math.sin(i / 9 * Math.PI) * .5, -8); g.add(l); }
  const vm = new THREE.Mesh(new THREE.CylinderGeometry(.018, .018, 1.4), std(0x202020, .4)); ctx.camera.add(vm); vm.position.set(.25, -.35, -.7); vm.rotation.set(-1.1, 0, .3); ctx.scene.add(ctx.camera);
  if (sun) { const d = ctx.env.sunDir, s = new THREE.Mesh(new THREE.SphereGeometry(30000 * .00465, 24, 16), new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .72, .4).multiplyScalar(400) })); s.position.copy(d).multiplyScalar(30000); g.add(s); }
  if (nan) for (const [x, v] of [[-1, '0./0.*uZ'], [0, '1./uZ'], [1, '-3.'], [2, 'sqrt(-1.+uZ)']]) { const m = new THREE.ShaderMaterial({ uniforms: { uZ: { value: 0 } }, vertexShader: 'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `uniform float uZ; void main(){ float k = uZ/uZ; gl_FragColor=vec4(vec3(${v}) + ${x < 1 && x > -1 ? '0.' : x < 0 ? 'k' : '0.'},1.);}` }); put(new THREE.PlaneGeometry(.3, .3), m, x * .8, 1.2, 8); }
  ctx.scene.add(g); return g;
}
