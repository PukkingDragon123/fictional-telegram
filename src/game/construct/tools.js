// [v34 build] The free-build tools: pointer gestures, previews, costs, undo.
//
// While game.tool.kind === 'construct' this takes the canvas's left-button / one-finger presses
// (window capture listeners, before Input.js sees them); right / middle drags still pan through
// Input.js, a two-finger pinch zooms + pans here. Keys (capture): R turns / cycles, Ctrl+Z undoes,
// Esc drops a drag in progress.
//
// Tools: room (drag a box: floor + walls + a door), wall (drag vertex to vertex; plain / door /
// window), floor (drag a box), roof (tap a room: style + colour; drag on open ground: a porch roof
// on posts), paint (walls / floors / roofs), furniture, facility (indoor builds you've unlocked or
// crafted), move (lift a build, BuildMove.js drops it) and erase.
import * as THREE from 'three';
import { STRUCTURES } from '../../data/structures.js';
import {
  WALL_MATS, FLOOR_MATS, ROOF_COLS, WALL_KINDS, ROOF_COST, PAINT_COST, REFUND, UNDO_MAX,
  INDOOR_FACILITIES, turnedOf, baseOf, DEFAULT_WALL, DEFAULT_FLOOR, DEFAULT_ROOF, DEFAULT_ROOF_COL,
} from '../../data/construct.js';
import { hKey, vKey, tKey, parseEdge, parseTile, edgeTiles, edgeVerts, runEdges, rectPerimeter, rectTiles, normRect } from './model.js';
import { GHOST_MATS } from './render.js';
import { kit } from './kit/index.js';

const TAP = 9;
const MAX_ROOM = 12;
export const TOOL_IDS = ['room', 'wall', 'floor', 'roof', 'paint', 'furniture', 'facility', 'erase']; // [v36] 'move' removed (BuildMove.MOVE_UI)

export const wallCost = (kind, mat) => (WALL_MATS[mat]?.cost || 3) + (WALL_KINDS[kind]?.extra || 0);
export const floorCost = (mat) => FLOOR_MATS[mat]?.cost || 1;

export class ConstructTools {
  constructor(cx) {
    this.cx = cx;
    this.game = cx.game;
    this.tool = 'room';
    this.wallKind = 'wall';
    this.wallMat = DEFAULT_WALL;
    this.floorMat = DEFAULT_FLOOR;
    this.roofStyle = DEFAULT_ROOF;
    this.roofCol = DEFAULT_ROOF_COL;
    this.layer = 'walls';
    this.item = 'cx_table';
    this.facility = null;
    this.rot = 0;
    this.drag = null;
    this.hoverPt = null;
    this.pointers = new Map();
    this.pinch = null;
    this.undoStack = [];
    this.preview = null;
    this.ghostCache = new Map();
    this.ray = new THREE.Ray();
    this.box = new THREE.Box3();
    this.hit = new THREE.Vector3();
    this.bind();
  }

  // ------------------------------------------------------------ state
  active() {
    const g = this.game;
    return g.tool?.kind === 'construct' && !g.buildMove?.moving && !g.inputLocked && !g.homes?.active && !g.homePC?.roomActive && !g.lab?.active && !g.feast?.active && g.started;
  }
  setTool(id) {
    if (!TOOL_IDS.includes(id)) return;
    this.tool = id;
    this.drag = null;
    if (id === 'facility' && !this.facility) this.facility = this.facilities()[0]?.type || null;
    this.cx.changed('tool');
  }

  // indoor facilities you can place: unlocked ones, and crafted woodwork in the inventory
  facilities() {
    const g = this.game;
    const inv = g.state.inventory || {};
    const out = [];
    for (const type of Object.keys(INDOOR_FACILITIES)) {
      const d = STRUCTURES[type];
      if (!d || d.retired) continue; // beaver-built ones list too: placing them says "Need beavers first!" until there's a lodge
      if (d.place && !['land', 'landOrPlatform', 'any', 'nearWillow'].includes(d.place)) continue;
      const n = inv[type] || 0;
      if (d.craft) { if (n > 0) out.push({ type, n, free: true }); continue; }
      if (g.isStructureUnlocked(type)) out.push({ type, n, free: false });
    }
    return out;
  }

  // ------------------------------------------------------------ picking
  canvas() { return this.game.input?.canvas || this.game.renderer?.domElement; }
  local(e) {
    const r = this.canvas().getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }
  pick(p) {
    const t = this.game.input.pickTile(p.x, p.y);
    const fx = t.wx - Math.floor(t.wx), fz = t.wz - Math.floor(t.wz);
    const x = Math.floor(t.wx), z = Math.floor(t.wz);
    // nearest tile edge
    const ds = [[fx, vKey(x, z)], [1 - fx, vKey(x + 1, z)], [fz, hKey(x, z)], [1 - fz, hKey(x, z + 1)]].sort((a, b) => a[0] - b[0]);
    return { x, z, wx: t.wx, wz: t.wz, vx: Math.round(t.wx), vz: Math.round(t.wz), edge: ds[0][1], edgeD: ds[0][0], sx: p.x, sy: p.y };
  }
  // the wall piece under the cursor (ray against the pieces' boxes)
  pickWall(p) {
    const game = this.game;
    const ray = game.rig.screenRay(p.x, p.y, game.renderer);
    this.ray.origin.copy(ray.origin); this.ray.direction.copy(ray.direction);
    let best = null, bd = Infinity;
    for (const [k, pc] of this.cx.view.pieces) {
      const e = pc.e;
      const y0 = pc.base ?? 0, y1 = y0 + kit.wallH * Math.max(0.3, pc.obj.scale.y);
      if (e.d === 'h') this.box.min.set(e.x, y0, e.z - 0.12), this.box.max.set(e.x + 1, y1, e.z + 0.12);
      else this.box.min.set(e.x - 0.12, y0, e.z), this.box.max.set(e.x + 0.12, y1, e.z + 1);
      if (this.ray.intersectBox(this.box, this.hit)) {
        const d = this.hit.distanceToSquared(this.ray.origin);
        if (d < bd) { bd = d; best = k; }
      }
    }
    return best;
  }

  // ------------------------------------------------------------ rules
  tileInfo(x, z) {
    const g = this.game.grid;
    if (!g.inb(x, z)) return null;
    const i = z * g.w + x;
    return { i, meadow: !!g.meadow[i], water: g.isWater(x, z), deco: g.deco[i] >= 0, occ: g.occ[i], h: g.height[i] };
  }
  nearEntry(x, z, r = 1) {
    const e = this.game.bears?.entryTile;
    return e && Math.max(Math.abs(x - e[0]), Math.abs(z - e[1])) <= r;
  }
  floorOk(x, z) {
    const t = this.tileInfo(x, z);
    if (!t) return { ok: false, reason: 'Out of bounds' };
    if (!t.meadow) return { ok: false, reason: 'Not your land yet!' };
    if (t.water) return { ok: false, reason: 'Not on water!' };
    if (t.deco) return { ok: false, reason: 'Clear it first!' };
    if (t.occ === -2) return { ok: false, reason: 'That\'s the hut!' };
    if (this.nearEntry(x, z)) return { ok: false, reason: 'Keep the trail clear for customers!' };
    return { ok: true };
  }
  edgeOk(k) {
    const e = parseEdge(k);
    const [a, b] = edgeTiles(e);
    const ta = this.tileInfo(a[0], a[1]), tb = this.tileInfo(b[0], b[1]);
    if (!ta || !tb) return { ok: false, reason: 'Out of bounds' };
    if (!ta.meadow && !tb.meadow) return { ok: false, reason: 'Not your land yet!' };
    if (ta.water || tb.water) return { ok: false, reason: 'Not on water!' };
    if ((ta.deco && ta.meadow) || (tb.deco && tb.meadow)) return { ok: false, reason: 'Clear it first!' };
    if (ta.occ === -2 || tb.occ === -2) return { ok: false, reason: 'That\'s the hut!' };
    if (ta.occ >= 0 && ta.occ === tb.occ) return { ok: false, reason: 'A build is in the way' };
    if (this.nearEntry(a[0], a[1]) || this.nearEntry(b[0], b[1])) return { ok: false, reason: 'Keep the trail clear for customers!' };
    if (Math.abs(ta.h - tb.h) > 0.3) return { ok: false, reason: 'Too steep for a wall' };
    return { ok: true };
  }
  // a build's footprint must not straddle a wall
  footprintOk(type, x, z) {
    const d = STRUCTURES[type];
    const [w, dd] = d?.size || [1, 1];
    const walls = this.cx.walls;
    for (let zz = z; zz < z + dd; zz++) for (let xx = x; xx < x + w; xx++) {
      if (xx + 1 < x + w && walls.has(vKey(xx + 1, zz))) return false;
      if (zz + 1 < z + dd && walls.has(hKey(xx, zz + 1))) return false;
    }
    return true;
  }
  placeOk(type, x, z) {
    if (!STRUCTURES[type]) return { ok: false, reason: 'Pick something first' };
    if (STRUCTURES[type].builder === 'beaver' && !this.game.structures.list.some((s) => s.type === 'lodge' && s.built)) return { ok: false, reason: 'Need beavers first: build a lodge' };
    const c = this.game.structures.canPlace(type, x, z);
    if (!c.ok) return c;
    if (!this.footprintOk(type, x, z)) return { ok: false, reason: 'A wall is in the way' };
    return c;
  }

  // ------------------------------------------------------------ plans (preview + commit share them)
  planWalls(keys, kind, mat) {
    const cx = this.cx;
    const out = [];
    let cost = 0, ok = true, reason = '';
    for (const k of keys) {
      const cur = cx.walls.get(k);
      if (cur && cur[0] === kind && cur[1] === mat) { out.push({ k, ok: true, skip: true }); continue; }
      const r = cur ? { ok: true } : this.edgeOk(k);
      const c = cur ? Math.ceil(wallCost(kind, mat) * 0.5) : wallCost(kind, mat);
      if (r.ok) cost += c; else { ok = false; reason = reason || r.reason; }
      out.push({ k, ok: r.ok, reason: r.reason, cost: c });
    }
    return { edges: out, cost, ok: ok && out.some((e) => !e.skip), reason };
  }
  planFloors(tiles, mat) {
    const cx = this.cx;
    const out = [];
    let cost = 0, ok = true, reason = '';
    for (const [x, z] of tiles) {
      const cur = cx.floors.get(tKey(x, z));
      if (cur && cur[0] === mat) { out.push({ x, z, ok: true, skip: true }); continue; }
      const r = cur ? { ok: true } : this.floorOk(x, z);
      const c = cur ? Math.max(PAINT_COST, floorCost(mat) - floorCost(cur[0])) : floorCost(mat);
      if (r.ok) cost += c; else { ok = false; reason = reason || r.reason; }
      out.push({ x, z, ok: r.ok, reason: r.reason, cost: c });
    }
    return { tiles: out, cost, ok: ok && out.some((t) => !t.skip), reason };
  }
  // the camera-facing side of a rect gets the door
  doorEdge(x0, z0, x1, z1) {
    const yaw = this.game.rig.yaw;
    const d = [Math.sin(yaw), Math.cos(yaw)];
    const mx = Math.floor((x0 + x1) / 2), mz = Math.floor((z0 + z1) / 2);
    const sides = [
      [d[1], hKey(mx, z1 + 1)], [-d[1], hKey(mx, z0)],
      [d[0], vKey(x1 + 1, mz)], [-d[0], vKey(x0, mz)],
    ].sort((a, b) => b[0] - a[0]);
    for (const [, k] of sides) if (this.edgeOk(k).ok || this.cx.walls.has(k)) return k;
    return sides[0][1];
  }
  planRoom(a, b, tap) {
    let [x0, z0, x1, z1] = normRect([a.x, a.z], [b.x, b.z]);
    if (tap) { x0 = a.x - 1; z0 = a.z - 1; x1 = a.x + 1; z1 = a.z + 1; }
    x1 = Math.min(x1, x0 + MAX_ROOM - 1); z1 = Math.min(z1, z0 + MAX_ROOM - 1);
    const tiles = rectTiles(x0, z0, x1, z1);
    const fl = this.planFloors(tiles, this.floorMat);
    // keep existing floors as they are (a room over a floored patch just walls it in)
    for (const t of fl.tiles) if (this.cx.floors.has(tKey(t.x, t.z))) { if (!t.skip) fl.cost -= t.cost; t.skip = true; t.ok = true; }
    let hMin = Infinity, hMax = -Infinity;
    for (const [x, z] of tiles) { const t = this.tileInfo(x, z); if (t) { hMin = Math.min(hMin, t.h); hMax = Math.max(hMax, t.h); } }
    const per = rectPerimeter(x0, z0, x1, z1);
    const hasDoor = per.some((k) => this.cx.walls.get(k)?.[0] === 'door');
    const door = hasDoor ? null : this.doorEdge(x0, z0, x1, z1);
    const edges = [];
    let cost = 0, ok = fl.tiles.every((t) => t.ok), reason = fl.reason;
    for (const k of per) {
      const cur = this.cx.walls.get(k);
      const kind = k === door ? 'door' : 'wall';
      if (cur && !(k === door && cur[0] !== 'door')) { edges.push({ k, kind: cur[0], ok: true, skip: true }); continue; }
      const r = cur ? { ok: true } : this.edgeOk(k);
      const c = wallCost(kind, this.wallMat);
      if (r.ok) cost += c; else { ok = false; reason = reason || r.reason; }
      edges.push({ k, kind, ok: r.ok, cost: c });
    }
    if (hMax - hMin > 0.3) { ok = false; reason = reason || 'Needs flat ground'; }
    if (x1 - x0 < 1 || z1 - z0 < 1) { ok = false; reason = reason || 'Rooms are at least 2 x 2'; }
    return { rect: [x0, z0, x1, z1], tiles: fl.tiles, edges, cost: cost + Math.max(0, fl.cost), ok, reason, door };
  }
  planErase(a, b, tap, p) {
    const cx = this.cx;
    const out = { walls: [], floors: [], items: [], roofs: [], card: null, refund: 0 };
    if (tap) {
      const wk = this.pickWall(p);
      if (wk) { out.walls.push(wk); out.refund = Math.floor(wallCost(...cx.walls.get(wk)) * REFUND); return out; }
      const s = this.game.grid.structAt(a.x, a.z);
      if (s) {
        if (s.def.cx) { out.items.push(s); out.refund = Math.floor((s.paid || 0) * REFUND); } else out.card = s;
        return out;
      }
      const f = cx.floors.get(tKey(a.x, a.z));
      if (f) { out.floors.push(tKey(a.x, a.z)); out.refund = Math.floor(floorCost(f[0]) * REFUND); return out; }
      const mi = cx.manualRoofs.findIndex((r) => a.x >= r[0] && a.x <= r[2] && a.z >= r[1] && a.z <= r[3]);
      if (mi >= 0) { out.roofs.push(mi); out.refund = Math.floor(this.manualRoofCost(cx.manualRoofs[mi]) * REFUND); }
      return out;
    }
    const [x0, z0, x1, z1] = normRect([a.x, a.z], [b.x, b.z]);
    for (const [k, w] of cx.walls) {
      const e = parseEdge(k);
      if (edgeVerts(e).every(([vx, vz]) => vx >= x0 && vx <= x1 + 1 && vz >= z0 && vz <= z1 + 1)) { out.walls.push(k); out.refund += Math.floor(wallCost(w[0], w[1]) * REFUND); }
    }
    for (const [x, z] of rectTiles(x0, z0, x1, z1)) {
      const k = tKey(x, z);
      const f = cx.floors.get(k);
      if (f) { out.floors.push(k); out.refund += Math.floor(floorCost(f[0]) * REFUND); }
    }
    for (const s of this.game.structures.list) if (s.def.cx && s.x >= x0 && s.x <= x1 && s.z >= z0 && s.z <= z1) { out.items.push(s); out.refund += Math.floor((s.paid || 0) * REFUND); }
    cx.manualRoofs.forEach((r, i) => { if (r[0] >= x0 && r[2] <= x1 && r[1] >= z0 && r[3] <= z1) { out.roofs.push(i); out.refund += Math.floor(this.manualRoofCost(r) * REFUND); } });
    return out;
  }
  manualRoofCost(r) { return (r[2] - r[0] + 1) * (r[3] - r[1] + 1) * 4; }
  planManualRoof(a, b) {
    const [x0, z0, x1, z1] = normRect([a.x, a.z], [b.x, b.z]);
    const r = [x0, z0, Math.min(x1, x0 + 7), Math.min(z1, z0 + 7), this.roofStyle === 'none' ? 'gable' : this.roofStyle, this.roofCol, this.wallMat];
    let ok = true, reason = '';
    for (const [x, z] of rectTiles(r[0], r[1], r[2], r[3])) {
      const t = this.tileInfo(x, z);
      if (!t || !t.meadow || t.water) { ok = false; reason = 'Not your land yet!'; break; }
      if (this.cx.floors.has(tKey(x, z)) && this.cx.roomAt(x + 0.5, z + 0.5)?.enclosed) { ok = false; reason = 'That room has its own roof'; break; }
    }
    if (this.cx.manualRoofs.some((m) => !(m[2] < r[0] || m[0] > r[2] || m[3] < r[1] || m[1] > r[3]))) { ok = false; reason = reason || 'Roofs overlap'; }
    return { roof: r, cost: this.manualRoofCost(r), ok, reason };
  }

  // ------------------------------------------------------------ money + undo
  charge(c) { return c <= 0 || this.game.spend(c, 'builds'); }
  refund(n, at) {
    if (n <= 0) return;
    const g = this.game;
    g.state.coins += n;
    g.emit('coins', { delta: n });
    if (at) g.particles.coins?.(at[0], at[1], at[2], Math.min(10, 3 + Math.floor(n / 4)));
  }
  begin() { this.tx = { f: new Map(), w: new Map(), r: null, placed: [], removed: [], spent: 0, popWalls: new Set() }; return this.tx; }
  setF(k, v) {
    const tx = this.tx, cx = this.cx;
    if (!tx.f.has(k)) tx.f.set(k, cx.floors.get(k) || null);
    if (v) cx.floors.set(k, v); else cx.floors.delete(k);
  }
  setW(k, v) {
    const tx = this.tx, cx = this.cx;
    if (!tx.w.has(k)) tx.w.set(k, cx.walls.get(k) || null);
    if (v) { if (!cx.walls.has(k) || cx.walls.get(k)[0] !== v[0]) tx.popWalls.add(k); cx.walls.set(k, v); } else cx.walls.delete(k);
  }
  setRoofs(list) {
    if (!this.tx.r) this.tx.r = this.cx.manualRoofs.map((r) => [...r]);
    this.cx.manualRoofs = list;
  }
  end(label) {
    const tx = this.tx;
    this.tx = null;
    if (!tx) return;
    const any = tx.f.size || tx.w.size || tx.r || tx.placed.length || tx.removed.length;
    if (!any) return;
    tx.label = label;
    this.undoStack.push(tx);
    if (this.undoStack.length > UNDO_MAX) this.undoStack.shift();
    this.cx.commit({ popWalls: tx.popWalls, floors: tx.f.size > 0, roofs: !!tx.r });
  }
  undo() {
    const tx = this.undoStack.pop();
    const g = this.game;
    if (!tx) { g.audio.play('error', { volume: 0.3 }); this.cx.say('Nothing to undo'); return; }
    if (tx.spent < 0 && g.state.coins < -tx.spent) { this.undoStack.push(tx); g.notify('Not enough coins to undo that!', 'no'); g.audio.play('error', { volume: 0.4 }); return; }
    const cx = this.cx;
    for (const [k, v] of tx.f) { if (v) cx.floors.set(k, v); else cx.floors.delete(k); }
    for (const [k, v] of tx.w) { if (v) cx.walls.set(k, v); else cx.walls.delete(k); }
    if (tx.r) cx.manualRoofs = tx.r;
    for (const s of tx.placed) if (!s.removed) g.structures.remove(s, { silent: true });
    if (tx.freeType) { const inv = g.state.inventory; inv[tx.freeType] = (inv[tx.freeType] || 0) + 1; g.emit('inventory', inv); }
    for (const r of tx.removed) {
      const s = g.structures.place(r.type, r.x, r.z, { instant: true, free: true });
      if (s) { s.paid = r.paid; if (r.rot != null) { s.rot = r.rot; if (s.obj) s.obj.rotation.y = (r.rot * Math.PI) / 2; } }
    }
    if (tx.spent > 0) this.refund(tx.spent); else if (tx.spent < 0) { g.state.coins += tx.spent; g.emit('coins', { delta: tx.spent }); }
    g.audio.play('page', { volume: 0.45, pitch: 0.85 });
    g.audio.play('whoosh', { volume: 0.2, pitch: 0.7 });
    cx.commit({ popWalls: new Set([...tx.w.keys()].filter((k) => cx.walls.has(k))), floors: true, roofs: true });
    cx.say(`Undo: ${tx.label}`);
  }

  // ------------------------------------------------------------ gestures
  bind() {
    const opt = true;
    window.addEventListener('pointerdown', (e) => this.onDown(e), opt);
    window.addEventListener('pointermove', (e) => this.onMove(e), opt);
    window.addEventListener('pointerup', (e) => this.onUp(e, false), opt);
    window.addEventListener('pointercancel', (e) => this.onUp(e, true), opt);
    window.addEventListener('keydown', (e) => this.onKey(e), opt);
  }
  stop(e) { e.stopPropagation(); e.stopImmediatePropagation?.(); }
  onDown(e) {
    if (!this.active() || e.target !== this.canvas()) return;
    if (e.button === 1 || e.button === 2) return; // Input.js pans
    this.stop(e);
    this.game.audio.unlock?.();
    this.canvas().setPointerCapture?.(e.pointerId);
    const p = this.local(e);
    this.pointers.set(e.pointerId, { x: p.x, y: p.y });
    if (this.pointers.size === 2) {
      this.drag = null;
      const [a, b] = [...this.pointers.values()];
      this.pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2 };
      return;
    }
    if (this.pointers.size > 2) return;
    const pk = this.pick(p);
    this.drag = { id: e.pointerId, sx: p.x, sy: p.y, start: pk, cur: pk, moved: false, path: [pk], seen: new Set([pk.x + ',' + pk.z]), seenW: new Set(), touch: e.pointerType !== 'mouse' };
    this.hoverPt = p;
    this.dragStep();
  }
  onMove(e) {
    const ptr = this.pointers.get(e.pointerId);
    if (!ptr) {
      if (e.pointerType === 'mouse' && this.game.tool?.kind === 'construct') this.hoverPt = e.target === this.canvas() ? this.local(e) : null;
      return;
    }
    this.stop(e);
    const p = this.local(e);
    ptr.x = p.x; ptr.y = p.y;
    if (this.pinch) {
      if (this.pointers.size < 2) return;
      const [a, b] = [...this.pointers.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      const rig = this.game.rig;
      if (this.pinch.d > 0 && d > 0) rig.zoom(this.pinch.d / d);
      rig.panPixels(mx - this.pinch.mx, my - this.pinch.my, this.game.renderer);
      rig.userCamT = performance.now();
      Object.assign(this.pinch, { d, mx, my });
      return;
    }
    const d = this.drag;
    if (!d || d.id !== e.pointerId) return;
    if (Math.hypot(p.x - d.sx, p.y - d.sy) > TAP) d.moved = true;
    this.hoverPt = p;
    d.cur = this.pick(p);
    this.dragStep();
  }
  onUp(e, cancel) {
    if (!this.pointers.has(e.pointerId)) return;
    this.stop(e);
    this.pointers.delete(e.pointerId);
    try { this.canvas().releasePointerCapture?.(e.pointerId); } catch { /* ignore */ }
    if (this.pinch) { if (!this.pointers.size) this.pinch = null; return; }
    const d = this.drag;
    if (!d || d.id !== e.pointerId) return;
    this.drag = null;
    if (!cancel && this.active()) this.commit(d);
    if (d.touch) this.hoverPt = null;
  }
  onKey(e) {
    if (!this.active()) return;
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    const k = e.key.toLowerCase();
    if ((e.ctrlKey || e.metaKey) && k === 'z') { this.stop(e); e.preventDefault(); this.undo(); return; }
    if (k === 'r' && !e.ctrlKey && !e.metaKey) { this.stop(e); this.rotate(); return; }
    if (k === 'escape' && this.drag) { this.stop(e); this.drag = null; this.game.audio.play('close', { volume: 0.3 }); }
  }
  rotate() {
    const g = this.game;
    if (this.tool === 'wall') {
      const order = ['wall', 'door', 'window'];
      this.wallKind = order[(order.indexOf(this.wallKind) + 1) % 3];
    } else this.rot = (this.rot + 1) % 4;
    g.audio.play('pop', { volume: 0.3, pitch: 1.1 + this.rot * 0.08 });
    this.cx.changed('rot');
  }

  // live strokes (paint, furniture rows) happen during the drag
  dragStep() {
    const d = this.drag;
    if (!d) return;
    if (this.tool === 'paint' && this.layer === 'walls') {
      const wk = this.pickWall({ x: this.hoverPt.x, y: this.hoverPt.y });
      if (wk && !d.seenW.has(wk)) { d.seenW.add(wk); this.paintWall(wk, d); }
    } else if (this.tool === 'paint' && this.layer === 'floors') {
      const k = tKey(d.cur.x, d.cur.z);
      if (!d.seen.has(k) || d.path.length === 1) { d.seen.add(k); this.paintFloor(d.cur.x, d.cur.z, d); }
    }
  }

  // ------------------------------------------------------------ commits
  commit(d) {
    const tap = !d.moved;
    const a = d.start, b = d.cur;
    switch (this.tool) {
      case 'room': return this.doRoom(a, b, tap);
      case 'wall': return this.doWalls(a, b, tap);
      case 'floor': return this.doFloors(a, b, tap);
      case 'roof': return this.doRoof(a, b, tap);
      case 'paint': return this.endPaint(d);
      case 'furniture': return this.doPlace(this.item, b);
      case 'facility': return this.doPlace(this.facility, b, true);
      case 'move': return this.doMove(b);
      case 'erase': return this.doErase(a, b, tap, { x: d.sx, y: d.sy });
    }
  }
  fail(reason) {
    this.game.notify(reason || 'Can\'t build there', 'no');
    this.game.audio.play('error', { volume: 0.4 });
  }
  doRoom(a, b, tap) {
    const plan = this.planRoom(a, b, tap);
    if (!plan.ok) return this.fail(plan.reason);
    if (!this.charge(plan.cost)) return;
    this.begin();
    this.tx.spent = plan.cost;
    for (const t of plan.tiles) if (!t.skip) this.setF(tKey(t.x, t.z), [this.floorMat, this.roofStyle, this.roofCol]);
    for (const e of plan.edges) if (!e.skip) this.setW(e.k, [e.kind, this.wallMat]);
    // the room's roof style / colour: what's picked now
    for (const t of plan.tiles) { const k = tKey(t.x, t.z); const f = this.cx.floors.get(k); if (f && (f[1] !== this.roofStyle || f[2] !== this.roofCol)) this.setF(k, [f[0], this.roofStyle, this.roofCol]); }
    this.end('room');
    const [x0, z0, x1, z1] = plan.rect;
    this.cx.celebrateBuild((x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2, plan.cost, 'room');
  }
  doWalls(a, b, tap) {
    const keys = tap ? [a.edge] : runEdges([a.vx, a.vz], [b.vx, b.vz]);
    if (!keys.length) return;
    const plan = this.planWalls(keys, this.wallKind, this.wallMat);
    if (!plan.ok) return this.fail(plan.reason || 'Already there');
    if (!this.charge(plan.cost)) return;
    this.begin();
    this.tx.spent = plan.cost;
    for (const e of plan.edges) if (!e.skip && e.ok) this.setW(e.k, [this.wallKind, this.wallMat]);
    this.end(this.wallKind);
    const e = parseEdge(keys[Math.floor(keys.length / 2)]);
    this.cx.celebrateBuild(e.d === 'h' ? e.x + 0.5 : e.x, e.d === 'h' ? e.z : e.z + 0.5, plan.cost, this.wallKind);
  }
  doFloors(a, b, tap) {
    const [x0, z0, x1, z1] = tap ? [a.x, a.z, a.x, a.z] : normRect([a.x, a.z], [b.x, b.z]);
    const plan = this.planFloors(rectTiles(x0, z0, Math.min(x1, x0 + 15), Math.min(z1, z0 + 15)), this.floorMat);
    const good = plan.tiles.filter((t) => t.ok && !t.skip);
    if (!good.length) return this.fail(plan.reason || 'Already floored');
    const cost = good.reduce((s, t) => s + t.cost, 0);
    if (!this.charge(cost)) return;
    this.begin();
    this.tx.spent = cost;
    for (const t of good) { const cur = this.cx.floors.get(tKey(t.x, t.z)); this.setF(tKey(t.x, t.z), [this.floorMat, cur?.[1] || this.roofStyle, cur?.[2] || this.roofCol]); }
    this.end('floor');
    this.cx.celebrateBuild((x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2, cost, 'floor');
  }
  roofTarget(a) {
    const room = this.cx.roomAt(a.wx, a.wz);
    if (room?.enclosed) return { room };
    const mi = this.cx.manualRoofs.findIndex((r) => a.x >= r[0] && a.x <= r[2] && a.z >= r[1] && a.z <= r[3]);
    if (mi >= 0) return { manual: mi };
    return null;
  }
  doRoof(a, b, tap, colourOnly = false) {
    const cx = this.cx;
    if (tap) {
      const t = this.roofTarget(a);
      if (!t) return this.fail(cx.roomAt(a.wx, a.wz) ? 'Close the walls all round first' : 'Tap a room (or drag a porch roof)');
      if (t.room) {
        const style = colourOnly ? cx.roofOf(t.room)[0] : this.roofStyle;
        const changes = t.room.tiles.filter(([x, z]) => { const f = cx.floors.get(tKey(x, z)); return f[1] !== style || f[2] !== this.roofCol; });
        if (!changes.length) return this.fail('Already that roof');
        const cost = changes.length * ROOF_COST;
        if (!this.charge(cost)) return;
        this.begin();
        this.tx.spent = cost;
        for (const [x, z] of t.room.tiles) { const k = tKey(x, z); const f = cx.floors.get(k); this.setF(k, [f[0], style, this.roofCol]); }
        this.end('roof');
        cx.celebrateRoof(t.room, cost);
      } else {
        const list = cx.manualRoofs.map((r) => [...r]);
        const r = list[t.manual];
        if (!colourOnly && this.roofStyle === 'none') {
          list.splice(t.manual, 1);
          const back = Math.floor(this.manualRoofCost(r) * REFUND);
          this.begin();
          this.tx.spent = -back;
          this.setRoofs(list);
          this.end('roof');
          this.refund(back, [(r[0] + r[2] + 1) / 2, this.cx.view.groundY(r[0], r[1]) + kit.wallH, (r[1] + r[3] + 1) / 2]);
          this.game.audio.play('demolish', { volume: 0.4, pitch: 1.2 });
          return;
        }
        const cost = ROOF_COST * (r[2] - r[0] + 1) * (r[3] - r[1] + 1);
        if (!this.charge(cost)) return;
        if (!colourOnly) r[4] = this.roofStyle;
        r[5] = this.roofCol;
        this.begin();
        this.tx.spent = cost;
        this.setRoofs(list);
        this.end('roof');
        cx.celebrateBuild((r[0] + r[2] + 1) / 2, (r[1] + r[3] + 1) / 2, cost, 'roof');
      }
      return;
    }
    if (colourOnly) return;
    const plan = this.planManualRoof(a, b);
    if (!plan.ok) return this.fail(plan.reason);
    if (!this.charge(plan.cost)) return;
    this.begin();
    this.tx.spent = plan.cost;
    this.setRoofs([...cx.manualRoofs.map((r) => [...r]), plan.roof]);
    this.end('porch roof');
    const r = plan.roof;
    cx.celebrateBuild((r[0] + r[2] + 1) / 2, (r[1] + r[3] + 1) / 2, plan.cost, 'roof');
  }
  // paint strokes collect into one undo step
  paintWall(k, d) {
    const cur = this.cx.walls.get(k);
    if (!cur || cur[1] === this.wallMat) return;
    const cost = Math.max(PAINT_COST, (WALL_MATS[this.wallMat]?.cost || 0) - (WALL_MATS[cur[1]]?.cost || 0));
    if (!this.charge(cost)) { this.drag = null; return; }
    if (!d.tx) d.tx = this.begin();
    this.tx = d.tx;
    this.tx.spent += cost;
    this.setW(k, [cur[0], this.wallMat]);
    this.tx = null;
    this.cx.commit({ popWalls: new Set([k]), floors: false, roofs: true, light: true });
    this.cx.paintFx(parseEdge(k));
  }
  paintFloor(x, z, d) {
    const k = tKey(x, z);
    const cur = this.cx.floors.get(k);
    if (!cur || cur[0] === this.floorMat) return;
    const cost = Math.max(PAINT_COST, floorCost(this.floorMat) - floorCost(cur[0]));
    if (!this.charge(cost)) { this.drag = null; return; }
    if (!d.tx) d.tx = this.begin();
    this.tx = d.tx;
    this.tx.spent += cost;
    this.setF(k, [this.floorMat, cur[1], cur[2]]);
    this.tx = null;
    this.cx.commit({ popWalls: null, floors: true, roofs: false, light: true });
    this.cx.paintFx({ d: 't', x, z });
  }
  endPaint(d) {
    if (this.layer === 'roofs') return this.doRoof(d.start, d.cur, true, true);
    if (!d.tx) {
      if (!d.moved) this.fail(this.layer === 'walls' ? 'Tap or drag across walls to paint them' : 'Tap or drag across floors to paint them');
      return;
    }
    this.tx = d.tx;
    this.end('paint');
  }
  doPlace(type, b, facility = false) {
    const g = this.game;
    if (!type || !STRUCTURES[type]) return this.fail(facility ? 'Nothing to place yet: unlock or craft indoor builds' : 'Pick a piece first');
    const t = this.placeType(type);
    const ok = this.placeOk(t.type, b.x, b.z);
    if (!ok.ok) return this.fail(ok.reason);
    const inv = g.state.inventory || {};
    const free = facility && STRUCTURES[t.type].craft && inv[t.type] > 0;
    const before = g.state.coins;
    if (!g.placeStructure(t.type, b.x, b.z, { free })) return;
    const s = g.grid.structAt(b.x, b.z);
    if (!s) return;
    if (t.rot) { s.rot = t.rot; if (s.obj) s.obj.rotation.y = (t.rot * Math.PI) / 2; }
    this.begin();
    this.tx.spent = before - g.state.coins;
    this.tx.placed.push(s);
    this.tx.freeType = free ? t.type : null;
    this.end(STRUCTURES[t.type].name);
    g.save?.();
  }
  // furniture turned with R: square pieces just turn, long ones swap to their turned twin
  placeType(type) {
    const d = STRUCTURES[type];
    const [w, dd] = d?.size || [1, 1];
    if (w === dd) return { type, rot: this.rot };
    const tw = turnedOf(baseOf(type));
    if (!tw) return { type, rot: this.rot >= 2 ? 2 : 0 };
    return { type: this.rot % 2 ? tw : baseOf(type), rot: this.rot >= 2 ? 2 : 0 };
  }
  doMove(b) {
    const s = this.game.grid.structAt(b.x, b.z);
    if (!s) return this.fail('Tap a build to move it');
    this.game.buildMove.startMove(s);
  }
  doErase(a, b, tap, p) {
    const g = this.game, cx = this.cx;
    const plan = this.planErase(a, b, tap, p);
    if (plan.card) { g.buildMove.openCard(plan.card); return; }
    if (!plan.walls.length && !plan.floors.length && !plan.items.length && !plan.roofs.length) return this.fail('Nothing to erase there');
    this.begin();
    this.tx.spent = -plan.refund;
    for (const k of plan.walls) this.setW(k, null);
    for (const k of plan.floors) this.setF(k, null);
    if (plan.roofs.length) this.setRoofs(cx.manualRoofs.filter((_, i) => !plan.roofs.includes(i)).map((r) => [...r]));
    for (const s of plan.items) {
      this.tx.removed.push({ type: s.type, x: s.x, z: s.z, rot: s.rot, paid: s.paid });
      g.structures.remove(s);
    }
    this.end('erase');
    const [x0, z0, x1, z1] = tap ? [a.x, a.z, a.x, a.z] : normRect([a.x, a.z], [b.x, b.z]);
    const at = [(x0 + x1 + 1) / 2, g.grid.surfaceY(a.x, a.z) + 0.6, (z0 + z1 + 1) / 2];
    this.refund(plan.refund, at);
    g.audio.play('demolish', { volume: 0.45, pitch: 1.1 });
    g.particles.debris(at[0], at[1], at[2], 10 + Math.min(20, plan.walls.length * 2));
    g.particles.dust(at[0], at[1] - 0.4, at[2], 8);
    if (plan.refund) g.ui?.floatTextAt?.(at[0], at[1] + 0.8, at[2], `+${plan.refund}`, '#ffe9a0');
    g.save?.();
  }

  // ------------------------------------------------------------ previews (every frame)
  updatePreview() {
    const r = this.cx.view;
    r.ghostBegin();
    this.preview = null;
    this.hideGhostModel();
    if (!this.active() || (!this.drag && !this.hoverPt)) { r.ghostEnd(); return; }
    const d = this.drag;
    const a = d ? d.start : this.pick(this.hoverPt);
    const b = d ? d.cur : a;
    const tap = !d || !d.moved;
    const sp = d ? { x: this.hoverPt?.x ?? d.sx, y: this.hoverPt?.y ?? d.sy } : this.hoverPt;
    const M = GHOST_MATS;
    let cost = 0, ok = true, reason = '', label = '';
    switch (this.tool) {
      case 'room': {
        if (!d) { r.ghostTile(a.x, a.z, M.ok); label = 'Drag a room'; break; }
        const plan = this.planRoom(a, b, tap);
        for (const t of plan.tiles) r.ghostTile(t.x, t.z, t.ok ? M.ok : M.bad);
        for (const e of plan.edges) if (!e.skip || e.k === plan.door) r.ghostWall(e.k, e.kind, e.ok ? M.ok : M.bad);
        ({ cost, ok, reason } = plan);
        const [x0, z0, x1, z1] = plan.rect;
        label = `${x1 - x0 + 1} x ${z1 - z0 + 1}`;
        break;
      }
      case 'wall': {
        const keys = d && d.moved ? runEdges([a.vx, a.vz], [b.vx, b.vz]) : [a.edge];
        const plan = this.planWalls(keys, this.wallKind, this.wallMat);
        for (const e of plan.edges) r.ghostWall(e.k, this.wallKind, e.skip ? M.paint : e.ok ? M.ok : M.bad);
        ({ cost, ok, reason } = plan);
        label = keys.length > 1 ? `${keys.length} ${WALL_KINDS[this.wallKind].name.toLowerCase()}s` : WALL_KINDS[this.wallKind].name;
        break;
      }
      case 'floor': {
        const [x0, z0, x1, z1] = tap ? [a.x, a.z, a.x, a.z] : normRect([a.x, a.z], [b.x, b.z]);
        const plan = this.planFloors(rectTiles(x0, z0, Math.min(x1, x0 + 15), Math.min(z1, z0 + 15)), this.floorMat);
        for (const t of plan.tiles) r.ghostTile(t.x, t.z, t.skip ? M.paint : t.ok ? M.ok : M.bad);
        cost = plan.tiles.filter((t) => t.ok && !t.skip).reduce((s, t) => s + t.cost, 0);
        ok = cost > 0; reason = plan.reason;
        break;
      }
      case 'roof': {
        if (d && d.moved) {
          const plan = this.planManualRoof(a, b);
          const [x0, z0, x1, z1] = plan.roof;
          for (const [x, z] of rectTiles(x0, z0, x1, z1)) r.ghostTile(x, z, plan.ok ? M.ok : M.bad, r.groundY(x, z) + kit.wallH);
          ({ cost, ok, reason } = plan);
          label = 'Porch roof';
        } else {
          const t = this.roofTarget(a);
          if (t?.room) { for (const [x, z] of t.room.tiles) r.ghostTile(x, z, M.paint); cost = t.room.tiles.length * ROOF_COST; label = 'Roof this room'; }
          else if (t?.manual != null) { const m = this.cx.manualRoofs[t.manual]; for (const [x, z] of rectTiles(m[0], m[1], m[2], m[3])) r.ghostTile(x, z, M.paint); label = this.roofStyle === 'none' ? 'Take it down' : 'Restyle'; }
          else { r.ghostTile(a.x, a.z, M.bad); ok = false; reason = 'Tap a room, or drag a porch roof'; }
        }
        break;
      }
      case 'paint': {
        if (this.layer === 'walls') {
          const wk = this.pickWall(sp);
          if (wk) { const w = this.cx.walls.get(wk); r.ghostWall(wk, w[0], M.paint); cost = Math.max(PAINT_COST, (WALL_MATS[this.wallMat]?.cost || 0) - (WALL_MATS[w[1]]?.cost || 0)); ok = w[1] !== this.wallMat; reason = ok ? '' : 'Already that'; }
          else { ok = false; reason = 'Point at a wall'; }
        } else if (this.layer === 'floors') {
          const f = this.cx.floors.get(tKey(a.x, a.z));
          r.ghostTile(a.x, a.z, f ? M.paint : M.bad);
          ok = !!f && f[0] !== this.floorMat; reason = f ? (ok ? '' : 'Already that') : 'Point at a floor';
          if (ok) cost = Math.max(PAINT_COST, floorCost(this.floorMat) - floorCost(f[0]));
        } else {
          const t = this.roofTarget(a);
          if (t?.room) for (const [x, z] of t.room.tiles) r.ghostTile(x, z, M.paint);
          else { ok = false; reason = 'Point at a roofed room'; }
          if (t?.room) cost = t.room.tiles.length * ROOF_COST;
        }
        break;
      }
      case 'furniture':
      case 'facility': {
        const type = this.tool === 'facility' ? this.facility : this.item;
        if (!type) { ok = false; reason = 'Nothing to place yet'; break; }
        const t = this.placeType(type);
        const c = this.placeOk(t.type, b.x, b.z);
        ok = c.ok; reason = c.reason;
        const def = STRUCTURES[t.type];
        const [w, dd] = def.size || [1, 1];
        for (let z = b.z; z < b.z + dd; z++) for (let x = b.x; x < b.x + w; x++) r.ghostTile(x, z, ok ? M.ok : M.bad);
        this.showGhostModel(t, b.x, b.z, ok);
        const inv = this.game.state.inventory || {};
        cost = this.tool === 'facility' && def.craft && inv[t.type] > 0 ? 0 : def.cost || 0;
        label = def.name;
        break;
      }
      case 'move': {
        const s = this.game.grid.structAt(b.x, b.z);
        if (s) { const [w, dd] = s.def.size || [1, 1]; for (let z = s.z; z < s.z + dd; z++) for (let x = s.x; x < s.x + w; x++) r.ghostTile(x, z, M.paint); label = `Move ${s.def.name}`; }
        else { r.ghostTile(b.x, b.z, M.bad); ok = false; reason = 'Tap a build'; }
        break;
      }
      case 'erase': {
        const plan = this.planErase(a, b, tap, sp);
        for (const k of plan.walls) { const w = this.cx.walls.get(k); r.ghostWall(k, w[0], M.erase); }
        for (const k of plan.floors) { const [x, z] = parseTile(k); r.ghostTile(x, z, M.erase); }
        for (const s of plan.items) { const [w, dd] = s.def.size || [1, 1]; for (let z = s.z; z < s.z + dd; z++) for (let x = s.x; x < s.x + w; x++) r.ghostTile(x, z, M.erase); }
        for (const i of plan.roofs) { const m = this.cx.manualRoofs[i]; for (const [x, z] of rectTiles(m[0], m[1], m[2], m[3])) r.ghostTile(x, z, M.erase); }
        if (plan.card) { const s = plan.card; r.ghostTile(s.x, s.z, M.paint); label = `${s.def.name}: move / store / sell`; }
        else if (!d && !plan.walls.length && !plan.floors.length && !plan.items.length && !plan.roofs.length) r.ghostTile(a.x, a.z, M.erase);
        cost = -plan.refund;
        ok = true;
        break;
      }
    }
    r.ghostEnd();
    if (sp) this.preview = { sx: sp.x, sy: sp.y, cost, ok, reason, label, coins: this.game.state.coins };
  }

  // a translucent copy of the build under the cursor
  showGhostModel(t, x, z, ok) {
    const g = this.game;
    const key = t.type;
    let o = this.ghostCache.get(key);
    if (!o) {
      try { o = g.structures.previewObject(t.type); } catch { o = null; }
      if (!o) return;
      o.traverse((m) => { if (m.isMesh) { m.userData.ghostMats = true; m.castShadow = false; m.receiveShadow = false; m.renderOrder = 32; } });
      this.ghostCache.set(key, o);
    }
    const mat = ok ? GHOST_MATS.ok : GHOST_MATS.bad;
    o.traverse((m) => { if (m.isMesh) m.material = mat; });
    const [w, dd] = STRUCTURES[t.type].size || [1, 1];
    o.position.set(x + w / 2, this.cx.view.floorY(x, z) + 0.01 + Math.sin(performance.now() / 180) * 0.02, z + dd / 2);
    o.rotation.y = (t.rot * Math.PI) / 2;
    this.cx.view.ghostObject(o);
    this.shownGhost = o;
  }
  hideGhostModel() { if (this.shownGhost) { this.shownGhost.visible = false; this.shownGhost = null; } }
}
