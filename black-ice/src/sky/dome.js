// The visible sky. One box drawn at the far plane; every term is a function of view direction, so mirrored cameras just work.
import * as THREE from 'three';
import { Pass } from './gpu.js';

// Azimuth/elevation layout of the pre-rendered cloud and aurora maps: finer toward -Z (where play faces) and toward the horizon.
export const mapGlsl = /* glsl */`
vec2 domeUv(vec3 d) { float a = atan(d.x, -d.z + 1e-7); return vec2((a + 0.42 * sin(a)) * 0.1591549 + 0.5, sqrt(max(asin(clamp(d.y, 0.0, 1.0)) * 0.63662, 0.0))); }
vec3 domeDir(vec2 uv) { float t = (uv.x - 0.5) * 6.2831853, a = t * 0.75; for (int i = 0; i < 7; i++) a -= (a + 0.42 * sin(a) - t) / (1.0 + 0.42 * cos(a));
  float e = uv.y * uv.y * 1.5707963; return vec3(sin(a) * cos(e), sin(e), -cos(a) * cos(e)); }
`;

const body = (atmo) => /* glsl */`
${atmo}
${mapGlsl}
uniform sampler2D uCloudA, uCloudB, uAurA, uAurB, uNoise; uniform float uCloudMix, uAurMix, uStarK, uHalo; uniform vec3 uSunE, uSunHi, uMoonE, uSunDiscCol; uniform mat3 uGal;
vec4 cubicSky(vec3 d) { // smooth B-spline-ish lookup, removes the faint facets bilinear leaves in large gradients
  vec2 sz = vec2(256.0, 192.0), uv = skyLutUv(d), st = uv * sz - 0.5, i = floor(st), f = st - i;
  if (d.y < 0.004 || uv.x < 0.02) return texture(uSkyLut, uv);
  vec2 f2 = f * f, f3 = f2 * f, w0 = (1.0 - 3.0 * f + 3.0 * f2 - f3) / 6.0, w1 = (4.0 - 6.0 * f2 + 3.0 * f3) / 6.0, w3 = f3 / 6.0, w2 = 1.0 - w0 - w1 - w3;
  vec2 g0 = w0 + w1, g1 = w2 + w3, h0 = (i + w1 / g0 - 0.5) / sz, h1 = (i + w3 / g1 + 1.5) / sz; float lo = 0.5 + 0.5 / 192.0; h0.y = max(h0.y, lo); h1.y = max(h1.y, lo);
  return g0.y * (g0.x * texture(uSkyLut, h0) + g1.x * texture(uSkyLut, vec2(h1.x, h0.y))) + g1.y * (g0.x * texture(uSkyLut, vec2(h0.x, h1.y)) + g1.x * texture(uSkyLut, h1));
}
vec4 clouds(vec3 d) { vec2 u = domeUv(d); return mix(textureLod(uCloudA, u, 0.0), textureLod(uCloudB, u, 0.0), uCloudMix); }
vec3 aurora(vec3 d) { vec2 u = domeUv(d); return mix(textureLod(uAurA, u, 0.0).rgb, textureLod(uAurB, u, 0.0).rgb, uAurMix); }
float hash12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }

vec3 milkyWay(vec3 d) {
  vec3 g = uGal * d; float b = asin(clamp(g.y, -1.0, 1.0)), l = atan(g.z, g.x);
  vec2 q = vec2(l * 0.9, b * 1.3);
  float n = textureLod(uNoise, q * 0.35, 0.0).r, n2 = textureLod(uNoise, q * 1.1 + 0.3, 0.0).r, n3 = textureLod(uNoise, q * 3.1 + 0.7, 1.0).r;
  float w = 0.16 + 0.07 * cos(l), band = exp(-b * b / (w * w)) * (0.55 + 0.45 * cos(l));
  float dust = smoothstep(0.42, 0.68, n * 0.55 + n2 * 0.45 + 0.10 * exp(-b * b * 160.0));
  float v = band * (0.35 + 0.9 * n2 + 0.35 * n3) * (1.0 - 0.72 * dust * exp(-b * b * 30.0));
  return v * mix(vec3(0.72, 0.84, 1.10), vec3(1.10, 0.94, 0.80), 0.5 + 0.5 * cos(l) * 0.8);
}
vec3 moonDisc(vec3 d, float cosA) {
  const float R = 0.0056; float s = sqrt(max(2.0 - 2.0 * cosA, 0.0)) / R; if (s > 1.12) return vec3(0.0);
  vec3 m = uSkyMoon, x = normalize(cross(vec3(0, 1, 0), m)), y = cross(m, x); vec2 p = vec2(dot(d, x), dot(d, y)) / R;
  float z = sqrt(max(1.0 - dot(p, p), 0.0)); vec3 n = normalize(x * p.x + y * p.y - m * z);
  float lit = smoothstep(-0.02, 0.10, dot(n, uSkySun)); // almost full: no limb darkening (lunar regolith)
  float maria = smoothstep(0.46, 0.60, textureLod(uNoise, p * 0.085 + vec2(0.31, 0.77), 1.0).r) * smoothstep(0.95, 0.5, length(p - vec2(-0.12, 0.16)));
  float ray = textureLod(uNoise, p * 0.31 + 0.13, 1.0).r;
  return vec3(1.0, 0.965, 0.90) * lit * (0.95 - 0.52 * maria + 0.35 * (ray - 0.5)) * (1.0 - smoothstep(0.93, 1.06, s));
}
vec3 halos(vec3 d, float c) { // diamond dust: 22 degree halo, sun dogs, a short pillar
  float a = acos(clamp(c, -1.0, 1.0)) * 57.29578; vec3 o = vec3(0.0);
  vec3 e = a - vec3(21.5, 21.75, 22.0); vec3 ring = smoothstep(-0.35, 0.35, e) * exp(-max(e, 0.0) * 0.55);
  float same = (asin(clamp(d.y, -1.0, 1.0)) - asin(clamp(uSkySun.y, -1.0, 1.0))) * 57.29578;
  vec3 e2 = a - vec3(21.9, 22.3, 22.7); vec3 dog = smoothstep(-0.45, 0.45, e2) * exp(-max(e2, 0.0) * 0.42) * exp(-same * same * 0.9);
  o += uSunE * (ring * 0.0045 + dog * 0.075);
  float az = abs(d.x * uSkySunAz.y - d.z * uSkySunAz.x) * 57.29578, up = max(same, 0.0);
  if (dot(d.xz, uSkySunAz) > 0.0) o += uSunHi * 0.030 * exp(-az * az * 1.6) * exp(-up * 0.30) * smoothstep(-1.5, 0.3, same);
  return o * uHalo * smoothstep(-0.02, 0.02, d.y);
}
vec3 skyColor(vec3 d, bool full) {
  vec3 sky = (full ? cubicSky(d).rgb : texture(uSkyLut, skyLutUv(d)).rgb) + nightSky(d) * (d.y < 0.0 ? 0.6 : 1.0);
  if (d.y < 0.0) return sky;
  vec4 cl = clouds(d); float airm = exp(-0.10 / (d.y + 0.04));
  vec3 back = aurora(d); float c = dot(d, uSkySun);
  if (full) {
    float s = sqrt(max(2.0 - 2.0 * c, 0.0)) / 0.0050;
    if (s < 1.1) { float mu = sqrt(max(1.0 - s * s, 0.0)); back += uSunDiscCol * (vec3(0.30, 0.18, 0.10) + vec3(0.70, 0.82, 0.90) * pow(max(mu, 1e-3), 0.65)) * (1.0 - smoothstep(0.92, 1.08, s)); }
    if (uStarK > 0.001) back += milkyWay(d) * uStarK * 0.0075 * airm;
    float cm = dot(d, uSkyMoon); if (cm > 0.9999) back += uMoonE * 36.0 * moonDisc(d, cm) * airm;
  }
  if (uSunE.x + uSunHi.x > 1e-4) back += uSunE * (0.0035 * atmoHG(c, 0.985) + 0.006 * atmoHG(c, 0.93)) + halos(d, c);
  back += uMoonE * 0.010 * atmoHG(dot(d, uSkyMoon), 0.95);
  return sky * (0.45 + 0.55 * cl.a) + back * cl.a + cl.rgb;
}
`;

export class Dome {
  constructor(atmo, uniforms) {
    const src = body(atmo.glsl); this.uniforms = { ...atmo.uniforms, ...uniforms };
    this.material = new THREE.ShaderMaterial({ name: 'sky', uniforms: this.uniforms, side: THREE.DoubleSide, depthWrite: false, depthFunc: THREE.LessEqualDepth, fog: false,
      vertexShader: 'varying highp vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position * 10., 1.); gl_Position.z = gl_Position.w; }',
      fragmentShader: `precision highp float; precision highp sampler2D; varying highp vec3 vDir;\n${src}
void main() { vec3 d = normalize(vDir); vec3 c = skyColor(d, true); c *= 1.0 + (hash12(gl_FragCoord.xy) + hash12(gl_FragCoord.xy + 17.3) - 1.0) * 0.008; gl_FragColor = vec4(clamp(c, vec3(0.0), vec3(6e4)), 1.0);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` });
    this.mesh = new THREE.Mesh(new THREE.BoxGeometry(2, 2, 2), this.material); this.mesh.name = 'sky'; this.mesh.frustumCulled = false; this.mesh.renderOrder = 1e4; this.mesh.matrixAutoUpdate = false;
    this.mesh.raycast = () => {};
    // Environment cube: same sky minus the disc (that is the DirectionalLight), over a believable snowy basin.
    this.envPass = new Pass(`${src}
uniform int uFace; uniform vec3 uGround;
void main() {
  vec2 p = vUv * 2.0 - 1.0; vec3 d = uFace == 0 ? vec3(1, -p.y, -p.x) : uFace == 1 ? vec3(-1, -p.y, p.x) : uFace == 2 ? vec3(p.x, 1, p.y) : uFace == 3 ? vec3(p.x, -1, -p.y) : uFace == 4 ? vec3(p.x, -p.y, 1) : vec3(-p.x, -p.y, -1);
  d = normalize(d); vec3 c = skyColor(vec3(d.x, max(d.y, 0.0), d.z), false);
  float a = atan(d.x, -d.z), ridge = 0.085 + 0.045 * sin(a * 3.0 + 1.0) + 0.03 * sin(a * 7.0 + 2.0) + 0.015 * sin(a * 17.0);
  float facing = 0.5 - 0.5 * dot(normalize(d.xz + 1e-6), uSkySunAz);           // peaks opposite the sun catch it
  vec3 rock = uGround * 0.42 + uSunAlt[1] * 0.10 * facing + uAirAmb * 0.25;
  c = mix(rock, c, smoothstep(ridge - 0.02, ridge + 0.02, d.y));
  vec3 g = mix(rock, uGround * mix(0.92, 0.55, smoothstep(0.05, 0.5, -d.y)), smoothstep(0.0, 0.10, -d.y));  // shovelled snow around, dark ice underfoot
  outColor = vec4(min(d.y < 0.0 ? g : c, vec3(60.0)), 1.0);
}`, { ...this.uniforms, uFace: { value: 0 }, uGround: { value: new THREE.Vector3() } });
  }
}
