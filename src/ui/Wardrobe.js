// [v26 evening] Reynard's wardrobe: the inside of the walnut wardrobe (a brass rail of hangers,
// one per outfit; locked ones are dark silhouettes with the trophy that earns them) and a
// gilded oval mirror. The mirror's glass is a hole: the live 3D room shows through it, with
// Reynard framed inside wearing the hanger you picked (drag the mirror to turn him round).
//
//   const wd = openWardrobe(root, { items: [{ id, name, swatch, locked, earn, isNew }], current,
//     sfx, onPick(id), onWear(id), onClose(), onTurn(dx) });
//   wd.mirrorRect() -> CSS px rect of the glass;  wd.setCurrent(id);  wd.close()
import './homepc.css';
import { injectPanelKit, pkScrews, pkX, pkWire } from './physical/panelKit.js'; // [v35 ui-panels]
import { spriteImg, hasSprite } from './sprites.js'; // [v35 ui-panels]

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

// a little coat on a hanger, in the outfit's colours (or a dark silhouette when locked)
// [v36 ui-boards] callers that pass no swatch still get a proper coat (was a TypeError that left an
// empty closet frame on screen): a fixed palette picked from the outfit id
const SW_FALLBACK = [['#6c3b90', '#ffdc4a', '#221c2a'], ['#f6f4ee', '#e03a32', '#ffffff'], ['#1e2c5a', '#ffd23f', '#f4f4f4'], ['#c8282a', '#1a1418', '#d8402a'], ['#3a6a3a', '#e8c89a', '#8a7048']];
const swatchFor = (sw, id = '') => (Array.isArray(sw) && sw.length >= 3 ? sw : SW_FALLBACK[[...String(id)].reduce((a, ch) => a + ch.charCodeAt(0), 0) % SW_FALLBACK.length]);
function garment(sw, locked) {
  const c = document.createElement('canvas');
  c.width = 22; c.height = 26;
  const g = c.getContext('2d');
  const px = (x, y, w, h, col) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
  const [main, trim, hat] = locked ? ['#2a1c16', '#3a2a20', '#2a1c16'] : sw;
  // hanger hook + bar
  px(10, 0, 2, 1, '#c8a040'); px(12, 1, 1, 2, '#c8a040'); px(10, 3, 2, 1, '#c8a040');
  px(4, 5, 14, 1, locked ? '#4a3626' : '#8a5a30'); px(6, 4, 10, 1, locked ? '#4a3626' : '#a8743e');
  // shoulders, body, sleeves
  px(4, 6, 14, 2, main); px(5, 8, 12, 13, main); px(2, 7, 3, 9, main); px(17, 7, 3, 9, main);
  px(2, 15, 3, 2, trim); px(17, 15, 3, 2, trim);
  // collar V + buttons / trim
  px(9, 6, 4, 1, trim); px(10, 7, 2, 4, locked ? main : '#f6eedc');
  px(10, 12, 2, 1, trim); px(10, 15, 2, 1, trim); px(10, 18, 2, 1, trim);
  px(5, 20, 12, 1, trim);
  // its hat, hooked on the hanger
  px(13, 1, 6, 2, hat); px(14, 0, 4, 1, hat);
  if (locked) { px(9, 11, 4, 4, '#c8a040'); px(10, 9, 2, 2, '#c8a040'); px(10, 12, 2, 1, '#2a1c16'); }
  g.fillStyle = 'rgba(0,0,0,0.25)'; g.fillRect(16, 9, 1, 11);
  return c;
}

// [v36 ui-boards] an empty wooden hanger for the bare-rail state (hook, shoulders, a little sway)
function bareHanger() {
  const c = document.createElement('canvas');
  c.width = 22; c.height = 26;
  const g = c.getContext('2d');
  const px = (x, y, w, h, col) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
  px(10, 0, 2, 1, '#c8a040'); px(12, 1, 1, 2, '#c8a040'); px(10, 3, 2, 1, '#8a6a20');
  px(3, 6, 16, 1, '#2a160a'); px(4, 5, 14, 1, '#a8743e'); px(6, 4, 10, 1, '#d29a5e'); px(4, 6, 14, 1, '#7e5230');
  px(2, 7, 2, 1, '#2a160a'); px(18, 7, 2, 1, '#2a160a'); px(9, 4, 4, 1, '#f0c070');
  return c;
}

// [v35 ui-panels] the gilded oval mirror frame, painted pixel by pixel (2 CSS px per art px) to fit
// the glass: ink rim, bronze lip, a gold body lit top-left (ordered dither between tones), a bead
// row, a bright inner bevel; and a two-streak glint on the glass. Replaces the smooth CSS border,
// rings and gradient glint.
const BAYER4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const hx = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
function mirrorFrame(wCss, hCss, border = 12, pad = 10) {
  const P = 2;
  const W = Math.round((wCss + pad * 2) / P), H = Math.round((hCss + pad * 2) / P);
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d'), img = g.createImageData(W, H), d = img.data;
  const set = (x, y, col, a = 255) => { const i = (y * W + x) * 4; d[i] = col[0]; d[i + 1] = col[1]; d[i + 2] = col[2]; d[i + 3] = a; };
  const INK = hx('#2a1a08'), BRZ = hx('#6a4a14'), G0 = hx('#8a6420'), G1 = hx('#b8862a'), G2 = hx('#d8a83a'), G3 = hx('#f0c858'), HI = hx('#fff0a0'), WHT = hx('#ffffff');
  const cx = W / 2, cy = H / 2;
  const ax = (wCss / 2 + pad) / P, ay = (hCss / 2 + pad) / P, bx = (wCss / 2 - border) / P, by = (hCss / 2 - border) / P;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const px = x + 0.5 - cx, py = y + 0.5 - cy, len = Math.hypot(px, py) || 1e-6;
    const so = Math.sqrt((px / ax) ** 2 + (py / ay) ** 2), si = Math.sqrt((px / bx) ** 2 + (py / by) ** 2);
    if (so > 1) continue;
    if (si < 1) {
      // the glint: two short diagonal streaks up on the left of the glass
      if (px < 0 && py < 0) {
        const u = px / bx + py / by;
        if (u > -1.06 && u < -0.98 && si > 0.55 && si < 0.86) set(x, y, WHT, 90);
        else if (u > -0.9 && u < -0.86 && si > 0.6 && si < 0.8) set(x, y, WHT, 60);
      }
      continue;
    }
    const dOut = len * (1 / so - 1), dIn = len * (1 - 1 / si);
    const lit = -(px / ax + py / ay) * 0.7; // -1.4 .. 1.4, top-left is lit
    const th = (BAYER4[(y & 3) * 4 + (x & 3)] + 0.5) / 16;
    let col;
    if (dOut < 1) col = INK;
    else if (dOut < 2) col = BRZ;
    else if (dIn < 1) col = INK;
    else if (dIn < 2) col = G0;
    else if (dIn < 3) col = lit > 0 ? HI : G1;
    else if (dOut < 3) col = lit > 0.2 ? HI : G1;
    else {
      const t = lit * 0.5 + 0.5 + (th - 0.5) * 0.5; // dithered tone pick
      col = t > 0.78 ? G3 : t > 0.45 ? G2 : t > 0.2 ? G1 : G0;
      // a row of beads along the middle of the gold body
      const mid = (dOut + dIn) / 2;
      if (Math.abs(dOut - mid) < 0.75) {
        const ang = Math.atan2(py, px), per = Math.round((ax + ay) * 1.1);
        const k = ((ang + Math.PI) / (2 * Math.PI)) * per;
        if ((k % 3) < 1.3) col = lit > -0.1 ? HI : G2;
        else if ((k % 3) < 2) col = G0;
      }
    }
    set(x, y, col);
  }
  g.putImageData(img, 0, 0);
  c.className = 'wd-frame';
  c.style.cssText = `left:${-(border + pad)}px;top:${-(border + pad)}px;width:${W * P}px;height:${H * P}px`;
  return c;
}

class Wardrobe {
  constructor(root, o) {
    this.o = o;
    this.items = o.items || [];
    this.sel = o.current || 'default';
    this.worn = o.current || 'default';
    injectPanelKit(); // [v35 ui-panels]
    const el = document.createElement('div');
    el.className = 'wd';
    // [v35 ui-panels] the closet is a kit board (wood frame, brass screws, plaque title, red knob), the
    // info card a parchment sheet, the button a painted plank; the mirror frame is painted (mirrorFrame)
    el.innerHTML = `
      <div class="wd-closet pk-board">${pkScrews()}
        <div class="wd-head"><h2 class="pk-plaque">Wardrobe <span class="wd-count"></span></h2>${pkX()}</div>
        <div class="wd-rail"><i class="wd-bar"></i><div class="wd-hangers"></div></div>
        <div class="wd-info pk-sheet"></div>
        <div class="wd-btns"><button class="wd-btn pk-btn go" data-a="wear"></button></div>
      </div>
      <div class="wd-mirror" data-a="mirror"><span class="wd-hint">&lsaquo; drag to turn &rsaquo;</span></div>`;
    el.querySelector('.pk-x').dataset.a = 'close';
    pkWire(el, (n, opt) => o.sfx?.(n, opt));
    root.appendChild(el);
    this.el = el;
    this.$hang = el.querySelector('.wd-hangers');
    this.$info = el.querySelector('.wd-info');
    this.$btn = el.querySelector('.wd-btn');
    this.$mirror = el.querySelector('.wd-mirror');
    el.querySelector('.wd-count').textContent = `${this.items.filter((i) => !i.locked).length}/${this.items.length}`;
    // [v36 ui-boards] never an empty closet: with no outfits the rail holds three bare hangers and a pinned note
    if (!this.items.length) {
      for (let k = 0; k < 3; k++) { const b = document.createElement('span'); b.className = 'wd-hanger bare'; b.appendChild(bareHanger()); this.$hang.appendChild(b); }
      this.$info.innerHTML = '<b>Bare rail</b><span>Trophies earn outfits. Win one and it hangs here.</span>';
      this.$btn.textContent = 'Close'; this.$btn.dataset.a = 'close';
    }
    for (const it of this.items) {
      const b = document.createElement('button');
      b.className = `wd-hanger${it.locked ? ' locked' : ''}${it.isNew ? ' new' : ''}`;
      b.dataset.id = it.id;
      b.title = it.locked ? `Earn: ${it.earn}` : it.name;
      b.appendChild(garment(swatchFor(it.swatch, it.id), it.locked)); // [v36 ui-boards]
      const n = document.createElement('em');
      n.textContent = it.locked ? '???' : it.name;
      b.appendChild(n);
      if (hasSprite('check')) b.insertAdjacentHTML('beforeend', `<span class="wd-tick">${spriteImg('check', 2)}</span>`); // [v35 ui-panels] painted tick (was a ✓ glyph)
      this.$hang.appendChild(b);
    }
    el.addEventListener('click', (e) => this._click(e));
    el.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      if (e.target.closest('[data-a="mirror"]')) { this.drag = { x: e.clientX }; this.$mirror.setPointerCapture?.(e.pointerId); }
    });
    el.addEventListener('pointermove', (e) => { if (this.drag) { this.o.onTurn?.((e.clientX - this.drag.x) * 0.012); this.drag.x = e.clientX; } });
    el.addEventListener('pointerup', () => { this.drag = null; });
    el.addEventListener('wheel', (e) => e.stopPropagation(), { passive: true });
    this._onKey = (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); this.o.onClose?.(); } };
    addEventListener('keydown', this._onKey, true);
    this._layout();
    this._onResize = () => this._layout();
    addEventListener('resize', this._onResize);
    this.render();
  }

  _layout() {
    const vw = innerWidth, vh = innerHeight, wide = vw >= 720 && vw / vh >= 1.05;
    this.el.classList.toggle('wd-narrow', !wide);
    const m = this.$mirror.style;
    if (wide) {
      const w = Math.min(320, vw * 0.3), h = Math.min(vh - 80, w * 1.45);
      Object.assign(m, { left: `${Math.round(vw * 0.66 - w / 2)}px`, top: `${Math.round((vh - h) / 2)}px`, width: `${Math.round(w)}px`, height: `${Math.round(h)}px` });
    } else {
      const h = Math.min(vh * 0.42, 400), w = Math.min(vw - 60, h * 0.72); // [v36 ui-boards] a taller glass above the closet
      Object.assign(m, { left: `${Math.round((vw - w) / 2)}px`, top: '14px', width: `${Math.round(w)}px`, height: `${Math.round(h)}px` });
    }
    // [v35 ui-panels] repaint the gilded frame for the glass size (even CSS sizes keep 2 px art pixels whole)
    const mw = Math.round(parseFloat(m.width) / 2) * 2, mh = Math.round(parseFloat(m.height) / 2) * 2;
    m.width = `${mw}px`; m.height = `${mh}px`;
    this.$mirror.querySelector('.wd-frame')?.remove();
    this.$mirror.prepend(mirrorFrame(mw, mh));
  }

  mirrorRect() { const r = this.$mirror.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }

  setCurrent(id) { this.worn = id; this.render(); }

  render() {
    for (const b of this.$hang.children) {
      b.classList.toggle('on', b.dataset.id === this.sel);
      b.classList.toggle('worn', b.dataset.id === this.worn);
    }
    const it = this.items.find((i) => i.id === this.sel) || this.items[0]; // [v36 ui-boards] an unknown current id still fills the card
    if (!it) return;
    if (this.sel !== it.id) { this.sel = it.id; for (const b of this.$hang.children) b.classList.toggle('on', b.dataset.id === this.sel); }
    this.$info.innerHTML = it.locked
      ? `<b>???</b><span>Earn the trophy <u>${esc(it.earn)}</u>${it.earnDesc ? `: ${esc(it.earnDesc)}` : ''}</span>`
      : `<b>${esc(it.name)}</b><span>${it.id === this.worn ? 'Wearing it. Naturally.' : 'Looking sharp.'}</span>`;
    this.$btn.textContent = it.locked ? 'Locked' : it.id === this.worn ? 'Wearing' : 'Wear this';
    this.$btn.disabled = it.locked || it.id === this.worn;
  }

  _click(e) {
    const t = e.target.closest('[data-a], .wd-hanger');
    if (!t) return;
    e.stopPropagation();
    if (t.classList.contains('wd-hanger')) {
      const id = t.dataset.id, it = this.items.find((i) => i.id === id);
      this.sel = id;
      t.classList.remove('new');
      this.o.sfx?.(it?.locked ? 'error' : 'whoosh', { volume: it?.locked ? 0.25 : 0.3 });
      if (!it?.locked) this.o.onPick?.(id);
      this.render();
    } else if (t.dataset.a === 'wear') {
      if (this.$btn.disabled) return;
      this.o.onWear?.(this.sel);
      this.worn = this.sel;
      this.render();
    } else if (t.dataset.a === 'close') this.o.onClose?.();
  }

  close() {
    removeEventListener('keydown', this._onKey, true);
    removeEventListener('resize', this._onResize);
    this.el.classList.add('wd-out');
    setTimeout(() => this.el.remove(), 260);
  }
}

export function openWardrobe(root, opts = {}) { return new Wardrobe(root || document.body, opts); }
