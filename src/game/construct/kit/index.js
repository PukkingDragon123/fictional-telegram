// [v34 build] THE adapter between free-build and its art. Everything construct draws comes from
// here: walls (plain / door / window), door leaves, corner posts, floor tiles, roofs, furniture.
//
// Painted kit (the "paint" helper's low-poly Blender models):
//   src/assets/models/kit/manifest.js   KIT = { id: { url, size, snap } }
//   src/world/painted.js                paintedModel(id) -> Promise<Object3D>, paintedModelSync(id)
// Both are optional: they're found with import.meta.glob, so the game builds without them and the
// pieces switch to the painted models the moment the files exist (kit.ready fires, construct and
// the furniture rebuild). Painted ids tried per piece (first hit wins, `<id>_<material>` before
// `<id>`): see PAINTED_IDS. Painted pieces are fitted by their bounding box to the piece's slot
// (a wall to 1 tile along X, its own height becomes the wall height). A painted piece is used for
// the material it is painted in (NATIVE) or an exact `<id>_<mat>` variant; other materials keep the
// TEMP voxel piece, squashed to the painted wall height. The painted gable is palette-swapped into
// the chosen roof colour.
//
// Until then: TEMP voxel stand-ins (./tempPieces.js, ./tempRoof.js, ./tempFurniture.js), in the
// game's palette. TEMP_PIECES lists what still has no painted art.
import * as THREE from 'three';
import { artRegister } from '../../../core/artPixel.js'; // [v35 artpx]
import { voxelMaterial, addGrain } from '../../../core/voxel.js';
import { glassMaterial } from '../../../entities/extra/facilityModels.js';
import { WALL_MATS, FLOOR_MATS, WALL_H, ROOF_COLS } from '../../../data/construct.js';
import { wallModel, windowGlass, doorLeaf, postModel, floorModel, VF } from './tempPieces.js';
import { roofModel, chimneyModel } from './tempRoof.js';
import { TEMP_FURNITURE, TEMP_FURNITURE_FOOTPRINTS } from './tempFurniture.js'; // [v34 paint] footprints: painted 2-tile pieces keep their size

const PAINTED_MOD = import.meta.glob('../../../world/painted.js', { eager: true });
const KIT_MANIFEST = import.meta.glob('../../../assets/models/kit/manifest.js', { eager: true });
const KIT = Object.values(KIT_MANIFEST)[0]?.KIT || {};

// piece -> painted ids to try (in order)
const PAINTED_IDS = {
  wall: ['wall'],
  door: ['wall_door', 'door_wall', 'door'],
  window: ['wall_window', 'window_wall', 'window'],
  post: ['corner_post', 'post', 'cornerpost', 'corner'],
  floor: ['floor', 'floor_tile', 'floortile'],
  roof_gable: ['roof_gable', 'gable_roof', 'roof_section', 'roof'],
  roof_end: ['roof_end', 'gable_end', 'roof_gable_end'],
  cx_table: ['table'],
  cx_chair: ['chair'],
  // [v34 paint] the rest of the painted kit (tools/blender/kit.py)
  door_leaf: ['door_leaf'], roof_hip: ['roof_hip'], roof_flat: ['roof_flat'], roof_flat_edge: ['roof_flat_edge'], roof_flat_corner: ['roof_flat_corner'], chimney: ['chimney'],
  cx_counter: ['cx_counter'], cx_stove: ['cx_stove'], cx_bed: ['cx_bed'], cx_shelf: ['cx_shelf'], cx_lamp: ['cx_lamp'], cx_rug: ['cx_rug'], cx_sofa: ['cx_sofa'],
  cx_armchair: ['cx_armchair'], cx_plant: ['cx_plant'], cx_tub: ['cx_tub'], cx_bench: ['cx_bench'], cx_dresser: ['cx_dresser'], cx_clock: ['cx_clock'],
};
/** pieces still drawn by TEMP stand-ins (reported in the hand-over; empty entries = painted) */
export const TEMP_PIECES = []; // [v34 paint] every piece has painted art now (src/assets/models/kit); TEMP only when the kit can't load

// the material a painted base piece is drawn in: a piece asked for in another material uses its
// `<id>_<mat>` variant when the kit has one, else the TEMP voxel piece in that material (a stone
// wall must read as stone, not as tinted planks). null = any material (the gable end caps).
// The painted gable's shingles are red: other roof colours use `roof_gable_<col>` when the kit has
// it, else a palette swap of the red shingles.
const NATIVE = { wall: 'planks', door: 'planks', window: 'planks', post: 'planks', floor: 'planks', roof_gable: 'red', roof_end: null, roof_hip: 'red', roof_flat_edge: 'red', roof_flat_corner: 'red' }; // [v34 paint] + hip / flat

class Kit {
  constructor() {
    this.templates = new Map(); // painted id -> Object3D (loaded)
    this.listeners = new Set();
    this.painted = false;
    this.wallH = WALL_H;
    this.geo = new Map();
    this.tempH = new Map(); // TEMP furniture heights
    this.ready = this.load();
  }

  // ------------------------------------------------------------ painted loading
  async load() {
    const ids = Object.keys(KIT);
    const mod = Object.values(PAINTED_MOD)[0];
    if (!ids.length || !mod) return false;
    if (typeof mod.paintedModel !== 'function' || mod.PAINTED_ON === false) return false; // ?painted=0: the TEMP / voxel look
    const want = new Set();
    const mats = [...Object.keys(WALL_MATS), ...Object.keys(FLOOR_MATS), ...Object.keys(ROOF_COLS)];
    for (const list of Object.values(PAINTED_IDS)) for (const id of list) { if (KIT[id]) want.add(id); for (const m of mats) if (KIT[`${id}_${m}`]) want.add(`${id}_${m}`); }
    await Promise.all([...want].map(async (id) => {
      try { const o = await mod.paintedModel(id); if (o) this.templates.set(id, o); } catch (e) { console.warn('[construct kit] painted', id, e); }
    }));
    if (!this.templates.size) return false;
    this.painted = true;
    const w = this.paintedFor('wall');
    if (w) { const b = new THREE.Box3().setFromObject(w.obj); const s = b.getSize(new THREE.Vector3()); const len = Math.max(s.x, s.z) || 1; this.wallH = Math.max(0.8, Math.min(3, s.y / len)); }
    for (const fn of this.listeners) { try { fn(); } catch (e) { console.warn(e); } }
    return true;
  }
  onReady(fn) { this.listeners.add(fn); return () => this.listeners.delete(fn); }

  // painted template for a piece in a material: { obj, id, recolor? } or null (-> TEMP)
  paintedFor(piece, mat = null) {
    if (!this.templates.size) return null;
    const native = NATIVE[piece];
    for (const id of PAINTED_IDS[piece] || [piece]) {
      if (mat && this.templates.has(`${id}_${mat}`)) return { obj: this.templates.get(`${id}_${mat}`), id: `${id}_${mat}` };
      if (this.templates.has(id) && (!mat || !native || native === mat)) return { obj: this.templates.get(id), id };
    }
    return null;
  }

  // a fitted clone: mode 'edge' (1 along X, keep aspect) | 'tile' (1x1 footprint, keep aspect) | 'box' [w, h, d] (stretch)
  fit(p, mode, box = null) {
    const src = p.obj.clone(true);
    artRegister(src); // [v35 artpx] painted kit pieces pixelate like the sprites when zoomed in
    const b = new THREE.Box3().setFromObject(src);
    const s = b.getSize(new THREE.Vector3());
    // the manifest's nominal size (world units: [x, y, z]) beats the bounding box when given
    const nom = Array.isArray(KIT[p.id]?.size) ? KIT[p.id].size : null;
    if (nom && nom.length >= 3 && nom.every((v) => v > 0)) s.set(nom[0], nom[1], nom[2]);
    const wrap = new THREE.Group();
    const inner = new THREE.Group();
    inner.add(src);
    if ((mode === 'edge') && s.z > s.x * 1.2) { inner.rotation.y = Math.PI / 2; const t = s.x; s.x = s.z; s.z = t; }
    const c = b.getCenter(new THREE.Vector3());
    src.position.sub(new THREE.Vector3(c.x, b.min.y, c.z));
    if (mode === 'box' && box) inner.scale.set(box[0] / (s.x || 1), box[1] / (s.y || 1), box[2] / (s.z || 1));
    else if (mode === 'edge') inner.scale.setScalar(1 / (s.x || 1));
    else {
      // 'tile': a piece with a nominal size is modelled at world scale (1 tile = 1): keep it, only
      // shrink one that would overhang its tile; without one, fit it to the tile
      const room = Array.isArray(box) ? box[0] : 0.9, big = Math.max(s.x, s.z) || 1;
      inner.scale.setScalar(nom ? Math.min(1, room / big) : room / big);
    }
    wrap.add(inner);
    if (p.recolor) wrap.traverse((o) => { if (o.isMesh && o.material) o.material = Array.isArray(o.material) ? o.material.map((m) => recolored(m, p.recolor)) : recolored(o.material, p.recolor); });
    wrap.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    wrap.userData.painted = true;
    return wrap;
  }

  // ------------------------------------------------------------ voxel geometry cache
  vgeo(key, make, { scale = VF, ao = true } = {}) {
    let g = this.geo.get(key);
    if (!g) { g = make().build({ scale, ao }); this.geo.set(key, g); }
    return g;
  }

  // ------------------------------------------------------------ pieces
  /** wall piece group: { obj, leaf? (door leaf pivot group) } */
  wall(kind, mat, variant = 0) {
    const p = this.paintedFor(kind === 'door' ? 'door' : kind === 'window' ? 'window' : 'wall', mat);
    if (p) {
      const obj = this.fit(p, 'edge');
      // [v34 paint] the painted door leaf: hinge at the opening's left edge (x -0.3), 0.6 x 1.2, colour by variant
      let leaf = null;
      const lp = kind === 'door' ? this.paintedFor('door_leaf', [null, 'red', 'green'][variant % 3]) || this.paintedFor('door_leaf') : null;
      if (lp) {
        leaf = new THREE.Group();
        leaf.position.set(-0.3, 0, 0);
        const l = this.fit(lp, 'box', [0.6, 1.2, 0.07]);
        l.position.x = 0.3;
        leaf.add(l);
        obj.add(leaf);
      }
      return { obj, leaf };
    }
    // TEMP (squashed to the painted wall height once the kit is in, so mixed rooms line up)
    const obj = new THREE.Group();
    const body = this.tempBody(obj);
    const m = new THREE.Mesh(this.vgeo(`w:${kind}:${mat}:${variant}`, () => wallModel(kind, mat, variant)), voxelMaterial());
    m.castShadow = true; m.receiveShadow = true; m.userData.tintable = true;
    body.add(m);
    let leaf = null;
    if (kind === 'window') {
      const gl = new THREE.Mesh(this.vgeo('w:glass', () => windowGlass(), { ao: false }), glassMaterial());
      gl.renderOrder = 2; gl.userData.glass = true;
      body.add(gl);
    } else if (kind === 'door') {
      leaf = new THREE.Group();
      leaf.position.set(-6 * VF, 0, 0);
      const lm = new THREE.Mesh(this.vgeo(`w:leaf:${variant}`, () => doorLeaf(variant)), voxelMaterial());
      lm.castShadow = true; lm.receiveShadow = true;
      leaf.add(lm);
      body.add(leaf);
    }
    return { obj, leaf };
  }

  post(mat, variant = 0) {
    const p = this.paintedFor('post', mat);
    if (p) return this.fit(p, 'box', [0.3, this.wallH + 0.05, 0.3]);
    const m = new THREE.Mesh(this.vgeo(`p:${mat}:${variant % 2}`, () => postModel(mat, variant % 2)), voxelMaterial());
    m.castShadow = true; m.receiveShadow = true;
    const g = new THREE.Group(); this.tempBody(g).add(m);
    return g;
  }

  // inner group for a TEMP wall / post, scaled to the current wall height (voxel pieces are WALL_H)
  tempBody(obj) {
    const body = new THREE.Group();
    body.scale.y = this.wallH / WALL_H;
    obj.add(body);
    return body;
  }

  /** floor: painted -> { painted: Object3D factory } ; TEMP -> { geo } for instancing */
  floor(mat, variant = 0) {
    const p = this.paintedFor('floor', mat);
    if (p) return { make: () => this.fit(p, 'box', [1, 0.06, 1]) };
    return { geo: this.vgeo(`f:${mat}:${variant}`, () => floorModel(mat, variant)) };
  }

  /** roof over a w x d rect: Group, origin at the rect's min corner, base at the wall top */
  roof(w, d, style, col, wallMat, opts = {}) {
    if (style === 'hip') { const r = this.paintedHip(w, d, col, opts); if (r) return r; } // [v34 paint]
    if (style === 'flat') { const r = this.paintedFlat(w, d, col); if (r) return r; } // [v34 paint]
    const g = new THREE.Group();
    let gable = style === 'gable' ? this.paintedFor('roof_gable', col) : null;
    if (style === 'gable' && !gable) { const b = this.paintedFor('roof_gable'), rc = recolorSpec(col); if (b && rc) gable = { ...b, recolor: rc }; }
    if (gable) {
      // painted gable: one section per tile along the ridge, stretched across the span, ends capped
      const alongX = w >= d;
      const n = alongX ? w : d, span = (alongX ? d : w) + 0.4;
      const rise = Math.min(2.2, span * 0.5);
      for (let i = 0; i < n; i++) {
        const s = this.fit(gable, 'box', [1, rise, span]);
        if (alongX) s.position.set(i + 0.5, 0, d / 2); else { s.rotation.y = Math.PI / 2; s.position.set(w / 2, 0, i + 0.5); }
        g.add(s);
      }
      const end = this.paintedFor('roof_end', wallMat) || this.paintedFor('roof_end');
      if (end) for (const k of [0, n]) {
        const e = this.fit(end, 'box', [span - 0.4, rise, 0.12]);
        if (alongX) { e.rotation.y = Math.PI / 2; e.position.set(k, 0, d / 2); } else e.position.set(w / 2, 0, k);
        g.add(e);
      }
      g.userData.peak = rise;
      if (opts.chimney && !this.paintedChimney(g, rise, opts)) { // [v34 paint] the painted stack when the kit has one
        // TEMP brick stack through the painted roof, over the stove (the kit has no chimney piece)
        const [tx, tz] = opts.chimney;
        const ch = Math.round(rise * 10) + 3;
        const c = new THREE.Mesh(this.vgeo(`chim:${ch}`, () => chimneyModel(ch), { scale: 0.1 }), roofMaterial());
        c.castShadow = true; c.receiveShadow = true;
        c.position.set(tx + 0.3, 0, tz + 0.3);
        g.add(c);
        g.userData.chimneyTop = [tx + 0.5, (ch + 1) * 0.1, tz + 0.5];
      }
      return g;
    }
    // TEMP
    const key = `r:${w}x${d}:${style}:${col}:${wallMat}:${opts.chimney ? opts.chimney.join('.') : ''}`;
    let rec = this.geo.get(key);
    if (!rec) {
      const r = roofModel(w, d, style, ROOF_COLS[col] ? col : 'red', wallMat, opts);
      rec = { geo: r.model.build({ scale: 0.1 }), peak: r.peak, chimneyTop: r.model.chimneyTop || null };
      this.geo.set(key, rec);
    }
    const m = new THREE.Mesh(rec.geo, roofMaterial());
    m.castShadow = true; m.receiveShadow = true;
    g.add(m);
    g.userData.peak = rec.peak;
    g.userData.chimneyTop = rec.chimneyTop;
    return g;
  }

  // [v34 paint] painted hip roof: a hip end at each end of the ridge, gable sections between (none on a square room)
  paintedHip(w, d, col, opts) {
    const end = this.paintedFor('roof_hip', col), sec = this.paintedFor('roof_gable', col);
    if (!end || !sec) return null;
    const g = new THREE.Group();
    const alongX = w >= d;
    const n = alongX ? w : d, span = (alongX ? d : w) + 0.4;
    const rise = Math.min(2.2, span * 0.5), he = span / 2;
    const place = (o, a, rot) => {
      if (alongX) { o.position.set(a, 0, d / 2); o.rotation.y = rot; } else { o.position.set(w / 2, 0, a); o.rotation.y = rot - Math.PI / 2; }
      g.add(o);
    };
    place(this.fit(end, 'box', [he, rise, span]), -0.2 + he / 2, 0);
    place(this.fit(end, 'box', [he, rise, span]), n + 0.2 - he / 2, Math.PI);
    const mid = n + 0.4 - 2 * he;
    if (mid > 0.01) {
      const k = Math.max(1, Math.round(mid));
      for (let i = 0; i < k; i++) place(this.fit(sec, 'box', [mid / k, rise, span]), -0.2 + he + (i + 0.5) * mid / k, 0);
    }
    g.userData.peak = rise;
    this.paintedChimney(g, rise, opts);
    return g;
  }

  // [v34 paint] painted flat roof: deck tiles, a parapet round the edge in the roof colour, corner blocks
  paintedFlat(w, d, col) {
    const deck = this.paintedFor('roof_flat'), edge = this.paintedFor('roof_flat_edge', col), corner = this.paintedFor('roof_flat_corner', col);
    if (!deck || !edge || !corner) return null;
    const g = new THREE.Group();
    const put = (o, x, z, ry = 0) => { o.position.set(x, 0, z); o.rotation.y = ry; g.add(o); };
    for (let i = 0; i < w; i++) for (let j = 0; j < d; j++) put(this.fit(deck, 'box', [1, 0.1, 1]), i + 0.5, j + 0.5);
    const E = 0.05; // the parapet sits just outside the wall line, over the wall tops
    const ed = () => this.fit(edge, 'box', [1, 0.3, 0.18]);
    for (let i = 0; i < w; i++) { put(ed(), i + 0.5, d + E); put(ed(), i + 0.5, -E, Math.PI); }
    for (let j = 0; j < d; j++) { put(ed(), w + E, j + 0.5, Math.PI / 2); put(ed(), -E, j + 0.5, -Math.PI / 2); }
    for (const [x, z] of [[-E, -E], [w + E, -E], [-E, d + E], [w + E, d + E]]) put(this.fit(corner, 'box', [0.22, 0.32, 0.22]), x, z);
    g.userData.peak = 0.32;
    return g;
  }

  // [v34 paint] painted chimney stack over the stove's tile, up past the ridge
  paintedChimney(g, rise, opts) {
    if (!opts?.chimney) return false;
    const p = this.paintedFor('chimney');
    if (!p) return false;
    const [tx, tz] = opts.chimney;
    const h = rise + 0.5;
    const c = this.fit(p, 'box', [0.48, h + 0.06, 0.48]);
    c.position.set(tx + 0.5, 0, tz + 0.5);
    g.add(c);
    g.userData.chimneyTop = [tx + 0.5, h + 0.12, tz + 0.5];
    return true;
  }

  /** furniture model for a cx_* structure (StructureSystem hook) */
  furniture(type, base, { variant = 0, seed = 1, preview = false } = {}) {
    const p = this.paintedFor(base);
    const fp = TEMP_FURNITURE_FOOTPRINTS[base]; // [v34 paint] a 2-tile piece fits its footprint, not one tile
    if (p) return this.fit(p, 'tile', [0.96 * Math.max(fp?.w || 1, fp?.d || 1)]);
    const make = TEMP_FURNITURE[base];
    if (!make) return null;
    const m = make({ variant, seed, preview });
    if (m && this.wallH < WALL_H) {
      // TEMP pieces are drawn for WALL_H walls: squash them like the TEMP walls, and under the roof
      let h = this.tempH.get(base);
      if (h == null) { h = new THREE.Box3().setFromObject(m).max.y || 1; this.tempH.set(base, h); }
      m.scale.y *= Math.min(this.wallH / WALL_H, (this.wallH - 0.12) / h);
    }
    return m;
  }
}

// palette swap of the painted shingles (texture 'shingles', painted red) into a ROOF_COLS ramp:
// the texel's brightness against the red's picks a step of the colour's 4-tone ramp, so the
// painted strokes survive and the result is still hard-edged pixels (no smooth hue shift)
const SHINGLE_LUM = 0.11; // mean linear luminance of shingles.png (about 154, 63, 49)
function recolorSpec(col) {
  const r = ROOF_COLS[col];
  const ramp = (Array.isArray(r) ? r : r?.ramp || []).slice(0, 3).map((h) => new THREE.Color(h)); // [base, dark, light]
  return ramp.length === 3 ? { col, ramp } : null;
}
const recolorCache = new Map();
function recolored(m, spec) {
  if (!spec || !/shingles/.test(m.name || '')) return m; // painted.js names materials 'painted:<tex>|<kind>'
  const key = m.uuid + '|' + spec.col;
  if (recolorCache.has(key)) return recolorCache.get(key);
  const c = m.clone();
  const prev = m.onBeforeCompile;
  const [base, dark, light] = spec.ramp;
  const u = { uCxBase: { value: base }, uCxDark: { value: dark }, uCxLight: { value: light } };
  c.onBeforeCompile = (shader, r) => {
    if (prev) prev.call(c, shader, r);
    Object.assign(shader.uniforms, u);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
uniform vec3 uCxBase; uniform vec3 uCxDark; uniform vec3 uCxLight;`)
      .replace('#include <map_fragment>', `#ifdef USE_MAP
  vec4 cxT = texture2D(map, vMapUv);
  float cxL = dot(cxT.rgb, vec3(0.2126, 0.7152, 0.0722)) / ${SHINGLE_LUM.toFixed(3)};
  vec3 cxC = cxL < 0.55 ? uCxDark * 0.8 : cxL < 0.9 ? uCxDark : cxL < 1.35 ? uCxBase : uCxLight;
  diffuseColor *= vec4(cxC, cxT.a);
#endif`);
  };
  const pk = m.customProgramCacheKey ? m.customProgramCacheKey.bind(m) : null;
  c.customProgramCacheKey = () => (pk ? pk() : '') + '|cxrecolor';
  recolorCache.set(key, c);
  return c;
}

// roofs fade out with an ordered dither (no alpha blending) when cut away; each roof group gets
// its own material clone sharing the program, with userData.fade = { value: 0..1 }
let roofBase = null;
export function roofMaterial() {
  if (!roofBase) roofBase = addGrain(new THREE.MeshLambertMaterial({ vertexColors: true }));
  return roofBase;
}
export function fadeMaterialFor(group) {
  const u = { value: 0 };
  const cache = new Map();
  group.traverse((o) => {
    if (!o.isMesh || !o.material || o.userData.glass) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    const out = mats.map((m) => {
      if (cache.has(m)) return cache.get(m);
      const c = m.clone();
      const prev = m.onBeforeCompile;
      c.onBeforeCompile = (shader, r) => {
        if (prev) prev.call(c, shader, r);
        shader.uniforms.uCxFade = u;
        shader.fragmentShader = shader.fragmentShader
          .replace('#include <common>', `#include <common>
uniform float uCxFade;
float cxBayer(vec2 a) { ivec2 q = ivec2(mod(floor(a), 4.0)); int i = q.x + q.y * 4;
  int m[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5); return (float(m[i]) + 0.5) / 16.0; }`)
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
if (uCxFade > 0.0 && uCxFade >= cxBayer(gl_FragCoord.xy)) discard;`);
      };
      const pk = m.customProgramCacheKey ? m.customProgramCacheKey.bind(m) : null;
      c.customProgramCacheKey = () => (pk ? pk() : '') + '|cxfade';
      cache.set(m, c);
      return c;
    });
    o.material = Array.isArray(o.material) ? out : out[0];
  });
  return u;
}

export const kit = new Kit();
