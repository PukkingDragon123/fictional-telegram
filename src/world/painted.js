// [v34 paint] Painted buildings: low-poly models made in Blender (tools/blender/*.py), hand-painted
// textures, lit by the game's own light. "Painted 3D that reads like 2D": chunky wonky shapes,
// painted albedo (src/assets/models/tex/*.png, shared by every model), soft AO + painted top-light
// baked into the vertex colours, 2D cards for flowers, signs, smoke and window light.
//
//   paintedModel(id)       -> Promise<THREE.Object3D>   a fresh clone (geometry + materials shared)
//   paintedModelSync(id)   -> THREE.Object3D | null     the same, once loaded (null before)
//   paintedReady(id)       -> boolean
//   preloadPainted(ids?)   -> Promise                   loads (all by default); await it at boot to skip the swap-in
//   paintedTick(time, night)                           day / night glow, glass, water scroll (world.update -> hut fx)
//   PAINTED_ON                                         false with ?painted=0 (the old voxel buildings)
//   PAINTED_IDS                                        every id: 'hut', 'bar', 'hottub', kit pieces ('wall', ...)
//
// Hooks used by the dispatchers (each marked [v34 paint] there):
//   paintHut(g)                          hut.js buildHut: swaps the voxel cottage for the painted one
//   paintRestaurant(s, obj)              StructureSystem.addRestaurant: the Daisy Beer bar
//   paintFacility(type, root, opts)      resortModels makeFacility: the hot tub
// Each one keeps the voxel model when the painted GLB is missing or still loading, and swaps in
// place the moment it lands (same object, same parts / seats / decals).
//
// Ids: models are src/assets/models/<id>.glb plus the construction kit (src/assets/models/kit,
// manifest.js KIT: { id: { url, size, snap } }); 'kit/<id>' works too.
//
// GLB format (tools/blender/lib/pt.py quantize_glb): positions int16 (node scale), normals int8,
// UVs int16 (asset.extras.paintq.uv), vertex colours ubyte display-space / paintq.col. Decoded to
// floats here once per model. Materials carry extras { tex, kind } only: no images in the GLBs,
// the texture set is shared. kind: lit | cutout | glow_room | glow_lamp | glass | water.
// Node extras { cast, receive } set the shadows; empties named '@name' are anchors
// (root.userData.anchors.name = [x, y, z]).
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { patchVoxelMaterial } from './weatherFx.js';
import CARDS from '../assets/models/tex/cards.json';

const GLB = import.meta.glob('../assets/models/*.glb', { eager: true, query: '?url', import: 'default' });
const TEX = import.meta.glob('../assets/models/tex/*.png', { eager: true, query: '?url', import: 'default' });
const KIT_MOD = import.meta.glob('../assets/models/kit/manifest.js', { eager: true });
const KIT = Object.values(KIT_MOD)[0]?.KIT || {};

const base = (p) => p.split('/').pop().replace(/\.[^.]+$/, '');
const URLS = {};
for (const [p, u] of Object.entries(GLB)) URLS[base(p)] = u;
for (const [id, k] of Object.entries(KIT)) if (k?.url) URLS[id] = k.url;
export const PAINTED_IDS = Object.keys(URLS);

export const PAINTED_ON = (() => {
  try { return new URLSearchParams(globalThis.location?.search || '').get('painted') !== '0'; } catch (e) { return true; }
})();

// ------------------------------------------------------------------ textures
const texCache = new Map();
const texLoader = new THREE.TextureLoader();
function texture(name) {
  if (texCache.has(name)) return texCache.get(name);
  const url = TEX[`../assets/models/tex/${name}.png`];
  let t = null;
  if (url) {
    t = texLoader.load(url);
    t.flipY = false; // glTF UVs (v from the top)
    t.colorSpace = THREE.SRGBColorSpace;
    t.magFilter = THREE.NearestFilter; // crisp painted texels up close
    t.minFilter = THREE.LinearMipmapLinearFilter; // averaged into the low-res pixels from afar (no shimmer)
    t.wrapS = t.wrapT = name === 'cards' ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping;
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

function material(tex, kind) {
  const key = tex + '|' + kind;
  if (matCache.has(key)) return matCache.get(key);
  const map = tex ? texture(tex) : null;
  const cut = tex === 'cards';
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
  m.name = 'painted:' + key;
  m.userData.painted = kind;
  matCache.set(key, m);
  return m;
}

let lastNight = -1;
/** per frame: glow / glass by day and night, the water drifting (called from the hut's fx.update) */
export function paintedTick(time = 0, night = 0) {
  const n = Math.max(0, Math.min(1, night));
  if (Math.abs(n - lastNight) > 0.002) {
    lastNight = n;
    for (const [m, d, k] of nightMats) m.color.copy(d).lerp(k, n);
    smokeMat?.color.copy(DAY_SMOKE).lerp(NIGHT_SMOKE, n);
  }
  if (waterTex) waterTex.offset.set(Math.sin(time * 0.21) * 0.06, (time * 0.025) % 1);
}

// ------------------------------------------------------------------ loading
const loader = new GLTFLoader();
const templates = new Map(); // id -> Object3D (decoded)
const pending = new Map(); // id -> Promise<Object3D>

function decode(gltf) {
  const q = gltf.asset?.extras?.paintq || gltf.parser?.json?.asset?.extras?.paintq;
  const root = gltf.scene;
  root.updateMatrixWorld(true);
  const anchors = {};
  const done = new Set();
  root.traverse((o) => {
    if (o.name?.startsWith('@')) { anchors[o.name.slice(1)] = [o.position.x, o.position.y, o.position.z]; return; }
    if (q && Math.abs(o.scale.x - q.pos) < 1e-7) o.scale.set(1, 1, 1); // the position quantum, baked below
    if (!o.isMesh) return;
    const g = o.geometry;
    if (q && !done.has(g)) { done.add(g); dequantize(g, q); }
    const ex = o.material?.userData || {};
    o.material = material(ex.tex || '', ex.kind || 'lit');
  });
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
  return root;
}

function dequantize(g, q) {
  const n = g.attributes.position.count;
  const P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2), C = new Float32Array(n * 3);
  const pa = g.attributes.position, na = g.attributes.normal, ua = g.attributes.uv, ca = g.attributes.color;
  for (let i = 0; i < n; i++) {
    P[i * 3] = pa.getX(i) * q.pos; P[i * 3 + 1] = pa.getY(i) * q.pos; P[i * 3 + 2] = pa.getZ(i) * q.pos;
    if (na) { let x = na.getX(i), y = na.getY(i), z = na.getZ(i); const l = Math.hypot(x, y, z) || 1; N[i * 3] = x / l; N[i * 3 + 1] = y / l; N[i * 3 + 2] = z / l; }
    if (ua) { U[i * 2] = ua.getX(i) * q.uv; U[i * 2 + 1] = ua.getY(i) * q.uv; }
    if (ca) for (let k = 0; k < 3; k++) C[i * 3 + k] = Math.pow(ca.getComponent(i, k) * q.col, 2.2);
    else C[i * 3] = C[i * 3 + 1] = C[i * 3 + 2] = 1;
  }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  if (na) g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); else g.computeVertexNormals();
  g.setAttribute('uv', new THREE.BufferAttribute(U, 2));
  g.setAttribute('color', new THREE.BufferAttribute(C, 3));
  g.computeBoundingBox();
  g.computeBoundingSphere();
}

function load(id) {
  id = String(id).replace(/^kit\//, '');
  if (templates.has(id)) return Promise.resolve(templates.get(id));
  if (pending.has(id)) return pending.get(id);
  const url = URLS[id];
  if (!url) return Promise.reject(new Error('[painted] no model ' + id));
  const p = loader.loadAsync(url).then((gltf) => {
    const t = decode(gltf);
    t.name = 'painted:' + id;
    templates.set(id, t);
    return t;
  });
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
  const t = templates.get(String(id).replace(/^kit\//, ''));
  return t ? cloneOf(t) : null;
}
export function paintedReady(id) { return templates.has(String(id).replace(/^kit\//, '')); }
export function preloadPainted(ids = PAINTED_IDS) {
  return Promise.allSettled(ids.map((id) => load(id))).then(() => true);
}
function cloneOf(t) {
  const c = t.clone(true);
  c.userData = { ...t.userData, anchors: { ...t.userData.anchors } };
  return c;
}
// start loading the buildings right away (the kit loads when free-build asks for it)
if (PAINTED_ON) for (const id of ['hut', 'bar', 'hottub']) if (URLS[id]) load(id).catch(() => {});

// swap now if loaded, else as soon as it lands (the voxel model stays when it never does)
function whenReady(id, fn) {
  if (!PAINTED_ON || !URLS[id]) return false;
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
/** hut.js buildHut(): the painted cottage replaces the voxel layers (pools stay: warm light spill at night) */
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
    if (fx && !fx.paintWrapped) {
      const prev = fx.update;
      const flag = m.getObjectByName('flag');
      fx.update = (time, night) => {
        prev.call(fx, time, night);
        smoke.update(time);
        if (flag) { const t = time || 0; flag.rotation.y = Math.sin(t * 1.3) * 0.12 + Math.sin(t * 3.1) * 0.04; }
        paintedTick(time, night);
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
