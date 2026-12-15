// [v34 build] Free construction: rooms, walls (plain / door / window) on tile edges, floors, roofs
// (automatic per enclosed room, gable / hip / flat, or porch roofs by hand), paint, furniture and
// indoor facilities. Installed as game.construct by src/game/ext/construct.js.
//
//   data (game.state.construct, saved as is; old saves simply have none):
//     { v: 1, f: { 'x,z': [floorMat, roofStyle, roofCol] }, w: { edgeKey: [kind, wallMat] },
//       r: [[x0, z0, x1, z1, style, col, postMat]] (porch roofs) }
//   furniture: real structures (src/data/construct.js STRUCTURES_CONSTRUCT, drawn by
//     furnitureObject() through the StructureSystem hook), so move / store / sell / save work.
//   rooms (model.js + rooms.js): enclosed + a door -> a type (Diner, Spa, Bunkhouse...) and a cosy
//     bonus added to game.beauty(). Walls block the bears' flow fields (pathing.js), doors don't.
//
// Debug (console): __game.construct.debugRoom(x0, z0, x1, z1, { wall, floor, roof, col })
//                  __game.construct.tools.setTool('furniture') ; __game.construct.enter()
import * as THREE from 'three';
import { kit, TEMP_PIECES } from './kit/index.js';
import { ConstructRender, FLOOR_LIFT } from './render.js';
import { ConstructTools, wallCost } from './tools.js';
import { installPathing, refreshPathing } from './pathing.js';
import { computeRooms, tKey, parseEdge, rectPerimeter, rectTiles, hKey } from './model.js';
import { classifyRoom, furnitureSignature, roomAt } from './rooms.js';
import { Palette } from '../../ui/construct/Palette.js';
import { STRUCTURES } from '../../data/structures.js';
import { WALL_MATS, FLOOR_MATS, ROOF_STYLES, ROOF_COLS, DEFAULT_ROOF, DEFAULT_ROOF_COL, DEFAULT_WALL, DEFAULT_FLOOR, WALL_KINDS, baseOf } from '../../data/construct.js';

export function install(game) {
  return new ConstructSystem(game);
}

class ConstructSystem {
  constructor(game) {
    this.game = game;
    this.toolKind = 'construct';
    this.floors = new Map();
    this.walls = new Map();
    this.manualRoofs = [];
    this.rooms = [];
    this.roomOfEdge = new Map();
    this.cosy = 0;
    this.sig = 0;
    this.sigT = 0;
    this.known = new Map();
    this.loaded = false;
    this.view = new ConstructRender(this);
    this.tools = new ConstructTools(this);
    this.palette = null;
    this.TEMP_PIECES = TEMP_PIECES;
    installPathing(this);
    // cosy rooms make the place prettier
    const orig = game.beauty.bind(game);
    game.beauty = () => Math.round((orig() + this.cosy * (game.mods?.beautyMult || 1)) * 10) / 10;
    game.on('tool', (t) => { try { this.onTool(t); } catch (e) { console.warn('[construct] tool', e); } });
    const dirty = () => { this.sigT = 0; };
    for (const ev of ['built', 'moved', 'structureMoved', 'removed']) game.on(ev, dirty);
    kit.onReady(() => this.onKitReady());
  }

  // ------------------------------------------------------------ Blueprint tab (sys: 'construct')
  available() { return true; }
  panelHTML(tico) { return `<div class="bp-mode">${tico('hammer', 3)}<span>Rooms, walls, roofs &amp; furniture</span></div>`; }
  bindPanel() {}
  enter() {
    const bp = this.game.ui?.blueprint;
    if (bp && !bp.open) bp.enter('construct');
    else if (bp) { bp.tab = 'construct'; bp.render(); }
    this.game.setTool({ kind: 'construct' });
  }
  leave() {
    const g = this.game;
    g.audio.play('close', { volume: 0.35 });
    const bp = g.ui?.blueprint;
    g.setTool({ kind: 'feed' });
    if (bp?.open) { bp.tab = 'inv'; bp.render(); bp.selectTabTool(); }
  }
  onTool(t) {
    if (t?.kind === 'construct') {
      if (!this.palette) this.palette = new Palette(this);
      this.palette.show();
    } else {
      this.palette?.hide();
      this.tools.drag = null;
      this.tools.hoverPt = null;
      this.view.ghostBegin(); this.view.ghostEnd(); this.tools.hideGhostModel();
    }
  }
  changed(what) {
    if (!this.palette?.open) return;
    if (what === 'tool' || what === 'rot') this.palette.renderCard();
  }

  // ------------------------------------------------------------ save / load
  onNewGame() { this.loadState(null); }
  onLoad() { this.loadState(this.game.state.construct); }
  loadState(d) {
    this.floors.clear();
    this.walls.clear();
    this.manualRoofs = [];
    if (d && typeof d === 'object') {
      for (const [k, v] of Object.entries(d.f || {})) {
        if (!/^-?\d+,-?\d+$/.test(k)) continue;
        const r = Array.isArray(v) ? v : [v];
        this.floors.set(k, [FLOOR_MATS[r[0]] ? r[0] : DEFAULT_FLOOR, ROOF_STYLES[r[1]] ? r[1] : DEFAULT_ROOF, ROOF_COLS[r[2]] ? r[2] : DEFAULT_ROOF_COL]);
      }
      for (const [k, v] of Object.entries(d.w || {})) {
        if (!/^[hv]:-?\d+,-?\d+$/.test(k) || !Array.isArray(v)) continue;
        this.walls.set(k, [WALL_KINDS[v[0]] ? v[0] : 'wall', WALL_MATS[v[1]] ? v[1] : DEFAULT_WALL]);
      }
      for (const r of d.r || []) if (Array.isArray(r) && r.length >= 4) this.manualRoofs.push([r[0] | 0, r[1] | 0, r[2] | 0, r[3] | 0, ROOF_STYLES[r[4]] && r[4] !== 'none' ? r[4] : 'gable', ROOF_COLS[r[5]] ? r[5] : DEFAULT_ROOF_COL, WALL_MATS[r[6]] ? r[6] : DEFAULT_WALL]);
    }
    this.tools.undoStack.length = 0;
    this.known.clear();
    this.loaded = false;
    this.commit({ popWalls: null, floors: true, roofs: true, quiet: true });
    this.loaded = true;
  }
  saveState() {
    this.game.state.construct = {
      v: 1,
      f: Object.fromEntries(this.floors),
      w: Object.fromEntries(this.walls),
      r: this.manualRoofs.map((r) => [...r]),
    };
  }

  // ------------------------------------------------------------ after any change
  commit({ popWalls = null, floors = true, roofs = true, quiet = false } = {}) {
    const g = this.game;
    this.rooms = computeRooms(this.floors, this.walls);
    this.roomOfEdge.clear();
    for (const r of this.rooms) for (const e of r.edges) if (!this.roomOfEdge.has(e)) this.roomOfEdge.set(e, r);
    for (const r of this.rooms) classifyRoom(g, r);
    this.cosy = this.rooms.reduce((s, r) => s + (r.cosy || 0), 0);
    if (floors) {
      this.view.rebuildFloors();
      // grass tufts and pebbles don't poke through floors
      let cl = false;
      for (const k of this.floors.keys()) {
        const [x, z] = k.split(',').map(Number);
        if (g.world.hasClutter?.(x, z)) { g.world.removeClutter(x, z); cl = true; }
      }
      if (cl) g.structures.clutterDirty = true;
    }
    this.view.syncWalls(popWalls);
    if (roofs || floors || popWalls) this.view.rebuildRoofs();
    refreshPathing(this);
    this.liftFurniture();
    this.saveState();
    this.sig = furnitureSignature(g, this.floors);
    this.announceTypes(quiet);
    if (!quiet) this.queueSave();
  }
  queueSave() {
    clearTimeout(this._saveT);
    this._saveT = setTimeout(() => { try { if (this.game.started) this.game.save?.(); } catch (e) { console.warn('[construct] save', e); } }, 900);
  }

  // furniture sits on the floor boards, not under them
  liftFurniture() {
    for (const s of this.game.structures.list) {
      if (!s.def.cx || !s.extraModel) continue;
      s.extraModel.position.y = this.floors.has(tKey(s.x, s.z)) ? FLOOR_LIFT : 0;
    }
  }

  // new room types get a little fanfare
  announceTypes(quiet) {
    const g = this.game;
    const now = new Map();
    for (const r of this.rooms) if (r.type) now.set(r.id, r.type.id);
    if (!quiet && this.loaded) {
      for (const r of this.rooms) {
        if (!r.type || this.known.get(r.id) === r.type.id) continue;
        const x = (r.x0 + r.x1 + 1) / 2, z = (r.z0 + r.z1 + 1) / 2;
        const y = g.grid.height[r.z0 * g.grid.w + r.x0] + kit.wallH + 1.2;
        g.audio.play('fanfare_small', { volume: 0.45 });
        g.particles.confetti?.(x, y, z, 36);
        g.particles.hearts?.(x, y - 0.4, z, 4);
        try { g.ui?.floatTextAt?.(x, y + 0.6, z, r.type.line, '#ffe9a0'); } catch { /* ignore */ }
        g.rig.shake = Math.max(g.rig.shake, 0.1);
      }
    }
    this.known = now;
  }

  // ------------------------------------------------------------ queries
  roomAt(x, z) { return roomAt(this.rooms, x, z); }
  roofOf(room) {
    const f = this.floors.get(tKey(room.tiles[0][0], room.tiles[0][1]));
    return [f?.[1] || DEFAULT_ROOF, f?.[2] || DEFAULT_ROOF_COL];
  }
  wallMatOf(room) {
    const n = {};
    for (const e of room.edges) { const w = this.walls.get(e); if (w) n[w[1]] = (n[w[1]] || 0) + 1; }
    return Object.entries(n).sort((a, b) => b[1] - a[1])[0]?.[0] || DEFAULT_WALL;
  }

  // ------------------------------------------------------------ furniture art (StructureSystem hook)
  furnitureObject(s) {
    const base = baseOf(s.type);
    let m = null;
    try { m = kit.furniture(s.type, base, { variant: (s.seed || 0) % 3, seed: s.seed || 1, preview: !!s.preview }); } catch (e) { console.warn('[construct] furniture', s.type, e); }
    if (!m) return null;
    const wrap = new THREE.Group();
    const inner = new THREE.Group();
    inner.add(m);
    if (base !== s.type) inner.rotation.y = Math.PI / 2; // the turned twin: same model, quarter turn
    wrap.add(inner);
    if (m.userData?.update) wrap.userData.update = m.userData.update;
    if (m.userData?.seats && base === s.type) wrap.userData.seats = m.userData.seats;
    if (!s.preview && this.floors.has(tKey(s.x, s.z))) wrap.position.y = FLOOR_LIFT;
    return wrap;
  }
  onKitReady() {
    // painted pieces arrived: redraw everything with them
    for (const p of this.view.pieces.values()) this.view.wallsG.remove(p.obj);
    this.view.pieces.clear();
    this.tools.ghostCache.clear();
    this.commit({ popWalls: null, floors: true, roofs: true, quiet: true });
    for (const s of this.game.structures.list) if (s.def.cx) this.game.structures.buildMesh(s);
    this.liftFurniture();
  }

  // ------------------------------------------------------------ fx
  say(text) {
    const g = this.game;
    const t = g.rig.target;
    try { g.ui?.floatTextAt?.(t.x, g.grid.surfaceY(Math.floor(t.x), Math.floor(t.z)) + 1.6, t.z, text, '#fff6dc'); } catch { g.notify?.(text); }
  }
  celebrateBuild(x, z, cost, kind) {
    const g = this.game;
    const y = g.grid.surfaceY(Math.floor(x), Math.floor(z));
    g.audio.play(kind === 'floor' ? 'rs_plank' : 'hammer', { volume: 0.45, pitch: 0.95 + Math.random() * 0.15 });
    g.audio.play(kind === 'room' ? 'build' : 'place', { volume: 0.35 });
    if (kind === 'door') g.audio.play('rs_door', { volume: 0.35 });
    g.particles.puff(x, y + 0.2, z, kind === 'room' ? 18 : 8, 0.4);
    g.particles.dust(x, y + 0.1, z, 8);
    g.particles.stars?.(x, y + kit.wallH, z, kind === 'room' ? 8 : 4);
    g.particles.word?.(kind === 'room' ? 'built' : 'pow', x, y + kit.wallH + 0.6, z, { size: 0.3, life: 0.8 });
    if (cost) try { g.ui?.floatTextAt?.(x, y + kit.wallH + 0.2, z, `-${cost}`, '#ffd0a0'); } catch { /* ignore */ }
    g.rig.shake = Math.max(g.rig.shake, kind === 'room' ? 0.14 : 0.06);
  }
  celebrateRoof(room, cost) {
    const x = (room.x0 + room.x1 + 1) / 2, z = (room.z0 + room.z1 + 1) / 2;
    this.celebrateBuild(x, z, cost, 'roof');
    this.game.audio.play('box_thump', { volume: 0.35 });
  }
  paintFx(e) {
    const g = this.game;
    let x, z, y;
    if (e.d === 't') { x = e.x + 0.5; z = e.z + 0.5; y = g.grid.surfaceY(e.x, e.z) + 0.1; }
    else { x = e.d === 'h' ? e.x + 0.5 : e.x; z = e.d === 'h' ? e.z : e.z + 0.5; y = g.grid.surfaceY(Math.floor(x), Math.floor(z)) + kit.wallH * 0.6; }
    g.audio.play('tf_paint', { volume: 0.3, pitch: 0.9 + Math.random() * 0.3 });
    g.particles.sparkle?.(x, y, z, 4, 0xfff2a0);
  }

  // ------------------------------------------------------------ frame hooks
  update(simDt, dt) {
    // room types follow the furniture inside them
    this.sigT -= dt || simDt || 0.016;
    if (this.sigT <= 0) {
      this.sigT = 0.6;
      const s = furnitureSignature(this.game, this.floors);
      if (s !== this.sig) {
        this.sig = s;
        const chim = this.rooms.map((r) => r.chimney).join();
        for (const r of this.rooms) classifyRoom(this.game, r);
        this.cosy = this.rooms.reduce((a, r) => a + (r.cosy || 0), 0);
        if (this.rooms.map((r) => r.chimney).join() !== chim) this.view.rebuildRoofs();
        this.liftFurniture();
        this.announceTypes(false);
      }
    }
  }
  render(dt) {
    this.view.update(dt);
    if (this.game.tool?.kind === 'construct') this.tools.updatePreview();
    this.palette?.frame(dt);
  }

  // ------------------------------------------------------------ debug / tests
  debugRoom(x0, z0, x1, z1, o = {}) {
    const T = this.tools;
    const keep = [T.wallMat, T.floorMat, T.roofStyle, T.roofCol];
    if (o.wall) T.wallMat = o.wall;
    if (o.floor) T.floorMat = o.floor;
    if (o.roof) T.roofStyle = o.roof;
    if (o.col) T.roofCol = o.col;
    const coins = this.game.state.coins;
    this.game.state.coins = Math.max(coins, 99999);
    T.doRoom({ x: x0, z: z0 }, { x: x1, z: z1 }, false);
    this.game.state.coins = coins;
    [T.wallMat, T.floorMat, T.roofStyle, T.roofCol] = keep;
    return this.rooms.find((r) => r.set.has(tKey(x0, z0))) || null;
  }
  debugInfo() {
    return { floors: this.floors.size, walls: this.walls.size, roofs: this.view.roofs.length, rooms: this.rooms.map((r) => ({ id: r.id, n: r.tiles.length, enclosed: r.enclosed, doors: r.doors, type: r.type?.id || null, cosy: r.cosy, why: r.why })), cosy: this.cosy, painted: kit.painted, temp: TEMP_PIECES };
  }
}
