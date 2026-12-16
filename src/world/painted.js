// [v34 paint] Painted buildings: low-poly models made in Blender (tools/blender/*.py), hand-painted
// textures, lit by the game's own light. "Painted 3D that reads like 2D": chunky wonky shapes,
// painted albedo (src/assets/models/tex/*.png, shared by every model), soft AO + painted top-light
// baked into the vertex colours, 2D cards for flowers, signs, smoke and window light.
//
//   paintedModel(id)       -> Promise<THREE.Object3D>   a fresh clone (geometry + materials shared)
//   paintedModelSync(id)   -> THREE.Object3D | null     the same, once loaded (null before)
//   paintedReady(id)       -> boolean
//   preloadPainted(ids?)   -> Promise                   loads (all by default); await it at boot to skip the swap-in
//   paintedTick(time, night)                           day / night glow, glass, water scroll
//   paintedClock(game)                                 drive paintedTick from the game's own clock (main.js, once)
//   paintedDamage(obj, level)                          damage look on painted meshes (StructureSystem.tint): 0 = healthy, 1..3
//   PAINTED_ON                                         false with ?painted=0 (the old voxel buildings)
//   PAINTED_IDS                                        every id: 'hut', 'bar', 'hottub', kit pieces ('wall', ...)
//
// Hooks used by the dispatchers (each marked [v34 paint] there):
//   paintHut(g)                          hut.js buildHut: swaps the voxel cottage for the painted one
//   paintRestaurant(s, obj)              StructureSystem.addRestaurant: the Daisy Beer bar
//   paintFacility(type, root, opts)      resortModels makeFacility: the hot tub
//   paintStructure(s, obj)               StructureSystem.makeObject: ANY structure whose id (def.painted ||
//                                        def.model || type) has a src/assets/models/<id>.glb.gz (STYLE.md)
//   paintObject(id, group, opts)         the same swap for any other voxel group (landmarks, one-offs)
// Each one keeps the voxel model when the painted GLB is missing or still loading, and swaps in
// place the moment it lands (same object, same parts / seats / decals).
//
// Ids: models are src/assets/models/<id>.glb.gz (gzipped GLB) plus the construction kit (src/assets/models/kit,
// manifest.js KIT: { id: { url, size, snap } }); 'kit/<id>' works too. A kit entry can be a
// variant of another one with no GLB of its own: { base: 'wall_brick', retex: { brick: 'plaster_mint' },
// tint: { boards: 0x9a7058 } } shares the base's geometry and swaps its textures / multiplies a colour.
//
// GLB format (tools/blender/lib/pt.py quantize_glb, tools/blender/STYLE.md): one vertex set per node,
// positions int16 (node scale), UVs int16 (asset.extras.paintq.uv), vertex colours ubyte display-space
// / paintq.col, no normals (flat-shaded faces: recomputed here). Decoded to floats once per model.
// Materials carry extras { tex, kind } only: no images in the GLBs, the texture set is shared
// (tex/*.png; card atlases are 'cards' and the per-helper sheets 'cards_<tag>', alpha cut-outs).
// kind: lit | cutout | glow_room | glow_lamp | glass | water.
// Node extras { cast, receive } set the shadows; empties named '@name' are anchors
// (root.userData.anchors.name = [x, y, z]).
// [v34 skins] Node names carry skins, seed variants and ambient life (tools/blender/STYLE.md "Skins", "Ambient life"):
//   '<name>~s<skin>[+<skin>]'  kept only for those skins; an unmarked '<name>' is the default for skins without their own
//   '<name>~v<k>'              seed colour variants (one kept: seed % count)
//   '<name>@<verb>[:k=v]...'   animated in paintedTick: sway flap bob spin tick blink flicker steam smoke drip
//   '@worker[:face=..:act=..]' StaffSystem work spot (paintedWorkSpot), '@vendor[:act=..:outfit=..]' an attached
//                              beaver for unstaffed types. Per-skin retex / tint: asset.extras.paintskins.
//   paintedWorkSpot(s, i)  -> { x, z, face, act, via } | null      paintedAct(act, t) -> anim name
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'; // [v34 skins] GLBs ship EXT_meshopt_compression (tools/blender/lib/meshopt_glb.mjs)
import { patchVoxelMaterial } from './weatherFx.js';
import { skinOf, skinsFor } from './skins.js'; // [v34 skins]
import { artRegister } from '../core/artPixel.js'; // [v35 artpx]
import { BeaverChibi } from '../entities/beaverChibi.js'; // [v34 skins] '@vendor' figures
import { rollLook } from '../data/staffGen.js'; // [v34 skins]
import { mulberry32 } from '../core/rng.js'; // [v34 skins]
import CARDS from '../assets/models/tex/cards.json';

const GLB = import.meta.glob(['../assets/models/*.glb.gz', '../assets/models/*.glb'], { eager: true, query: '?url', import: 'default' });
const TEX = import.meta.glob('../assets/models/tex/*.png', { eager: true, query: '?url', import: 'default' });
const KIT_MOD = import.meta.glob('../assets/models/kit/manifest.js', { eager: true });
const KIT = Object.values(KIT_MOD)[0]?.KIT || {};

const base = (p) => p.split('/').pop().replace(/\.glb(\.gz)?$/, '').replace(/\.[^.]+$/, '');
const URLS = {};
for (const [p, u] of Object.entries(GLB)) { URLS[base(p)] = u; URLS['model/' + base(p)] = u; }
const ALIAS = {}; // kit variants: id -> { base, retex, tint }
for (const [id, k] of Object.entries(KIT)) { if (k?.url) URLS[id] = k.url; else if (k?.base) { ALIAS[id] = k; delete URLS[id]; } }
// 'kit/<id>' is a kit piece; 'model/<id>' a top-level model even where a kit piece has the same bare
// name ('chair'); a bare id is the kit piece if there is one, else the model
const keyOf = (id) => {
  id = String(id).replace(/^kit\//, '');
  if (id.startsWith('model/') && URLS[id.slice(6)] === URLS[id]) return id.slice(6);
  return id;
};
export const PAINTED_IDS = [...Object.keys(URLS).filter((k) => keyOf(k) === k), ...Object.keys(ALIAS)];

export const PAINTED_ON = (() => {
  try { return new URLSearchParams(globalThis.location?.search || '').get('painted') !== '0'; } catch (e) { return true; }
})();

// ------------------------------------------------------------------ textures
const texCache = new Map();
const texLoader = new THREE.TextureLoader();
const isSheet = (name) => /^cards(_|$)/.test(name || ''); // card atlases: 'cards' + per-helper sheets 'cards_<tag>'
function texture(name) {
  if (texCache.has(name)) return texCache.get(name);
  const url = TEX[`../assets/models/tex/${name}.png`];
  let t = null;
  if (url) {
    t = texLoader.load(url);
    t.flipY = false; // glTF UVs (v from the top)
    t.colorSpace = THREE.SRGBColorSpace;
    t.magFilter = THREE.NearestFilter; // crisp painted texels up close
    t.minFilter = THREE.NearestMipmapNearestFilter; // [v35 artpx] from afar: the nearest averaged mip, still one flat colour per texel (never a blur)
    t.wrapS = t.wrapT = isSheet(name) ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping;
  }
  texCache.set(name, t);
  return t;
}

// pixel glass (one pane, v from the top): blue-white edges, a highlight streak, mostly clear
let glassTex = null;
function glassTexture() {
  if (glassTex) return glassTex;
  const W = 8, H = 12, data = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      let c = [150, 196, 226, 30];
      if (x === W - 1 || y === H - 1) c = [64, 92, 132, 84];
      if (x === 0 || y === 0) c = [226, 242, 255, 120];
      const s = x + (H - 1 - y);
      if (x > 0 && y > 0 && x < W - 1 && y < H - 1) {
        if (s === 13 && y <= 5) c = [255, 255, 255, 120];
        else if (s === 12 && y >= 2 && y <= 5) c = [255, 255, 255, 70];
        else if (s === 6 && x >= 4) c = [235, 248, 255, 60];
      }
      data.set(c, (y * W + x) * 4);
    }
  glassTex = new THREE.DataTexture(data, W, H, THREE.RGBAFormat);
  glassTex.magFilter = glassTex.minFilter = THREE.NearestFilter;
  glassTex.colorSpace = THREE.SRGBColorSpace;
  glassTex.needsUpdate = true;
  return glassTex;
}

// ------------------------------------------------------------------ materials (shared by every model)
// same day / night curve as the voxel cottage (hut.js)
const DAY_ROOM = new THREE.Color(0.5, 0.45, 0.4), NIGHT_ROOM = new THREE.Color(1.08, 0.9, 0.66);
const DAY_GLOW = new THREE.Color(0.86, 0.84, 0.8), NIGHT_GLOW = new THREE.Color(1.35, 1.2, 0.95);
const DAY_GLASS = new THREE.Color(1, 1, 1), NIGHT_GLASS = new THREE.Color(0.5, 0.48, 0.46);
const DAY_SMOKE = new THREE.Color(0xe4e0da), NIGHT_SMOKE = new THREE.Color(0x7c7c92);
const matCache = new Map();
const nightMats = []; // [material, day colour, night colour]
let waterTex = null;

function material(tex, kind, tint = null) {
  const key = tex + '|' + kind + (tint != null ? '|' + tint : '');
  if (matCache.has(key)) return matCache.get(key);
  const map = tex ? texture(tex) : null;
  const cut = isSheet(tex);
  let m;
  if (kind === 'glow_room' || kind === 'glow_lamp') {
    const room = kind === 'glow_room';
    m = new THREE.MeshBasicMaterial({ map, vertexColors: true, color: (room ? DAY_ROOM : DAY_GLOW).clone(), alphaTest: cut ? 0.5 : 0, side: cut ? THREE.DoubleSide : THREE.FrontSide });
    nightMats.push([m, room ? DAY_ROOM : DAY_GLOW, room ? NIGHT_ROOM : NIGHT_GLOW]);
  } else if (kind === 'glass') {
    m = new THREE.MeshBasicMaterial({ map: glassTexture(), transparent: true, depthWrite: false, side: THREE.DoubleSide, color: DAY_GLASS.clone() });
    nightMats.push([m, DAY_GLASS, NIGHT_GLASS]);
  } else if (kind === 'water') {
    if (!waterTex && map) { waterTex = map.clone(); waterTex.needsUpdate = true; }
    m = new THREE.MeshLambertMaterial({ map: waterTex || map, vertexColors: true });
  } else {
    m = new THREE.MeshLambertMaterial({ map, vertexColors: true, alphaTest: kind === 'cutout' || cut ? 0.5 : 0, side: kind === 'cutout' ? THREE.DoubleSide : THREE.FrontSide });
    try { patchVoxelMaterial(m); } catch (e) { /* no snow on this one */ }
  }
  if (tint != null) {
    const k = new THREE.Color(tint);
    m.color.multiply(k);
    const e = nightMats.find((x) => x[0] === m);
    if (e) { e[1] = e[1].clone().multiply(k); e[2] = e[2].clone().multiply(k); }
  }
  m.name = 'painted:' + key;
  m.userData.painted = kind;
  matCache.set(key, m);
  return m;
}

let lastNight = -1;
let clockGame = null, clockRaf = 0;
/** drive the day / night glow from the game's own clock (sky.state.night), every frame, whatever is
 *  on screen (main.js calls this once the game exists; until then the cottage's fx drives it) */
export function paintedClock(game) {
  clockGame = game || null;
  if (clockRaf || typeof requestAnimationFrame !== 'function') return;
  const tick = () => {
    clockRaf = requestAnimationFrame(tick);
    const g = clockGame;
    if (!g) return;
    paintedTick(performance.now() / 1000, g.sky?.state?.night ?? 0);
  };
  clockRaf = requestAnimationFrame(tick);
}
/** per frame: glow / glass by day and night, the water drifting */
export function paintedTick(time = 0, night = 0) {
  const n = Math.max(0, Math.min(1, night));
  if (Math.abs(n - lastNight) > 0.002) {
    lastNight = n;
    for (const [m, d, k] of nightMats) m.color.copy(d).lerp(k, n);
    smokeMat?.color.copy(DAY_SMOKE).lerp(NIGHT_SMOKE, n);
  }
  if (waterTex) waterTex.offset.set(Math.sin(time * 0.21) * 0.06, (time * 0.025) % 1);
  lifeTick(time, n); // [v34 skins] ambient life on the models on screen
}

// ------------------------------------------------------------------ loading
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); // [v34 skins] lossless meshopt streams (about 30% smaller)
const templates = new Map(); // id -> Object3D (decoded)
const pending = new Map(); // id -> Promise<Object3D>

// the GLBs ship gzipped (<id>.glb.gz, tools/blender/lib/pt.py gzip_glb): inflate when the bytes say so
// (a dev server may already have done it)
async function fetchGLB(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error('[painted] ' + res.status + ' ' + url);
  const buf = await res.arrayBuffer();
  const b = new Uint8Array(buf, 0, 2);
  if (b[0] !== 0x1f || b[1] !== 0x8b) return buf;
  if (typeof DecompressionStream === 'undefined') throw new Error('[painted] no DecompressionStream');
  return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

function decode(gltf) {
  const q = gltf.asset?.extras?.paintq || gltf.parser?.json?.asset?.extras?.paintq;
  const root = gltf.scene;
  root.updateMatrixWorld(true);
  const anchors = {};
  const conv = new Map(); // quantized attribute -> float attribute (the primitives of a node share them)
  const byPos = new Map(); // float position attribute -> geometries using it (for the normals)
  root.traverse((o) => {
    if (o.name?.startsWith('@')) { anchors[parseNode(o).base] = [o.position.x, o.position.y, o.position.z]; return; } // [v34 skins] '@key:k=v' -> key
    if (q && Math.abs(o.scale.x - q.pos) < 1e-7) o.scale.set(1, 1, 1); // the position quantum, baked below
    if (!o.isMesh) return;
    const g = o.geometry;
    if (q && !g.userData.dq) { dequantize(g, q, conv); g.userData.dq = true; }
    if (!g.attributes.normal) { const pa = g.attributes.position; if (!byPos.has(pa)) byPos.set(pa, []); byPos.get(pa).push(g); }
    const ex = o.material?.userData || {};
    o.userData.ptex = ex.tex || '';
    o.userData.pkind = ex.kind || 'lit';
    o.material = material(o.userData.ptex, o.userData.pkind);
  });
  for (const [pa, geos] of byPos) flatNormals(pa, geos);
  // shadows per node (extras cast / receive), never on glass / unlit room boxes
  root.traverse((o) => {
    if (!o.isMesh) return;
    let p = o, cast = 1, receive = 1;
    while (p && p !== root) { if (p.userData.cast != null) { cast = p.userData.cast; receive = p.userData.receive; break; } p = p.parent; }
    const kind = o.material.userData.painted;
    o.castShadow = !!cast && kind !== 'glass' && kind !== 'glow_room';
    o.receiveShadow = !!receive && (kind === 'lit' || kind === 'cutout' || kind === 'water');
    if (kind === 'glass') o.renderOrder = 2;
    o.userData.tintable = false;
    o.userData.painted = true;
    if (kind === 'glass') o.userData.glass = true; // StructureSystem leaves these out of the shadows
    if (kind === 'glow_room' || kind === 'glow_lamp') o.userData.glow = true;
  });
  root.userData.anchors = anchors;
  root.userData.painted = true;
  root.userData.skins = gltf.asset?.extras?.paintskins || gltf.parser?.json?.asset?.extras?.paintskins || null; // [v34 skins] { skin: { retex, tint } }
  return root;
}

// a kit variant: the base model's geometry with textures swapped / a colour multiplied
function variant(t, a) {
  const v = t.clone(true);
  v.userData = { ...t.userData, anchors: { ...t.userData.anchors } };
  v.traverse((o) => {
    if (!o.isMesh || o.userData.ptex == null) return;
    const tex = a.retex?.[o.userData.ptex] || o.userData.ptex;
    const tint = a.tint?.[o.userData.ptex] ?? null;
    o.material = material(tex, o.userData.pkind, tint);
    o.userData.ptex = tex;
  });
  return v;
}

function dequantize(g, q, conv) {
  const f = (a, fn) => { if (!a) return null; if (!conv.has(a)) conv.set(a, fn(a)); return conv.get(a); };
  const pos = f(g.attributes.position, (pa) => {
    const n = pa.count, P = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { P[i * 3] = pa.getX(i) * q.pos; P[i * 3 + 1] = pa.getY(i) * q.pos; P[i * 3 + 2] = pa.getZ(i) * q.pos; }
    return new THREE.BufferAttribute(P, 3);
  });
  const uv = f(g.attributes.uv, (ua) => {
    const n = ua.count, U = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) { U[i * 2] = ua.getX(i) * q.uv; U[i * 2 + 1] = ua.getY(i) * q.uv; }
    return new THREE.BufferAttribute(U, 2);
  });
  const col = f(g.attributes.color, (ca) => {
    const n = ca.count, C = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) C[i * 3 + k] = Math.pow(ca.getComponent(i, k) * q.col, 2.2);
    return new THREE.BufferAttribute(C, 3);
  });
  const nrm = f(g.attributes.normal, (na) => {
    const n = na.count, N = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { const x = na.getX(i), y = na.getY(i), z = na.getZ(i), l = Math.hypot(x, y, z) || 1; N[i * 3] = x / l; N[i * 3 + 1] = y / l; N[i * 3 + 2] = z / l; }
    return new THREE.BufferAttribute(N, 3);
  });
  g.setAttribute('position', pos);
  if (uv) g.setAttribute('uv', uv);
  if (col) g.setAttribute('color', col);
  else { const C = new Float32Array(pos.count * 3).fill(1); g.setAttribute('color', new THREE.BufferAttribute(C, 3)); }
  if (nrm) g.setAttribute('normal', nrm); else g.deleteAttribute('normal');
  g.computeBoundingBox();
  g.computeBoundingSphere();
}

// area-weighted normals over every primitive sharing one vertex set (vertices only merge across
// faces of one normal at export, so flat faces stay flat and the few smooth runs stay smooth)
function flatNormals(pa, geos) {
  const P = pa.array, N = new Float32Array(P.length);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (const g of geos) {
    const I = g.index ? g.index.array : null;
    const n = I ? I.length : pa.count;
    for (let t = 0; t + 2 < n; t += 3) {
      const i0 = I ? I[t] : t, i1 = I ? I[t + 1] : t + 1, i2 = I ? I[t + 2] : t + 2;
      a.fromArray(P, i0 * 3); b.fromArray(P, i1 * 3); c.fromArray(P, i2 * 3);
      c.sub(b); a.sub(b); c.cross(a);
      for (const i of [i0, i1, i2]) { N[i * 3] += c.x; N[i * 3 + 1] += c.y; N[i * 3 + 2] += c.z; }
    }
  }
  for (let i = 0; i < N.length; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1; N[i] /= l; N[i + 1] /= l; N[i + 2] /= l; }
  const attr = new THREE.BufferAttribute(N, 3);
  for (const g of geos) g.setAttribute('normal', attr);
}

function load(id) {
  id = keyOf(id);
  if (templates.has(id)) return Promise.resolve(templates.get(id));
  if (pending.has(id)) return pending.get(id);
  let p;
  if (ALIAS[id]) {
    p = load(ALIAS[id].base).then((t) => { const v = variant(t, ALIAS[id]); v.name = 'painted:' + id; templates.set(id, v); return v; });
  } else {
    const url = URLS[id];
    if (!url) return Promise.reject(new Error('[painted] no model ' + id));
    p = fetchGLB(url).then((buf) => loader.parseAsync(buf, '')).then((gltf) => {
      const t = decode(gltf);
      t.name = 'painted:' + id;
      templates.set(id, t);
      return t;
    });
  }
  p.catch((e) => console.warn('[painted]', id, e));
  pending.set(id, p);
  return p;
}

/** a fresh clone of a painted model (geometry and materials are shared, do not dispose them) */
export async function paintedModel(id) {
  const t = await load(id);
  return cloneOf(t);
}
export function paintedModelSync(id) {
  const t = templates.get(keyOf(id));
  return t ? cloneOf(t) : null;
}
export function paintedReady(id) { return templates.has(keyOf(id)); }
export function preloadPainted(ids = PAINTED_IDS) {
  return Promise.allSettled(ids.map((id) => load(id))).then(() => true);
}
function cloneOf(t) {
  const c = t.clone(true);
  c.userData = { ...t.userData, anchors: { ...t.userData.anchors } };
  artRegister(c); // [v35 artpx] zoomed in, it pixelates like the sprites
  return c;
}
// start loading the buildings right away (main.js awaits preloadPainted() before the world is built)
if (PAINTED_ON) for (const id of ['hut', 'bar', 'hottub']) if (URLS[id]) load(id).catch(() => {});

// swap now if loaded, else as soon as it lands (the voxel model stays when it never does)
function whenReady(id, fn) {
  if (!PAINTED_ON || !(URLS[keyOf(id)] || ALIAS[keyOf(id)])) return false;
  const now = paintedModelSync(id);
  if (now) { fn(now); return true; }
  load(id).then(() => fn(paintedModelSync(id))).catch(() => {});
  return false;
}
const hideAll = (list) => { for (const o of list) o.visible = false; };

// ------------------------------------------------------------------ cards at runtime (smoke, steam)
function cardGeo(name, w, h) {
  const r = CARDS.cards[name];
  const [W, H] = CARDS.size;
  const g = new THREE.PlaneGeometry(w, h);
  if (!r) return g;
  const [x, y, cw, ch] = r;
  const u0 = (x + 0.5) / W, u1 = (x + cw - 0.5) / W, vt = (y + 0.5) / H, vb = (y + ch - 0.5) / H;
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) < 0.5 ? u0 : u1, uv.getY(i) > 0.5 ? vt : vb);
  return g;
}
const cardPx = (name, tpu = 96) => { const r = CARDS.cards[name]; return r ? [r[2] / tpu, r[3] / tpu] : [0.2, 0.2]; };

let smokeMat = null;
/** painted smoke puffs drifting up from `at` (local), facing the camera. { group, update(time) } */
export function smokePuffs(at, { n = 5, cards = ['puff_s', 'puff_m', 'puff_l', 'puff_m', 'puff_s'], period = 3.4, rise = 0.95, drift = 0.3, scale = 1 } = {}) {
  if (!smokeMat) smokeMat = new THREE.MeshBasicMaterial({ map: texture('cards'), color: DAY_SMOKE.clone(), alphaTest: 0.5, side: THREE.DoubleSide });
  const group = new THREE.Group();
  group.name = 'paintedSmoke';
  const puffs = [];
  for (let i = 0; i < n; i++) {
    const c = cards[i % cards.length];
    const [w, h] = cardPx(c);
    const m = new THREE.Mesh(cardGeo(c, w * scale, h * scale), smokeMat);
    m.frustumCulled = false;
    m.userData.tintable = false;
    group.add(m);
    puffs.push(m);
  }
  const update = (time) => {
    const t = time || 0;
    for (let i = 0; i < n; i++) {
      const m = puffs[i];
      const k = (t / period + i / n) % 1;
      const s = (0.35 + 0.9 * Math.sin(Math.min(1, k * 1.4) * Math.PI * 0.5)) * (k > 0.78 ? Math.max(0, (1 - k) / 0.22) : 1);
      m.position.set(at[0] + k * drift + Math.sin(t * 1.3 + i * 2.1) * 0.03, at[1] + k * rise, at[2] - k * 0.08);
      m.rotation.set(-0.77, 0, Math.sin(t * 0.7 + i) * 0.3); // faces the default camera pitch (44 deg)
      m.scale.setScalar(Math.max(0.001, s));
      m.visible = s > 0.02;
    }
  };
  update(0);
  return { group, update };
}

// ------------------------------------------------------------------ hooks
/** hut.js buildHut(): the painted cottage replaces the voxel layers (pools stay: warm light spill at night).
 *  Decals (structureDecals.js hutDecals, added after this) move to the model's '@decal:<key>' anchors,
 *  where it has them (the e-Buy plaque hangs on the door: no porch gable in front of it any more) */
export function paintHut(g) {
  if (!PAINTED_ON || !g) return false;
  const voxel = g.children.filter((o) => o.name !== 'hutPools');
  return whenReady('hut', (m) => {
    hideAll(voxel);
    g.add(m);
    const smoke = smokePuffs(m.userData.anchors.chimney || [0.8, 3.3, 0.8]);
    g.add(smoke.group);
    g.userData.painted = m;
    const fx = g.userData.fx;
    let decalsDone = false;
    const moveDecals = () => {
      const dg = g.getObjectByName('hutDecals');
      if (!dg) return false;
      for (const [k, p] of Object.entries(m.userData.anchors)) {
        if (!k.startsWith('decal:')) continue;
        const d = dg.getObjectByName(k);
        if (d) d.position.set(p[0], p[1], p[2]);
      }
      return true;
    };
    if (fx && !fx.paintWrapped) {
      const prev = fx.update;
      const flag = m.getObjectByName('flag');
      fx.update = (time, night) => {
        prev.call(fx, time, night);
        smoke.update(time);
        if (!decalsDone) decalsDone = moveDecals();
        if (flag) { const t = time || 0; flag.rotation.y = Math.sin(t * 1.3) * 0.12 + Math.sin(t * 3.1) * 0.04; }
        if (!clockGame) paintedTick(time, night);
      };
      fx.paintWrapped = true;
    }
  });
}

const REST_IDS = { bar: 'bar' };
/** StructureSystem.addRestaurant: painted body + painted parts (by name: part0, part1... or the
 *  part's own name) dropped into the existing part holders, so animation, seats and decals stay */
export function paintRestaurant(s, obj) {
  const id = REST_IDS[s?.def?.model || s?.type];
  if (!id || !obj) return false;
  const voxel = obj.children.slice();
  const preview = !!s.preview;
  const apply = (m) => {
    if (!m) return;
    const parts = obj.userData.parts || [];
    // painted part nodes: 'part0'... (pivot = the voxel part's pivot) go into the matching holder
    parts.forEach((p, i) => {
      const node = m.getObjectByName('part' + i);
      if (!node) return;
      hideAll(p.holder.children);
      node.removeFromParent();
      node.position.set(0, 0, 0);
      p.holder.add(node);
    });
    hideAll(voxel.filter((o) => !parts.some((p) => p.holder === o)));
    obj.add(m);
    obj.userData.painted = m;
  };
  if (preview) { const m = PAINTED_ON ? paintedModelSync(id) : null; if (m) apply(m); return !!m; }
  return whenReady(id, apply);
}

const FACILITY_IDS = { rs_hottub: 'hottub' };
/** resortModels makeFacility: painted base; sub-models (rs.parts.water...) keep their group and get
 *  the painted node of the same name ('water' -> the GLB's 'water' node, + its 'duck', steam cards) */
export function paintFacility(type, root, opts = {}) {
  const id = FACILITY_IDS[type];
  if (!id || !root) return false;
  const rs = root.userData.rs;
  const subs = new Set(Object.values(rs?.parts || {}));
  const voxel = root.children.filter((o) => !subs.has(o));
  const apply = (m) => {
    if (!m) return;
    hideAll(voxel);
    for (const [name, sub] of Object.entries(rs?.parts || {})) {
      if (name === 'closed') continue;
      const node = m.getObjectByName(name);
      if (!node) continue;
      hideAll(sub.children);
      node.removeFromParent();
      // the node's pivot is in the model's space; the sub group sits at the origin
      sub.add(node);
    }
    root.add(m);
    if (type === 'rs_hottub') hotTubFx(root, m);
    root.userData.painted = m;
  };
  if (opts.preview) { const m = PAINTED_ON ? paintedModelSync(id) : null; if (m) apply(m); return !!m; }
  return whenReady(id, apply);
}

// ------------------------------------------------------------------ any structure (STYLE.md "Hooking a model in")
// src/assets/models/<id>.glb.gz with id = def.painted || def.model || type replaces that structure's
// voxel model, no code needed. Kit pieces (models/kit) never match: they are not structure models.
const TOP = new Set(Object.keys(GLB).map(base));
const OWN_HOOK = new Set(['hut', 'bar', 'hottub']); // swapped by paintHut / paintRestaurant / paintFacility
const STATIC_NODES = new Set(['body', 'glow', 'glass']); // the model's fixed base nodes, never ride an old object
const HIDDEN = new THREE.MeshStandardMaterial({ visible: false }); // (Standard: old update code may still poke .color / .emissive / .opacity on it)
HIDDEN.name = 'painted:hidden';
const _m4 = new THREE.Matrix4(), _id = new THREE.Quaternion(), _one = new THREE.Vector3(1, 1, 1);

/** the painted id a structure would use, or null (no GLB / not a whole-model structure) */
export function structurePaintId(s) {
  const d = s?.def || {};
  if (d.painted === false || d.cx || d.connect) return null; // free-build furniture, fences / dams (masks)
  if ((d.sprite || d.crop) && !d.painted) return null; // 2D sprite plants
  const id = d.painted || d.model || s?.type;
  return id && TOP.has(id) && !OWN_HOOK.has(id) ? 'model/' + id : null; // ('model/': never a kit piece of the same name)
}

// [v34 world] a machine part by name from any userData.parts map under obj (named map, not an array)
function namedPart(obj, name) {
  let hit = null;
  obj.traverse((o) => { const p = o.userData.parts; if (!hit && p && !Array.isArray(p) && p[name]?.isObject3D) hit = p[name]; });
  return hit;
}

// obj-space matrix of o; part holders count at rest (their animation is not baked in)
function restRel(o, root, rest) {
  const chain = [];
  for (let p = o; p && p !== root; p = p.parent) chain.push(p);
  const m = new THREE.Matrix4();
  for (let i = chain.length - 1; i >= 0; i--) {
    const c = chain[i];
    if (rest.has(c)) m.multiply(rest.get(c));
    else if (c.userData.rest) m.multiply(new THREE.Matrix4().compose(new THREE.Vector3().fromArray(c.userData.rest), _id, _one)); // [v34 resort] rig part's rest pose [x, y, z]
    else { c.updateMatrix(); m.multiply(c.matrix); }
  }
  return m;
}

/** StructureSystem.makeObject: swap the voxel model for the painted one (paintObject below). */
export function paintStructure(s, obj) {
  if (!PAINTED_ON || !obj || obj.userData.paintClaim) return false;
  const id = structurePaintId(s);
  if (!id) return false;
  const sk = s.preview ? clockGame?.state?.skinPick?.[s.type] : s.skin; // [v34 skins] the build menu's pick for the ghost
  return paintObject(id, obj, { preview: !!s.preview, ghost: s.built === false, seed: s.seed, skin: skinsFor(s.type).includes(sk) ? sk : skinOf(s), s }); // [v34 resort] seed: colour variants // [v34 skins] skin, life state
}

/** Swap any voxel group for painted model `id` (structures go through paintStructure; a landmark,
 *  NPC house or other one-off can call this from its own builder with one marked line).
 *  Painted nodes named 'part<i>' ride obj.userData.parts[i].holder (decor / restaurant animation),
 *  any other node named like an object of the old model rides that object (gate 'board', feeder
 *  'arm', berries 'full'...), at the painted position. The old meshes stay (logic keeps its
 *  references) but never draw; decals (signs, posters: userData.decals) stay.
 *  opts.preview: swap only if already loaded (no later swap); opts.ghost: an unbuilt ghost (the
 *  painted meshes take the old meshes' ghost material). Returns true if swapped right away. */
export function paintObject(id, obj, opts = {}) {
  if (!PAINTED_ON || !obj || !(URLS[keyOf(id)] || ALIAS[keyOf(id)])) return false;
  obj.userData.paintClaim = id;
  const apply = (m) => {
    if (!m || obj.userData.painted) return;
    const old = [], rest = new Map();
    obj.traverse((o) => {
      if (o.userData.decals || o.userData.keepVox) return; // (its children are skipped below) // [v34 resort] keepVox: a live rig part stays voxel
      if (o.isMesh || o.isSprite || o.isLine || o.isPoints) old.push(o);
    });
    const inDecals = (o) => { for (let p = o; p && p !== obj; p = p.parent) if (p.userData.decals || p.userData.keepVox) return true; return false; }; // [v34 resort] + keepVox
    const parts = Array.isArray(obj.userData.parts) ? obj.userData.parts : []; // [v34 world] machine roots keep a named map in userData.parts, not an array
    parts.forEach((p) => rest.set(p.holder, new THREE.Matrix4().compose(new THREE.Vector3(p.holder.position.x, p.y0 ?? p.holder.position.y, p.holder.position.z), _id, _one)));
    obj.traverse((o) => { const np = o.userData.parts; if (np && !Array.isArray(np)) for (const h of Object.values(np)) if (h?.isObject3D && h.userData.base?.isVector3) rest.set(h, new THREE.Matrix4().compose(h.userData.base, _id, _one)); }); // [v34 world] named machine parts rest at their base pose
    const ghost = opts.ghost ? old.find((o) => o.isMesh)?.material : null; // still under construction
    // [v34 resort] seed colour variants: of sibling nodes '<name>~v0', '<name>~v1'... only the one for seed % count
    // stays, renamed '<name>' (so it rides like any other node)
    // [v34 skins] + '~s<skin>' nodes for the chosen skin, '@<verb>' life nodes, '@anchor:k=v' params (pickNodes)
    const lifeNodes = pickNodes(m, opts.skin || 'classic', opts.seed);
    const SK = m.userData.skins?.[opts.skin || 'classic']; // [v34 skins] M.skin(): whole-model texture swaps / tints for this skin
    if (SK) m.traverse((o) => {
      if (!o.isMesh || o.userData.ptex == null) return;
      const tex = SK.retex?.[o.userData.ptex] || o.userData.ptex, tint = SK.tint?.[o.userData.ptex] ?? null;
      if (tex !== o.userData.ptex || tint != null) { o.material = material(tex, o.userData.pkind, tint); o.userData.ptex = tex; }
    });
    const riders = [];
    for (const node of m.children.slice()) {
      if (!node.name || node.name.startsWith('@') || STATIC_NODES.has(node.name)) continue;
      const pi = /^part(\d+)$/.exec(node.name);
      const target = pi ? parts[+pi[1]]?.holder : obj.getObjectByName(node.name) || namedPart(obj, node.name); // [v34 world] + named machine parts
      if (!target || inDecals(target)) continue;
      node.updateMatrix();
      _m4.copy(restRel(target, obj, rest)).invert();
      if (obj.userData.paintDy) _m4.multiply(new THREE.Matrix4().makeTranslation(0, obj.userData.paintDy, 0)); // [v34 deco] riders shift with the model too (paintDy below)
      _m4.multiply(node.matrix);
      node.removeFromParent();
      _m4.decompose(node.position, node.quaternion, node.scale);
      riders.push([target, node]);
    }
    for (const o of old) {
      if (inDecals(o)) continue;
      o.userData.tintable = false; // StructureSystem.tint would put the voxel material back
      o.castShadow = false;
      if (o.isMesh) o.material = HIDDEN; // drawn by nothing, shadows included; also holds if logic toggles .visible
      if (!riders.some(([t]) => t === o)) o.visible = false; // (a mesh carrying a rider stays on: its children draw)
    }
    for (const [target, node] of riders) target.add(node);
    if (obj.userData.paintDy) m.position.y += obj.userData.paintDy; // [v34 resort] (StructureSystem: the lodge's water depth)
    obj.add(m);
    if (ghost) m.traverse((o) => { if (o.isMesh) { o.material = ghost; o.castShadow = false; } });
    obj.userData.painted = m;
    if (!opts.preview) lifeAdd(obj, m, lifeNodes, opts); // [v34 skins]
  };
  if (opts.preview) { const m = paintedModelSync(id); if (m) apply(m); return !!m; }
  return whenReady(id, apply);
}

// ------------------------------------------------------------------ [v34 skins] skins, variants, ambient life, work spots
// Node name grammar (tools/blender/STYLE.md "Skins", "Ambient life"):
//   [@]<base>[~s<skin>[+<skin>]][~v<k>][:<k>=<v>...][@<verb>[:<k>=<v>...]]...
// GLTFLoader strips ': . / [ ]' from .name; the full name stays in userData.name.
const sanitize = (t) => t.replace(/[[\].:/]/g, '').replace(/\s/g, '_');
function kvParams(list) {
  const o = {};
  for (const e of list) {
    const i = e.indexOf('=');
    if (i <= 0) continue;
    const v = e.slice(i + 1);
    o[e.slice(0, i)] = v !== '' && isFinite(+v) ? +v : v;
  }
  return o;
}
function parseNode(n) {
  let raw = String(n.userData?.name || n.name || '');
  const anchor = raw.startsWith('@');
  if (anchor) raw = raw.slice(1);
  const [head, ...verbs] = raw.split('@');
  const [h0, ...hp] = head.split(':');
  let base = h0, skins = null, v = -1;
  for (let mm; (mm = /~(?:v(\d+)|s([a-z0-9+]+))$/i.exec(base)); base = base.slice(0, mm.index)) {
    if (mm[1] != null) v = +mm[1];
    else skins = mm[2].toLowerCase().split('+');
  }
  const life = verbs.map((t) => { const [verb, ...p] = t.split(':'); return { verb: verb.toLowerCase(), p: kvParams(p) }; });
  return { base, anchor, skins, v, params: kvParams(hp), life };
}

/** keep the nodes for this skin and seed (top-level children of m), rename them to their base name; rebuild the
 *  anchors (+ their params); returns the life nodes [[node, [{ verb, p }]]] */
function pickNodes(m, skin, seed) {
  const groups = new Map();
  for (const n of m.children) {
    const p = parseNode(n);
    const k = (p.anchor ? '@' : '') + p.base;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push([n, p]);
  }
  const anchors = {}, params = {}, life = [];
  for (const list of groups.values()) {
    let keep = list;
    if (list.some(([, p]) => p.skins)) {
      const mine = list.filter(([, p]) => p.skins?.includes(skin));
      keep = mine.length ? mine : list.filter(([, p]) => !p.skins); // no node of its own: the unmarked default (if any)
    }
    const vs = [...new Set(keep.filter(([, p]) => p.v >= 0).map(([, p]) => p.v))].sort((a, b) => a - b);
    const pick = vs.length ? vs[((seed | 0) % vs.length + vs.length) % vs.length] : -1;
    for (const e of list) {
      const [n, p] = e;
      if (!keep.includes(e) || (p.v >= 0 && p.v !== pick)) { n.removeFromParent(); continue; }
      if (p.skins || p.v >= 0 || p.life.length || p.anchor) n.name = (p.anchor ? '@' : '') + sanitize(p.base);
      if (p.anchor) {
        anchors[p.base] = [n.position.x, n.position.y, n.position.z];
        params[p.base] = p.params;
        if (p.params.act) p.params.acts = parseAct(p.params.act);
      }
      if (p.life.length) life.push([n, p.life]);
    }
  }
  m.userData.anchors = anchors;
  m.userData.anchorParams = params;
  return life;
}

// 'serve2.6+fold1.6' -> [['serve', 2.6], ['fold', 1.6]]
function parseAct(t) {
  const out = [];
  for (const a of String(t).split('+')) { const mm = /^([a-z_]+?)([\d.]+)?$/i.exec(a); if (mm) out.push([mm[1], mm[2] ? +mm[2] : 2]); }
  return out.length ? out : null;
}
/** the anim of an action loop (paintedWorkSpot().act) at time t */
export function paintedAct(acts, t) {
  if (!acts?.length) return null;
  let T = 0;
  for (const a of acts) T += a[1];
  let u = ((t % T) + T) % T;
  for (const a of acts) { if (u < a[1]) return a[0]; u -= a[1]; }
  return acts[0][0];
}

const _wv = new THREE.Vector3(), _wd = new THREE.Vector3();
/** StaffSystem.workSpot: where beaver i works at s, from the painted model's '@worker' ('@worker1'...) anchor:
 *  world { x, z, face (heading: 0 = +x, PI / 2 = +z), act (action loop or null), via (a waypoint beside the
 *  building when the spot is inside its footprint, or null), painted: true }, or null (no such anchor) */
export function paintedWorkSpot(s, i = 0) {
  const m = s?.obj?.userData?.painted;
  if (!m?.isObject3D) return null;
  const key = i ? 'worker' + i : 'worker';
  const a = m.userData.anchors?.[key];
  if (!a) return null;
  const P = m.userData.anchorParams?.[key] || {};
  m.updateWorldMatrix(true, false);
  const f = ((P.face ?? 90) * Math.PI) / 180;
  _wd.set(Math.cos(f), 0, Math.sin(f)).transformDirection(m.matrixWorld);
  const [w, d] = s.def?.size || [1, 1];
  let via = null;
  if (Math.abs(a[0]) < w / 2 && Math.abs(a[2]) < d / 2) {
    _wv.set(a[0] < 0 ? -w / 2 - 0.22 : w / 2 + 0.22, a[1], a[2]).applyMatrix4(m.matrixWorld);
    via = { x: _wv.x, z: _wv.z };
  }
  _wv.fromArray(a).applyMatrix4(m.matrixWorld);
  return { x: _wv.x, z: _wv.z, face: Math.atan2(_wd.z, _wd.x), act: P.acts || null, via, painted: true };
}

// ambient life: per painted structure on screen, '<name>@<verb>' nodes move in paintedTick. Defaults per verb:
// amp (sway / flap: radians, bob / drip: world units, flicker: scale, blink: lit fraction, tick: degrees per
// step), spd (cycles per second; spin: turns per second), axis, when (always | open | busy | idle | closed |
// night | day, joined with '+'), busy (speed factor while busy), ph (phase offset, cycles)
const LIFE_DEF = {
  sway: { amp: 0.06, spd: 0.5, axis: 'z', when: '' },
  flap: { amp: 0.1, spd: 1.4, axis: 'x', when: '' },
  bob: { amp: 0.015, spd: 0.7, axis: 'y', when: '' },
  spin: { amp: 1, spd: 0.4, axis: 'y', when: '' },
  tick: { amp: 30, spd: 1, axis: 'z', when: '' },
  blink: { amp: 0.7, spd: 0.8, axis: 'y', when: 'night' },
  flicker: { amp: 0.12, spd: 5, axis: 'y', when: 'night' },
  steam: { amp: 1, spd: 1, axis: 'y', when: 'open' },
  smoke: { amp: 1, spd: 1, axis: 'y', when: 'open' },
  drip: { amp: 0.1, spd: 0.45, axis: 'y', when: 'open' },
};
const AX = { x: 0, y: 1, z: 2 };
const LIFE = new Set();
let lifeFrame = 0, lifeLast = 0;
const TAU = Math.PI * 2;
const hashSeed = (seed) => (((seed | 0) * 2654435761) >>> 0) / 4294967296;

function lifeAdd(obj, m, nodes, opts) {
  const vend = m.userData.anchors.vendor ? m.children.find((n) => n.name === '@vendor') : null;
  if (!nodes.length && !vend) return;
  const ph0 = hashSeed(opts.seed ?? 0);
  const L = { obj, m, s: opts.s || null, e: [], seen: -9, gone: 0, stT: 0, open: true, busy: false, vendor: null, seed: opts.seed | 0 };
  for (const [n, verbs] of nodes) {
    for (const { verb, p } of verbs) {
      const D = LIFE_DEF[verb];
      if (!D) { console.warn('[painted] unknown life verb @' + verb, n.name); continue; }
      const axis = AX[p.axis] ?? AX[D.axis];
      const e = {
        n, verb, amp: p.amp ?? D.amp, spd: p.spd ?? D.spd, axis, busyK: p.busy ?? 1, g: -1,
        when: String(p.when ?? D.when).split('+').filter((w) => w && w !== 'always'),
        p: ph0 + (p.ph ?? 0) + (n.id % 7) * 0.137,
        b: [n.position.x, n.position.y, n.position.z, n.rotation.x, n.rotation.y, n.rotation.z, n.scale.x, n.scale.y, n.scale.z],
        fx: null,
      };
      if (verb === 'tick') e.amp = (e.amp * Math.PI) / 180;
      if (verb === 'steam' || verb === 'smoke') {
        const steam = verb === 'steam';
        e.fx = smokePuffs([n.position.x, n.position.y + (p.y ?? 0), n.position.z], {
          n: p.n ?? 4, cards: steam ? ['steam_m', 'puff_s', 'steam_m', 'puff_s'] : undefined, period: p.period ?? (steam ? 2.8 : 3.4),
          rise: p.rise ?? (steam ? 0.55 : 0.9), drift: p.drift ?? (steam ? 0.1 : 0.28), scale: p.scale ?? (steam ? 0.6 : 0.8),
        });
        e.fx.group.visible = false;
        n.parent.add(e.fx.group);
        e.p *= 3;
      }
      L.e.push(e);
    }
  }
  if (vend) {
    const P = m.userData.anchorParams.vendor || {};
    L.vendor = { at: vend, acts: P.acts || [['hammer', 3], ['idle', 1.5]], face: P.face ?? 90, sc: +P.sc || 1, outfit: P.outfit || 'apron',
      when: String(P.when ?? 'day+open').split('+').filter((w) => w && w !== 'always'), rig: null, t: ph0 * 10, cur: '', g: 0 };
  }
  // seen this frame: the first painted mesh drawing (onBeforeRender only runs for meshes in view)
  let probe = null;
  m.traverse((o) => { if (!probe && o.isMesh && o.name === 'body') probe = o; });
  if (!probe) m.traverse((o) => { if (!probe && o.isMesh) probe = o; });
  if (probe) {
    const prev = probe.onBeforeRender;
    probe.onBeforeRender = function (...a) { L.seen = lifeFrame; return prev.apply(this, a); };
  } else L.seen = Infinity;
  LIFE.add(L);
}

function lifeDrop(L) {
  LIFE.delete(L);
  for (const e of L.e) e.fx?.group.removeFromParent();
  if (L.vendor?.rig) { try { L.vendor.rig.dispose(); } catch (err) { /* already gone */ } }
}

const inScene = (o) => { for (let p = o; p; p = p.parent) if (p.isScene) return true; return false; };

function lifeState(L) {
  const g = clockGame, s = L.s;
  let open = true, busy = false;
  if (s) {
    open = !!s.built && !s.removed;
    if (open && s.def?.visit && g?.resort?.isOpen) { try { open = g.resort.isOpen(s); } catch (err) { /* keep */ } }
    if (open) {
      try {
        busy = (g?.staff?.workersAt?.(s)?.length || 0) > 0 || (!!s.def?.visit && (g?.resort?.rtOf?.(s)?.users?.length || 0) > 0);
      } catch (err) { busy = false; }
    }
  }
  const u = L.obj.userData.life; // any game code can say so: obj.userData.life = { open, busy }
  if (u?.open != null) open = !!u.open;
  if (u?.busy != null) busy = !!u.busy;
  L.open = open; L.busy = busy;
}

function gateOf(when, L, n) {
  let k = 1;
  for (const w of when) {
    if (w === 'open') { if (!L.open) k = 0; }
    else if (w === 'busy') { if (!L.busy) k = 0; }
    else if (w === 'idle') { if (L.busy) k = 0; }
    else if (w === 'closed') { if (L.open) k = 0; }
    else if (w === 'night') { if (n < 0.4) k = 0; }
    else if (w === 'day') { if (n > 0.6) k = 0; }
  }
  return k;
}

function lifeTick(time, night) {
  let dt = time - lifeLast;
  lifeLast = time;
  dt = dt > 0 ? Math.min(dt, 0.1) : 0;
  const g = clockGame;
  if (g?.state?.paused) dt = 0;
  lifeFrame++;
  if (!LIFE.size) return;
  const sweep = (lifeFrame & 63) === 0;
  const wind = Math.max(0.6, Math.min(1.8, 0.7 + 0.3 * (g?.wind ?? 1)));
  for (const L of LIFE) {
    if (sweep) {
      if (!inScene(L.obj)) { if (++L.gone > 5) lifeDrop(L); continue; }
      L.gone = 0;
    }
    if (lifeFrame - L.seen > 2) continue; // off screen: frozen
    if ((L.stT -= dt) <= 0 || L.stT > 1) { L.stT = 0.5; lifeState(L); }
    const busyOn = L.busy;
    for (const e of L.e) {
      const tgt = gateOf(e.when, L, night);
      e.g = e.g < 0 ? tgt : e.g + (tgt - e.g) * Math.min(1, dt * 2.5);
      const G = e.g, n = e.n, b = e.b;
      const sp = e.spd * (busyOn ? e.busyK : 1);
      switch (e.verb) {
        case 'sway': {
          e.p += dt * sp;
          const v = b[3 + e.axis] + e.amp * G * wind * (Math.sin(e.p * TAU) * 0.75 + Math.sin(e.p * TAU * 2.3 + 1.3) * 0.25);
          if (e.axis === 0) n.rotation.x = v; else if (e.axis === 1) n.rotation.y = v; else n.rotation.z = v;
          break;
        }
        case 'flap': {
          e.p += dt * sp;
          const q = e.p * TAU;
          const v = b[3 + e.axis] + e.amp * G * wind * (Math.sin(q) * 0.55 + Math.sin(q * 2.7 + 0.4) * 0.3 + Math.sin(q * 5.3 + 2.1) * 0.15);
          if (e.axis === 0) n.rotation.x = v; else if (e.axis === 1) n.rotation.y = v; else n.rotation.z = v;
          break;
        }
        case 'bob': {
          e.p += dt * sp;
          const v = b[e.axis] + e.amp * G * Math.sin(e.p * TAU);
          if (e.axis === 0) n.position.x = v; else if (e.axis === 1) n.position.y = v; else n.position.z = v;
          break;
        }
        case 'spin': {
          e.p += dt * sp * G;
          const v = b[3 + e.axis] + (e.p % 1) * TAU;
          if (e.axis === 0) n.rotation.x = v; else if (e.axis === 1) n.rotation.y = v; else n.rotation.z = v;
          break;
        }
        case 'tick': {
          if (G > 0.5) e.p += dt * sp;
          const st = Math.floor(e.p), f = e.p - st;
          const ease = Math.min(1, f / 0.12);
          const v = b[3 + e.axis] - ((st % 360) + ease * ease * (3 - 2 * ease)) * e.amp;
          if (e.axis === 0) n.rotation.x = v; else if (e.axis === 1) n.rotation.y = v; else n.rotation.z = v;
          break;
        }
        case 'blink': {
          e.p += dt * sp;
          n.visible = G > 0.5 && e.p % 1 < e.amp;
          break;
        }
        case 'flicker': {
          e.p += dt * sp;
          const q = e.p * TAU;
          const k = 1 + e.amp * (Math.sin(q) * 0.5 + Math.sin(q * 2.7 + 1) * 0.3 + Math.sin(q * 6.1 + 2) * 0.2);
          n.visible = G > 0.5;
          n.scale.set(b[6] * k, b[7] * k, b[8] * k);
          break;
        }
        case 'drip': {
          e.p += dt * sp;
          const k = e.p % 1;
          n.visible = G > 0.5;
          if (k < 0.6) { const s = 0.35 + 0.65 * (k / 0.6); n.scale.set(b[6] * s, b[7] * s, b[8] * s); n.position.y = b[1]; }
          else { const f = (k - 0.6) / 0.4; n.scale.set(b[6], b[7], b[8]); n.position.y = b[1] - e.amp * f * f; }
          break;
        }
        case 'steam': case 'smoke': {
          e.p += dt * sp * G;
          e.fx.group.visible = G > 0.03;
          if (G > 0.03) { e.fx.update(e.p); e.fx.group.scale.setScalar(Math.max(0.05, G)); }
          break;
        }
        default: break;
      }
    }
    if (L.vendor) vendorTick(L, dt, night);
  }
}

// an attached beaver working a loop at the '@vendor' anchor (types with no staffing of their own); with staff
// working there, the staff beaver takes over and the vendor stays home
function vendorTick(L, dt, night) {
  const V = L.vendor;
  let tgt = gateOf(V.when, L, night);
  if (tgt && L.s?.def?.jobs && clockGame?.staff?.workersAt?.(L.s)?.length) tgt = 0;
  V.g = tgt;
  if (!V.rig) {
    if (!tgt) return;
    try {
      V.rig = new BeaverChibi({ look: rollLook(mulberry32(L.seed * 7919 + 11)), outfit: V.outfit, seed: L.seed + 1 });
    } catch (err) { console.warn('[painted] vendor', err); L.vendor = null; return; }
    V.rig.root.position.copy(V.at.position);
    V.rig.root.rotation.y = Math.PI / 2 - (V.face * Math.PI) / 180;
    if (V.sc !== 1) V.rig.root.scale.multiplyScalar(V.sc); // '@vendor:sc=..' a smaller figure for a small building
    V.rig.root.name = 'paintedVendor';
    V.at.parent?.add(V.rig.root);
  }
  V.rig.root.visible = !!tgt;
  if (!tgt) return;
  V.t += dt;
  const a = paintedAct(V.acts, V.t);
  if (a !== V.cur) { V.cur = a; try { V.rig.play(a, { fade: 0.25 }); } catch (err) { /* unknown anim */ } }
  V.rig.update(dt);
}

// the hot tub: steam cards rising, the duck bobbing, bubbles glinting
function hotTubFx(root, m) {
  const water = root.userData.rs?.parts?.water || root;
  const steam = smokePuffs([0.05, 0.62, 0.1], { n: 4, cards: ['steam_m', 'puff_s', 'steam_m', 'puff_s'], period: 3.0, rise: 0.7, drift: 0.12, scale: 0.8 });
  water.add(steam.group);
  const duck = m.getObjectByName('duck');
  if (duck && water !== root) water.add(duck); // rides the water (a leak drops it too)
  const y0 = duck ? duck.position.y : 0;
  const prev = root.userData.update;
  root.userData.update = (dt, t) => {
    prev?.(dt, t);
    steam.update(t);
    if (duck) { duck.position.y = y0 + Math.sin(t * 2.2) * 0.012; duck.rotation.z = Math.sin(t * 1.7) * 0.08; duck.rotation.y = Math.sin(t * 0.3) * 0.5; }
  };
}

// ------------------------------------------------------------------ damage look (StructureSystem.tint)
// the same idea as Breakage.brokenMat for the voxel builds: redder, chipped, cracked (world-space
// cells, so the cracks run across the painted strokes), on a clone of each painted material
const dmgOf = new Map(); // base material -> [lv1, lv2, lv3]
const baseOf = new WeakMap(); // damaged clone -> base material
function damagedMat(m, lv) {
  const kind = m.userData.painted;
  if (kind !== 'lit' && kind !== 'cutout') return m;
  let arr = dmgOf.get(m);
  if (!arr) { arr = []; dmgOf.set(m, arr); }
  if (arr[lv]) return arr[lv];
  const c = m.clone();
  c.color.multiply(new THREE.Color(1, 0.84 - lv * 0.06, 0.8 - lv * 0.07));
  c.userData = { ...c.userData, seaPatched: false }; // the clone has none of m's shader hooks yet
  try { patchVoxelMaterial(c); } catch (e) { /* no snow */ }
  const prev = c.onBeforeCompile;
  const hole = [0, 0.05, 0.1, 0.16][lv], crack = [0, 0.018, 0.03, 0.045][lv];
  c.onBeforeCompile = (shader, r) => {
    prev?.call(c, shader, r);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPdW;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvPdW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vPdW;
float pdH(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  float h = pdH(floor(vPdW * 6.0));
  if (h < ${hole.toFixed(3)}) diffuseColor.rgb *= 0.55;
  vec3 q = floor(vPdW * 20.0) / 20.0;
  float c1 = abs(fract(q.y * 1.7 + sin(q.x * 6.0 + q.z * 5.0) * 0.32) - 0.5);
  float c2 = abs(fract((q.x + q.z) * 1.3 + sin(q.y * 7.0) * 0.3) - 0.5);
  if (min(c1, c2) < ${crack.toFixed(3)}) diffuseColor.rgb *= 0.42;
}`);
  };
  const pk = c.customProgramCacheKey ? c.customProgramCacheKey.bind(c) : null;
  c.customProgramCacheKey = () => (pk ? pk() : '') + '|pdmg' + lv;
  c.name = m.name + '|dmg' + lv;
  arr[lv] = c;
  baseOf.set(c, m);
  return c;
}
/** damage look on every painted mesh under obj: level 0 (healthy) .. 3 (nearly smashed) */
export function paintedDamage(obj, level = 0) {
  if (!obj) return;
  const lv = Math.max(0, Math.min(3, Math.round(level)));
  obj.traverse((o) => {
    if (!o.isMesh || !o.userData.painted || Array.isArray(o.material)) return;
    const base = baseOf.get(o.material) || o.material;
    o.material = lv > 0 ? damagedMat(base, lv) : base;
  });
}
