// Writes the bind pose (set stance) bone matrices for the Python model builder: node --import ./tools/goalie/three-hook.mjs tools/goalie/bindpose.mjs > tools/goalie/bind.json
import { Rig, BONES, DIM, poseVec } from '../../src/goalie/rig.js';
const r = new Rig().solve(poseVec());
console.log(JSON.stringify({ dim: DIM, bones: Object.fromEntries(BONES.map((b, i) => [b, r.m[i].elements.map((v) => +v.toFixed(7))])) }));
