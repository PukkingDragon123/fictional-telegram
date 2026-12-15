// [v34 build] The free-build toolbox: a wooden tray of tools (pixel-art icons resting in sunken
// slots, the picked one lifted out), a blueprint drawer card above it with the tool's options
// (materials, wall kinds, roof styles + shingle colours, furniture, facilities), a paper price
// tag that follows the cursor, and paper tags over the rooms (type + cosy). Opens when the Build
// tool's "Rooms & Walls" tab is picked (game.tool.kind === 'construct'), hides the blueprint sheet.
import { Pix, artPx, hexc } from '../physical/pix.js';
import { textPix } from '../physical/clipArt.js';
import { spriteCanvas, hasSprite } from '../sprites.js';
import { STRUCTURES } from '../../data/structures.js';
import { WALL_MATS, FLOOR_MATS, ROOF_STYLES, ROOF_COLS, WALL_KINDS, FURNITURE } from '../../data/construct.js';
import { iconPix, wallSwatch, floorSwatch, shingleSwatch, paintTray, paintCard, paintTag } from './art.js';
import { wallCost, floorCost } from '../../game/construct/tools.js';
import * as THREE from 'three';
import './construct.css';

const TOOLS = [
  { id: 'room', icon: 'room', name: 'Room', key: 'Drag a box: floor, walls and a door' },
  { id: 'wall', icon: 'wall', name: 'Walls', key: 'Drag along the grid lines. R: wall / door / window' },
  { id: 'floor', icon: 'floor', name: 'Floor', key: 'Drag a box of floor tiles' },
  { id: 'roof', icon: 'roof', name: 'Roof', key: 'Tap a room to roof it. Drag on open ground: a porch roof' },
  { id: 'paint', icon: 'paint', name: 'Paint', key: 'Brush over walls or floors. Tap a roof to recolour it' },
  { id: 'furniture', icon: 'furniture', name: 'Furniture', key: 'Tap to place. R turns it' },
  { id: 'facility', icon: 'facility', name: 'Facilities', key: 'Your indoor builds: bars, spa tubs, beds, benches...' },
  { id: 'move', sprite: 'hand', name: 'Move', key: 'Tap a build to pick it up, tap again to drop it' },
  { id: 'erase', sprite: 'trash', name: 'Erase', key: 'Tap a piece, or drag a box. Half the cost back' },
];
const EXTRA = [
  { id: 'undo', sprite: 'rotate_left', name: 'Undo (Ctrl+Z)' },
  { id: 'back', icon: 'back', name: 'Back to the blueprint' },
];
const SLOT = 20;

const pixCache = new Map();
function cached(key, make) { let p = pixCache.get(key); if (!p) { p = make(); pixCache.set(key, p); } return p; }
// Pix -> <canvas> at P css px per art px
function cv(p, P, cls = '') {
  const c = p.canvas(1);
  c.className = cls;
  c.style.width = p.w * P + 'px';
  c.style.height = p.h * P + 'px';
  return c;
}
// a sprite canvas copied into a Pix
function spritePix(name) {
  return cached('spr:' + name, () => {
    const c = spriteCanvas(name, 1);
    const p = new Pix(c.width, c.height);
    try { p.d.set(c.getContext('2d').getImageData(0, 0, c.width, c.height).data); } catch { /* ignore */ }
    return p;
  });
}
function iconOf(t) { return t.icon ? iconPix(t.icon) : hasSprite(t.sprite) ? spritePix(t.sprite) : iconPix('room'); }
const txt = (s, o = {}) => cached(`t:${o.font || 'body'}:${o.color || ''}:${o.outline || ''}:${s}`, () => textPix(String(s), o));

export class Palette {
  constructor(cx) {
    this.cx = cx;
    this.game = cx.game;
    this.el = null;
    this.open = false;
    this.P = 2;
    this.tags = new Map();
    this.v3 = new THREE.Vector3();
  }

  // ------------------------------------------------------------ build / open / close
  show() {
    if (this.open) return;
    this.open = true;
    document.body.classList.add('cx-on');
    if (!this.el) this.build();
    this.el.classList.remove('out');
    this.el.classList.add('in');
    this.layout();
    this.renderCard();
    const a = this.game.audio;
    a.play('box_thump', { volume: 0.4 });
    a.play('paper', { volume: 0.35, pitch: 1.2 });
    this.tipOnce();
  }
  hide() {
    if (!this.open) return;
    this.open = false;
    document.body.classList.remove('cx-on');
    if (this.el) { this.el.classList.remove('in'); this.el.classList.add('out'); }
    this.price?.classList.remove('on');
    for (const t of this.tags.values()) t.el.remove();
    this.tags.clear();
  }
  build() {
    const root = document.getElementById('ui') || document.body;
    const el = document.createElement('div');
    el.className = 'cx-box';
    el.innerHTML = `<div class="cx-card"><div class="cx-card-in"></div></div><div class="cx-tray"><div class="cx-slots"></div></div><div class="cx-hover"></div>`;
    root.appendChild(el);
    el.addEventListener('pointerdown', (e) => e.stopPropagation());
    el.addEventListener('wheel', (e) => e.stopPropagation(), { passive: true });
    this.el = el;
    this.price = document.createElement('div');
    this.price.className = 'cx-price';
    root.appendChild(this.price);
    this.tagLayer = document.createElement('div');
    this.tagLayer.className = 'cx-tags';
    root.appendChild(this.tagLayer);
    addEventListener('resize', () => { if (this.open) { this.layout(); this.renderCard(); } });
  }

  // ------------------------------------------------------------ the tray
  layout() {
    const all = [...TOOLS, null, ...EXTRA];
    const W = innerWidth;
    const narrow = W < 640;
    const perRow = narrow ? 6 : all.length;
    const rows = Math.ceil(all.length / perRow);
    const tw = 8 + perRow * SLOT + (narrow ? 0 : 4), th = 8 + rows * SLOT;
    let P = artPx();
    while (P > 1 && tw * P > W - 16) P--;
    this.P = P;
    this.TW = tw;
    this.el.style.setProperty('--p', P + 'px');
    const tray = this.el.querySelector('.cx-tray');
    const slotsEl = this.el.querySelector('.cx-slots');
    const slots = [];
    let i = 0, gap = 0;
    for (const t of all) {
      if (!t) { if (!narrow) gap = 4; continue; }
      const r = Math.floor(i / perRow), c = i % perRow;
      slots.push({ t, x: 4 + c * SLOT + (c >= TOOLS.length ? gap : 0), y: 4 + r * SLOT, w: SLOT - 2, h: SLOT - 2 });
      i++;
    }
    tray.querySelector('canvas.cx-bg')?.remove();
    const bg = cv(paintTray(tw, th, slots, { seed: 7 }), P, 'cx-bg');
    tray.prepend(bg);
    tray.style.width = tw * P + 'px';
    tray.style.height = (th + 3) * P + 'px';
    slotsEl.innerHTML = '';
    for (const s of slots) {
      const b = document.createElement('button');
      b.className = 'cx-tool';
      b.dataset.tool = s.t.id;
      b.style.left = (s.x + 1) * P + 'px';
      b.style.top = (s.y + 1) * P + 'px';
      b.style.width = (s.w - 2) * P + 'px';
      b.style.height = (s.h - 2) * P + 'px';
      b.appendChild(cv(iconOf(s.t), P));
      b.addEventListener('pointerenter', () => { this.hoverLabel(b, s.t.name); this.game.audio.play('hover', { volume: 0.25, pitch: 1 + Math.random() * 0.2 }); });
      b.addEventListener('pointerleave', () => this.hoverLabel(null));
      b.addEventListener('click', () => this.onTool(s.t.id, b));
      slotsEl.appendChild(b);
    }
    this.syncTools();
  }
  syncTools() {
    const cur = this.cx.tools.tool;
    for (const b of this.el.querySelectorAll('.cx-tool')) b.classList.toggle('on', b.dataset.tool === cur);
  }
  onTool(id, b) {
    const g = this.game;
    b.classList.remove('boing'); void b.offsetWidth; b.classList.add('boing');
    if (id === 'undo') { this.cx.tools.undo(); return; }
    if (id === 'back') { this.cx.leave(); return; }
    g.audio.play('rs_plank', { volume: 0.3, pitch: 1.1 + Math.random() * 0.2 });
    g.audio.play('click', { volume: 0.3 });
    this.cx.tools.setTool(id);
  }
  hoverLabel(b, name) {
    const h = this.el.querySelector('.cx-hover');
    if (!b) { h.classList.remove('on'); return; }
    h.innerHTML = '';
    h.appendChild(cv(txt(name, { font: 'bold', color: '#fff6dc', outline: '#21160f', shadow: '#21160f' }), this.P));
    const r = b.getBoundingClientRect(), er = this.el.getBoundingClientRect();
    h.style.left = (r.left + r.width / 2 - er.left) + 'px';
    h.style.top = (r.top - er.top - 6 * this.P) + 'px';
    h.classList.remove('on'); void h.offsetWidth; h.classList.add('on');
  }

  // ------------------------------------------------------------ the drawer card
  renderCard() {
    if (!this.el) return;
    const P = this.P, T = this.cx.tools, g = this.game;
    const card = this.el.querySelector('.cx-card');
    const box = card.querySelector('.cx-card-in');
    const tool = TOOLS.find((t) => t.id === T.tool) || TOOLS[0];
    box.innerHTML = '';
    const row = (label) => {
      const r = document.createElement('div');
      r.className = 'cx-row';
      if (label) { const l = document.createElement('span'); l.className = 'cx-lab'; l.appendChild(cv(txt(label, { font: 'tiny', color: '#e8f2ff' }), P)); r.appendChild(l); }
      box.appendChild(r);
      return r;
    };
    // title + hint
    const head = row(null);
    head.classList.add('cx-head');
    head.appendChild(cv(txt(tool.name, { font: 'bold', color: '#fff6dc', shadow: '#173a6a' }), P));
    const hint = document.createElement('span');
    hint.className = 'cx-hint';
    hint.appendChild(cv(txt(tool.key, { font: 'tiny', color: '#a8c8ec', maxW: this.TW - 70 }), P));
    head.appendChild(hint);
    const sw = (pix, on, title, fn, cost = null) => {
      const b = document.createElement('button');
      b.className = 'cx-sw' + (on ? ' on' : '');
      b.appendChild(cv(pix, P));
      if (cost != null) { const c = document.createElement('i'); c.className = 'cx-c'; c.appendChild(cv(txt(String(cost), { font: 'tiny', color: '#fff6dc', outline: '#21160f' }), P)); b.appendChild(c); }
      b.addEventListener('pointerenter', () => this.hoverLabel(b, title));
      b.addEventListener('pointerleave', () => this.hoverLabel(null));
      b.addEventListener('click', () => { fn(); this.hoverLabel(null); this.renderCard(); });
      return b;
    };
    const pick = (snd = 'tf_paint') => () => g.audio.play(snd, { volume: 0.3, pitch: 0.9 + Math.random() * 0.3 });
    const wallRow = (label = 'WALLS') => {
      const r = row(label);
      for (const [id, m] of Object.entries(WALL_MATS)) r.appendChild(sw(cached('ws:' + id, () => wallSwatch(id)), T.wallMat === id, `${m.name}  ${wallCost(T.wallKind === 'wall' || T.tool !== 'wall' ? 'wall' : T.wallKind, id)}c`, () => { T.wallMat = id; pick()(); }));
    };
    const floorRow = () => {
      const r = row('FLOOR');
      for (const [id, m] of Object.entries(FLOOR_MATS)) r.appendChild(sw(cached('fs:' + id, () => floorSwatch(id)), T.floorMat === id, `${m.name}  ${floorCost(id)}c`, () => { T.floorMat = id; pick()(); }));
    };
    const roofRows = (styles = true) => {
      const r = row('ROOF');
      if (styles) for (const [id, s] of Object.entries(ROOF_STYLES)) r.appendChild(sw(iconPix(id), T.roofStyle === id, s.name, () => { T.roofStyle = id; pick('rs_plank')(); }));
      for (const [id, c] of Object.entries(ROOF_COLS)) r.appendChild(sw(cached('ss:' + id, () => shingleSwatch(id)), T.roofCol === id, c.name, () => { T.roofCol = id; pick()(); }));
    };
    switch (T.tool) {
      case 'room': wallRow(); floorRow(); roofRows(); break;
      case 'wall': {
        const r = row('KIND');
        for (const k of ['wall', 'door', 'window']) r.appendChild(sw(iconPix(k), T.wallKind === k, `${WALL_KINDS[k].name}  ${wallCost(k, T.wallMat)}c`, () => { T.wallKind = k; pick('rs_door')(); }, wallCost(k, T.wallMat)));
        wallRow();
        break;
      }
      case 'floor': floorRow(); break;
      case 'roof': roofRows(); break;
      case 'paint': {
        const r = row('LAYER');
        for (const [id, ic] of [['walls', 'wall'], ['floors', 'floor'], ['roofs', 'roof']]) r.appendChild(sw(iconPix(ic), T.layer === id, `Paint ${id}`, () => { T.layer = id; pick('page')(); }));
        if (T.layer === 'walls') wallRow('COLOUR');
        else if (T.layer === 'floors') floorRow();
        else roofRows(false);
        break;
      }
      case 'furniture': {
        const r = row(null);
        r.classList.add('cx-items');
        for (const type of FURNITURE) {
          const d = STRUCTURES[type];
          r.appendChild(this.itemButton(type, T.item === type, `${d.name}  ${d.cost}c`, () => { T.item = type; T.rot = 0; pick('box_thump')(); }, d.cost, !g.canAfford(d.cost)));
        }
        r.appendChild(this.rotButton());
        break;
      }
      case 'facility': {
        const list = T.facilities();
        const r = row(null);
        r.classList.add('cx-items');
        if (!list.length) r.appendChild(cv(txt('Unlock or craft indoor builds first: bars, tubs, beds, benches', { font: 'tiny', color: '#e8f2ff', maxW: this.TW - 20 }), P));
        if (list.length && !list.some((f) => f.type === T.facility)) T.facility = list[0].type;
        for (const f of list) {
          const d = STRUCTURES[f.type];
          r.appendChild(this.itemButton(f.type, T.facility === f.type, `${d.name}${f.free ? `  x${f.n}` : `  ${d.cost}c`}`, () => { T.facility = f.type; T.rot = 0; pick('box_thump')(); }, f.free ? `x${f.n}` : d.cost, !f.free && !g.canAfford(d.cost)));
        }
        if (list.length) r.appendChild(this.rotButton());
        break;
      }
      default: break;
    }
    // the card background is painted to the content size
    const W = this.TW;
    box.style.width = (W - 12) * P + 'px';
    const h = Math.ceil(box.offsetHeight / P) + 1;
    card.querySelector('canvas.cx-bg')?.remove();
    const bg = cv(paintCard(W, h, { seed: 4 + T.tool.length }), P, 'cx-bg');
    card.prepend(bg);
    card.style.width = W * P + 'px';
    card.style.height = (h + 2) * P + 'px';
    card.classList.remove('flip'); void card.offsetWidth; card.classList.add('flip');
    this.syncTools();
  }
  itemButton(type, on, title, fn, cost, poor) {
    const b = document.createElement('button');
    b.className = 'cx-it' + (on ? ' on' : '') + (poor ? ' poor' : '');
    const ic = this.game.ui?.blueprint?.icon?.(type) || '';
    b.innerHTML = `<span class="cx-ico">${ic}</span>`;
    const c = document.createElement('i');
    c.className = 'cx-c';
    c.appendChild(cv(txt(String(cost), { font: 'tiny', color: poor ? '#ffb0a0' : '#fff6dc', outline: '#21160f' }), this.P));
    b.appendChild(c);
    b.addEventListener('pointerenter', () => this.hoverLabel(b, title));
    b.addEventListener('pointerleave', () => this.hoverLabel(null));
    b.addEventListener('click', () => { fn(); this.hoverLabel(null); this.renderCard(); });
    return b;
  }
  rotButton() {
    const T = this.cx.tools;
    const b = document.createElement('button');
    b.className = 'cx-sw cx-rot';
    b.appendChild(cv(spritePix('rotate_left'), this.P));
    b.style.setProperty('--r', `${-T.rot * 90}deg`);
    b.addEventListener('pointerenter', () => this.hoverLabel(b, 'Turn it (R)'));
    b.addEventListener('pointerleave', () => this.hoverLabel(null));
    b.addEventListener('click', () => { T.rotate(); this.hoverLabel(null); });
    return b;
  }

  // ------------------------------------------------------------ per frame: price tag + room tags
  frame() {
    if (!this.open) return;
    const pv = this.cx.tools.preview;
    const pe = this.price;
    if (pv && (pv.cost || !pv.ok || pv.label)) {
      const bad = !pv.ok || (pv.cost > 0 && pv.cost > pv.coins);
      const key = `${pv.cost}|${bad}|${pv.reason || ''}|${pv.label || ''}`;
      if (key !== this.priceKey) {
        this.priceKey = key;
        pe.innerHTML = '';
        pe.appendChild(cv(this.priceTag(pv, bad), this.P));
      }
      pe.style.transform = `translate(${Math.round(pv.sx + 16)}px, ${Math.round(pv.sy + 14)}px)`;
      pe.classList.add('on');
    } else pe.classList.remove('on');
    this.roomTags();
  }
  priceTag(pv, bad) {
    return cached('pt:' + this.priceKey, () => {
      const parts = [];
      if (pv.label) parts.push(txt(pv.label, { font: 'tiny', color: '#2e2016' }));
      let line = null;
      if (pv.cost) {
        const coin = spritePix('coin');
        const t = txt(pv.cost < 0 ? `+${-pv.cost}` : `${pv.cost}`, { font: 'bold', color: bad ? '#b0303a' : pv.cost < 0 ? '#2f6f4a' : '#2e2016' });
        line = new Pix(coin.w + 2 + t.w, Math.max(coin.h, t.h));
        line.blit(coin, 0, Math.floor((line.h - coin.h) / 2));
        line.blit(t, coin.w + 2, Math.floor((line.h - t.h) / 2));
        parts.push(line);
      }
      if (!pv.ok && pv.reason) parts.push(txt(pv.reason, { font: 'tiny', color: '#b0303a' }));
      const w = Math.max(20, ...parts.map((p) => p.w)) + 12;
      const h = parts.reduce((s, p) => s + p.h, 0) + 4;
      const tag = paintTag(w, h, { seed: w });
      let y = 3;
      for (const p of parts) { tag.blit(p, 9, y); y += p.h; }
      if (bad) {
        // a red NO stamp across the corner
        const R = hexc('#d9453b');
        for (let i = 0; i < 6; i++) { tag.set(w - 6 + i, 2 + i, R); tag.set(w - 1 - i, 2 + i, R); }
      }
      return tag;
    });
  }
  roomTags() {
    const game = this.game, cx = this.cx, P = this.P;
    const seen = new Set();
    for (const room of cx.rooms) {
      if (!room.enclosed && !room.furniture) continue;
      const id = room.id;
      seen.add(id);
      const label = room.type ? room.type.name : room.enclosed ? (room.why ? `Room: ${room.why}` : 'Empty room') : `Open: ${room.why || 'add walls'}`;
      const key = `${label}|${room.cosy}|${room.type?.icon || ''}`;
      let t = this.tags.get(id);
      if (!t) { t = { el: document.createElement('div'), key: '' }; t.el.className = 'cx-tag'; this.tagLayer.appendChild(t.el); this.tags.set(id, t); }
      if (t.key !== key) {
        t.key = key;
        t.el.innerHTML = '';
        t.el.appendChild(cv(this.roomTag(room, label), P));
        t.el.classList.remove('pop'); void t.el.offsetWidth; t.el.classList.add('pop');
      }
      let base = 0;
      for (const [x, z] of room.tiles) base = Math.max(base, game.grid.height[z * game.grid.w + x]);
      this.v3.set((room.x0 + room.x1 + 1) / 2, base + 2.6, (room.z0 + room.z1 + 1) / 2);
      const s = (game.overrideRig || game.rig).worldToScreen(this.v3, game.renderer);
      t.el.style.transform = `translate(${Math.round(s.x)}px, ${Math.round(s.y)}px)`;
      t.el.style.display = s.visible === false ? 'none' : '';
    }
    for (const [id, t] of this.tags) if (!seen.has(id)) { t.el.remove(); this.tags.delete(id); }
  }
  roomTag(room, label) {
    return cached(`rt:${label}|${room.cosy}|${room.type?.icon || ''}|${room.enclosed}`, () => {
      const parts = [];
      const ic = room.type && hasSprite(room.type.icon) ? spritePix(room.type.icon) : null;
      const t = txt(label, { font: room.type ? 'bold' : 'tiny', color: room.type ? '#2e2016' : '#6a5a40' });
      let w = (ic ? ic.w + 2 : 0) + t.w;
      let h = Math.max(ic ? ic.h : 0, t.h);
      let hearts = null;
      if (room.cosy > 0) {
        const heart = spritePix('heart');
        const ht = txt(`+${room.cosy} cosy`, { font: 'tiny', color: '#b0303a' });
        hearts = new Pix(heart.w + 2 + ht.w, Math.max(heart.h, ht.h));
        hearts.blit(heart, 0, 0); hearts.blit(ht, heart.w + 2, Math.floor((hearts.h - ht.h) / 2));
        w = Math.max(w, hearts.w);
      }
      parts.push([ic, t]);
      const H = h + (hearts ? hearts.h : 0) + 4;
      const tag = paintTag(w + 12, H, { seed: label.length });
      let x = 9;
      if (ic) { tag.blit(ic, x, 2 + Math.floor((h - ic.h) / 2)); x += ic.w + 2; }
      tag.blit(t, x, 2 + Math.floor((h - t.h) / 2));
      if (hearts) tag.blit(hearts, 9, 2 + h);
      return tag;
    });
  }

  tipOnce() {
    const st = this.game.state;
    if (!st.tips || st.tips.cxIntro) return;
    st.tips.cxIntro = 1;
    this.cx.say('Drag a box to build a room!');
  }
}
