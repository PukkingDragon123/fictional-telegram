// Player-built structures: placement rules, meshes (with auto-connecting
// dams/fences/platforms), blueprints for beaver jobs, production (seaweed,
// honey, syrup, berries, bugs), contraptions, damage and serialization.
import * as THREE from 'three';
import { STRUCTURES, CHARM_CAP } from '../data/structures.js';
import { KIND, WATER_Y, N4 } from '../world/grid.js';
import { voxelMaterial, addGrain } from '../core/voxel.js';
import * as SM from '../entities/structureModels.js';
const decorMods = import.meta.glob('../entities/decorModels.js', { eager: true });
const DM = decorMods['../entities/decorModels.js'] || null;
const DECOR_SET = new Set(DM?.DECOR_TYPES || []);
const restMods = import.meta.glob('../entities/restaurantModels.js', { eager: true });
const RM = restMods['../entities/restaurantModels.js'] || null;
import { SpriteBatch } from '../core/spriteBatch.js';
const nestMods = import.meta.glob('../entities/critterNest.js', { eager: true });
const tankMods = import.meta.glob('../entities/glassTank.js', { eager: true });
const TM = tankMods['../entities/glassTank.js'] || null;
import { fallbackTank } from './Tanks.js';
import { decalsFor } from '../entities/structureDecals.js';
import { CROPS, stagesFor } from '../data/crops.js';
// extra 3D build models: src/entities/extra/*.js export STRUCTURE_MODELS = { type: (opts) => THREE.Object3D }
const EXTRA_MODELS = {};
for (const m of Object.values(import.meta.glob('../entities/extra/*.js', { eager: true }))) Object.assign(EXTRA_MODELS, m.STRUCTURE_MODELS || {});
import { RARITIES } from '../data/species.js';
import { STORAGE } from '../data/foods.js';
const farmMods = import.meta.glob('../entities/farmModels.js', { eager: true });
const FM = farmMods['../entities/farmModels.js'] || null;
const FARM_SET = new Set(FM?.FARM_TYPES || []);
const NM = nestMods['../entities/critterNest.js'] || null;

// a woven nest (the livestock rig module draws a nicer one with eggs)
function fallbackNest(kind) {
  const g = new THREE.Group();
  const big = kind === 'goose' ? 1.25 : 1;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.24 * big, 0.08 * big, 6, 14), new THREE.MeshLambertMaterial({ color: 0xb8904a }));
  ring.rotation.x = Math.PI / 2; ring.position.y = 0.07; ring.castShadow = true;
  const bed = new THREE.Mesh(new THREE.CircleGeometry(0.22 * big, 12), new THREE.MeshLambertMaterial({ color: 0x8a6a36 }));
  bed.rotation.x = -Math.PI / 2; bed.position.y = 0.04;
  g.add(ring, bed);
  const eggs = [];
  const egeo = new THREE.SphereGeometry(0.06 * big, 8, 6);
  for (let i = 0; i < 6; i++) {
    const e = new THREE.Mesh(egeo, new THREE.MeshLambertMaterial({ color: kind === 'goose' ? 0xf4f0e6 : 0xdde8c8 }));
    const a = i * 1.1;
    e.position.set(Math.cos(a) * 0.1 * big * (i ? 1 : 0), 0.09, Math.sin(a) * 0.1 * big * (i ? 1 : 0));
    e.scale.set(1, 1.25, 1); e.visible = false; e.castShadow = true;
    g.add(e); eggs.push(e);
  }
  return {
    root: g,
    setEggs(n) { eggs.forEach((e, i) => { e.visible = i < n; }); },
    setGolden(i, on) { if (eggs[i]) eggs[i].material.color.setHex(on ? 0xffd040 : kind === 'goose' ? 0xf4f0e6 : 0xdde8c8); },
    setBrooding() {},
    update() {},
  };
}
import { blinkOn } from '../world/world.js';
import { paintRestaurant, paintStructure, paintedDamage } from '../world/painted.js'; // [v34 paint]
import { skinsFor } from '../world/skins.js'; // [v34 skins]

export const PLATFORM_DECK_Y = 0.6;
const geoCache = new Map();
const ghostMat = new THREE.MeshBasicMaterial({ color: 0x9ad8ff, transparent: true, opacity: 0.42, depthWrite: false });
const damagedTint = new THREE.Color(1, 0.55, 0.5);

function cachedGeo(key, make, opts) {
  let g = geoCache.get(key);
  if (!g) {
    const vm = make();
    g = vm.build({ pivot: [0.5, 0, 0.5], ...(opts || {}) });
    geoCache.set(key, g);
  }
  return g;
}

// simple stand-ins until the detailed farm models load
function fallbackFarm(type) {
  const g = new THREE.Group();
  const wood = new THREE.MeshLambertMaterial({ color: 0x9a6a40 });
  const box = (w, h, d, x, y, z, m = wood) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = true; b.receiveShadow = true; g.add(b); return b; };
  if (type === 'snackbowl') { box(0.3, 0.16, 0.3, 0, 0.08, 0); box(0.5, 0.14, 0.5, 0, 0.23, 0, new THREE.MeshLambertMaterial({ color: 0xc88a50 })); }
  else if (type === 'pantry') { box(0.8, 1.1, 0.6, 0, 0.55, 0); box(0.9, 0.08, 0.7, 0, 1.14, 0, new THREE.MeshLambertMaterial({ color: 0x7a4a2a })); }
  else if (type === 'beaverbar') { box(0.8, 0.25, 0.4, 0, 0.14, 0); box(0.9, 0.06, 0.5, 0, 0.75, 0, new THREE.MeshLambertMaterial({ color: 0xd8b060 })); box(0.05, 0.6, 0.05, -0.4, 0.45, 0); box(0.05, 0.6, 0.05, 0.4, 0.45, 0); }
  else if (type === 'buggrinder') { box(0.5, 0.6, 0.5, 0, 0.3, 0, new THREE.MeshLambertMaterial({ color: 0x6a7a8a })); box(0.2, 0.2, 0.2, 0, 0.75, 0, new THREE.MeshBasicMaterial({ color: 0xa080ff })); }
  else { box(0.8, 0.5, 0.6, 0, 0.45, 0); box(0.9, 0.08, 0.7, 0, 0.74, 0, new THREE.MeshLambertMaterial({ color: 0xb04a3a })); }
  return g;
}

let nextId = 1;

export class StructureSystem {
  constructor(game) {
    this.game = game;
    this.list = [];
    this.byId = new Map();
    this.group = new THREE.Group();
    game.scene.add(this.group);
    this.glowMat = new THREE.MeshBasicMaterial({ vertexColors: true, color: 0xffffff });
    game.grid.getStruct = (id) => this.byId.get(id) || null;
    this.time = 0;
    this.sprites = null; // 2D plant sprites (nature atlas), built lazily
  }

  // footprint tiles of a (possibly multi-tile) structure anchored at x,z
  footprint(type, x, z) {
    const [w, d] = STRUCTURES[type]?.size || [1, 1];
    const out = [];
    for (let k = 0; k < d; k++) for (let j = 0; j < w; j++) out.push([x + j, z + k]);
    return out;
  }

  get grid() { return this.game.grid; }

  // ------------------------------------------------------------ placement
  tileInfo(x, z) {
    const g = this.grid;
    if (!g.inb(x, z)) return null;
    const i = z * g.w + x;
    return { i, water: g.kind[i] === KIND.WATER, meadow: !!g.meadow[i], deco: g.deco[i] >= 0, occ: g.occ[i] };
  }

  canPlace(type, x, z) {
    const def = STRUCTURES[type];
    const g = this.grid;
    if (def?.size) {
      for (const [tx, tz] of this.footprint(type, x, z).slice(1)) {
        const ti = this.tileInfo(tx, tz);
        if (!ti || !ti.meadow) return { ok: false, reason: 'Outside your land' };
        if (ti.deco) return { ok: false, reason: 'Clear it first!' };
        if (ti.water || ti.occ !== -1) return { ok: false, reason: 'Not enough room' };
      }
    }
    const t = this.tileInfo(x, z);
    if (!def || !t) return { ok: false, reason: 'Out of bounds' };
    const rule = this.game.placeRules?.[def.place]; // [v26 power] custom placement rules from src/game/ext/*.js (e.g. 'river'): (type, x, z, tile) -> { ok, reason }
    if (rule) return rule(type, x, z, t);
    if (!t.meadow) return { ok: false, reason: 'Not your land yet!' };
    const entry = this.game.bears?.entryTile;
    if (entry && Math.max(Math.abs(x - entry[0]), Math.abs(z - entry[1])) <= 1) return { ok: false, reason: 'Keep the trail clear for customers!' };
    if (t.deco) return { ok: false, reason: 'Clear it first!' };
    const occ = t.occ >= 0 ? this.byId.get(t.occ) : null;
    if (t.occ === -2) return { ok: false, reason: 'That\'s the hut!' };
    const onPlatform = occ && occ.def.supports && occ.built && !occ.top;
    const shore = !t.water && g.hasWaterNeighbor(x, z);
    const shoreWater = t.water && g.hasLandNeighbor(x, z);
    switch (def.place) {
      case 'water': if (!t.water || occ) return { ok: false, reason: 'Must be placed in water' }; break;
      case 'shoreWater': if (!shoreWater || occ) return { ok: false, reason: 'Must be in water next to the shore' }; break;
      case 'land': if (t.water || occ) return { ok: false, reason: 'Must be placed on empty land' }; break;
      case 'shore': if (!shore || occ) return { ok: false, reason: 'Must be on the shoreline' }; break;
      case 'landOrPlatform':
        if (onPlatform) break;
        if (t.water || occ) return { ok: false, reason: 'Needs empty land or a platform' }; break;
      case 'shoreOrPlatform':
        if (onPlatform) break;
        if (!shore || occ) return { ok: false, reason: 'Needs the shoreline or a platform' }; break;
      case 'nearWillow': {
        if (!onPlatform && (t.water || occ)) return { ok: false, reason: 'Must be on empty land or a platform' };
        if (!this.list.some((s) => s.type === 'willow' && s.built && Math.max(Math.abs(s.x - x), Math.abs(s.z - z)) <= 2))
          return { ok: false, reason: 'Must be within 2 tiles of a willow tree' };
        break;
      }
      case 'any': if (occ) return { ok: false, reason: 'Something is already there' }; break;
    }
    return { ok: true, onPlatform: onPlatform ? occ : null };
  }

  place(type, x, z, { instant = false, free = false, skin = null } = {}) { // [v34 skins] skin
    const def = STRUCTURES[type];
    const chk = this.canPlace(type, x, z);
    if (!chk.ok) return null;
    const g = this.grid;
    const s = {
      id: nextId++, type, def, x, z, hp: def.hp, maxHp: def.hp,
      built: instant || def.builder !== 'beaver', progress: instant || def.builder !== 'beaver' ? 1 : 0,
      stock: def.food ? def.food.max * 0.5 : 0, bugCount: 0, timer: Math.random() * 3, open: false,
      platform: chk.onPlatform ? chk.onPlatform.id : 0, top: 0, obj: null, removed: false, assigned: null,
      seed: Math.floor(Math.random() * 1000), paid: free ? 0 : def.cost,
      skin: skinsFor(type).length ? skin || this.game.state?.skinPick?.[type] || 'classic' : 'classic', // [v34 skins] src/world/skins.js
    };
    if (s.platform) {
      chk.onPlatform.top = s.id;
    } else {
      for (const [tx, tz] of this.footprint(type, x, z)) g.occ[tz * g.w + tx] = s.id;
    }
    this.list.push(s);
    this.spritesDirty = true;
    this.byId.set(s.id, s);
    if (def.crop) {
      this.game.harvest?.init(s);
      if (!instant && !def.underwater && !s.platform && this.game.world.hasClutter?.(x, z)) { this.game.world.removeClutter(x, z); this.clutterDirty = true; }
    }
    // freshly planted greenery grows in from a seedling
    else if (!instant && def.category === 'nature' && def.sprite) s.sprout = 0;
    this.buildMesh(s);
    this.refreshNeighbors(s);
    if (s.built) this.onBuilt(s, true);
    return s;
  }

  remove(s, { silent = false } = {}) {
    if (s.removed) return;
    s.removed = true;
    if (s.def.tank) this.game.tanks?.onRemoved(s);
    const g = this.grid;
    if (s.platform) {
      const p = this.byId.get(s.platform);
      if (p && p.top === s.id) p.top = 0;
    } else {
      for (const [tx, tz] of this.footprint(s.type, s.x, s.z)) if (g.occ[tz * g.w + tx] === s.id) g.occ[tz * g.w + tx] = -1;
      if (s.top) { const t = this.byId.get(s.top); if (t) this.remove(t, { silent: true }); }
    }
    if (s.obj) { this.group.remove(s.obj); }
    this.spritesDirty = true;
    this.list.splice(this.list.indexOf(s), 1);
    this.byId.delete(s.id);
    this.refreshNeighbors(s);
    if (s.def.blocksFish || s.def.blocksBear || s.def.beavers) this.game.onTopologyChanged();
    if (!silent) this.game.particles.debris(s.x + 0.5, this.baseY(s) + 0.4, s.z + 0.5, 10);
  }

  // [v19 buildings] can s be picked up and dropped at x,z? (its own tiles count as free)
  canMove(s, x, z) {
    if (!s || s.removed) return { ok: false, reason: 'Gone!' };
    if (s.def.noMove) return { ok: false, reason: `${s.def.name} can't be moved` };
    if (x === s.x && z === s.z) return { ok: true, same: true };
    const g = this.grid;
    const freed = [];
    let plat = null;
    if (s.platform) { plat = this.byId.get(s.platform); if (plat && plat.top === s.id) plat.top = 0; else plat = null; }
    else for (const [tx, tz] of this.footprint(s.type, s.x, s.z)) { const i = tz * g.w + tx; if (g.occ[i] === s.id) { g.occ[i] = -1; freed.push(i); } }
    let r;
    try { r = this.canPlace(s.type, x, z); } finally {
      for (const i of freed) g.occ[i] = s.id;
      if (plat) plat.top = s.id;
    }
    if (r.ok && r.onPlatform && (s.top || r.onPlatform === s)) r = { ok: false, reason: 'Can\'t stack that there' };
    return r;
  }

  // [v19 buildings] move a structure, keeping everything it holds (stock, crop, hp, store, beavers, tank fish...)
  moveTo(s, x, z) {
    const chk = this.canMove(s, x, z);
    if (!chk.ok || chk.same) return chk;
    const g = this.grid, game = this.game;
    const ox = s.x, oz = s.z, dx = x - ox, dz = z - oz;
    if (s.platform) { const p = this.byId.get(s.platform); if (p && p.top === s.id) p.top = 0; }
    else for (const [tx, tz] of this.footprint(s.type, ox, oz)) if (g.occ[tz * g.w + tx] === s.id) g.occ[tz * g.w + tx] = -1;
    s.x = x; s.z = z;
    s.platform = chk.onPlatform ? chk.onPlatform.id : 0;
    if (s.platform) chk.onPlatform.top = s.id;
    else for (const [tx, tz] of this.footprint(s.type, x, z)) g.occ[tz * g.w + tx] = s.id;
    // a platform carries whatever stands on it
    const top = s.top ? this.byId.get(s.top) : null;
    if (top) { top.x += dx; top.z += dz; }
    if (s.def.crop && !s.def.underwater && !s.platform && game.world.hasClutter?.(x, z)) { game.world.removeClutter(x, z); this.clutterDirty = true; }
    this.buildMesh(s);
    if (top) this.buildMesh(top);
    this.refreshNeighbors({ x: ox, z: oz });
    this.refreshNeighbors(s);
    this.spritesDirty = true;
    // fish (and their eggs) in a glass tank ride along
    for (const t of [s, top]) {
      if (!t?.def.tank) continue;
      for (const f of game.fish?.list || []) {
        if (f.tank !== t) continue;
        f.x += dx; f.z += dz; if (f.tx != null) { f.tx += dx; f.tz += dz; }
        if (f.eggs && f.eggs.x != null) { f.eggs.x += dx; f.eggs.z += dz; }
      }
    }
    if (s.def.blocksFish || s.def.blocksBear || s.def.beavers || s.def.gate || top?.def.blocksBear || top?.def.blocksFish) game.onTopologyChanged();
    game.emit?.('structureMoved', { s, from: [ox, oz] });
    return { ok: true };
  }

  // Beaver finished (or instant structure placed)
  onBuilt(s, initial = false) {
    s.built = true;
    s.progress = 1;
    this.buildMesh(s);
    this.refreshNeighbors(s);
    if (s.def.blocksFish || s.def.blocksBear || s.def.beavers || s.def.gate) this.game.onTopologyChanged();
    if (s.def.beavers) this.game.beavers.onLodgeBuilt(s);
    if (!initial) {
      this.game.particles.dust(s.x + 0.5, this.baseY(s) + 0.3, s.z + 0.5, 8, 0xd8c8a0);
      this.game.audio.play('build', { volume: 0.5 });
    }
  }

  damage(s, amt) {
    if (!s.def.smashable || s.platform) return false;
    s.hp -= amt;
    this.game.particles.debris(s.x + 0.5, this.baseY(s) + 0.5, s.z + 0.5, 6);
    if (s.hp <= 0) {
      this.game.audio.play('smash', { volume: 0.7 });
      this.game.stats.smashed++;
      this.game.breakage?.shatter(s); // [v26 resort] the build comes apart: chunks, planks, flying roof
      this.remove(s);
      return true;
    }
    this.game.breakage?.hit(s, amt); // [v26 resort] bits fly off the side that was hit
    this.tint(s);
    return false;
  }

  repair(s, amt) {
    s.hp = Math.min(s.maxHp, s.hp + amt);
    this.tint(s);
  }

  tint(s) {
    if (!s.obj) return;
    const dmg = s.hp < s.maxHp * 0.99 && s.maxHp < 90;
    const bm = dmg ? this.game.breakage?.brokenMat?.(s) : null; // [v26 resort] chipped + cracked broken look
    s.obj.traverse((o) => {
      if (o.isMesh && o.userData.tintable) o.material = dmg ? bm || this.damagedMat() : voxelMaterial();
    });
    paintedDamage(s.obj, dmg ? this.game.breakage?.level?.(s) || 1 : 0); // [v34 paint] painted meshes take the damage look too
    this.game.breakage?.pose?.(s, dmg); // [v26 resort] broken builds lean, roofs skew, signs hang
  }

  damagedMat() {
    if (!this._dmgMat) { this._dmgMat = addGrain(new THREE.MeshLambertMaterial({ vertexColors: true, color: damagedTint })); }
    return this._dmgMat;
  }

  toggleGate(s) {
    if (!s.def.gate || !s.built) return;
    s.open = !s.open;
    this.game.audio.play('gate', { volume: 0.6 });
    this.game.onTopologyChanged();
  }

  // ------------------------------------------------------------ meshes
  baseY(s) {
    const g = this.grid;
    if (s.platform) return PLATFORM_DECK_Y + 0.1;
    if (s.type === 'lilypad') return WATER_Y + 0.01;
    return g.height[s.z * g.w + s.x];
  }

  depthVox(s) {
    if (s.preview) return 9;
    const g = this.grid;
    return Math.max(3, Math.round((WATER_Y - g.height[s.z * g.w + s.x]) / 0.1));
  }

  connectMask(s) {
    const g = this.grid;
    let mask = 0;
    const bits = [1, 2, 4, 8];
    N4.forEach(([dx, dz], k) => {
      const nx = s.x + dx, nz = s.z + dz;
      if (!g.inb(nx, nz)) return;
      const o = g.structAt(nx, nz);
      const t = s.type;
      if (t === 'dam' || t === 'gate') {
        if (o && (o.type === 'dam' || o.type === 'gate' || o.type === 'fence' || o.type === 'lodge')) mask |= bits[k];
        else if (!g.isWater(nx, nz)) mask |= bits[k];
      } else if (t === 'fence') {
        if (o && (o.type === 'fence' || o.type === 'dam' || o.type === 'gate' || o.type === 'willow' || o.type === 'maple')) mask |= bits[k];
        if (g.occ[nz * g.w + nx] === -2) mask |= bits[k];
      } else if (t === 'platform') {
        if (o && o.type === 'platform') mask |= bits[k];
      }
    });
    return mask;
  }

  refreshNeighbors(s) {
    const g = this.grid;
    for (const [dx, dz] of N4) {
      const o = g.structAt(s.x + dx, s.z + dz);
      if (o && o.def.connect || (o && o.type === 'platform')) this.buildMesh(o);
    }
  }

  // A standalone model (used for placement previews).
  previewObject(type) {
    const def = STRUCTURES[type];
    const fake = { id: -1, type, def, x: 0, z: 0, seed: 0, built: true, progress: 1, stock: def.food ? def.food.max : 1, hp: 1, maxHp: 1, platform: 0, preview: true, crop: def.crop ? { stage: 3, t: 0, batch: null } : null };
    return this.makeObject(fake);
  }

  buildMesh(s) {
    if (s.obj) this.group.remove(s.obj);
    const obj = this.makeObject(s);
    s.obj = obj;
    this.group.add(obj);
    this.updateVisual(s);
    this.tint(s);
  }

  addRestaurant(s, obj, add) {
    const key = `rest:${s.type}`;
    let m;
    try { m = RM.restaurantModel(s.def.model || s.type, { seed: 1 }); } catch (e) { console.warn('restaurant', s.type, e); return false; }
    if (!m?.body) return false;
    add(cachedGeo(key, () => m.body, { scale: 0.1 }));
    if (m.glow) add(cachedGeo(key + 'g', () => m.glow, { scale: 0.1, ao: false }), this.glowMat, { shadow: false, tint: false });
    const parts = [];
    (m.parts || []).forEach((pt, i) => {
      const holder = new THREE.Group();
      holder.position.set((pt.pivot[0] - 0.5) * 0.1, pt.pivot[1] * 0.1, (pt.pivot[2] - 0.5) * 0.1);
      if (pt.model) { const mm = new THREE.Mesh(cachedGeo(`${key}p${i}`, () => pt.model, { pivot: pt.pivot, scale: 0.1 }), voxelMaterial()); mm.castShadow = true; mm.userData.tintable = true; holder.add(mm); }
      if (pt.glow) holder.add(new THREE.Mesh(cachedGeo(`${key}p${i}g`, () => pt.glow, { pivot: pt.pivot, scale: 0.1, ao: false }), this.glowMat));
      obj.add(holder);
      parts.push({ holder, anim: pt.anim, axis: pt.axis || (pt.anim === 'rotateY' ? 'y' : 'z'), speed: pt.speed ?? 1, phase: (pt.phase || 0) + (s.seed % 7) * 0.9, amp: pt.amp ?? 1, y0: holder.position.y });
    });
    if (parts.length) obj.userData.parts = parts;
    s.noRotate = true;
    s.seats = m.seats || [];
    paintRestaurant(s, obj); // [v34 paint] the painted Daisy Beer bar swaps in over the voxel one (?painted=0: off)
    return true;
  }

  // ------------------------------------------------------------ 2D plant sprites
  natureFrames() { return this.game.world.natureFrames(); }

  // which nature sprite a plant structure shows right now
  spriteFrame(s) {
    if (s.def.crop || (s.sprout != null && s.sprout < 1 && stagesFor(s.type))) { const fr = this.cropFrame(s); if (fr) return fr; }
    const names = s.def.sprite;
    if (!names) return null;
    const { frames } = this.natureFrames();
    const berry = names[1] && names[1].endsWith('_picked');
    let list = names;
    if (berry) list = s.stock >= 1 || s.preview ? [names[0]] : [names[1], names[0]];
    else if (s.def.variants || s.def.underwater) list = [names[s.seed % names.length], ...names];
    for (const n of list) if (frames[n]) return { name: n, f: frames[n][0], frames: frames[n] };
    if (!berry || !frames[names[0]]) return null;
    return { name: names[0], f: frames[names[0]][0], frames: frames[names[0]] };
  }

  // garden plants: the sprite for their growth stage (seed .. ripe). Missing
  // stage art falls back to the next-best sprite, shrunk (see renderSprites)
  cropFrame(s) {
    const { frames } = this.natureFrames();
    // nature plants: no harvest, but they still grow through their stages
    const stage = s.crop ? s.crop.stage : s.sprout != null && s.sprout < 1 ? Math.min(3, Math.floor(s.sprout * 4)) : 3;
    const names = stagesFor(s.type) || [];
    if (!CROPS[s.type] && !names.length) return null;
    const own = s.def.sprite || [];
    const want = names[stage] || (stage >= 3 ? own[0] : own[1] || own[0]);
    if (want && frames[want]) return { name: want, f: frames[want][0], frames: frames[want], cropStage: stage, exact: true };
    // fallbacks: the plant's own sprites, then generic greenery
    const chain = stage >= 3 ? [own[0], names[3], names[2], 'crop_sprout', 'fern_0'] : stage === 2 ? [own[1], names[3], own[0], 'crop_sprout', 'fern_0'] : ['crop_sprout', own[1], names[2], names[3], own[0], 'fern_0'];
    for (const n of chain) if (n && frames[n]) return { name: n, f: frames[n][0], frames: frames[n], cropStage: stage, exact: false };
    return null;
  }

  renderSprites() {
    const game = this.game;
    if (!this.sprites) {
      const { tex } = this.natureFrames();
      this.sprites = new SpriteBatch(tex, { max: 2048, lit: true, castShadow: true, receiveShadow: true, renderOrder: 12, name: 'plants' });
      game.scene.add(this.sprites.mesh);
    }
    const B = this.sprites;
    B.clear();
    const g = this.grid;
    for (const s of this.list) {
      if (s.removed || (!s.def.sprite && !stagesFor(s.type))) continue;
      const fr = this.spriteFrame(s);
      if (!fr) continue;
      const by = this.baseY(s) + (s.lift || 0); // [v19 buildings] lifted while being moved
      const cx = s.x + 0.5, cz = s.z + 0.5;
      let sc = (s.def.spriteScale || 1) * (0.92 + (s.seed % 13) / 80);
      let sy = 1;
      if (s.popT > 0) { const k = 1 - s.popT / 0.45; sy = 1 + Math.sin(k * Math.PI * 2.5) * 0.35 * (1 - k); }
      if (!s.built) sy *= 0.25 + 0.75 * s.progress;
      if (s.sprout != null && s.sprout < 1 && !fr.exact) { const k = s.sprout, e = 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2; sc *= 0.2 + 0.8 * Math.max(0, e); }
      // garden plots: a flat tilled bed under the plant so it reads as a garden
      if (s.def.crop && !s.def.flat && !s.def.underwater && s.type !== 'beehive' && s.type !== 'maple' && s.type !== 'wildrice') {
        sc *= 1.05;
        const bed = this.natureFrames().frames.crop_bed?.[0];
        if (bed) B.push(bed, cx, by + 0.012, cz, { texels: 24, mode: 1, ax: 0.5, ay: 0.5, rot: (s.seed % 2) * Math.PI / 2, alpha: s.built ? 1 : 0.55 });
      }
      if (s.type === 'seaweed') sy *= 0.45 + 0.55 * (s.stock / s.def.food.max);
      let cropTint = null, cropGlow = 0;
      if (fr.cropStage != null) {
        // stand-in art for a stage is drawn smaller (a seedling of the grown plant)
        if (!fr.exact) { const k = [0.3, 0.48, 0.75, 1][fr.cropStage]; sc *= k; }
        const b = s.crop?.batch;
        if (fr.cropStage === 3) {
          sy *= 1 + Math.sin(this.time * 3 + s.seed) * 0.03;
          if (b && b.r >= 2) { const c = RARITIES[b.r].glow; cropGlow = 0.12 + b.r * 0.06; cropTint = [parseInt(c.slice(1, 3), 16) / 255 * 0.3 + 0.85, parseInt(c.slice(3, 5), 16) / 255 * 0.3 + 0.85, parseInt(c.slice(5, 7), 16) / 255 * 0.3 + 0.85]; }
        }
      }
      const dmg = s.hp < s.maxHp * 0.99 && s.maxHp < 90;
      const tint = s.lift ? [1.15, 1.12, 0.9] : !s.built ? [0.6, 0.85, 1.25] : dmg ? [1.2, 0.65, 0.6] : (fr.cropStage != null && game.seasons?.cropTint?.(s)) || cropTint; // [v19 buildings] lift tint; [v26 seasons] frosty dormant crops
      const o = { texels: 24, scale: sc, sx: 1 / Math.sqrt(sy), sy, sway: s.def.flat ? 0 : s.def.underwater ? 1.2 : 0.7, phase: s.seed, flip: s.seed % 2 === 1, tint, alpha: s.built ? 1 : 0.55 };
      if (s.def.flat) { o.mode = 1; o.ax = 0.5; o.ay = 0.5; o.rot = (s.seed % 628) / 100; B.push(fr.f, cx, WATER_Y + 0.02, cz, o); }
      else if (s.def.underwater) { o.tint = [0.75, 0.9, 1]; B.push(fr.frames[Math.floor(this.time * 2 + s.seed) % fr.frames.length], cx, g.height[s.z * g.w + s.x], cz, o); }
      else {
        if (s.type === 'goldenberry') o.emissive = 0.25 + this.game.sky.state.night * 0.4;
        if (cropGlow) o.emissive = Math.max(o.emissive || 0, cropGlow * (0.7 + 0.3 * Math.sin(this.time * 4 + s.seed)));
        B.push(fr.f, cx, by, cz, o);
      }
    }
    B.commit();
  }

  addFarm(s, obj) {
    let m = null;
    try { m = FM.farmModel(s.type, { seed: s.seed, decals: !s.preview }); } catch (e) { console.warn('farm', s.type, e); return false; }
    if (!m?.root) return false;
    obj.add(m.root);
    s.noRotate = true; // signs and decals face the front
    if (!s.preview) { s.farmRig = m; this.syncFarm(s); }
    return true;
  }

  // storage contents / grinder sack -> the model
  syncFarm(s) {
    const m = s.farmRig;
    if (!m) return;
    try {
      const S = STORAGE[s.type];
      if (S) {
        let n = 0;
        const ids = [];
        for (const [id, v] of Object.entries(s.store || {})) { n += v; if (v >= 1) ids.push(id); }
        m.setFill?.(Math.min(1, n / S.cap), ids);
      } else if (s.def.grinder) m.setFill?.(Math.min(1, (s.made || 0) / s.def.grinder.max));
      else if (s.def.hutch) m.setFill?.(Math.min(1, (this.game.landAnimals?.bunniesOf?.(s)?.length || 0) / 4));
    } catch { /* ignore */ }
  }

  addDecor(s, obj, add) {
    const depth = DM.WATER_DECOR?.has(s.type) ? this.depthVox(s) : 10;
    const seed = s.preview ? 1 : (s.seed % 4) + 1;
    const key = `dec:${s.type}:${seed}:${depth}`;
    let dm;
    try { dm = DM.decorModel(s.type, { seed, depth }); } catch (e) { console.warn('decor', s.type, e); return false; }
    if (!dm || !dm.body) return false;
    add(cachedGeo(key, () => dm.body, { scale: 0.1 }));
    if (dm.glow) add(cachedGeo(key + 'g', () => dm.glow, { scale: 0.1, ao: false }), this.glowMat, { shadow: false, tint: false });
    const parts = [];
    (dm.parts || []).forEach((pt, i) => {
      const holder = new THREE.Group();
      holder.position.set((pt.pivot[0] - 0.5) * 0.1, pt.pivot[1] * 0.1, (pt.pivot[2] - 0.5) * 0.1);
      const mk = (vm, mat, glow) => {
        const geo = cachedGeo(`${key}p${i}${glow ? 'g' : ''}`, () => vm, { pivot: pt.pivot, scale: 0.1, ao: !glow });
        const m = new THREE.Mesh(geo, mat);
        m.castShadow = !glow;
        m.receiveShadow = !glow;
        m.userData.tintable = !glow;
        holder.add(m);
      };
      if (pt.model) mk(pt.model, voxelMaterial(), false);
      if (pt.glow) mk(pt.glow, this.glowMat, true);
      obj.add(holder);
      parts.push({ holder, anim: pt.anim, axis: pt.axis || (pt.anim === 'rotateY' ? 'y' : 'z'), speed: pt.speed ?? 1, phase: (pt.phase || 0) + (s.seed % 7) * 0.9, y0: holder.position.y });
    });
    if (parts.length) obj.userData.parts = parts;
    return true;
  }

  // animate decor parts: pinwheels spin, flags wave, lanterns bob, flames flicker
  animateParts(obj, t) {
    for (const p of obj.userData.parts) {
      const h = p.holder, tt = t * p.speed + p.phase;
      switch (p.anim) {
        case 'spin': case 'rotateY': h.rotation[p.axis] = tt; break;
        case 'sway': h.rotation[p.axis] = Math.sin(tt) * 0.15 * (p.amp ?? 1); break;
        case 'blink': h.visible = blinkOn(tt); break;
        case 'wave': h.rotation.y = Math.sin(tt) * 0.22; h.rotation.z = Math.sin(tt * 1.7) * 0.05; break;
        case 'bob': h.position.y = p.y0 + Math.sin(tt) * 0.03 * (p.amp ?? 1); h.rotation.z = Math.sin(tt * 0.8) * 0.06; break;
        case 'flicker': { const n = Math.sin(tt * 7.3) * 0.5 + Math.sin(tt * 13.1) * 0.3 + Math.sin(tt * 3.1) * 0.2; h.scale.set(1 - n * 0.05, 1 + n * 0.15, 1 - n * 0.05); break; }
        default: break;
      }
    }
  }

  makeObject(s) {
    const obj = new THREE.Group();
    const d = s.def;
    const add = (geo, mat = voxelMaterial(), { shadow = true, tint = true } = {}) => {
      const m = new THREE.Mesh(geo, mat);
      m.castShadow = shadow;
      m.receiveShadow = true;
      m.userData.tintable = tint;
      obj.add(m);
      return m;
    };
    const variant = s.seed % 3;
    let mask = 0;
    if (d.tank) {
      let t = null;
      try { t = TM?.makeGlassTank ? TM.makeGlassTank() : null; } catch (e) { console.warn('tank', e); }
      if (!t) t = fallbackTank();
      obj.add(t.root);
      if (!s.preview) s.tankRig = t;
    } else if (d.nest) {
      let n = null;
      try { n = NM?.makeNest ? NM.makeNest(d.nest.kind) : null; } catch (e) { console.warn('nest', e); }
      if (!n) n = fallbackNest(d.nest.kind);
      obj.add(n.root);
      if (!s.preview) { s.nestRig = n; n.setEggs?.((s.eggs || []).length); }
    } else if (d.cx && this.game.construct?.furnitureObject) { // [v34 build] free-build furniture (src/game/construct/kit/)
      const m = this.game.construct.furnitureObject(s);
      if (m) { obj.add(m); if (!s.preview) { s.extraModel = m; if (m.userData.seats) s.seats = m.userData.seats; } }
      s.noRotate = true;
    } else if (EXTRA_MODELS[d.model || s.type]) {
      // models from src/entities/extra/*.js (facilities, woodwork, ...)
      let m = null;
      try { m = EXTRA_MODELS[d.model || s.type]({ variant, seed: s.seed, preview: !!s.preview }); } catch (e) { console.warn('extra model', s.type, e); }
      if (m) {
        m.traverse?.((o) => { if (o.isMesh && !o.userData.glow && !o.userData.glass) { o.castShadow = true; o.receiveShadow = true; } });
        obj.add(m);
        s.noRotate = true; // signs, labels and clock faces look at the camera
        if (!s.preview) { s.extraModel = m; if (m.userData?.seats) s.seats = m.userData.seats; }
      }
    } else if ((d.sprite || d.crop) && this.spriteFrame(s)) {
      // drawn as a 2D sprite by renderSprites(); the group stays empty
    } else if (FARM_SET.has(s.type) && this.addFarm(s, obj)) {
      // bowls, pantry, beaver snack bar, bug grinder, bunny hutch
    } else if (STORAGE[s.type] || d.grinder || d.hutch) {
      obj.add(fallbackFarm(s.type));
    } else if (RM?.RESTAURANT_TYPES?.includes(d.model || s.type) && this.addRestaurant(s, obj, add)) {
      // beaver-built restaurant furniture
    } else if (DECOR_SET.has(s.type) && this.addDecor(s, obj, add)) {
      // detailed decor model (with animated parts)
    } else switch (s.type) {
      case 'seaweed': add(cachedGeo(`sw${variant}`, () => SM.seaweedModel(variant + 1, 1.25))); break;
      case 'cattail': add(cachedGeo(`ct${variant}`, () => SM.cattailModel(variant + 1))); break;
      case 'lilypad': add(cachedGeo(`lp${variant}`, () => SM.lilypadModel(variant + 1, variant !== 2)), undefined, { shadow: false }); break;
      case 'willow': add(cachedGeo('willow', () => SM.willowModel(3))); break;
      case 'beehive': {
        add(cachedGeo('skep', () => SM.skepModel()));
        const drip = add(cachedGeo('skepdrip', () => { const v = SM.skepModel(); v.vox.clear(); SM.honeyDrips(v, 4); return v; }), undefined, { shadow: false });
        drip.name = 'drip';
        break;
      }
      case 'flowers': add(cachedGeo(`fb${variant}`, () => SM.flowerBedModel(variant + 3))); break;
      case 'berries': {
        add(cachedGeo(`bb${variant}`, () => SM.berryBushModel(variant + 1, 1))).name = 'full';
        add(cachedGeo(`bb${variant}e`, () => SM.berryBushModel(variant + 1, 0))).name = 'empty';
        break;
      }
      case 'maple': add(cachedGeo('smaple', () => SM.sugarMapleModel())); break;
      case 'bughotel': add(cachedGeo('bughotel', () => SM.bugHotelModel())); break;
      case 'lodge': add(cachedGeo(`lodge${this.depthVox(s)}`, () => SM.lodgeModel(this.depthVox(s)))); break;
      case 'dam': mask = this.connectMask(s); add(cachedGeo(`dam${mask}_${this.depthVox(s)}`, () => SM.damModel(mask, this.depthVox(s), 3))); break;
      case 'fence': mask = this.connectMask(s); add(cachedGeo(`fence${mask}`, () => SM.fenceModel(mask, 2))); break;
      case 'gate': {
        mask = this.connectMask(s);
        const dv = this.depthVox(s);
        const key = `gate${mask}_${dv}`;
        const gm = SM.gateModel(mask, dv);
        add(cachedGeo(key, () => gm.body));
        const board = add(cachedGeo(key + 'b', () => gm.board));
        board.name = 'board';
        break;
      }
      case 'platform': {
        mask = this.connectMask(s);
        const stilt = s.preview ? 6 : Math.max(2, Math.round((PLATFORM_DECK_Y - this.grid.height[s.z * this.grid.w + s.x]) / 0.1));
        add(cachedGeo(`plat${mask}_${stilt}`, () => SM.platformModel(mask, stilt)));
        break;
      }
      case 'feeder': {
        const fm = SM.feederModel();
        add(cachedGeo('feeder', () => fm.body));
        const arm = add(cachedGeo('feederArm', () => fm.arm));
        arm.name = 'arm';
        arm.position.set(0, 1.62, 0);
        break;
      }
      case 'aerator': add(cachedGeo('aerator', () => SM.aeratorModel())); break;
      case 'chair': add(cachedGeo('chair', () => SM.chairModel())); break;
      case 'picnic': add(cachedGeo('picnic', () => SM.picnicModel())); break;
      case 'flag': {
        const fl = add(cachedGeo('flag', () => SM.flagpoleModel()));
        fl.name = 'flag';
        break;
      }
      case 'lantern': {
        const lm = SM.lanternModel();
        add(cachedGeo('lantern', () => lm.body));
        add(cachedGeo('lanternG', () => lm.glow, { ao: false }), this.glowMat, { shadow: false, tint: false });
        break;
      }
    }
    if (s.type === 'lodge') obj.userData.paintDy = (this.depthVox(s) - 7) * 0.1; // [v34 resort] the painted lodge is built for water depth 7
    else if (['stones', 'floatlantern', 'decoy', 'fountain'].includes(s.type)) obj.userData.paintDy = (this.depthVox(s) - 9) * 0.1; // [v34 deco] painted pond decor is built for depth 9
    paintStructure(s, obj); // [v34 paint] src/assets/models/<type>.glb.gz swaps in over the voxel model (tools/blender/STYLE.md)
    // 2D pixel details on the 3D builds: menus, posters, labels, signs
    if (s.built && !s.preview) {
      try {
        const dec = decalsFor(s.type, { seed: s.seed, depth: s.type === 'lodge' ? this.depthVox(s) : undefined });
        if (dec) obj.add(dec);
      } catch (e) { console.warn('decals', s.type, e); }
    }
    if (!s.built) {
      obj.traverse((o) => { if (o.isMesh) { o.material = ghostMat; o.castShadow = false; o.userData.tintable = false; } });
    }
    if (s.preview) return obj;
    const [fw, fd] = d.size || [1, 1];
    obj.position.set(s.x + fw / 2, this.baseY(s), s.z + fd / 2);
    if (s.type === 'lodge') {
      // face the entrance toward land
      const g = this.grid;
      for (let k = 0; k < 4; k++) {
        const [dx, dz] = N4[k];
        if (g.inb(s.x + dx, s.z + dz) && !g.isWater(s.x + dx, s.z + dz)) { obj.rotation.y = Math.atan2(dx, dz); break; }
      }
    } else if (!d.connect && !s.noRotate && !d.size && s.type !== 'platform' && s.type !== 'beehive' && s.type !== 'maple') {
      obj.rotation.y = ((s.seed % 4) * Math.PI) / 2;
    }
    if (s.rot != null) obj.rotation.y = (s.rot * Math.PI) / 2; // turned by the player
    return obj;
  }

  updateVisual(s) {
    const o = s.obj;
    if (!o) return;
    if (s.farmRig) this.syncFarm(s);
    if (s.type === 'seaweed') {
      const k = 0.35 + 0.65 * (s.stock / s.def.food.max);
      o.scale.set(1, k, 1);
    } else if (s.type === 'beehive') {
      const drip = o.getObjectByName('drip');
      if (drip) drip.visible = s.stock >= 1;
    } else if (s.type === 'berries') {
      const full = o.getObjectByName('full'), empty = o.getObjectByName('empty');
      if (full) full.visible = s.stock >= 1;
      if (empty) empty.visible = s.stock < 1;
    }
    if (!s.built) {
      const k = 0.15 + 0.85 * s.progress;
      o.scale.y = k;
    }
  }

  // ------------------------------------------------------------ queries
  nearestFood(kind, x, z, r, region = -2) {
    let best = null, bd = r * r;
    for (const s of this.list) {
      if (!s.built || !s.def.food || s.def.food.kind !== kind) continue;
      if (s.stock < (kind === 'seaweed' ? 0.3 : 1)) continue;
      if (region !== -2 && kind === 'seaweed' && this.grid.region[s.z * this.grid.w + s.x] !== region) continue;
      const dx = s.x + 0.5 - x, dz = s.z + 0.5 - z;
      const d = dx * dx + dz * dz;
      if (d < bd) { bd = d; best = s; }
    }
    return best;
  }

  consume(s, amt) {
    if (s.removed || s.stock < amt * 0.5) return false;
    s.stock = Math.max(0, s.stock - amt);
    this.updateVisual(s);
    return true;
  }

  totalStock(kind) {
    let t = 0;
    for (const s of this.list) if (s.built && s.def.food && s.def.food.kind === kind) t += Math.floor(s.stock);
    return t;
  }

  countBuilt(type) {
    let n = 0;
    for (const s of this.list) if (s.type === type && s.built) n++;
    return n;
  }

  // decor charm: +% on every bill (capped)
  charm() { return this.game.charmPct(); }

  sprinklerBoost(t) {
    let b = 1;
    for (const s of this.list) {
      if (s.type !== 'sprinkler' || !s.built) continue;
      if (Math.abs(s.x - t.x) <= 3 && Math.abs(s.z - t.z) <= 3) b += s.def.sprinkler.boost;
    }
    return Math.min(2.2, b);
  }

  nearestShelter(x, z, r = 6) {
    let best = null, bd = r * r;
    for (const s of this.list) {
      if (!s.built || !(s.def.shelter || s.def.shelterFry)) continue;
      const d = (s.x + 0.5 - x) ** 2 + (s.z + 0.5 - z) ** 2;
      if (d < bd) { bd = d; best = s; }
    }
    return best;
  }

  aeratorBoost(x, z) {
    let b = 0;
    for (const s of this.list) {
      if (s.type !== 'aerator' || !s.built) continue;
      const dx = s.x + 0.5 - x, dz = s.z + 0.5 - z;
      if (dx * dx + dz * dz < 16) b += s.def.aerator.boost;
    }
    return Math.min(1.5, b);
  }

  // fish under platforms / lily pads are hidden from bears
  isSheltered(x, z, f = null) {
    const s = this.grid.structAt(Math.floor(x), Math.floor(z));
    if (!s || !s.built) return false;
    return !!(s.def.shelter || (s.def.shelterFry && f && !f.adult));
  }

  smashTargets() {
    return this.list.filter((s) => s.def.smashable && !s.platform && s.built);
  }

  structureAtTile(x, z) {
    const s = this.grid.structAt(x, z);
    if (!s) return null;
    if (s.top) return this.byId.get(s.top) || s;
    return s;
  }

  // ------------------------------------------------------------ update
  update(dt) {
    this.time += dt;
    const game = this.game;
    if (this.clutterDirty) { this.clutterT = (this.clutterT || 0) - dt; if (this.clutterT <= 0) { this.clutterT = 0.4; this.clutterDirty = false; game.world.buildClutter(); } }
    const mods = game.mods;
    for (const s of this.list) {
      if (s.obj?.userData.parts) this.animateParts(s.obj, this.time);
      s.extraModel?.userData?.update?.(dt, this.time);
      if (!s.built) { this.updateVisual(s); continue; }
      if (s.popT > 0 && s.obj) {
        s.popT = Math.max(0, s.popT - dt);
        const k = 1 - s.popT / 0.45;
        const y = 1 + Math.sin(k * Math.PI * 2.5) * 0.35 * (1 - k);
        s.obj.scale.set(1 / Math.sqrt(y), y, 1 / Math.sqrt(y));
        if (s.popT === 0) s.obj.scale.set(1, 1, 1);
      }
      const d = s.def;
      if (s.sprout != null && s.sprout < 1) { s.sprout = Math.min(1, s.sprout + dt / 9); if (Math.random() < dt * 2) this.game.particles.sparkle(s.x + 0.5, this.baseY(s) + 0.2, s.z + 0.5, 1, 0xc8ff9a); }
      if (s.farmRig) { try { s.farmRig.update?.(dt, this.time); } catch { /* ignore */ } }
      if (d.grinder) this.updateGrinder(s, dt);
      if (d.food) {
        let mult = mods.produceMult;
        if (d.food.kind === 'honey') {
          let beds = 0;
          for (const o of this.list) if (o.type === 'flowers' && o.built && Math.abs(o.x - s.x) <= 3 && Math.abs(o.z - s.z) <= 3) beds++;
          mult *= 1 + 0.4 * Math.min(beds, 5);
          if (Math.random() < dt * 0.9) game.particles.lit.spawn(s.x + 0.5 + (Math.random() - 0.5), 0.8 + Math.random() * 0.4, s.z + 0.5 + (Math.random() - 0.5), 0, 0, 0, 1.6, 0.05, Math.random() < 0.5 ? 0xffd23a : 0x2a2010, 0, 0.5, 32);
        }
        const before = s.stock;
        mult *= this.sprinklerBoost(s);
        s.stock = Math.min(d.food.max, s.stock + d.food.regen * mult * dt * (game.state.phase === 'night' ? 0.5 : 1));
        if (Math.floor(before) !== Math.floor(s.stock) || s.type === 'seaweed') this.updateVisual(s);
        if (d.food.kind === 'syrup' && s.stock >= 1 && Math.random() < dt * 0.5)
          game.particles.lit.spawn(s.x + 0.5, 1.0, s.z + 0.5 + 0.2, 0, -0.3, 0, 0.8, 0.04, 0xb8621a, 1, 0, 0);
      }
      if (d.bugs && !game.bugs) {
        s.timer -= dt;
        if (s.timer <= 0) {
          s.timer = d.bugs.every / mods.bugMult;
          if (s.bugCount < d.bugs.max + mods.bugBonus) { game.food.spawnBug(s); s.bugCount++; }
        }
      }
      if (d.feeder) {
        s.timer -= dt;
        const arm = s.obj && s.obj.getObjectByName('arm');
        if (arm) arm.rotation.y += dt * (s.timer < 0.6 ? 14 : 1.5);
        if (s.timer <= 0 && game.state.phase !== 'night') {
          s.timer = d.feeder.every;
          const target = this.feederTarget(s);
          if (target) {
            game.food.throwHandful(s.x + 0.5, this.baseY(s) + 1.5, s.z + 0.5, target.x, target.z, d.feeder.n, 0.6);
            game.audio.play('click', { volume: 0.3, pitch: 0.7 });
          }
        }
      }
      if (d.aerator && Math.random() < dt * 5) {
        const a = Math.random() * Math.PI * 2, r = Math.random() * 1.2;
        game.particles.bubbles(s.x + 0.5 + Math.cos(a) * r, -0.8, s.z + 0.5 + Math.sin(a) * r, 1);
        if (Math.random() < 0.3) game.particles.ripple(s.x + 0.5 + Math.cos(a) * r, s.z + 0.5 + Math.sin(a) * r, 0.3, 0.7, 0.3);
      }
      if (d.gate) {
        const board = s.obj && s.obj.getObjectByName('board');
        if (board) board.position.y += ((s.open ? 1.05 : 0) - board.position.y) * Math.min(1, dt * 5);
      }
      if (s.type === 'seaweed' && s.obj) {
        s.obj.rotation.z = Math.sin(this.time * 1.2 + s.seed) * 0.06;
        s.obj.rotation.x = Math.cos(this.time * 0.9 + s.seed) * 0.05;
      }
      if (s.type === 'lilypad' && s.obj) s.obj.position.y = this.baseY(s) + Math.sin(this.time * 1.5 + s.seed) * 0.01;
      if (s.type === 'flag' && s.obj && !s.obj.userData.parts) s.obj.rotation.y = Math.sin(this.time * 0.7 + s.seed) * 0.35;
    }
  }

  // Bug Grinder: sucks in bugs that fly by and grinds them into Bug Bites
  updateGrinder(s, dt) {
    const game = this.game;
    const G = s.def.grinder;
    s.made ||= 0;
    s.grindT = Math.max(0, (s.grindT || 0) - dt);
    const full = s.made >= G.max;
    s.farmRig?.setState?.(full ? 'full' : s.grindT > 0 ? 'grinding' : 'idle');
    if (s.sucking) {
      const b = s.sucking;
      const tx = s.x + 0.5, tz = s.z + 0.5, ty = this.baseY(s) + 1.1;
      b.x += (tx - b.x) * Math.min(1, dt * 5); b.z += (tz - b.z) * Math.min(1, dt * 5); b.y += (ty - b.y) * Math.min(1, dt * 5);
      b.hx = b.x; b.hz = b.z;
      if (Math.hypot(tx - b.x, tz - b.z) < 0.12 || b.dead) {
        if (!b.dead) game.bugs.eat(b, 'grinder');
        s.sucking = null;
        s.bugsIn = (s.bugsIn || 0) + 1;
        s.grindT = 1.4;
        game.audio.play('zap', { volume: 0.25, pitch: 0.9 + Math.random() * 0.3 });
        s.farmRig?.zap?.();
        if (s.bugsIn >= G.per) {
          s.bugsIn = 0;
          s.made = Math.min(G.max, s.made + 1);
          game.audio.play('grinder', { volume: 0.3 });
          game.particles.puff(tx, ty - 0.6, tz, 4, 0.18);
          this.updateVisual(s);
          game.emit('grinderMade', s);
        }
      }
      return;
    }
    if (full || !game.bugs) return;
    s.timer -= dt;
    if (s.timer > 0) return;
    s.timer = 1.2;
    const R2 = G.radius * G.radius;
    let best = null, bd = R2;
    for (const b of game.bugs.list) {
      if (b.dead || b.targeted) continue;
      const d = (b.x - s.x - 0.5) ** 2 + (b.z - s.z - 0.5) ** 2;
      if (d < bd) { bd = d; best = b; }
    }
    if (best) { best.targeted = 'grinder'; s.sucking = best; }
  }

  // tap a grinder: collect its Bug Bites
  collectGrinder(s) {
    const game = this.game;
    const n = Math.floor(s.made || 0);
    if (n <= 0) { game.notify('Still grinding... (it needs bugs nearby)', 'info'); return 0; }
    s.made = 0;
    game.foodStore.add('bugbites', n);
    this.updateVisual(s);
    game.audio.play('crate_drop', { volume: 0.4 });
    game.ui?.onHarvest?.(s, [{ id: 'bugbites', count: n, rarity: 0 }]);
    return n;
  }

  feederTarget(s) {
    const g = this.grid;
    const R = s.def.feeder.radius;
    for (let tries = 0; tries < 12; tries++) {
      const a = Math.random() * Math.PI * 2, r = 1 + Math.random() * R;
      const x = s.x + 0.5 + Math.cos(a) * r, z = s.z + 0.5 + Math.sin(a) * r;
      if (g.fishPassable(Math.floor(x), Math.floor(z))) return { x, z };
    }
    return null;
  }

  // ------------------------------------------------------------ save
  // the player can turn 3D builds a quarter turn (non-square footprints: half turns)
  canRotate(s) {
    const d = s?.def;
    if (!s || !s.obj || s.removed || !d || d.connect || s.type === 'platform') return false;
    return true;
  }
  rotate(s) {
    if (!this.canRotate(s)) return false;
    const [fw, fd] = s.def.size || [1, 1];
    const step = fw === fd ? 1 : 2;
    const cur = s.rot != null ? s.rot : Math.round(((s.obj.rotation.y / (Math.PI / 2)) % 4) + 4) % 4;
    s.rot = (cur + step) % 4;
    s.obj.rotation.y = (s.rot * Math.PI) / 2;
    s.obj.scale.setScalar(1.08); setTimeout(() => s.obj?.scale.setScalar(1), 120);
    this.game.particles?.puff?.(s.x + fw / 2, this.baseY(s) + 0.2, s.z + fd / 2, 6, 0.4);
    this.game.audio?.play('pop', { volume: 0.35, pitch: 1.2 });
    this.game.save?.();
    return true;
  }

  serialize() {
    // platforms first so tops can attach on load
    const sorted = [...this.list].sort((a, b) => (a.platform ? 1 : 0) - (b.platform ? 1 : 0));
    return sorted.map((s) => {
      const row = [s.type, s.x, s.z, s.built ? 1 : 0, +s.progress.toFixed(2), +s.stock.toFixed(2), s.hp, s.open ? 1 : 0, s.seed];
      const ex = {};
      if (s.crop) ex.c = this.game.harvest?.serialize(s);
      if (s.store && Object.keys(s.store).length) ex.st = s.store;
      if (s.made) ex.m = s.made;
      if (s.rot != null) ex.r = s.rot;
      if (s.skin && s.skin !== 'classic') ex.sk = s.skin; // [v34 skins] (old saves: classic)
      if (Object.keys(ex).length) row.push(ex);
      return row;
    });
  }

  load(arr) {
    for (const s of [...this.list]) this.remove(s, { silent: true });
    for (const [type, x, z, built, progress, stock, hp, open, seed, ex] of arr || []) {
      if (!STRUCTURES[type]) continue;
      const s = this.place(type, x, z, { instant: !!built, free: true });
      if (!s) continue;
      s.progress = progress; s.stock = stock; s.hp = hp; s.open = !!open; s.seed = seed ?? s.seed;
      if (s.def.crop) this.game.harvest?.restore(s, ex?.c);
      if (ex?.st) s.store = { ...ex.st };
      if (ex?.m) s.made = ex.m;
      if (ex?.r != null) s.rot = ex.r;
      s.skin = ex?.sk || 'classic'; // [v34 skins]
      this.buildMesh(s);
    }
  }

  /** [v34 skins] reskin a placed structure live (src/world/skins.js): rebuild its model, squash pop, a sound */
  setSkin(s, id) {
    if (!s || s.removed || !skinsFor(s.type).includes(id) || s.skin === id) return false;
    s.skin = id;
    this.buildMesh(s);
    s.popT = 0.45;
    this.game.audio?.play?.('sticker', { volume: 0.5, pitch: 0.9 + Math.random() * 0.2 });
    this.game.audio?.play?.('pop_in', { volume: 0.35 });
    const [fw, fd] = s.def.size || [1, 1];
    this.game.particles?.sparkle?.(s.x + fw / 2, this.baseY(s) + 0.8, s.z + fd / 2, 8, 0xfff0c0);
    this.game.save?.();
    return true;
  }
}
