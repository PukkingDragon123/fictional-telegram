// [v34 build] Drawing the free-build pieces: floor tiles (instanced), wall pieces (plain / door /
// window, facing out of their room), corner posts, roofs per room (or placed by hand) and the
// ghost previews. All art comes from ./kit/index.js (painted kit, or TEMP stand-ins).
//
// Roof cut-away: a room's roof dithers out and lifts away (and the walls facing the camera drop to
// knee height, so you can see in) while the construct tool is out (except the roof tools), when the
// camera is zoomed right in near it, or when Reynard is inside.
import * as THREE from 'three';
import { kit, fadeMaterialFor } from './kit/index.js';
import { parseEdge, parseTile, edgeTiles, edgeVerts, tKey, rectsOf, insideSign, hKey, vKey } from './model.js';
import { hash3 } from '../../core/rng.js';
import { voxelMaterial } from '../../core/voxel.js';

export const FLOOR_LIFT = 0.1; // floor tops sit this far above the ground (a raised board floor: no grass in the seams)
const LOW_WALL = 0.24; // cut-away walls drop to this fraction
const CLOSE_WUPP = 0.019; // zoomed in this far: nearby roofs lift off

const ghostOk = new THREE.MeshBasicMaterial({ color: 0x9affa8, transparent: true, opacity: 0.5, depthWrite: false });
const ghostBad = new THREE.MeshBasicMaterial({ color: 0xff7a6a, transparent: true, opacity: 0.5, depthWrite: false });
const ghostPaint = new THREE.MeshBasicMaterial({ color: 0xfff2a0, transparent: true, opacity: 0.55, depthWrite: false });
const ghostErase = new THREE.MeshBasicMaterial({ color: 0xff5a4a, transparent: true, opacity: 0.45, depthWrite: false });
export const GHOST_MATS = { ok: ghostOk, bad: ghostBad, paint: ghostPaint, erase: ghostErase };

const easeBack = (t) => { const c = 1.9; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); };

export class ConstructRender {
  constructor(cx) {
    this.cx = cx;
    this.game = cx.game;
    this.root = new THREE.Group();
    this.root.name = 'construct';
    this.floorsG = new THREE.Group();
    this.wallsG = new THREE.Group();
    this.postsG = new THREE.Group();
    this.roofsG = new THREE.Group();
    this.ghostG = new THREE.Group();
    this.ghostG.renderOrder = 30;
    this.root.add(this.floorsG, this.wallsG, this.postsG, this.roofsG, this.ghostG);
    this.game.scene.add(this.root);
    this.pieces = new Map(); // edge key -> { obj, leaf, kind, mat, open, n, pop, lowK }
    this.roofs = []; // { group, fade, room, key, k, base, chimney }
    this.posts = new Map();
    this.time = 0;
    this.smokeT = 0;
    this.ghostPool = [];
    this.ghostUsed = 0;
    this.tileGeo = new THREE.PlaneGeometry(0.94, 0.94).rotateX(-Math.PI / 2);
    this.lineGeo = new THREE.BoxGeometry(1, 1, 1);
  }

  dispose() { this.game.scene.remove(this.root); }

  groundY(x, z) {
    const g = this.game.grid;
    return g.inb(x, z) ? g.height[z * g.w + x] : 0;
  }
  floorY(x, z) { return this.groundY(x, z) + FLOOR_LIFT; }
  // wall base: the higher of the two tiles it stands between
  edgeY(e) {
    const [a, b] = edgeTiles(e);
    return Math.max(this.groundY(a[0], a[1]), this.groundY(b[0], b[1]));
  }

  // ------------------------------------------------------------ floors
  rebuildFloors() {
    const G = this.floorsG;
    for (const c of [...G.children]) { G.remove(c); c.dispose?.(); }
    const groups = new Map();
    for (const [k, rec] of this.cx.floors) {
      const [x, z] = parseTile(k);
      const v = Math.floor(hash3(x, 3, z) * 3);
      const key = rec[0] + ':' + v;
      if (!groups.has(key)) groups.set(key, { mat: rec[0], v, list: [] });
      groups.get(key).list.push([x, z]);
    }
    const m4 = new THREE.Matrix4();
    for (const { mat, v, list } of groups.values()) {
      const f = kit.floor(mat, v);
      if (f.make) {
        for (const [x, z] of list) { const o = f.make(); o.position.set(x + 0.5, this.floorY(x, z) - 0.06, z + 0.5); G.add(o); }
        continue;
      }
      const im = new THREE.InstancedMesh(f.geo, this.floorMat || (this.floorMat = kitVoxelMat()), list.length);
      list.forEach(([x, z], i) => { m4.makeTranslation(x + 0.5, this.floorY(x, z), z + 0.5); im.setMatrixAt(i, m4); });
      im.instanceMatrix.needsUpdate = true;
      im.receiveShadow = true;
      im.castShadow = false;
      im.computeBoundingSphere?.();
      G.add(im);
    }
  }

  // ------------------------------------------------------------ walls
  // the outward normal of a wall piece: away from the room it bounds (or from the floored side)
  outward(e) {
    const cx = this.cx;
    const room = cx.roomOfEdge.get(e.k);
    let s;
    if (room) s = -insideSign(room, e);
    else {
      const [a, b] = edgeTiles(e);
      const fa = cx.floors.has(tKey(a[0], a[1])), fb = cx.floors.has(tKey(b[0], b[1]));
      s = fa && !fb ? 1 : fb && !fa ? -1 : 1;
    }
    return e.d === 'h' ? [0, s] : [s, 0];
  }

  syncWalls(popKeys = null) {
    const cx = this.cx;
    for (const [k, p] of this.pieces) {
      const w = cx.walls.get(k);
      if (!w || w[0] !== p.kind || w[1] !== p.mat) { this.wallsG.remove(p.obj); this.pieces.delete(k); }
    }
    for (const [k, w] of cx.walls) {
      const e = parseEdge(k);
      let p = this.pieces.get(k);
      if (!p) {
        const v = Math.floor(hash3(e.x, e.d === 'h' ? 1 : 2, e.z) * 3);
        const { obj, leaf } = kit.wall(w[0], w[1], v);
        p = { obj, leaf, kind: w[0], mat: w[1], open: 0, n: [0, 1], pop: popKeys?.has(k) ? 0 : 1, lowK: 0, e };
        this.pieces.set(k, p);
        this.wallsG.add(obj);
      }
      const n = this.outward(e);
      p.n = n;
      p.obj.rotation.y = Math.atan2(n[0], n[1]);
      const c = e.d === 'h' ? [e.x + 0.5, e.z] : [e.x, e.z + 0.5];
      p.obj.position.set(c[0], this.edgeY(e), c[1]);
      p.base = this.edgeY(e);
    }
    this.rebuildPosts();
  }

  rebuildPosts() {
    const cx = this.cx;
    const G = this.postsG;
    for (const c of [...G.children]) G.remove(c);
    this.posts.clear();
    const verts = new Map();
    for (const [k, w] of cx.walls) {
      const e = parseEdge(k);
      for (const [vx, vz] of edgeVerts(e)) {
        const vk = vx + ',' + vz;
        if (!verts.has(vk)) verts.set(vk, []);
        verts.get(vk).push([e, w]);
      }
    }
    for (const [vk, list] of verts) {
      const [vx, vz] = vk.split(',').map(Number);
      // a straight run of one material through the vertex needs no post
      if (list.length === 2 && list[0][0].d === list[1][0].d && list[0][1][1] === list[1][1][1]) continue;
      const mat = list.find(([, w]) => w[0] === 'wall')?.[1][1] || list[0][1][1];
      const y = Math.max(this.groundY(vx - 1, vz - 1), this.groundY(vx, vz - 1), this.groundY(vx - 1, vz), this.groundY(vx, vz));
      const o = kit.post(mat, Math.floor(hash3(vx, 5, vz) * 2));
      o.position.set(vx, y, vz);
      G.add(o);
      this.posts.set(vk, { obj: o, edges: list.map(([e]) => e.k) });
    }
  }

  // ------------------------------------------------------------ roofs
  rebuildRoofs() {
    const cx = this.cx;
    for (const r of this.roofs) this.roofsG.remove(r.group);
    const old = new Map(this.roofs.map((r) => [r.key, r]));
    this.roofs = [];
    const add = (rect, style, col, wallMat, room, chimney, manual) => {
      const [x0, z0, x1, z1] = rect;
      const w = x1 - x0 + 1, d = z1 - z0 + 1;
      let base = 0;
      for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) base = Math.max(base, this.groundY(x, z));
      base += kit.wallH;
      const g = kit.roof(w, d, style, col, wallMat, { chimney, seed: x0 * 31 + z0 });
      const wrap = new THREE.Group();
      wrap.add(g);
      if (manual) {
        // corner posts holding a roof up with no walls under it
        for (const [px, pz] of [[x0, z0], [x1 + 1, z0], [x0, z1 + 1], [x1 + 1, z1 + 1]]) {
          const p = kit.post(wallMat, 1);
          p.position.set(px - x0, this.groundY(Math.min(px, x1), Math.min(pz, z1)) - base, pz - z0);
          wrap.add(p);
        }
      }
      wrap.position.set(x0, base, z0);
      const fade = fadeMaterialFor(wrap);
      const key = `${rect.join(',')}:${style}:${col}:${wallMat}:${chimney ? chimney.join('.') : ''}`;
      const prev = old.get(key);
      const r = { group: wrap, fade, room, key, k: prev ? prev.k : 0, base, rect, chimney: chimney && g.userData.chimneyTop ? g.userData.chimneyTop : null, pop: prev ? 1 : 0, manual };
      if (r.k > 0.999) wrap.visible = false;
      this.roofsG.add(wrap);
      this.roofs.push(r);
    };
    for (const room of cx.rooms) {
      if (!room.enclosed) continue;
      const [style, col] = cx.roofOf(room);
      if (style === 'none') continue;
      const wallMat = cx.wallMatOf(room);
      // chimney above the first stove
      const stove = room.chimney ? room.items?.find((s) => (s.def.cx?.tags || []).some((t) => t === 'stove' || t === 'warm')) : null;
      for (const rect of rectsOf(room.tiles)) {
        const [x0, z0, x1, z1] = rect;
        const ch = stove && stove.x >= x0 && stove.x <= x1 && stove.z >= z0 && stove.z <= z1 ? [stove.x - x0, stove.z - z0] : null;
        add(rect, style, col, wallMat, room, ch, false);
      }
    }
    for (const mr of cx.manualRoofs) add(mr.slice(0, 4), mr[4], mr[5], mr[6] || 'planks', null, null, true);
  }

  // ------------------------------------------------------------ per frame
  update(dt) {
    const game = this.game, cx = this.cx;
    this.time += dt;
    const fox = game.fox;
    // doors swing open for Reynard and the bears
    const movers = [];
    if (fox) movers.push([fox.x, fox.z]);
    for (const b of game.bears?.list || []) if (b && !b.gone) movers.push([b.x, b.z]);
    for (const p of this.pieces.values()) {
      if (p.pop < 1) {
        p.pop = Math.min(1, p.pop + dt * 3.2);
        const s = easeBack(p.pop);
        p.obj.scale.set(1, Math.max(0.01, s), 1);
      }
      if (p.leaf) {
        const c = p.obj.position;
        let near = false;
        for (const [mx, mz] of movers) if (Math.abs(mx - c.x) < 1.05 && Math.abs(mz - c.z) < 1.05) { near = true; break; }
        const was = p.open;
        p.open += ((near ? 1 : 0) - p.open) * Math.min(1, dt * 7);
        if (near && was < 0.05 && p.open >= 0.05) game.audio.play('rs_door', { volume: 0.25, pitch: 0.95 + Math.random() * 0.15 });
        p.leaf.rotation.y = p.open * 1.6; // swings inward (-Z, the room side)
      }
    }
    // roofs: cut away?
    const tool = game.tool;
    const building = tool?.kind === 'construct';
    const roofTool = building && (cx.tools?.tool === 'roof' || (cx.tools?.tool === 'paint' && cx.tools?.layer === 'roofs'));
    const close = game.rig.wupp < CLOSE_WUPP;
    const tg = game.rig.target;
    const camDir = [Math.sin(game.rig.yaw), Math.cos(game.rig.yaw)];
    const foxRoom = fox ? cx.roomAt(fox.x, fox.z) : null;
    const lowered = new Set();
    for (const r of this.roofs) {
      const [x0, z0, x1, z1] = r.rect;
      const mx = (x0 + x1 + 1) / 2, mz = (z0 + z1 + 1) / 2;
      let cut = false;
      if (building && !roofTool) cut = true;
      if (close && Math.hypot(mx - tg.x, mz - tg.z) < 5 + Math.max(x1 - x0, z1 - z0) * 0.5) cut = true;
      if (r.room && foxRoom === r.room) cut = true;
      if (!r.room && fox && fox.x >= x0 && fox.x <= x1 + 1 && fox.z >= z0 && fox.z <= z1 + 1) cut = true;
      if (game.feast?.active || game.homes?.active) cut = false;
      const tgt = cut ? 1 : 0;
      const was = r.k;
      r.k += (tgt - r.k) * Math.min(1, dt * 6);
      if (Math.abs(r.k - tgt) < 0.004) r.k = tgt;
      if (was === 0 && r.k > 0 && building) game.audio.play('whoosh', { volume: 0.08, pitch: 1.6 });
      r.fade.value = r.k;
      r.group.visible = r.k < 0.999;
      let lift = r.k * 0.9;
      if (r.pop < 1) { r.pop = Math.min(1, r.pop + dt * 2.6); lift += (1 - easeBack(r.pop)) * 1.6; }
      r.group.position.y = r.base + lift;
      if (r.room && r.k > 0.3) lowered.add(r.room);
      // chimney smoke
      if (r.chimney && r.k < 0.2) {
        r.smokeT = (r.smokeT || Math.random()) - dt;
        if (r.smokeT <= 0) {
          r.smokeT = 0.45 + Math.random() * 0.3;
          game.particles.smoke?.(x0 + r.chimney[0], r.group.position.y + r.chimney[1], z0 + r.chimney[2]);
        }
      }
    }
    // the camera side walls of a cut-away room drop low (Sims style)
    for (const [k, p] of this.pieces) {
      let low = false;
      if (lowered.size) {
        const room = cx.roomOfEdge.get(k);
        if (room && lowered.has(room) && p.n[0] * camDir[0] + p.n[1] * camDir[1] > 0.3) low = true;
      }
      if (building && !roofTool && !low && cx.lowAll) low = p.n[0] * camDir[0] + p.n[1] * camDir[1] > 0.3;
      p.lowK += ((low ? 1 : 0) - p.lowK) * Math.min(1, dt * 8);
      if (p.pop >= 1) p.obj.scale.y = 1 - (1 - LOW_WALL) * p.lowK;
    }
    for (const post of this.posts.values()) {
      let lk = 0;
      for (const ek of post.edges) { const p = this.pieces.get(ek); if (p) lk = Math.max(lk, p.lowK); }
      post.obj.scale.y = 1 - (1 - LOW_WALL) * lk;
    }
  }

  // ------------------------------------------------------------ ghosts
  ghostBegin() { this.ghostUsed = 0; }
  ghostEnd() { for (let i = this.ghostUsed; i < this.ghostPool.length; i++) this.ghostPool[i].visible = false; }
  ghostMesh(geo, mat) {
    let m = this.ghostPool[this.ghostUsed];
    if (!m) { m = new THREE.Mesh(geo, mat); m.renderOrder = 31; this.ghostG.add(m); this.ghostPool.push(m); }
    this.ghostUsed++;
    m.geometry = geo; m.material = mat;
    m.visible = true;
    m.rotation.set(0, 0, 0);
    m.scale.set(1, 1, 1);
    return m;
  }
  ghostTile(x, z, mat, y = null) {
    const m = this.ghostMesh(this.tileGeo, mat);
    m.position.set(x + 0.5, (y ?? this.floorY(x, z)) + 0.02, z + 0.5);
    return m;
  }
  // a wall-shaped ghost on an edge (kind: wall/door/window)
  ghostWall(k, kind, mat, h = kit.wallH) {
    const e = parseEdge(k);
    const m = this.ghostMesh(this.lineGeo, mat);
    const y = this.edgeY(e);
    const c = e.d === 'h' ? [e.x + 0.5, e.z] : [e.x, e.z + 0.5];
    m.position.set(c[0], y + h / 2, c[1]);
    m.scale.set(e.d === 'h' ? 0.98 : 0.16, h, e.d === 'h' ? 0.16 : 0.98);
    if (kind === 'door' || kind === 'window') {
      // a darker opening marker
      const o = this.ghostMesh(this.lineGeo, mat === ghostBad ? ghostBad : ghostPaint);
      const oy = kind === 'door' ? 0.7 : 1.05, oh = kind === 'door' ? 1.4 : 0.7;
      o.position.set(c[0], y + oy, c[1]);
      o.scale.set(e.d === 'h' ? 0.55 : 0.2, oh, e.d === 'h' ? 0.2 : 0.55);
    }
    return m;
  }
  ghostObject(obj) {
    if (!obj.parent) this.ghostG.add(obj);
    obj.visible = true;
    return obj;
  }
}

// one shared voxel material for the floor instances
function kitVoxelMat() { return voxelMaterial(); }

// re-export for tools
export { hKey, vKey };
