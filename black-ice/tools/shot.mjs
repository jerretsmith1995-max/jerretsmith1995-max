// Headless screenshot: node tools/shot.mjs out.png [--w 960] [--h 540] [--q 'only=sky,ice&tod=.3&cam=0,1.6,13,0,1,-18'] [--steps 30] [--eval 'js run before the final render'] [--dpr 1] [--timeout 180]
// Runs with ?manual, so nothing advances except the steps you ask for. --eval may be repeated: a frame is captured after each as out-1.png, out-2.png...
import { createRequire } from 'module'; import { serve } from './serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const a = process.argv.slice(2), out = a[0]; const all = (k) => a.flatMap((v, i) => v === '--' + k ? [a[i + 1]] : []); const opt = (k, d) => all(k)[0] ?? d;
const s = await serve(), b = await chromium.launch();
const p = await b.newPage({ viewport: { width: +opt('w', 960), height: +opt('h', 540) }, deviceScaleFactor: +opt('dpr', 1) });
p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) || opt('log')) { const t = m.text(); if (!/GPU stall|GL Driver Message/.test(t)) console.log(`[${m.type()}] ${t.slice(0, 1500)}`); } }); p.on('pageerror', (e) => console.log('[pageerror]', e.stack));
const T = +opt('timeout', 180) * 1000; p.setDefaultTimeout(T);
await p.goto(`http://127.0.0.1:${s.address().port}/?manual&${opt('q', '')}`); await p.waitForFunction(() => window.__game?.ready, null, { timeout: T });
await p.evaluate((n) => __game.step(n), +opt('steps', 2));
const evs = all('eval'); let i = 0;
const snap = async (file) => { const r = await p.evaluate(() => { const t = performance.now(); __game.render(); const g = __game.renderer.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); const i = __game.renderer.info; return { ms: Math.round(performance.now() - t), calls: i.render.calls, tris: i.render.triangles, tex: i.memory.textures, url: __game.canvas.toDataURL('image/png') }; });
  // canvas is grabbed in the same task as render, so composite it under the DOM for the screenshot
  await p.evaluate((u) => new Promise((ok) => { let im = document.getElementById('__snap'); if (!im) { im = new Image(); im.id = '__snap'; im.style.cssText = 'position:fixed;inset:0;width:100%;height:100%'; __game.canvas.after(im); } im.onload = ok; im.src = u; }), r.url);
  await p.screenshot({ path: file }); delete r.url; console.log(file, JSON.stringify(r)); };
if (!evs.length) await snap(out);
for (const e of evs) { const r = await p.evaluate(e); if (r !== undefined) console.log('eval:', JSON.stringify(r)); await snap(evs.length > 1 ? out.replace(/\.png$/, `-${++i}.png`) : out); }
await b.close(); s.close();
