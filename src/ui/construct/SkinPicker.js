// [v34 skins] Skin picker: painted paper swatch tags hanging on a twine string, one per skin (src/world/skins.js).
// Each tag carries the skin's mini icon and palette swatches; hover floats the skin's name in the menu font, a
// press squashes the tag, a click flings pixel confetti in the skin's colours and the picked tag drops lower with
// a red ink stamp ring. Pixel art only: every piece is drawn per pixel on a canvas and scaled by whole numbers.
//
//   skinPicker(game, { type, value, onPick, px = 2, label })  -> HTMLElement | null  (null: the type has no skins)
//   el.setValue(id)                                             re-hang the tags for another pick
//   mountBuildPicker(bp)                                        Blueprint: the strip over the selected build item
//   mountCardPicker(el, s, game)                                BuildMove card: reskin a placed structure
// Hidden with ?painted=0 (voxel models have no skins).
import { SKINS, skinsFor, skinOf } from '../../world/skins.js';
import { PAINTED_ON } from '../../world/painted.js';
import './skins.css';

const INK = '#2a1a14';
const PAPER = { classic: ['#f6ead0', '#e2cfa8', '#fffaf0'], forest: ['#d8c48e', '#b89a62', '#ece0b0'], berry: ['#fbe0e6', '#e8b4c4', '#fff4f6'] };
const TWINE = ['#c8a070', '#8a6a40'];
const ICON_COLORS = {
  R: '#d8453b', r: '#a82a2a', W: '#f6f2ea', k: '#6a4428', T: '#5ab8b0', t: '#3a8a88', b: '#8a5a34',
  C: '#f6ead0', c: '#d8c8a0', g: '#5a8a3a', G: '#8ac04a', B: '#6a4428', P: '#e85a8a', p: '#a8205a',
};
const TW = 20, TH = 26; // tag art size (without its twine)
const hex = (n) => '#' + n.toString(16).padStart(6, '0');

// one tag: twine loop of `tw` art px, then the paper tag (clipped top corners, grommet hole, icon, swatches)
function drawTag(id, on, tw) {
  const k = SKINS.find((x) => x.id === id) || SKINS[0];
  const [paper, shade, hi] = PAPER[id] || PAPER.classic;
  const cv = document.createElement('canvas');
  cv.width = TW; cv.height = TH + tw;
  const g = cv.getContext('2d');
  const P = (x, y, c) => { g.fillStyle = c; g.fillRect(x, y, 1, 1); };
  // twine: a twisted two-tone cord down to the hole
  for (let y = 0; y < tw + 3; y++) P(9 + (y % 2), y, TWINE[(y >> 1) % 2]);
  const y0 = tw;
  // paper body rows: [x0, x1] per row (clipped corners at the top)
  const rows = [];
  for (let r = 0; r < TH; r++) {
    const cut = Math.max(0, 4 - r);
    rows.push([1 + cut, TW - 2 - cut]);
  }
  rows.forEach(([a, b], r) => {
    for (let x = a; x <= b; x++) {
      const edge = x === a || x === b || r === 0 || r === TH - 1;
      let c = edge ? INK : paper;
      if (!edge && r >= TH - 4 && (x + r) % 2 === 0) c = shade; // dithered bottom shade
      if (!edge && x === b - 1 && r > 2) c = shade; // right edge shade
      if (!edge && r === 1 && x > a + 1 && x < b - 1) c = hi; // top highlight
      P(x, y0 + r, c);
    }
  });
  // grommet: brass ring round a punched hole
  for (const [x, y] of [[8, 2], [9, 1], [10, 1], [11, 2], [8, 3], [11, 3], [9, 4], [10, 4]]) P(x, y0 + y, '#c8a040');
  P(9, y0 + 2, INK); P(10, y0 + 2, INK); P(9, y0 + 3, INK); P(10, y0 + 3, '#5a3a20');
  P(9, y0 + 1, '#f0d070');
  // the skin's icon (10 x 10)
  k.icon.forEach((row, y) => [...row].forEach((ch, x) => { const c = ICON_COLORS[ch]; if (c) P(5 + x, y0 + 7 + y, c); }));
  // palette swatches: four painted chips under the icon
  k.palette.slice(0, 4).forEach((c, i) => {
    for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) P(3 + i * 4 + x, y0 + 19 + y, y === 2 ? shade : hex(c));
  });
  // picked: a red ink stamp ring round the icon (a little broken, like a real stamp)
  if (on) {
    const R = '#c8302a';
    for (let x = 4; x <= 15; x++) { if (x % 5 !== 2) P(x, y0 + 6, R); if (x % 4 !== 1) P(x, y0 + 17, R); }
    for (let y = 7; y <= 16; y++) { if (y % 6 !== 3) P(3, y0 + y, R); if (y % 5 !== 0) P(16, y0 + y, R); }
  }
  return cv;
}

// the twine the tags hang on: sagging between two brass pins
function drawRope(w) {
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = 8;
  const g = cv.getContext('2d');
  const P = (x, y, c) => { g.fillStyle = c; g.fillRect(x, y, 1, 1); };
  for (let x = 2; x < w - 2; x++) {
    const y = ropeY(x, w);
    P(x, y, TWINE[(x >> 1) % 2]);
    if (x % 3 === 0) P(x, y + 1, TWINE[1]);
  }
  for (const x of [1, w - 3]) { P(x, 1, '#f0d070'); P(x + 1, 1, '#c8a040'); P(x, 2, '#c8a040'); P(x + 1, 2, '#8a6a20'); }
  return cv;
}
function ropeY(x, w) { const u = (x - w / 2) / (w / 2); return Math.round(2 + 3 * (1 - u * u)); }

/** a strip of skin tags for `type` (null if it has no skins or painted models are off) */
export function skinPicker(game, { type, value, onPick, px = 2, label = '' } = {}) {
  const ids = skinsFor(type);
  if (!PAINTED_ON || ids.length < 2) return null;
  const gap = 24, W = ids.length * gap + 10;
  const el = document.createElement('div');
  el.className = 'skp';
  el.style.setProperty('--px', px + 'px');
  el.style.width = W * px + 'px';
  el.style.height = (8 + TH + 8) * px + 'px';
  const rope = drawRope(W);
  rope.className = 'skp-rope';
  rope.style.width = W * px + 'px';
  el.appendChild(rope);
  if (label) { const l = document.createElement('span'); l.className = 'skp-title'; l.textContent = label; el.appendChild(l); }
  const tags = ids.map((id, i) => {
    const x = 5 + gap * i + gap / 2;
    const t = document.createElement('button');
    t.className = 'skp-tag';
    t.type = 'button';
    t.dataset.skin = id;
    t.style.left = (x - TW / 2) * px + 'px';
    t.style.top = (ropeY(x, W) + 1) * px + 'px';
    t.style.animationDelay = `${-i * 0.7}s`;
    const inner = document.createElement('span');
    inner.className = 'skp-in';
    t.appendChild(inner);
    const lab = document.createElement('span');
    lab.className = 'skp-lab';
    lab.textContent = (SKINS.find((k) => k.id === id) || {}).label || id;
    t.appendChild(lab);
    t.addEventListener('pointerdown', (e) => e.stopPropagation());
    t.addEventListener('pointerenter', () => { game?.audio?.play?.('paper', { volume: 0.12, pitch: 1.5 + i * 0.1 }); t.classList.remove('wig'); void t.offsetWidth; t.classList.add('wig'); });
    t.addEventListener('click', (e) => {
      e.stopPropagation();
      burst(el, t, id, px);
      inner.classList.remove('press'); void inner.offsetWidth; inner.classList.add('press');
      game?.audio?.play?.('tag', { volume: 0.4 });
      if (id !== el.value) { el.setValue(id); onPick?.(id); }
    });
    el.appendChild(t);
    return t;
  });
  el.value = null;
  el.setValue = (v) => {
    el.value = v;
    tags.forEach((t) => {
      const on = t.dataset.skin === v;
      t.classList.toggle('on', on);
      const cv = drawTag(t.dataset.skin, on, on ? 7 : 3);
      cv.style.width = cv.width * px + 'px';
      cv.style.height = cv.height * px + 'px';
      const inner = t.firstChild;
      inner.replaceChildren(cv);
    });
  };
  el.setValue(ids.includes(value) ? value : ids[0]);
  return el;
}

// pixel confetti in the skin's colours, flung out of the tag
function burst(host, tag, id, px) {
  const k = SKINS.find((x) => x.id === id) || SKINS[0];
  const cx = tag.offsetLeft + tag.offsetWidth / 2, cy = tag.offsetTop + tag.offsetHeight * 0.6;
  for (let i = 0; i < 10; i++) {
    const d = document.createElement('i');
    d.className = 'skp-bit';
    const a = (i / 10) * Math.PI * 2 + Math.random() * 0.4;
    const r = (10 + Math.random() * 10) * px;
    d.style.left = cx + 'px';
    d.style.top = cy + 'px';
    d.style.setProperty('--dx', Math.round(Math.cos(a) * r) + 'px');
    d.style.setProperty('--dy', Math.round(Math.sin(a) * r - 6 * px) + 'px');
    d.style.background = hex(k.palette[i % k.palette.length]);
    host.appendChild(d);
    setTimeout(() => d.remove(), 520);
  }
}

/** Blueprint (build menu): the strip hangs over the selected build item while a skinned type is the tool */
export function mountBuildPicker(bp) {
  const game = bp.game, tool = game.tool;
  bp.el?.querySelector('.skp-float')?.remove();
  bp._skpType = tool?.kind === 'build' ? tool.type : null; // Blueprint.update re-mounts when the tool changes
  if (!bp.el || tool?.kind !== 'build' || skinsFor(tool.type).length < 2 || !PAINTED_ON) return;
  const type = tool.type;
  const pick = (game.state.skinPick ||= {});
  const el = skinPicker(game, {
    type, value: pick[type] || 'classic', px: 2, label: 'SKIN',
    onPick: (id) => { pick[type] = id; game.emit?.('skinPick', { type, id }); },
  });
  if (!el) return;
  const wrap = document.createElement('div');
  wrap.className = 'skp-float';
  wrap.appendChild(el);
  bp.el.appendChild(wrap);
  const place = () => {
    const item = bp.el?.querySelector('.bp-item.sel'), sheet = bp.el?.querySelector('.bp-sheet');
    if (!item || !sheet || !wrap.isConnected) return;
    const r = item.getBoundingClientRect(), sr = sheet.getBoundingClientRect();
    const w = el.offsetWidth;
    const x = Math.max(8, Math.min(window.innerWidth - w - 8, r.left + r.width / 2 - w / 2));
    wrap.style.left = Math.round(x) + 'px';
    wrap.style.top = Math.round(sr.top - el.offsetHeight - 4) + 'px';
  };
  place();
  requestAnimationFrame(place);
  bp._skpPlace = place;
  const items = bp.el.querySelector('.bp-items');
  if (items && !items._skp) { items._skp = true; items.addEventListener('scroll', () => bp._skpPlace?.(), { passive: true }); }
}

/** BuildMove card: a row of tags under the buttons; a pick reskins the placed structure live */
export function mountCardPicker(card, s, game) {
  if (!card || !s || skinsFor(s.type).length < 2 || !PAINTED_ON) return;
  const el = skinPicker(game, {
    type: s.type, value: skinOf(s), px: 2,
    onPick: (id) => {
      if (game.structures?.setSkin?.(s, id)) (game.state.skinPick ||= {})[s.type] = id;
    },
  });
  if (!el) return;
  const row = document.createElement('div');
  row.className = 'skp-row';
  const h = document.createElement('b');
  h.textContent = 'SKIN';
  row.appendChild(h);
  row.appendChild(el);
  const tip = card.querySelector('.bm-tip');
  card.insertBefore(row, tip || null);
}
