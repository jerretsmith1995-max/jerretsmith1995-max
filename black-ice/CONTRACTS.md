# Black Ice: module contracts

First-person pond hockey on Abraham Lake, Alberta. The whole match is one evening: golden hour -> alpenglow -> blue hour -> aurora.
The bar is "I thought that was a photo". Native ES modules, three r186 WebGL2, no build step, no network requests outside this folder.

## Rules for everyone
- Edit only the files you own (listed per module). Need a change elsewhere? Message the owner or `main`. Never run git commands that change state; the lead commits.
- Each module is `src/<name>.js` exporting `async create(ctx)` returning the API below. Split into `src/<name>/*.js` as you like. Assets go in `assets/<name>/`.
- A failed module falls back to its stub, so check the console: `[module x] failed`.
- Assets: JPEG/PNG/WebP, MP3/WAV, JSON only. No GLB/EXR/KTX/AVIF/M4A at runtime. Meshes use `ctx.assets.meshPack()` (base64 typed arrays in JSON; quantize). Whole game budget is 30 MB, first load; per-module budgets below. CC0 sources only (Poly Haven `https://api.polyhaven.com/files/<id>`, ambientCG); record each in `assets/<name>/CREDITS.md`.
- Shaders: GLSL ES 3.00 via three. Must compile on ANGLE/Metal/Mali: no uninitialised varyings, no dynamic sampler indexing, loops with constant bounds. Watch for NaN (pow of negatives, normalize(0)), since bloom spreads one NaN over the screen: guard them.
- Allocate nothing per frame in update loops. Target 60 fps at 1440p on a mid laptop GPU for `high`, and phones on `low`. Respect `ctx.quality` and the `quality` event.
- Scene colour is linear HDR, unclamped. post.js owns exposure, tone mapping and sRGB. Never tone map in a module. Radiance scale: sunlit snow at golden hour ~ 3-5, sky near sun ~ 5-20, sun disc hundreds, night snow under aurora ~ 0.02-0.08 (env.exposure lifts it).
- `ctx.time.dt` is scaled (slow-mo); `ctx.time.realDt` is not. All motion must work through `ctx.step()` and be deterministic enough to test.

## Testing (headless SwiftShader, no real GPU, CPU shared by ~8 agents: keep frames small)
`node tools/shot.mjs out.png --q 'only=ice,sky&tod=.3&cam=ex,ey,ez,tx,ty,tz' --steps 30 --eval '__game.tod=.8; __game.step(60)' --w 800 --h 450`
`only=` picks real modules (others are stubs); `skip=` the opposite. Add `pr=1`. Then Read the PNG and judge it like an art director comparing to a photograph; iterate many times. Write scratch images to your scratch dir, not the repo.
`node tools/serve.mjs 8080` serves for a browser.

## World
Metres, Y up, ice at y=0, player attacks -Z. Constants in src/config.js: RINK, PUCK, EYE, LAYER, QUALITY. Goal line z=-18 facing +Z. Cleared ice is x -12..12, z -24..20, ringed by shovelled snow banks (props). Beyond the banks the lake ice is wind-swept black ice with drifted snow patches until the shoreline (terrain). Everything on the ice near the rink is props; the nearest shore/trees is terrain at ~70-120 m on the left (-X), wide open lake to the right and ahead.
-Z points up-lake toward the big peaks; the sun sets just right of the goal as the player sees it (sunDir about x +0.35, z -1), so play is backlit with a glitter path on the ice.
`ctx.tod` 0..1: 0 golden hour (sun ~7deg) | .35 sunset + alpenglow on peaks | .6 blue hour | .85-1 night + aurora. game.js advances it; everyone reads it.

## ctx
`THREE renderer canvas camera scene events params uiRoot quality RINK PUCK LAYER assets time size tod env atmo mods setQuality(name) resize() step(n,dt) render() setCam([..]|null) headless ready`
- `ctx.env` (sky writes every update): `sunDir` (unit, toward sun), `sunColor`, `sunIntensity` (0 after set), `moonDir`, `ambientColor` (sky irradiance colour), `night` 0..1, `aurora` 0..1, `exposure` (suggested), `envMap` (PMREM or null; also assigned to scene.environment), `wind` Vector3.
- `ctx.atmo` (sky): `{ uniforms, glsl, apply(material) }`. `glsl` defines `vec3 applyAtmosphere(vec3 color, vec3 worldPos, vec3 camPos)` and `vec3 skyRadiance(vec3 dir)` (cheap sky without sun disc or clouds detail) and declares its uniforms. Custom ShaderMaterials spread `...ctx.atmo.uniforms` (shared by reference) and include the glsl. main.js calls `apply` on every built-in fogged material after load (it must chain an existing onBeforeCompile and customProgramCacheKey); set `material.fog=false` to opt out.

## Events (ctx.events.on/emit)
loading{name,progress} ready quality{name} fatal | start restart pause resume (from ui) mode{mode}
stride{speed,foot:-1|1} stop{intensity,pos} carve{intensity,pos} | puckTouch{intensity,pos} puckIce{intensity,pos} pass
charge{} shot{pos,vel,power,type:'wrist'|'snap'|'slap'|'backhand'} post{pos,intensity,which:'left'|'right'|'bar'} save{pos,part,vel,type} goal{pos,vel,style:[..],points} miss{} target{index,pos}
roundStart{round,name,need,shots} roundEnd{round,passed,goals} attemptStart{n} attemptEnd{result} matchEnd{score,best} replayStart{} replayEnd{} iceBoom{pos,intensity} toast{text}

## Modules
**sky** (src/sky.js, src/sky/*, assets/sky, 3 MB): env, atmo, sky dome, sun disc, clouds, stars, moon, aurora, sun/moon DirectionalLight with rink-focused shadow (+-28 m), ambient via envMap refreshed as tod changes (budgeted). API `update(dt)`.
**terrain** (src/terrain.js, src/terrain/*, assets/terrain, 9 MB): real DEM mountains, snow/rock/forest, near shoreline, trees. `update(dt)`, `heightAt(x,z)`.
**ice** (src/ice.js, src/ice/*, assets/ice, 4 MB): lake ice, planar reflection, track render target, snow spray and ice-chip particles. `update preRender addTrack(x,z,dirX,dirZ,width,depth) spray(pos,dir,amount,kind:'stop'|'carve'|'puck'|'chip') clearTracks() mesh`.
**props** (src/props.js, src/props/*, assets/props, 4 MB): goal frame + simulated net, snow banks, string lights, fire, bench and clutter, shooter-tutor targets. `update netHit(pos,vel) setTargets(list|null) hitTarget(i)`. Targets: `{index,x,y,r}` on the goal plane.
**goalie** (src/goalie.js, src/goalie/*, assets/goalie, 4 MB): model, rig, animation, save AI. `object update setVisible(b) setDifficulty(0..1) reset() onShot({pos,vel}) react('save'|'goal'|'miss') getColliders() getPose() setPose(p)`. Colliders are world space, updated in place: `{type:'capsule',a,b,r,part,restitution}` or `{type:'box',center,quaternion,half,part,restitution}`; parts: mask chest armL armR glove blocker padL padR skateL skateR stick. getPose returns a compact number array for replay.
**stick** (src/stick.js, src/stick/*, assets/stick, 2 MB): first-person stick, gloves, forearms. Reads game.blade + game.player. `update setVisible(b)`.
**game** (src/game.js, src/game/*): input (kb/mouse, touch, pad), skating, puck physics, stickhandling, shooting, rules, camera, slow-mo, replay, tod progression. Exposes `puck{position,velocity,quaternion,spin,controlled}`, `player{position,velocity,yaw,pitch,lean,bob,stride,eye}`, `blade{position (heel-to-toe centre, world), yaw, tilt, charge 0..1, phase:'carry'|'load'|'release'|'follow'|'idle', phaseT, side:1 forehand|-1 backhand}`, `state{mode:'menu'|'play'|'replay'|'between'|'over'|'free',paused,round,roundName,score,combo,shotsLeft,goals,need,best,aim:{x,y,valid}|null}`, `start(mode) setInputSetting(k,v)`.
**audio** (src/audio.js, src/audio/*, assets/audio, 3 MB): `update unlock() setVolume(bus,v)`.
**ui** (src/ui.js, src/ui.css, src/ui/*): loading, title, HUD, pause/settings, touch controls, results. Emits start/restart/pause/resume; writes nothing else.
**post** (src/post.js, src/post/*): `render() resize(w,h) setFocus(dist|null)`; HDR MSAA target, bloom, optics, tone mapping, grade, motion blur, AA, adaptive resolution.

## Game module conventions (from the game module's author)
**All**: `player.yaw` / `blade.yaw` are three.js rotation.y: 0 faces -Z, positive turns left; forward = (-sin yaw, 0, -cos yaw). `game.player.hand`: +1 right shot (default), -1 left shot.
**stick**: blade.yaw = 0 means the forehand face points forward (-Z). Toe direction = hand*(cos yaw, 0, -sin yaw); forehand face normal n = (-sin yaw, 0, -cos yaw). Puck sits on the face given by blade.side: puck ~= blade.position + n*side*0.045. For a right shot, yaw relative to player.yaw: ~0.7 wide forehand (blade right), ~1.57 centred (toe away from the player), ~2.3 wide backhand, 0 at wrist-shot release, PI at backhand release (mirrored signs for a left shot). The blade hops over the puck when side flips (position.y rises ~4 cm). Reach ~1.7 m ahead of the feet, eye ~1.5 while skating. `blade.toe` 0..1 = toe-drag amount. Derive the handle and hands from camera + blade.position; blade.position is the bottom-centre of the blade (y = 0 on the ice).
**ui**: the crosshair is not at screen centre: draw it at `state.aim.sx/.sy` (NDC -1..1, y up), always present in play; `aim.x/.y/.valid` is the point on the goal plane. Extra state: `clock` (s left), `clockMax`, `mode`, `paused`, `targetsHit`, `won`, `lastGoal{speed (m/s),style,points}`, `controlled`. Esc/P/lost pointer lock and gamepad Start: game emits pause/resume itself, so show the menu on the event. Payloads: start `{mode:'match'|'free'}`, restart `{}`. Any input skips a replay. Touch drawing state: `game.input.touch {left:{active,ox,oy,x,y}, right:{...}, charge}` in CSS px. game listens for touch on the canvas/window, so overlays must be pointer-events:none except buttons. setInputSetting keys: sensitivity (1), invertY, handedness 'R'|'L', motion 0..1, replays bool.
**props**: net collider: posts are capsules at x = +-goalWidth/2 on z = goalZ, bar centred at y = goalHeight, r = postRadius; net depth 1.02 at the ice, 0.56 at the bar. If the model differs, expose `props.netShape = {halfWidth,height,depthTop,depthBottom}` and `props.banks = {halfWidth,zMin,zMax,cornerRadius,height}` (inner toe of the bank); game reads them.
**goalie**: during replay state.mode === 'replay' and game calls setPose() every frame before goalie.update(); no AI then. Resets call reset() + setVisible.

## Sky extras (from the sky module's author)
- `ctx.atmo.glsl` also defines `vec3 sunIrradianceAt(vec3 worldPos)`: direct sun irradiance (three light units) at height. Peaks stay lit red after the lake loses the sun (env.sunIntensity reaches 0 at tod ~.36, peaks at ~.45), so terrain uses this instead of the DirectionalLight for alpenglow. Also `atmosphereSegment(worldPos, camPos, out trans, out inscatter)`.
- `env.ambientColor` = mean sky radiance (radiance of a white diffuse up-facing surface lit by the sky alone). Extra: env.moonColor, env.moonIntensity, env.sunElevation (deg).
- Sun elevation: tod 0 -> 7 deg, .12 -> 4.7, .25 -> 2.1, .35 -> 0, .6 -> -4.8, 1 -> -16. The disc sits at azimuth +19 deg (right) from -Z: terrain needs a low notch in the ridge there.
- One shadow-casting DirectionalLight ('keyLight') that is the sun, then the moon (behind-left of the player).
