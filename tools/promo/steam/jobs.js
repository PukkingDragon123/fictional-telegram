// Steam art jobs for tools/promo/steam/steam.mjs (stage.js scenes posed with the game's real rigs).
// size = the exact output size; scale = screen px per art px (2 everywhere: crisp, visible pixels).
// Screen positions (sx, sy) are fractions of the frame, y down.

// ------------------------------------------------------------------ the key art: 5 PM at Reynard's pond
// The bears knock off work and cannonball into the pond, coins and fish fly; Reynard in his top hat gasps
// in front. (The cinematic itch cover's cast, re-framed for each Steam shape, with leaping fish added.)
const LOOK = { fill: 0.8, fillColor: 0xffe2c8, bloom: 0.9, rim: { color: 0xffb860, i: 1.1, dir: [0.25, 0.45, 1] } };
const LOOP = { frames: 40, period: 3.2, timeAmp: 0.25 };
const cannons = (o = {}) => [
  { kind: 'cannon', type: 'ceo', seed: 4.4, from: [0.86, 0.47], to: [0.62, 0.68], arc: 1.55, scale: 0.9, rot: 0.1, off: 0.0, air: 0.52, lean: -1.6, roll: -0.3, slowTuck: 1.1, face: 'excited', name: 'b1', splash: { k: 1.2, coins: 10 } },
  { kind: 'cannon', type: 'office', seed: 3.7, from: [0.5, 0.455], to: [0.44, 0.61], arc: 1.8, scale: 0.8, rot: 0.25, off: 0.333, air: 0.52, lean: -1.6, roll: 0.3, slowTuck: 1.1, face: 'cheer', name: 'b2', splash: { k: 1.0 } },
  { kind: 'cannon', type: 'gymbro', seed: 7.7, from: [1.02, 0.5], to: [0.86, 0.6], arc: 1.7, scale: 0.8, rot: -0.2, off: 0.666, air: 0.52, lean: -1.6, roll: -0.2, slowTuck: 1.1, face: 'roar', name: 'b3', splash: { k: 1.0 } },
].map((a) => ({ ...a, ...(o[a.name] || {}) })).filter((a) => o[a.name] !== false);
const stream = (from, to, n = 3, scale = 0.34) => ['office', 'intern', 'accountant', 'office'].slice(0, n).map((type, i) => (
  { kind: 'runner', type, seed: 1.3 + i * 2.1, from: { at: from }, to: { at: to }, scale, off: i / n, strides: 3, face: 'excited' }));
const fox = (sx, sy, scale, o = {}) => ({ kind: 'fox', sx, sy, front: 6, scale, rot: 0.3, name: 'fox',
  shock: { cheeks: true, expr: 'shocked', eyes: 'wide', blush: 1, calm: true, look: [0.75, -0.25], gasps: 3, gaspOff: 0.7, hop: 0.25 }, ...o });
// leaping fish: the game's own sprites on an arc out of the water (sx, sy) -> arc [sx, sy, height]
const leap = (id, sx, sy, ex, ey, h, s, off, dir = 1) => ({ kind: 'fish', id, sx, sy, arc: [ex, ey, h], s, off, dir, loop: {} });

export const JOBS = {};

// Main capsule 1232 x 706 (low-res 616 x 353): the logo top-left over the sky, the splash right of centre
JOBS.keyMain = {
  scene: 'banner', size: [1232, 706], scale: 2, still: 12,
  opts: { ...LOOK, loop: LOOP, wupp: 0.0175, pitch: 17, camR: 0.9, camF: -1.0, sun: [0.3, 0.5], lookUp: 0.6,
    clear: [[0, 0.3, 0.45, 3], [0.4, 0.3, 0.98, 0.62]],
    cast: [
      { kind: 'office', at: [3.4, 1.7], s: 0.028, sink: 0.42, rot: 0.15 },
      ...stream([3.3, 1.5], [2.3, 0.7]),
      ...cannons({ b1: { from: [0.92, 0.5], to: [0.66, 0.74] }, b2: { from: [0.62, 0.5], to: [0.52, 0.68] }, b3: { from: [1.05, 0.55], to: [0.88, 0.66] } }),
      leap('sockeye', 0.36, 0.8, 0.5, 0.86, 1.4, 1.3, 0.1),
      leap('rainbow', 0.74, 0.86, 0.6, 0.9, 1.2, 1.25, 0.45, -1),
      leap('goldfish', 0.46, 0.92, 0.56, 0.96, 0.9, 1.4, 0.7),
      fox(0.15, 1.2, 3.1),
    ],
    loopFx: [{ type: 'steam', spot: 'whistle', n: 10, rate: 2, rise: 0.8, drift: 0.3, size: 0.1, spread: 0.05 }] },
};

// ------------------------------------------------------------------ the 3D title logo (src/game/title/logo3d.js) on a key colour
// compose.py cuts it out along the key. One render per size, so its voxels land on that size's pixel grid.
const logo = (w, h, scale = 2, o = {}) => ({ scene: 'logo', size: [w, h], scale, still: 0,
  opts: { daylight: true, hour: 13, loop: { frames: 1, period: 3.2, timeAmp: 0 },
    logo: { voxel: 0.068, pitch: 15, fill: o.fill ?? 0.86, dy: o.dy ?? 0, fish: o.fish ?? false, key: o.key ?? 0xff00ff, sun: 0xfff2e0, sunI: 2.0, sky: 0xffffff, ground: 0x6a5a48, hemiI: 1.3, style: o.style, warm: o.warm } } });
// one logo per placement: [width, height] of the frame it is rendered in (the cut-out is a little smaller)
for (const [name, w, sc] of [['logoMain', 560, 2], ['logoHeader', 600, 2], ['logoVert', 720, 2], ['logoLibCap', 580, 2], ['logoSmall', 470, 1], ['logoHdr', 480, 2], ['logoLib', 1370, 2], ['logoHeaderBig', 900, 2]])
  for (const [suf, key] of [['', 0xff00ff], ['_g', 0x00ff00]]) JOBS[name + suf] = logo(w, Math.round(w / 1.7), sc, { fish: false, style: 'grove', fill: 0.8, dy: -0.22, key });
// (two keys: compose.py mattes the see-through water / spray from the difference, alpha = 1 - |A - B| / |kA - kB|)

// Header capsule 920 x 430 (library header too): the logo big on the left, the splash and Reynard on the right
JOBS.keyHeader = {
  scene: 'banner', size: [920, 430], scale: 2, still: 12,
  opts: { ...LOOK, loop: LOOP, wupp: 0.02, pitch: 16, camR: 1.0, camF: -0.9, sun: [0.5, 0.45], lookUp: 1.0,
    clear: [[0, 0.3, 1, 3]],
    cast: [
      { kind: 'office', at: [3.4, 1.7], s: 0.028, sink: 0.42, rot: 0.15 },
      ...stream([3.3, 1.5], [2.3, 0.7]),
      ...cannons({ b1: { from: [1.0, 0.62], to: [0.8, 0.84], arc: 0.8, scale: 0.8 }, b2: { from: [0.56, 0.62], to: [0.5, 0.8], arc: 0.8, scale: 0.7 }, b3: false }),
      leap('sockeye', 0.34, 0.86, 0.5, 0.9, 1.0, 1.15, 0.12),
      leap('rainbow', 0.7, 0.92, 0.58, 0.95, 0.9, 1.1, 0.45, -1),
      fox(0.1, 1.3, 2.3),
    ],
    loopFx: [{ type: 'steam', spot: 'whistle', n: 10, rate: 2, rise: 0.8, drift: 0.3, size: 0.1, spread: 0.05 }] },
};
// Vertical capsule 748 x 896 and the library capsule 600 x 900: the logo over the sky, the bears dropping in
// below it, Reynard huge at the bottom, fish leaping between
const tall = (size, k = 1) => ({
  scene: 'banner', size, scale: 2, still: 12,
  opts: { ...LOOK, loop: LOOP, wupp: 0.0165 / k, pitch: 22, camR: 0.7, camF: -1.4, sun: [0.3, 0.42], lookUp: 1.1,
    clear: [[0, 0.3, 1, 3]],
    cast: [
      { kind: 'office', at: [3.4, 1.7], s: 0.028, sink: 0.42, rot: 0.15 },
      ...stream([3.3, 1.5], [2.3, 0.7]),
      ...cannons({ b1: { from: [0.92, 0.6], to: [0.66, 0.78], arc: 0.9, scale: 0.95 }, b2: { from: [0.5, 0.56], to: [0.44, 0.7], arc: 0.9, off: 0.36 }, b3: false }),
      leap('sockeye', 0.3, 0.72, 0.52, 0.76, 1.3, 1.3, 0.12),
      leap('rainbow', 0.86, 0.78, 0.66, 0.8, 1.1, 1.25, 0.45, -1),
      leap('goldfish', 0.5, 0.84, 0.62, 0.86, 0.9, 1.4, 0.7),
      fox(0.22, 1.1, 2.4 * k),
    ],
    loopFx: [{ type: 'steam', spot: 'whistle', n: 10, rate: 2, rise: 0.8, drift: 0.3, size: 0.1, spread: 0.05 }] },
});
JOBS.keyVert = tall([748, 896]);
JOBS.keyLibCap = tall([600, 900], 0.9);
// Library hero 3840 x 1240 (rendered 1920 x 620 at 2 px, then x2 = 4 px a pixel): no text. Reynard's face in the
// centre safe area (860 x 380 of 3840 x 1240), the whole 5 PM splash spread wide round him
JOBS.keyHero = {
  scene: 'banner', size: [1920, 620], scale: 2, still: 12,
  opts: { ...LOOK, loop: LOOP, wupp: 0.019, pitch: 16, camR: 0.9, camF: -0.6, sun: [0.12, 0.42], lookUp: 0.9, skyD: 3.2,
    clear: [[0, 0.25, 1, 3]],
    cast: [
      { kind: 'office', at: [5.2, 1.4], s: 0.026, sink: 0.4, rot: 0.1 },
      ...stream([5.0, 1.2], [3.6, 0.5], 3, 0.3),
      ...cannons({ b1: { from: [0.8, 0.5], to: [0.66, 0.78], arc: 1.5, scale: 0.85 }, b2: { from: [0.3, 0.52], to: [0.36, 0.72], scale: 0.75, off: 0.36 }, b3: { from: [0.98, 0.55], to: [0.86, 0.75], scale: 0.75, off: 0.7 } }),
      leap('sockeye', 0.24, 0.78, 0.4, 0.82, 1.2, 1.2, 0.12),
      leap('rainbow', 0.7, 0.84, 0.6, 0.88, 1.1, 1.2, 0.45, -1),
      leap('goldfish', 0.14, 0.9, 0.22, 0.93, 0.8, 1.3, 0.7),
      leap('char', 0.9, 0.9, 0.8, 0.93, 0.9, 1.2, 0.3, -1),
      fox(0.5, 0.92, 1.9, { rot: 0.1, shock: { cheeks: true, expr: 'shocked', eyes: 'wide', blush: 1, calm: true, look: [0.2, -0.3], gasps: 3, gaspOff: 0.7, hop: 0.25 } }),
    ],
    loopFx: [{ type: 'steam', spot: 'whistle', n: 10, rate: 2, rise: 0.7, drift: 0.3, size: 0.09, spread: 0.05 }] },
};

// ------------------------------------------------------------------ [v33 steam2] the key art, take 2: the pond town
// The user prefers the itch base cover (the town, the Bear Resort, the bar under string lights, the forest) in the
// game's own golden-hour light: no bloom, no rim light, no warm fill. These replace the 5 PM cannonball jobs above.
import { PRESETS as P0 } from '../presets.js';
const TT = P0.famTownThumb.opts, TB = P0.famTownBanner.opts;
const TOWNCAST = TT.cast.filter((a) => a.kind !== 'fox');
const tfox = (at, scale = 1.7) => ({ kind: 'fox', at, scale, rot: 0.25, anim: 'cheer', t: 1.2, name: 'fox', loop: { cycles: 2 } });
const town = (size, o) => ({ scene: 'banner', size, scale: 2, still: 12,
  opts: { loop: LOOP, skyD: 14, fill: 0.5, cast: [...TOWNCAST, tfox(o.fox || [5.6, -6.4], o.foxS)], ...o.cam } });
JOBS.keyMain = town([1232, 706], { cam: { wupp: 0.036, pitch: 24, lookUp: 5.6, camR: 1.0, camF: 0.0, sun: [0.85, 0.1] } });
JOBS.keyHeader = town([920, 430], { cam: { wupp: 0.042, pitch: 24, lookUp: 4.4, camR: -2.6, camF: 0.0, sun: [0.9, 0.08] } });
JOBS.keyVert = town([748, 896], { cam: { wupp: 0.038, pitch: 24, lookUp: 3.6, camR: 1.0, camF: 0.2, sun: [0.8, 0.14] } });
JOBS.keyLibCap = town([600, 900], { cam: { wupp: 0.044, pitch: 24, lookUp: 3.6, camR: 1.0, camF: 0.2, sun: [0.8, 0.14] } });
JOBS.keyHero = town([1920, 620], { fox: [1.4, -0.4], foxS: 1.6, cam: { wupp: 0.026, pitch: 21, lookUp: 3.0, camR: -1.0, camF: 1.2, sun: [0.36, 0.7] } });

// ------------------------------------------------------------------ GIF loops rendered here (40 frames, 3.2 s): beavers at work
// Flint's Quarry: two miner beavers chipping a copper vein (sparks), Flint swinging his pick, the turbine and the
// coal bunker behind; close in on the beavers. (The Flint & Steel cover cast, without the big Reynard.)
const FS = P0.famFsThumb.opts;
JOBS.beaverWork = { scene: 'banner', size: [1232, 696], scale: 2, still: 0,
  opts: { ...FS, wupp: 0.0105, pitch: 24, focusWorld: [51.2, 15.4], cast: FS.cast.filter((a) => a.kind !== 'fox') } };
