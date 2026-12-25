// GLSL shared by the post passes.
export const COMMON = `
const vec3 LUMA = vec3(.2126, .7152, .0722);
const float PI = 3.14159265;
float luma(vec3 c){ return dot(c, LUMA); }
// Bit test, not isnan(): drivers with fast-math are allowed to fold isnan away.
bool badf(float x){ return (floatBitsToUint(x) & 0x7f800000u) == 0x7f800000u; }
bool bad3(vec3 c){ return badf(c.r) || badf(c.g) || badf(c.b); }
#define HDR_MAX 1500.
vec3 sane(vec3 c){ return bad3(c) ? vec3(0.) : clamp(c, 0., HDR_MAX); }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p, vec2(.06711056,.00583715)))); }
`;
// uDepthK = (a, b, c): view distance = a / (b + c*depth). uProjK = (tanX, tanY, shiftX, shiftY).
export const DEPTH = `
uniform sampler2D tDepth; uniform vec3 uDepthK; uniform vec4 uProjK; uniform vec2 uRes;
float viewDist(float d){ return uDepthK.x/max(uDepthK.y + uDepthK.z*d, 1e-6); }
float distAt(vec2 uv){ return viewDist(textureLod(tDepth, uv, 0.).r); }
vec3 viewPos(vec2 uv, float z){ return vec3((uv*2.-1. + uProjK.zw)*uProjK.xy*z, -z); }
`;
