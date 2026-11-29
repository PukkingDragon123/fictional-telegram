// Staging helpers for the Steam screenshots / GIFs: imported into the running game page
// (const P = await import('/tools/promo/steam/play.js')). Real game systems only (structures.place,
// fish.spawn, research...), so the shots are true gameplay with the game's own HUD.

const rnd = (() => { let x = 12345; return () => { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return (x >>> 0) / 4294967296; }; })();

// the home pond's water tiles inside your meadow, and their centre
export function pond(g) {
  const S = g.structures, G = g.grid, out = [];
  for (let z = 0; z < G.h; z++) for (let x = 0; x < G.w; x++) {
    const t = S.tileInfo(x, z);
    if (t && t.meadow && t.water) out.push([x, z]);
  }
  const cx = out.reduce((a, p) => a + p[0], 0) / out.length, cz = out.reduce((a, p) => a + p[1], 0) / out.length;
  return { tiles: out, cx, cz };
}

// place `n` of each type on the free tiles nearest the pond (rings outwards), skipping ones that fail
export function dress(g, plan, { r0 = 0, r1 = 14, seed = 1 } = {}) {
  const S = g.structures, P = pond(g), G = g.grid;
  const tiles = [];
  for (let z = Math.floor(P.cz - r1); z <= P.cz + r1; z++) for (let x = Math.floor(P.cx - r1); x <= P.cx + r1; x++) {
    const d = Math.hypot(x - P.cx, z - P.cz);
    if (d >= r0 && d <= r1 && G.inb(x, z)) tiles.push([x, z, d + ((x * 7 + z * 13 + seed * 5) % 11) * 0.37]);
  }
  tiles.sort((a, b) => a[2] - b[2]);
  const placed = [];
  for (const [type, n, o = {}] of plan) {
    let k = 0;
    const skip = o.skip || 0;
    let i = 0;
    for (const [x, z] of tiles) {
      if (k >= n) break;
      if (o.min && Math.hypot(x - P.cx, z - P.cz) < o.min) continue;
      if (o.max && Math.hypot(x - P.cx, z - P.cz) > o.max) continue;
      if (skip && (i++ % (skip + 1))) continue;
      const s = S.place(type, x, z, { instant: true, free: true });
      if (s) { placed.push(s); k++; }
    }
  }
  S.spritesDirty = true;
  return placed.length;
}

export const FISH_MIX = ['bluegill', 'pumpkinseed', 'goldfish', 'perch', 'bass', 'rainbow', 'sockeye', 'brook', 'crappie', 'koi', 'char', 'pike', 'walleye', 'goldentrout', 'chinook'];
export function fish(g, n = 24, ids = FISH_MIX, { morphs = { golden: 0.12, rainbow: 0.06, calico: 0.06, albino: 0.04 } } = {}) {
  let k = 0;
  for (let i = 0; i < n; i++) {
    const id = ids[i % ids.length];
    const p = g.fish.randomWaterPoint();
    if (!p) continue;
    const f = g.fish.spawn(id, p.x, p.z, { adult: true, hunger: 0.3 });
    if (!f) continue;
    let u = rnd();
    for (const [m, w] of Object.entries(morphs)) { if (u < w) { f.g.morph = m; break; } u -= w; }
    k++;
  }
  return k;
}

// unlock what the screenshots need without the story popups
export function unlock(g, branches = null) {
  return import('/src/data/research.js').then(({ RESEARCH }) => {
    let n = 0;
    for (const r of RESEARCH) if (!branches || branches.includes(r.branch)) { try { if (g.research(r.id)) n++; } catch { /* */ } }
    return n;
  });
}

// hide the transient bits (toasts, floating hints) so the HUD is clean
export function cleanHud() {
  for (const sel of ['.toast', '.quest-toast', '.qt', '.float-text', '.fox-note', '.hint-bubble']) for (const el of document.querySelectorAll(sel)) el.remove();
}
