// ctx.atmo: shared uniforms + GLSL for sky lookups, aerial perspective and sunlight at altitude; and the material patch.
import * as THREE from 'three';
import { PHYS, LAKE } from './physics.js';

export function createAtmo(skyLut) {
  const v = () => ({ value: new THREE.Vector3() });
  const uniforms = {
    uSkyLut: { value: skyLut }, uSkySun: { value: new THREE.Vector3(0, 1, 0) }, uSkySunAz: { value: new THREE.Vector2(0, -1) },
    uSkyMoon: { value: new THREE.Vector3(0, 1, 0) }, uSkyMoonCol: v(), uNightZen: v(), uNightHor: v(), uSkyAurora: v(),
    uAirSun: v(), uAirAmb: v(), uAirHaze: { value: new THREE.Vector4(1e-4, 14, .72, 1) },  // density/m, scale height m, phase g, unused
    uSunAlt: { value: [0, 1, 2, 3].map(() => new THREE.Vector3()) },
  };
  // metres: Rayleigh and Mie at lake level
  const bR = PHYS.RAY.map((x) => x * Math.exp(-LAKE / 8) * 1e-3), bM = PHYS.MIE * Math.exp(-LAKE / PHYS.MIE_H) * 1e-3;
  const glsl = /* glsl */`
#ifndef BI_ATMO
#define BI_ATMO
uniform highp sampler2D uSkyLut; uniform vec3 uSkySun, uSkyMoon, uSkyMoonCol, uNightZen, uNightHor, uSkyAurora, uAirSun, uAirAmb, uSunAlt[4];
uniform vec2 uSkySunAz; uniform vec4 uAirHaze;
float atmoHG(float c, float g) { float g2 = g * g; return 0.0795775 * (1.0 - g2) / pow(max(1.0 + g2 - 2.0 * g * c, 1e-3), 1.5); }
vec2 skyLutUv(vec3 d) {
  vec2 h = d.xz + vec2(1e-6, 0.0);
  float az = atan(abs(h.x * uSkySunAz.y - h.y * uSkySunAz.x) + 1e-7, dot(h, uSkySunAz));
  float el = asin(clamp(d.y, -1.0, 1.0)) * 0.63662;
  float v = sqrt(abs(el));
  return vec2(sqrt(az * 0.318310) * (1.0 - 1.0 / 256.0) + 0.5 / 256.0, el >= 0.0 ? 0.5 + 0.5 * mix(1.0 / 192.0, 1.0 - 1.0 / 192.0, v) : 0.5 - 0.5 * mix(1.0 / 192.0, 1.0 - 1.0 / 192.0, v));
}
vec3 nightSky(vec3 d) { // airglow + moonlit air + aurora spill, no features
  float y = max(d.y, 0.0), m = max(dot(d, uSkyMoon), 0.0);
  return mix(uNightHor, uNightZen, 1.0 - exp(-y * 3.2)) + uSkyMoonCol * (0.25 + 0.75 * m * m + 3.0 * pow(m, 24.0)) * mix(1.0, 0.45, y)
    + uSkyAurora * (0.35 + 0.65 * smoothstep(-0.35, 0.9, -d.z * 0.8 + d.y * 0.6)) * smoothstep(0.0, 0.3, y + 0.12);
}
vec3 skyRadiance(vec3 d) { return texture(uSkyLut, skyLutUv(d)).rgb + nightSky(d) * (d.y < 0.0 ? 0.6 : 1.0); }
// Direct sunlight (irradiance on a surface facing the sun) at a height above the lake. Peaks stay lit, and redden, after the lake loses the sun.
vec3 sunIrradianceAt(vec3 worldPos) {
  float h = clamp(worldPos.y / 700.0, 0.0, 2.999);
  return h < 1.0 ? mix(uSunAlt[0], uSunAlt[1], h) : h < 2.0 ? mix(uSunAlt[1], uSunAlt[2], h - 1.0) : mix(uSunAlt[2], uSunAlt[3], h - 2.0);
}
float atmoPath(float y0, float y1, float d, float H) { // mean density of an exponential layer along the segment, times length
  float a = exp(-y0 / H), b = exp(-y1 / H), dy = y1 - y0;
  return d * (abs(dy) < 0.02 * H ? 0.5 * (a + b) : (a - b) * H / dy);
}
void atmosphereSegment(vec3 worldPos, vec3 camPos, out vec3 trans, out vec3 inscatter) {
  vec3 rel = worldPos - camPos; float d = max(length(rel), 1e-3); vec3 dir = rel / d;
  float y0 = abs(camPos.y), y1 = max(worldPos.y, 0.0), c = dot(dir, uSkySun);  // abs: also right for the mirrored reflection camera
  vec3 tR = vec3(${bR.map((x) => x.toExponential(6))}) * atmoPath(y0, y1, d, 8000.0);
  float tM = ${(bM * 1.25).toExponential(6)} * atmoPath(y0, y1, d, 1300.0), tG = uAirHaze.x * atmoPath(y0, y1, d, uAirHaze.y);
  vec3 tau = tR + tM + tG;
  float pM = 0.88 * atmoHG(c, 0.76) + 0.0095;
  vec3 src = tR * (uAirSun * 0.0596831 * (1.0 + c * c) + uAirAmb) + tM * (uAirSun * pM + uAirAmb)
           + tG * (uAirSun * (0.7 * atmoHG(c, uAirHaze.z) + 0.024) + uAirAmb);
  trans = exp(-tau); inscatter = src / max(tau, vec3(1e-7)) * (1.0 - trans);
}
vec3 applyAtmosphere(vec3 color, vec3 worldPos, vec3 camPos) { vec3 t, s; atmosphereSegment(worldPos, camPos, t, s); return color * t + s; }
#endif
`;
  const seen = new WeakSet();
  function apply(material) {
    if (!material || seen.has(material) || material.fog === false && material.isShaderMaterial) return material;
    seen.add(material); material.fog = false;
    const prev = material.onBeforeCompile, key = material.customProgramCacheKey, own = key !== THREE.Material.prototype.customProgramCacheKey;
    const prevSrc = prev ? prev.toString() : '';
    material.onBeforeCompile = function (s, r) {
      prev?.call(this, s, r);
      if (s.vertexShader.includes('vAtmoRel') || !s.fragmentShader.includes('#include <opaque_fragment>') || !s.vertexShader.includes('#include <logdepthbuf_vertex>')) return;
      for (const k in uniforms) if (!(k in s.uniforms)) s.uniforms[k] = uniforms[k];
      s.vertexShader = 'varying highp vec3 vAtmoRel;\n' + s.vertexShader.replace('#include <logdepthbuf_vertex>', '#include <logdepthbuf_vertex>\n\tvAtmoRel = mvPosition.xyz * mat3(viewMatrix);');
      const add = this.blending === THREE.AdditiveBlending;
      s.fragmentShader = s.fragmentShader.replace('void main() {', `varying highp vec3 vAtmoRel;\n${s.fragmentShader.includes('BI_ATMO') ? '' : glsl}\nvoid main() {`)
        .replace('#include <opaque_fragment>', `#include <opaque_fragment>\n\t{ vec3 atT, atS; atmosphereSegment(cameraPosition + vAtmoRel, cameraPosition, atT, atS); gl_FragColor.rgb = gl_FragColor.rgb * atT${add ? '' : ' + atS'}; }`);
    };
    material.customProgramCacheKey = function () { return 'biAtmo1|' + this.blending + '|' + (own ? key.call(this) : prevSrc); };
    material.needsUpdate = true;
    return material;
  }
  return { uniforms, glsl, apply };
}
