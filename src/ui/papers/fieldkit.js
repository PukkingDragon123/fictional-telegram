// [v36 ui-papers] Field-card kit: the parts the little paper cards are built from
// (building sheet, crop / nest / hutch / bowl / bug-hotel cards, discovery, confirm).
// Everything is a physical pixel-art object, never a web box:
//   fkBtn(kind, label, { id, icon, attrs, size })  painted wooden plank button (HTML string);
//                                                 fkWire(root, sfx) paints + wires every one under root
//   fkRelabel(btn, label, kind?)                  repaint a plank (e.g. the Sell -> "Sure?" stamp)
//   fkHead({ icon, title, sub, kicker })          icon in a wooden specimen frame + title + blurb
//   fkTags([{ icon, value, label, gauge, tone }]) pinned manila luggage tags (stats)
//   fkGauge(frac, { tone, cells })                segmented pixel gauge in an ink frame
//   fkSlots(items, cap, { sketch, label })        cubbies: real sprites, empty ones drawn in pencil
//   fkNote({ sketch, title, text })               pinned sticky note with a pencil doodle (empty states)
//   sketchURL(spriteName, scale)                  a sprite redrawn as a graphite pencil sketch
// Text sizes are the font's crisp sizes: 21 px (1 font px = 1 screen px) and 42 px (2).
import './fieldkit.css';
import { hasSprite, spriteCanvas, spriteImg } from '../sprites.js';
import { INK, FONTS, text as bmText, measure, wood, WOOD } from '../titleArt.js';
import { texelPx, artCanvas, blit, trackDpr } from '../pxCrisp.js';
import { deco, injectPaperCSS } from '../paper.js';
import { frameStyle, injectFrameCSS } from '../frames.js';

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const ico = (n, s = 2) => (n && hasSprite(n) ? spriteImg(n, s) : '');

// ------------------------------------------------------------------ painted plank buttons
const KINDS = {
  go: { wood: WOOD.green, lip: '#2f6a2c', lipD: '#1d4a1a', fill: '#fff8e2', shade: '#dff2c0' },
  sell: { wood: WOOD.red, lip: '#7e2a1c', lipD: '#561810', fill: '#fff4dc', shade: '#ffd2b4' },
  wood: { wood: undefined, lip: '#6a3c1c', lipD: '#46260e', fill: '#fff4dc', shade: '#f2d6a2' },
  brass: { wood: WOOD.gold, lip: '#8a5a14', lipD: '#5a3a08', fill: '#fffbe8', shade: '#fff0a8' },
  blue: { wood: WOOD.blue, lip: '#2c4a78', lipD: '#1c3050', fill: '#f4f8ff', shade: '#cfe0ff' },
  dark: { wood: WOOD.dark, lip: '#3a2214', lipD: '#24140a', fill: '#fff4dc', shade: '#e8c890' },
};
const SIZE = {
  l: { padX: 5, padY: 3, gap: 3, thick: 3, sh: 2, nails: true },
  s: { padX: 3, padY: 2, gap: 2, thick: 2, sh: 1, nails: false },
};
const seedOf = (s) => { let h = 7; for (const ch of String(s)) h = (h * 31 + ch.charCodeAt(0)) % 997; return h; };

function paintPlank(kind, label, icon, size, down) {
  const K = KINDS[kind] || KINDS.wood, S = SIZE[size] || SIZE.l;
  const str = String(label || '').toUpperCase();
  const bm = str ? measure(FONTS.big, str) : { w: 0, h: 0 };
  const ic = icon && hasSprite(icon) ? spriteCanvas(icon, 1) : null;
  const iw = ic ? ic.width : 0, ih = ic ? ic.height : 0;
  const tw = str ? bm.w + 2 : 0, th = str ? bm.h + 3 : 0;
  const innerH = Math.max(th, ih, 11);
  const faceH = innerH + S.padY * 2;
  const nailW = S.nails ? 4 : 0;
  const W = 1 + S.padX + nailW + iw + (iw && tw ? S.gap : 0) + tw + nailW + S.padX + 1;
  const lip = down ? 1 : S.thick, oy = down ? S.thick - 1 : 0;
  const h = faceH + lip + 2;
  const { c, g } = artCanvas(W + S.sh, faceH + S.thick + 2 + S.sh);
  const inside = (x, y) => x >= 0 && y >= 0 && x < W && y < h && !((x === 0 || x === W - 1) && (y === 0 || y === h - 1));
  g.fillStyle = 'rgba(28,10,4,.4)';
  const so = down ? 1 : S.sh;
  for (let y = 0; y < h; y++) for (let x = 0; x < W; x++) if (inside(x, y)) g.fillRect(x + so, y + oy + so, 1, 1);
  g.fillStyle = INK;
  for (let y = 0; y < h; y++) for (let x = 0; x < W; x++) if (inside(x, y)) g.fillRect(x, y + oy, 1, 1);
  const fy = oy + 1;
  wood(g, 1, fy, W - 2, faceH, seedOf(str) + seedOf(kind), K.wood);
  const Wd = K.wood || { light: [206, 146, 88], dark: [122, 72, 38] };
  g.fillStyle = `rgb(${Wd.light})`; g.fillRect(1, fy, W - 2, 1); g.fillRect(1, fy, 1, faceH - 1);
  g.fillStyle = 'rgba(255,255,255,.3)'; g.fillRect(2, fy, W - 5, 1);
  g.fillStyle = `rgb(${Wd.dark})`; g.fillRect(W - 2, fy + 1, 1, faceH - 1);
  g.fillStyle = INK;
  g.fillRect(1, fy, 1, 1); g.fillRect(W - 2, fy, 1, 1); g.fillRect(1, oy + h - 2, 1, 1); g.fillRect(W - 2, oy + h - 2, 1, 1);
  // lip (the plank's thickness)
  const ly = fy + faceH;
  g.fillStyle = K.lip; g.fillRect(2, ly, W - 4, lip);
  g.fillStyle = K.lipD; if (lip > 1) g.fillRect(2, ly + lip - 1, W - 4, 1);
  g.fillStyle = 'rgba(255,255,255,.2)'; g.fillRect(2, ly, W - 4, 1);
  // nails, one each end
  if (S.nails) {
    const ny = fy + Math.floor(faceH / 2) - 1;
    for (const nx of [1 + S.padX - 1, W - 2 - S.padX - 1]) {
      g.fillStyle = INK; g.fillRect(nx, ny, 3, 3);
      g.fillStyle = '#e4e8ee'; g.fillRect(nx, ny, 2, 2);
      g.fillStyle = '#8a909e'; g.fillRect(nx + 1, ny + 1, 1, 1);
    }
  }
  let x = 1 + S.padX + nailW;
  if (ic) {
    const iy = fy + S.padY + Math.floor((innerH - ih) / 2);
    // a 1 texel drop under the icon so it sits on the wood
    g.globalAlpha = 0.35; g.globalCompositeOperation = 'source-over';
    const sh = document.createElement('canvas'); sh.width = iw; sh.height = ih;
    const sg = sh.getContext('2d'); sg.drawImage(ic, 0, 0); sg.globalCompositeOperation = 'source-in'; sg.fillStyle = '#1a0a04'; sg.fillRect(0, 0, iw, ih);
    g.drawImage(sh, x + 1, iy + 1); g.globalAlpha = 1;
    g.drawImage(ic, x, iy);
    x += iw + (tw ? S.gap : 0);
  }
  if (str) {
    const ty = fy + S.padY + Math.floor((innerH - th) / 2) + 1;
    bmText(g, FONTS.big, str, x + 1, ty, { fill: K.fill, shade: K.shade, ink: INK, split: 0.55, drop: 1 });
  }
  return c;
}

/** HTML for a plank button; fkWire() paints it. kind: go | sell | wood | brass | blue | dark */
export function fkBtn(kind, label, { id = '', icon = '', attrs = '', size = 'l', cls = '' } = {}) {
  return `<button type="button" class="fk-btn fk-${kind} ${cls}"${id ? ` id="${id}"` : ''} data-fk="${kind}" data-fk-size="${size}" data-fk-label="${esc(label)}" data-fk-icon="${esc(icon)}" aria-label="${esc(label)}" ${attrs}><span class="fk-art" aria-hidden="true"><canvas class="fk-up"></canvas><canvas class="fk-dn"></canvas></span></button>`;
}
function paintBtn(b) {
  const kind = b.dataset.fk, size = b.dataset.fkSize || 'l', label = b.dataset.fkLabel || '', icon = b.dataset.fkIcon || '';
  const t = texelPx(2);
  blit(paintPlank(kind, label, icon, size, false), t, b.querySelector('.fk-up'));
  blit(paintPlank(kind, label, icon, size, true), t, b.querySelector('.fk-dn'));
  b.style.setProperty('--fk-t', `${t}px`);
}
/** paint + wire every plank under root (idempotent). sfx(name, opts) is optional */
export function fkWire(root, sfx) {
  if (!root) return;
  injectPaperCSS(); injectFrameCSS();
  root.querySelectorAll('.fk-btn').forEach((b) => {
    paintBtn(b);
    if (b._fk) return;
    b._fk = 1;
    const down = (on) => b.classList.toggle('is-down', on && !b.disabled);
    b.addEventListener('pointerdown', (e) => { if (e.button === 0 || e.pointerType !== 'mouse') down(true); });
    for (const ev of ['pointerup', 'pointercancel', 'pointerleave', 'blur']) b.addEventListener(ev, () => down(false));
    b.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse' && !b.disabled) { try { sfx?.('hover', { volume: 0.18, pitch: 0.9 + Math.random() * 0.25 }); } catch { /* optional */ } } });
    b.addEventListener('click', () => { b.classList.remove('fk-pop'); void b.offsetWidth; b.classList.add('fk-pop'); });
    let seen = false;
    trackDpr(() => { if (b.isConnected) { seen = true; paintBtn(b); return true; } return !seen; });
  });
}
/** repaint a plank with a new label (and optionally kind / icon) */
export function fkRelabel(b, label, kind, icon) {
  if (!b) return;
  b.dataset.fkLabel = label; b.setAttribute('aria-label', label);
  if (kind) { b.classList.remove(`fk-${b.dataset.fk}`); b.dataset.fk = kind; b.classList.add(`fk-${kind}`); }
  if (icon != null) b.dataset.fkIcon = icon;
  paintBtn(b);
}

// ------------------------------------------------------------------ pencil sketch of a sprite
const sketchCache = new Map();
/** the sprite (name) or a canvas redrawn as a graphite pencil sketch (outline + hatching), as a data URL at `scale` */
export function sketchURL(name, scale = 2, ink = [62, 58, 80]) {
  const key = typeof name === 'string' ? `${name}|${scale}|${ink}` : null;
  if (key && sketchCache.has(key)) return sketchCache.get(key);
  if (typeof name === 'string' && !hasSprite(name)) return '';
  const src = typeof name === 'string' ? spriteCanvas(name, 1) : name, w = src.width, h = src.height;
  const d = src.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data;
  const A = (x, y) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : d[(y * w + x) * 4 + 3]);
  const L = (x, y) => { const i = (y * w + x) * 4; return (d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11) / 255; };
  const c = document.createElement('canvas'); c.width = w * scale; c.height = h * scale;
  const g = c.getContext('2d');
  const put = (x, y, a) => { g.fillStyle = `rgba(${ink[0]},${ink[1]},${ink[2]},${a})`; g.fillRect(x * scale, y * scale, scale, scale); };
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (A(x, y) < 128) continue;
    const edge = A(x - 1, y) < 128 || A(x + 1, y) < 128 || A(x, y - 1) < 128 || A(x, y + 1) < 128;
    const l = L(x, y);
    if (edge) { if ((x * 7 + y * 3) % 11 !== 0) put(x, y, 1); continue; } // a skipped pixel here and there: a pencil line
    if (l < 0.26) put(x, y, 0.85);
    else if (l < 0.5 && (x + y) % 2 === 0) put(x, y, 0.55);
    else if ((x - y + 64) % 3 === 0) put(x, y, 0.35);
  }
  const url = c.toDataURL();
  if (key) sketchCache.set(key, url);
  return url;
}
export const sketchImg = (name, scale = 2, cls = '') => {
  const u = sketchURL(name, scale);
  return u ? `<img class="fk-sketch ${cls}" src="${u}" alt="" draggable="false">` : '';
};

// ------------------------------------------------------------------ header, tags, gauges
/** header: the icon in a wooden specimen frame + title + blurb. icon: HTML */
export function fkHead({ icon = '', title = '', sub = '', kicker = '', tag = '' } = {}) {
  injectFrameCSS();
  const long = String(title).length > 15;
  return `<div class="fk-head">
    <div class="fk-frame" style="${frameStyle('wood', 2)}"><div class="fk-mat">${icon}</div></div>
    <div class="fk-ht">${kicker ? `<div class="fk-kicker">${kicker}</div>` : ''}<h2 class="fk-title${long ? ' fk-long' : ''}">${esc(title)}</h2>${sub ? `<p class="fk-sub">${sub}</p>` : ''}${tag}</div>
  </div>`;
}
/** segmented gauge; frac 0..1 */
export function fkGauge(frac, { tone = 'green', cells = 10 } = {}) {
  const n = Math.max(0, Math.min(cells, Math.round((+frac || 0) * cells)));
  return `<span class="fk-gauge fk-g-${tone}" role="img" aria-label="${Math.round((+frac || 0) * 100)}%">${Array.from({ length: cells }, (_, i) => `<i class="${i < n ? 'on' : ''}" style="--i:${i}"></i>`).join('')}</span>`;
}
/** pinned manila tags. stat: { icon, value, label, gauge?: frac, tone?, sub? } */
export function fkTags(stats, { pin = true } = {}) {
  const list = stats.filter(Boolean);
  if (!list.length) return '';
  return `<div class="fk-tags">${list.map((s, i) => `<div class="fk-tagw${pin ? '' : ' fk-nopin'}" style="--d:${120 + i * 70}ms">
      <div class="fk-tag paper paper--cream${s.tone ? ` fk-t-${s.tone}` : ''}">
        <span class="fk-hole"></span>
        <div class="fk-tv">${s.icon ? `<span class="fk-ti">${s.icon}</span>` : ''}<b>${s.value}</b></div>
        ${s.gauge != null ? fkGauge(s.gauge, { tone: s.gtone || (s.gauge < 0.34 ? 'red' : s.gauge < 0.67 ? 'gold' : 'green'), cells: 8 }) : ''}
        <div class="fk-tl">${esc(s.label)}</div>
        ${s.sub ? `<div class="fk-ts">${s.sub}</div>` : ''}
      </div></div>`).join('')}</div>`;
}

/** cubbies: items [{ html, name, cls }] up to cap; empty cubbies show the pencil sketch */
export function fkSlots(items, cap, { sketch = '', label = '' } = {}) {
  injectFrameCSS();
  const n = Math.max(cap, items.length);
  const cells = Array.from({ length: n }, (_, i) => {
    const it = items[i];
    if (it) return `<div class="fk-slot ${it.cls || ''}" style="--d:${i * 60}ms"><div class="fk-cub">${it.html}</div>${it.name ? `<span class="fk-sn">${it.name}</span>` : ''}</div>`;
    return `<div class="fk-slot fk-empty" style="--d:${i * 60}ms"><div class="fk-cub">${sketch ? sketchImg(sketch, 2) : ''}</div><span class="fk-sn">${label ? esc(label) : '&nbsp;'}</span></div>`;
  }).join('');
  return `<div class="fk-slots">${cells}</div>`;
}

/** an empty state: a taped sticky note with a pencil doodle and a line in pencil */
export function fkNote({ sketch = '', art = '', title = '', text = '', tone = 'sticky', mini = false } = {}) {
  return `<div class="fk-notew${mini ? ' fk-mini' : ''}"><div class="fk-note paper paper--${tone}">
      ${deco('tape', { variant: 'plain', w: 22, cls: 'fk-ntape', rot: -4 })}
      <div class="fk-doodle">${art || (sketch ? sketchImg(sketch, mini ? 2 : 3) : '')}</div>
      <div class="fk-nt">${title ? `<b>${esc(title)}</b>` : ''}${text ? `<span>${text}</span>` : ''}</div>
    </div></div>`;
}

/** a hand-inked ruled divider with a word in the middle */
export const fkRule = (word = '') => `<div class="fk-rule"><i></i>${word ? `<span>${esc(word)}</span><i></i>` : ''}</div>`;

/** an action row of planks */
export const fkActs = (html) => `<div class="fk-acts">${html}</div>`;
