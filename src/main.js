import './ui/fonts.css'; // TBME Goofy, the game font (everything uses it)
import './ui/style.css';
import audio from './game/audioProxy.js';
import { PixelRenderer } from './core/pixelRenderer.js';
import { viewSize, lockPageZoom } from './ui/uiScale.js'; // [v26 uiscale]
import { DEMO, demoBoot } from './demo/demo.js'; // [v26 demo]
if (DEMO) demoBoot(); // [v26 demo] the demo build: its own saves + the DEMO ribbon on the title sign
window.__tbmeLoad?.(0.3); // [v33 title] the loading screen (index.html): the big script is in

// Startup (v26): no loading screen. [v33 title] Now there is one: a bear eating a salmon (index.html), fed by window.__tbmeLoad(p). index.html shows the title's first frame
// inline before any module loads (a still of the pond diorama saved on the last
// visit, else the painted valley); this file shows the menu (src/ui/TitleMenu.js)
// at once, builds the game, starts the 3D pond diorama (src/game/TitleScene.js)
// in the real game world and crossfades from that frame to it. The game is
// handed the same PixelRenderer (one WebGL context, shaders compiled once).
//   ?autostart=new | continue   straight into the game (tests), &notut=1 skips the tutorial
//   ?title=pond                 the pond diorama with no cover frame (tools/promo poses it)
//   ?title=valley               the 2D painted valley title (src/game/title/TitleWorld.js)
const params = new URLSearchParams(location.search);
const canvas = document.getElementById('game');
// [v33 menu] a choice made on a title that had loaded a save: the page reloads into it (see startGame)
let bootPick = null;
try { bootPick = JSON.parse(sessionStorage.getItem('tbme.boot') || 'null'); sessionStorage.removeItem('tbme.boot'); } catch { bootPick = null; }
const autostart = params.has('autostart') ? (params.get('autostart') === 'continue' ? 'continue' : 'new') : bootPick ? (bootPick.mode === 'continue' ? 'continue' : 'new') : null;
const pondTitle = !autostart && params.get('title') === 'pond';
const valleyTitle = !autostart && params.get('title') === 'valley'; // [v26 title2]
import settings from './ui/settings.js'; // [v26 menu] player settings (applied to the renderer here, the game once built)
import { clampSlot, setLastSlot, lastSlot, hasSlot } from './game/saveSlots.js'; // [v26 menu] 3 save slots
const startSlot = clampSlot(params.get('slot') || bootPick?.slot || 1); // [v26 menu] ?slot=N for autostart (default 1)

const renderer = new PixelRenderer(canvas);
try {
  const px = localStorage.getItem('tbme.px');
  if (px) renderer.pixelDensity = +px;
} catch { /* storage unavailable */ }
settings.bind({ audio, renderer, resize: () => resize() }); // [v26 menu]

let game = null, ui = null, titleWorld = null, titleScene = null, titleMenu = null;
let mode = autostart ? 'boot' : 'title';

// [v26 uiscale] the canvas backing store maps 1:1 onto device pixels at any devicePixelRatio
// (fractional ones too: browser zoom, Windows 125%, Safari page zoom), so the world's pixels are
// never resampled; sized from the layout viewport (what #ui covers), which iOS Safari keeps
// steady while innerWidth/innerHeight follow a pinch-zoomed visual viewport
let lastView = '';
function resize() {
  const { w, h } = viewSize();
  const raw = window.devicePixelRatio || 1;
  const dpr = raw > 3 ? raw / Math.ceil(raw / 3) : raw; // very dense screens: a <= 3x canvas shown at an exact integer zoom
  renderer.resize(w, h, dpr);
  canvas.style.width = `${renderer.W / dpr}px`;
  canvas.style.height = `${renderer.H / dpr}px`;
  lastView = `${w}x${h}@${raw}`;
  titleWorld?.resize();
}
window.addEventListener('resize', resize);
window.addEventListener('orientationchange', () => setTimeout(resize, 200));
window.visualViewport?.addEventListener('resize', () => { const v = viewSize(); if (`${v.w}x${v.h}@${window.devicePixelRatio || 1}` !== lastView) resize(); }); // [v26 uiscale] iPad Safari: toolbars, split view
lockPageZoom(); // [v26 uiscale] a pinch / double-tap on the HUD must not zoom (and blur) the whole page on iOS
resize();
// [v33 title] the loading screen's 3D scene (a bear eating a salmon) on this renderer while the game boots;
// it stops itself once the title / the game draws (src/game/title/loadingBear.js)
if (window.__tbmeLoader && !window.__tbmeLoader.done) import('./game/title/loadingBear.js').then(({ startLoadingBear }) => startLoadingBear(renderer, { audio })).catch((e) => console.warn('loading scene', e));

// a frame for the browser to breathe between the big build steps
const breathe = () => new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));

// ---- the game, built while the title runs
let gameP = null;
function bootGame() {
  if (gameP) return gameP;
  gameP = (async () => {
    const [{ Game }, { UI }, { Input }, { Ghost }, { Cinematic }, { LabMode }, nature] = await Promise.all([
      import('./game/Game.js'), import('./ui/UI.js'), import('./game/Input.js'), import('./game/Ghost.js'),
      import('./game/Cinematic.js'), import('./game/LabMode.js'), import('./art/natureArt.js'),
    ]);
    window.__tbmeLoad?.(0.42); // [v33 title]
    if (!autostart) { await breathe(); nature.buildNatureAtlas(); await breathe(); } // the world's sprites, in their own task
    window.__tbmeLoad?.(0.55); // [v33 title]
    const painted = await import('./world/painted.js'); // [v34 paint] the painted buildings are decoded before the world is built (no voxel flash)
    await Promise.race([painted.preloadPainted(), new Promise((r) => setTimeout(r, 6000))]); // [v34 paint]
    game = new Game(canvas, { renderer });
    painted.paintedClock(game); // [v34 paint] their window glow follows the game's own day / night
    window.__tbmeLoad?.(0.75); // [v33 title]
    game.titleMode = !autostart;
    game.resize = resize;
    settings.bind({ game }); // [v26 menu] camera / particles / shadows on the real game
    window.__game = game;
    if (!autostart) await breathe();
    ui = new UI(game);
    game.ui = ui;
    window.__tbmeLoad?.(0.86); // [v33 title]
    game.input = new Input(game, canvas);
    game.ghost = new Ghost(game);
    game.cine = new Cinematic(game);
    game.lab = new LabMode(game);
    import('./data/research.js').then((m) => { window.__data = m; });
    warmCaches();
    if (titleWorld) titleWorld.gameReady = true;
    return game;
  })();
  gameP.catch((e) => { console.error('game boot failed', e); window.__tbmeLoad?.(1); }); // [v33 title] never leave the loader up
  return gameP;
}

let titleLoaded = 0; // [v33 menu] the save slot shown behind the title (0 = none)
function startGame(choice) {
  window.__tbmeLoad?.(0.95); // [v33 title] the loading scene stops: the game draws now
  // [v26 menu] choice: 'new' | 'continue' | { slot, mode: 'new' | 'continue' }
  const slot = clampSlot(typeof choice === 'object' ? choice.slot : startSlot);
  if (typeof choice === 'object') choice = choice.mode;
  // [v33 menu] the title had your save loaded (and its fish swimming): start clean from a reload
  if (titleLoaded) {
    try {
      sessionStorage.setItem('tbme.boot', JSON.stringify({ slot, mode: choice === 'continue' ? 'continue' : 'new' }));
      location.reload();
      return;
    } catch { /* no session storage: carry on in place */ }
  }
  game.slot = slot;
  setLastSlot(slot);
  mode = 'play';
  try { titleWorld?.stop(); } catch (e) { console.warn(e); }
  try { titleScene?.stop(); } catch (e) { console.warn(e); }
  titleWorld = null; titleScene = null;
  game.titleMode = false;
  titleMenu?.close?.();
  titleMenu = null;
  document.body.classList.remove('at-title');
  document.getElementById('tbme-paint')?.remove();
  let loaded = false;
  if (choice === 'continue') loaded = game.load();
  if (!loaded) {
    if (params.has('notut')) game.skipTutorial = true;
    game.newGame();
    game.rig.wuppGoal = 0.04;
    game.rig.lookAt(68.5, 36);
    if (!params.has('notut')) ui.startTutorialIfNew();
    else ui.refreshUnlocks();
  } else {
    if (!game.state.tutorialDone && !game.skipTutorial) game.skipTutorial = true;
    ui.refreshUnlocks();
    setTimeout(() => ui.notify(`Welcome back! Day ${game.state.day}`, 'happy'), 800);
  }
  game.running = true;
  requestAnimationFrame(() => requestAnimationFrame(() => window.__tbmeLoad?.(1))); // [v33 title] the game's first frames are drawn
}

// pixel-block iris over the title; the game (ready or getting ready) starts behind it
let starting = false;
async function irisToGame(choice) {
  if (starting) return;
  starting = true;
  const { Transition } = await import('./ui/Transition.js');
  const T = ui?.trans || new Transition();
  let covered = false, ready = false, t1 = null;
  const inDur = 0.55, outDur = 0.7;
  const run = {
    draw: (ctx, W, H, t) => {
      let cover = Math.min(1, t / inDur);
      if (cover >= 1) covered = true;
      if (ready) { t1 ??= t; cover = 1 - (t - t1) / outDur; }
      T.blocks(ctx, W, H, 'iris', Math.max(0, cover) * 1.15, '#1a1420');
      if (ready && cover <= 0) run.done = true;
    },
  };
  T.start(run);
  await bootGame();
  while (!covered) await breathe();
  try { startGame(choice); } catch (e) { console.error(e); }
  await breathe();
  ready = true;
  setTimeout(() => { run.done = true; }, (outDur + 0.6) * 1000);
}

// [v26 menu] the title menu reads the save slots itself (src/game/saveSlots.js)
function menuOpts(onStart) {
  return {
    onStart,
    sfx: (n, o) => audio.play(n, { volume: 0.4, ...(o || {}) }),
    onSound: (on) => { audio.unlock(); audio.setMuted(!on); },
    isMuted: () => audio.isMuted(),
  };
}

window.addEventListener('pointerdown', () => { if (mode === 'title' || mode === 'pond') { audio.unlock(); audio.setMusic('title'); } }, { once: true });

if (autostart) {
  bootGame().then(() => startGame(autostart));
} else if (valleyTitle) {
  document.body.classList.add('at-title');
  import('./ui/TitleMenu.js').then(({ showTitleMenu }) => {
    if (mode !== 'title') return;
    titleMenu = showTitleMenu(document.body, menuOpts((c) => irisToGame(c)));
  }).catch((e) => console.warn('TitleMenu failed', e));
  import('./game/title/TitleWorld.js').then(({ TitleWorld }) => {
    if (mode !== 'title') return;
    titleWorld = new TitleWorld(renderer, { paint: window.__tbmePaint, audio });
    titleWorld.onCalm = () => setTimeout(() => bootGame(), 60);
    titleWorld.start();
    window.__tbmeLoad?.(1); // [v33 title]
    if (game) titleWorld.gameReady = true;
  }).catch((e) => { console.warn('TitleWorld failed', e); bootGame(); });
  setTimeout(() => bootGame(), 9000);
} else {
  // the pond diorama, live in the game world. The cover frame (#tbme-paint)
  // stays up until the 3D scene has drawn a few frames, then fades out.
  document.body.classList.add('at-title');
  if (pondTitle) document.getElementById('tbme-paint')?.remove(); // tools/promo/stage.js wants the bare canvas
  import('./ui/TitleMenu.js').then(({ showTitleMenu }) => {
    if (mode !== 'title') return;
    titleMenu = showTitleMenu(document.body, menuOpts((c) => irisToGame(c)));
  }).catch((e) => console.warn('TitleMenu failed', e));
  Promise.all([bootGame(), import('./game/TitleScene.js')]).then(([, { TitleScene }]) => {
    if (mode !== 'title' || starting) return;
    // [v33 menu] your pond: the last save behind the menu, or the starter pond with a few fish
    const pickSlot = TitleScene.isPondView ? [lastSlot(), 1, 2, 3].find((n) => hasSlot(n)) : 0;
    if (pickSlot) {
      try { game.slot = pickSlot; if (game.load()) titleLoaded = pickSlot; } catch (e) { console.warn('title: save failed to load', e); }
    }
    if (!titleLoaded) {
      game.state.hour = 17.4;
      for (let i = 0; i < (TitleScene.isPondView ? 6 : 10); i++) {
        const p = game.fish.randomWaterPoint();
        if (p) game.fish.spawn(['bluegill', 'perch', 'brook', 'sockeye', 'aurora'][i % 5], p.x, p.z, { adult: true });
      }
    }
    titleScene = new TitleScene(game);
    titleScene.start();
    window.__tbmeLoad?.(0.95); // [v33 title] (1 once its first frames are drawn: titleCover)
    mode = 'pond';
  }).catch((e) => { console.error('title scene failed', e); window.__tbmeLoad?.(1); }); // [v33 title]
}

// the cover frame: fade it out once the live scene is on screen, and keep a
// still of the scene for the next visit's first frame (index.html shows it)
const STILL_KEY = 'tbme.titleStill', STILL_VER = 5; // [v26 uiscale] 5: + ps / dpr, block-exact samples
let coverFading = false, stillDone = pondTitle;
function titleCover(dt) {
  if (!titleScene) return;
  titleCover.frames = (titleCover.frames || 0) + 1;
  if (titleCover.frames === 4) window.__tbmeLoad?.(1); // [v33 title] the title is on screen: the loader can go
  if (!stillDone && titleScene.T > 0.6) { stillDone = true; saveStill(); }
  if (!coverFading && titleCover.frames > 4 && titleScene.T > 0.3) {
    coverFading = true;
    const el = document.getElementById('tbme-paint');
    if (el) {
      el.style.transition = 'opacity 0.9s ease';
      el.style.opacity = '0';
      setTimeout(() => el.remove(), 1000);
    }
  }
}
function saveStill() {
  // runs right after game.render in the same task, so the canvas still holds the frame
  try {
    const W = renderer.lowW, H = renderer.lowH;
    if (!W || !H || W * H > 400000) return;
    const c = document.createElement('canvas');
    c.width = W; c.height = H;
    const g = c.getContext('2d');
    g.imageSmoothingEnabled = false;
    const ps = renderer.pixelScale; // [v26 uiscale] one sample per low-res pixel (its blocks start at the canvas's bottom-left)
    g.drawImage(canvas, 0, canvas.height - H * ps, W * ps, H * ps, 0, 0, W, H);
    const src = c.toDataURL('image/png');
    if (src.length > 800000) return;
    let used = 0;
    for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k !== STILL_KEY) used += (localStorage.getItem(k) || '').length; }
    if (used + src.length > 2400000) return; // never crowd out the save
    localStorage.setItem(STILL_KEY, JSON.stringify({ v: STILL_VER, w: window.innerWidth, h: window.innerHeight, px: renderer.pixelDensity, ps, dpr: renderer.dpr, src })); // [v26 uiscale] ps / dpr: index.html shows it at the live canvas's exact pixel size
  } catch { /* storage full / unavailable: the painted frame it is */ }
}

// ---- adaptive quality: if the device struggles, cheapen shadows
const perf = { t: 0, frames: 0, level: 0, checks: 0 };
function adaptQuality(dt) {
  perf.t += dt;
  perf.frames++;
  if (perf.t < 4) return;
  const fps = perf.frames / perf.t;
  perf.t = 0; perf.frames = 0; perf.checks++;
  if (perf.checks < 2 || navigator.webdriver) return; // skip the shader-compile warmup and automated tests
  if (fps < 38 && perf.level === 0) {
    perf.level = 1;
    game.sky.sun.shadow.mapSize.set(1024, 1024);
    game.sky.sun.shadow.map?.dispose();
    game.sky.sun.shadow.map = null;
    game.world.decoGroup.children.forEach((m) => { m.castShadow = false; });
  } else if (fps < 24 && perf.level === 1) {
    perf.level = 2;
    game.renderer.renderer.shadowMap.enabled = false;
    game.scene.traverse((o) => { if (o.material) o.material.needsUpdate = true; });
  }
}

// ---- warm caches while the title screen is up, in small idle chunks, so
// nothing is built for the first time mid-game (bear meshes, sprite images)
function warmCaches() {
  Promise.all([import('./entities/bearRig.js'), import('./data/bears.js'), import('./ui/sprites.js')]).then(([bm, bd, sp]) => {
    const jobs = [];
    for (const id of Object.keys(bd.BEAR_TYPES)) jobs.push(() => bm.bearRigGeometry(id, bd.BEAR_TYPES[id]));
    for (const name of Object.keys(sp.SPRITES)) {
      if (name.startsWith('fox_')) continue;
      jobs.push(() => { sp.spriteURL(name, 1); sp.spriteURL(name, 2); });
    }
    for (const e of sp.FOX_EXPRESSIONS) jobs.push(() => { sp.foxPortraitURL(e, 2); sp.foxPortraitURL(e, 3); });
    import('./data/species.js').then(({ SPECIES }) => { for (const s2 of SPECIES) jobs.push(() => ui.icons.fish(s2)); });
    import('./data/structures.js').then(({ STRUCTURES }) => { for (const t of Object.keys(STRUCTURES)) jobs.push(() => ui.icons.structure(t, game.structures)); });
    for (const id of Object.keys(bd.BEAR_TYPES)) jobs.push(() => ui.icons.bear(id));
    const next = () => {
      if (mode === 'play' && !game?.running) return setTimeout(next, 200);
      const t0 = performance.now();
      while (jobs.length && performance.now() - t0 < 6) jobs.shift()();
      window.__warmLeft = jobs.length;
      if (jobs.length) setTimeout(next, 24);
    };
    setTimeout(next, 600);
  });
}

// ---- main loop
let last = performance.now();
function frame(now) {
  // rAF stamps the frame start, which can be earlier than `last` after a long synchronous load
  const dt = Math.max(0, Math.min(0.1, (now - last) / 1000));
  last = now;
  if (mode === 'play') {
    adaptQuality(dt);
    game.update(dt);
    game.input.updateKeys(dt);
    ui.update(dt);
    game.render(dt);
  } else if (mode === 'title') {
    if (titleWorld) { titleWorld.update(dt); titleWorld.render(); }
  } else if (mode === 'pond' && titleScene) {
    game.state.phase = 'day';
    titleScene.update(dt);
    game.structures.update(dt);
    game.food.update(dt);
    game.fox.update(dt);
    game.ambient.update(dt);
    game.particles.update(dt);
    game.time += dt;
    game.render(dt);
    titleCover(dt);
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

// debug handles (handy for testing in the console)
window.__step = (sec, dt = 0.05) => {
  for (let t = 0; t < sec; t += dt) { game.update(dt); ui.update(dt); }
  return { hour: +game.state.hour.toFixed(2), phase: game.state.phase, coins: game.state.coins, fish: game.fish.count, bears: game.bears.list.length, rating: +game.state.rating.toFixed(2) };
};
