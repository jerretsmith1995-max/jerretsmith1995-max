// Lets Node import the browser modules: maps the bare specifier 'three' to vendor/. Use: node --import ./tools/goalie/three-hook.mjs file.mjs
import { registerHooks } from 'node:module';
const three = new URL('../../vendor/three.module.js', import.meta.url).href;
registerHooks({ resolve: (s, c, next) => s === 'three' ? { url: three, shortCircuit: true } : next(s, c) });
