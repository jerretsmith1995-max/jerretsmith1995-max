// Shared constants. Metres, Y up, ice surface at y = 0. The player attacks toward -Z.
export const RINK = {
  halfWidth: 12,          // cleared ice spans x = -12..12
  zMin: -24, zMax: 20,    // and z = -24..20, ringed by shovelled snow banks
  goalZ: -18,             // goal line; the net opens toward +Z
  goalWidth: 1.83, goalHeight: 1.22, goalDepth: 1.02, postRadius: 0.03,
  creaseRadius: 1.83,
  start: { x: 0, z: 13 },
};
export const PUCK = { radius: 0.0381, half: 0.0127, mass: 0.17 };
export const EYE = 1.66;
// Objects on NO_REFLECT are skipped by the planar ice reflection.
export const LAYER = { DEFAULT: 0, NO_REFLECT: 1 };
// tod (time of day) runs 0..1 over a match.
// 0 golden hour (sun ~7deg up) | .35 sunset + alpenglow | .6 blue hour | .85..1 night + aurora
export const QUALITY = {
  low:    { name: 'low',    pixelRatio: 0.75, msaa: 0, reflection: 0.35, shadow: 1024, trees: 0.4, clouds: 0.4, particles: 0.4 },
  medium: { name: 'medium', pixelRatio: 1.0,  msaa: 4, reflection: 0.5,  shadow: 2048, trees: 0.7, clouds: 0.7, particles: 0.7 },
  high:   { name: 'high',   pixelRatio: 1.5,  msaa: 4, reflection: 0.75, shadow: 2048, trees: 1.0, clouds: 1.0, particles: 1.0 },
  ultra:  { name: 'ultra',  pixelRatio: 2.0,  msaa: 4, reflection: 1.0,  shadow: 4096, trees: 1.0, clouds: 1.0, particles: 1.0 },
};
