// Camera motion blur from depth reprojection. The viewmodel (nearer than ~1.2 m) neither smears nor bleeds.
import * as THREE from 'three';
import { COMMON, DEPTH } from './common.glsl.js';
const FRAG = COMMON + DEPTH + `
uniform sampler2D tSrc; uniform mat4 uReproj; uniform float uShutter, uMaxLen; uniform int uTaps; uniform float uSeed; in vec2 vUv; out vec4 o;
void main(){
  vec3 c = texture(tSrc, vUv).rgb; o = vec4(c, 1.);
  float z = distAt(vUv), keep = smoothstep(1.0, 1.5, z); if (keep <= 0.) return;
  vec4 q = uReproj*vec4(viewPos(vUv, z), 1.); if (q.w < .02) return;
  vec2 v = (vUv - (q.xy/q.w*.5+.5))*uShutter*keep; float asp = uRes.x/uRes.y, l = length(v*vec2(asp, 1.));
  if (l*uRes.y < .75) return;
  v *= min(1., uMaxLen/l);
  float n = float(uTaps), j = ign(gl_FragCoord.xy + uSeed*5.588238) - .5; vec3 s = c; float w = 1.;
  for (int i=0; i<16; i++){ if (i >= uTaps) break;
    vec2 u = vUv + v*((float(i)+.5+j)/n - .5); if (u.x < 0. || u.y < 0. || u.x > 1. || u.y > 1.) continue;
    float k = smoothstep(1.0, 1.5, distAt(u)); s += textureLod(tSrc, u, 0.).rgb*k; w += k;
  }
  o = vec4(s/w, 1.);
}`;
export function createMotion(passes, F) {
  const m = passes.make('motion', FRAG, { ...F, tSrc: null, uReproj: new THREE.Matrix4(), uShutter: .5, uMaxLen: .035, uTaps: 10, uSeed: 0 });
  const prevVP = new THREE.Matrix4(), vp = new THREE.Matrix4(), prevPos = new THREE.Vector3(), pos = new THREE.Vector3(), dir = new THREE.Vector3(), prevDir = new THREE.Vector3(), t = new THREE.Vector3(), t2 = new THREE.Vector3();
  let valid = false, prevFrame = -1;
  return {
    material: m,
    reset() { valid = false; },
    // Returns true when there is enough camera motion to be worth a pass. Call once per frame.
    begin(camera, frame) {
      vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
      pos.setFromMatrixPosition(camera.matrixWorld); camera.getWorldDirection(dir);
      const n = frame - prevFrame; let run = false;
      if (valid && n >= 1 && pos.distanceTo(prevPos) < 1.6 * n && dir.dot(prevDir) > .8) {
        m.u.uReproj.value.multiplyMatrices(prevVP, camera.matrixWorld);
        m.u.uShutter.value = .5 / n;                  // 180 degree shutter over one displayed frame
        for (let i = 0; i < 4 && !run; i++) { // corners of the view a few metres out, and far away
          t.set(i & 1 ? .8 : -.8, i & 2 ? .8 : -.8, .98).unproject(camera); t2.copy(t).applyMatrix4(prevVP); t.applyMatrix4(vp);
          run = Math.hypot(t.x - t2.x, t.y - t2.y) * .25 / n > .0006;
        }
      }
      prevVP.copy(vp); prevPos.copy(pos); prevDir.copy(dir); prevFrame = frame; valid = true;
      return run;
    },
    render(src, dst, taps, seed) { m.u.tSrc.value = src; m.u.uTaps.value = taps; m.u.uSeed.value = seed & 63; passes.draw(m, dst); },
  };
}
