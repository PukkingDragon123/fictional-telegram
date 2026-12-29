// [v36 desk3d] The nightly report as a 3D scene: Reynard's desk at night.
//
// The flat BOOKS.EXE form (src/ui/HomePC.js) is replaced by the desk itself. The camera sits over
// the desk in Reynard's room (src/entities/bedroomScene.js + foxOffice.js), his chair rolled back to
// the side so the desk is clear:
//   - the CRT shows the headline (net, grade, coins); click it to flip to the trend lines
//   - the LEDGER: click -> it lifts to you and opens; the pages are written in ink (money in / out,
//     the day in numbers, resort & crew, the last days); click a page to flip it (every day on the
//     books is in there, newest last)
//   - the COIN JAR: click -> the day's takings pour in, the spending flies out, the tag counts
//   - the CLIPBOARD: today's rating, bears and the reviews (several sheets)
//   - the NOTEPAD: the fish count, in tally marks
//   - the LAMP: lights out (the evening -> bed, the same flow as "Go to bed") / get up (a visit)
// Hover lifts and outlines a thing and floats its name; click outside or Esc puts it back.
//
// Same API as openHomePC (src/game/ext/homePC.js session() swaps it in when DESK3D.enabled):
//   const d = openDeskReport(sys, { mode: 'evening' | 'visit', history, index, sfx, onBed, onClose })
//   d.highlight(key, sec) / d.glitch(k) / d.update(dt) / d.onDown(e) -> bool / d.close() -> Promise / d.destroy()
import * as THREE from 'three';
import { VoxelModel } from '../../core/voxel.js';
import { pxTextBuf, pxTextCanvas, pxMeasure, pxWrap } from '../../ui/kinetic/pxfont.js';
import { hasSprite, spriteCanvas } from '../../ui/sprites.js';
import { OFFICE } from '../../entities/foxOffice.js';

/** false -> the old 2D BOOKS.EXE report */
export const DESK3D = { enabled: true, v37: true }; // [v37 desk] v37: Closing the Books (desk37.js); false -> the v36 desk

const TX = 0.0024; // world size of one page texel at design scale (= one low-res pixel in the desk view)
const VS = 0.012; // voxel size of the desk props (5 texels)
const PITCH = 45 * Math.PI / 180;
const PW = 140, PH = 180; // ledger page, texels
const CW = 140, CH = 196; // clipboard sheet
const NW = 96, NH = 112; // notepad sheet
const TW = 56, TH = 36; // coin-jar tag
const SW = 124, SH = 74; // CRT canvas (foreshortened by the 45 degree view: ~1 texel per pixel)

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const fmt = (n) => Math.round(+n || 0).toLocaleString('en-US');
const sgn = (n) => (n > 0 ? '+' : n < 0 ? '-' : '') + fmt(Math.abs(n));
const ease = (k) => 1 - (1 - k) ** 3;
const easeIO = (k) => (k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2);
const WD3 = (w) => String(w || '').slice(0, 3).toUpperCase();
function hsh(x, y, s = 0) {
  let h = (x * 374761393 + y * 668265263 + s * 1274126177) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
const rgbOf = (h) => [(h >> 16) & 255, (h >> 8) & 255, h & 255];

// ------------------------------------------------------------------ painting helpers (canvas 2D, hard pixels)
const INK = '#23305a', RED = '#b0302a', GREEN = '#2f6a34', PENCIL = '#5e5a66', GOLD = '#c8962a';
function cv(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.imageSmoothingEnabled = false; return [c, g]; }
function tex(c) {
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
/** pixel text; y = top of the capitals. align 'left' | 'right' | 'center' around x. Returns the width. */
function txt(g, s, x, y, o = {}) {
  s = String(s ?? '');
  if (!s) return 0;
  const b = pxTextBuf(s, { font: o.font || 'script', color: o.color || INK, outline: o.outline, maxW: o.maxW, maxLines: o.maxLines, lineH: o.lineH, align: o.wrapAlign });
  const dx = o.align === 'right' ? x - b.w : o.align === 'center' ? x - (b.w >> 1) : x;
  g.drawImage(b.toCanvas(), Math.round(dx), Math.round(y) - 2);
  return b.w;
}
const tw = (s, font = 'script') => pxMeasure(String(s), font) + (font === 'script' ? 3 : 0);
function px(g, x, y, c, w = 1, h = 1) { g.fillStyle = c; g.fillRect(x | 0, y | 0, w, h); }
// a hand-drawn pen line: 1 px with the odd 1 px wobble
function penLine(g, x0, y, x1, c, seed = 1) {
  g.fillStyle = c;
  let dy = 0;
  for (let x = x0; x <= x1; x++) { if (hsh(x, seed, 3) < 0.07) dy = dy ? 0 : (hsh(x, seed, 5) < 0.5 ? -1 : 1); g.fillRect(x, y + dy, 1, 1); }
}
function bres(g, x0, y0, x1, y1, c) {
  x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
  const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
  let e = dx + dy; g.fillStyle = c;
  for (let n = 0; n < 600; n++) { g.fillRect(x0, y0, 1, 1); if (x0 === x1 && y0 === y1) break; const e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
}
// a pen loop around a number (hand-circled): a pixel ellipse with a small overshoot tail
function penLoop(g, cx, cy, rx, ry, c) {
  g.fillStyle = c;
  let last = null;
  for (let i = 0; i <= 140; i++) {
    const a = (i / 128) * Math.PI * 2 - 0.4, w = 1 + (i > 128 ? 0.1 : 0);
    const x = Math.round(cx + Math.cos(a) * rx * w), y = Math.round(cy + Math.sin(a) * ry * w + (i > 120 ? -1 : 0));
    const k = `${x},${y}`;
    if (k !== last) g.fillRect(x, y, 1, 1);
    last = k;
  }
}
// pixel star: 11 x 10 (filled 0..1: left part filled)
const STAR = [
  '.....#.....',
  '....###....',
  '....###....',
  '###########',
  '.#########.',
  '..#######..',
  '..#######..',
  '.####.####.',
  '.###...###.',
  '##.......##',
];
function star(g, x, y, fill, big = true) {
  const S = big ? STAR : ['..#..', '.###.', '#####', '.###.', '##.##'];
  const w = S[0].length;
  const isIn = (i, j) => S[j]?.[i] === '#';
  for (let j = 0; j < S.length; j++) for (let i = 0; i < w; i++) {
    if (!isIn(i, j)) continue;
    const edge = !isIn(i - 1, j) || !isIn(i + 1, j) || !isIn(i, j - 1) || !isIn(i, j + 1);
    const on = i < fill * w;
    const c = edge && big ? '#6a4210' : on ? (j < 4 && i < w / 2 && big ? '#fff3a0' : '#f0b828') : '#e2d4b0';
    px(g, x + i, y + j, edge && !big ? (on ? '#c88a18' : '#bfae8a') : c);
  }
}
function stars(g, x, y, v, big = true) {
  const w = big ? 12 : 6;
  for (let i = 0; i < 5; i++) star(g, x + i * w, y, clamp(v - i, 0, 1), big);
  return 5 * w;
}
// paper: base + fibres + stepped edge darkening + optional rulings; returns g
function paperBG(g, w, h, o = {}) {
  const base = rgbOf(o.base ?? 0xf1e6c6), dark = rgbOf(o.dark ?? 0xe2d2a8), light = rgbOf(o.light ?? 0xfbf3dc), edge = rgbOf(o.edge ?? 0xd8c494);
  const rule = o.rule != null ? rgbOf(o.rule) : null, mg = o.margin != null ? rgbOf(o.margin) : null;
  const id = g.createImageData(w, h), d = id.data;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let c = base;
    const r = hsh(x, y, o.seed || 1);
    if (r < 0.04) c = dark; else if (r > 0.975) c = light;
    if (rule && y >= (o.ruleY0 ?? 30) && (y - (o.ruleY0 ?? 30)) % (o.ruleStep ?? 14) === 0 && hsh(x, y, 9) > 0.08) c = rule;
    if (mg && (x === o.marginX || x === o.marginX + 2) && y > 2 && y < h - 2) c = mg;
    if (o.colX && o.colX.includes(x) && y >= (o.ruleY0 ?? 30) - 14 && hsh(x, y, 11) > 0.1) c = rule;
    const ed = Math.min(x, y, w - 1 - x, h - 1 - y);
    if (ed === 0 || (ed === 1 && hsh(x, y, 4) < 0.5)) c = edge;
    if (o.gutter != null) { const gd = Math.abs(x - o.gutter); if (gd < 2) c = edge; else if (gd < 5 && (x + y) % 2 === 0) c = dark; }
    const i = (y * w + x) * 4;
    d[i] = c[0]; d[i + 1] = c[1]; d[i + 2] = c[2]; d[i + 3] = 255;
  }
  g.putImageData(id, 0, 0);
  return g;
}
// half-size copy for the desk (rest scale 0.5): the darkest pixel of each 2x2 block (text stays as scribble lines)
function halfCanvas(src) {
  const w = src.width >> 1, h = src.height >> 1;
  const s = src.getContext('2d').getImageData(0, 0, src.width, src.height).data;
  const [c, g] = cv(w, h);
  const id = g.createImageData(w, h), d = id.data;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let best = -1, bl = 1e9;
    for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) {
      const k = ((y * 2 + j) * src.width + x * 2 + i) * 4;
      const l = s[k] * 0.3 + s[k + 1] * 0.59 + s[k + 2] * 0.11;
      if (l < bl) { bl = l; best = k; }
    }
    const o = (y * w + x) * 4;
    d[o] = s[best]; d[o + 1] = s[best + 1]; d[o + 2] = s[best + 2]; d[o + 3] = 255;
  }
  g.putImageData(id, 0, 0);
  return c;
}
function icon(g, name, x, y) {
  if (!name || !hasSprite(name)) return 0;
  try { const s = spriteCanvas(name, 1); g.drawImage(s, Math.round(x), Math.round(y)); return s.width; } catch { return 0; }
}

// ------------------------------------------------------------------ the pages
function ledgerSpreads(H) {
  const out = [];
  H.forEach((e, i) => { out.push({ kind: 'money', e, i }); out.push({ kind: 'day', e, i }); });
  if (H.length) out.push({ kind: 'trend' });
  return out;
}
function paintLedgerPage(sp, side, H, po = {}) { // [v37 desk] po.paperOnly: the ruled paper alone; po.noGrade: an empty pencilled GRADE box
  const [c, g] = cv(PW, PH);
  const left = side === 'L';
  paperBG(g, PW, PH, { base: 0xeef0d4, dark: 0xdfe2bf, light: 0xf8f9e6, edge: 0xc8cc9c, rule: 0xa9c79c, ruleY0: 34, ruleStep: 14, margin: 0xd88878, marginX: left ? 14 : 10, colX: [PW - 46], gutter: left ? PW - 1 : 0, seed: left ? 3 : 5 });
  const X0 = left ? 20 : 16, X1 = PW - 8;
  if (po.paperOnly) return c; // [v37 desk]
  if (!sp) { // the blank end paper
    for (let y = 40; y < PH - 20; y += 9) for (let x = 24; x < PW - 20; x++) if (hsh(x, y, 2) < 0.18) px(g, x, y, '#dfe2bf');
    return c;
  }
  const e = sp.e;
  const head = (s, col = INK) => { txt(g, s, X0, 8, { font: 'alagard', color: col }); penLine(g, X0, 23, X1 - 4, col, s.length); };
  const row = (y, label, val, col = INK, ic = null) => {
    const x = X0; void ic; // handwritten: no icons in the rows
    const vw = val != null ? tw(val) : 0;
    txt(g, label, x, y, { maxW: Math.max(20, X1 - vw - 3 - x), maxLines: 1 });
    if (val != null) txt(g, val, X1, y, { align: 'right', color: col });
  };
  const L0 = 25; // first written line (cap top), lines every 14 (sitting on the rulings)
  const lineY = (i) => L0 + i * 14;
  if (sp.kind === 'money') {
    if (left) {
      head(`Day ${e.d} ${WD3(e.wd)}`);
      txt(g, 'MONEY IN', X0, lineY(0) + 1, { font: 'bold', color: GREEN });
      const ins = (e.inc || []).filter((x) => x.v > 0).sort((a, b) => b.v - a.v);
      let i = 1;
      for (const x of ins.slice(0, 8)) row(lineY(i++), x.label, `+${fmt(x.v)}`, GREEN, x.icon);
      if (!ins.length) { txt(g, e.off ? 'Day off. Closed.' : 'Not one coin.', X0 + 4, lineY(1) + 2, { color: PENCIL }); i = 2; }
      const ty = lineY(Math.max(i, 2)) + 3;
      penLine(g, PW - 52, ty - 4, X1, INK, 7);
      txt(g, 'total', X0 + 4, ty, { color: PENCIL });
      txt(g, e.inTotal ? `+${fmt(e.inTotal)}` : 'nil', X1, ty, { align: 'right', color: e.inTotal ? GREEN : PENCIL }); // [v38 v38desk] never '+0'
      if (e.golden) { star(g, X0, PH - 20, 1); txt(g, 'golden fish!', X0 + 15, PH - 18, { color: GOLD }); }
      else if (i <= 5) {
        const quiet = ins.length <= 2 || e.off; // [v38 v38desk] r3: a quiet page's foot belongs to the desk's doodle, note and tally
        if (!quiet) coffeeRing(g, PW - 30, PH - 30, 13, e.d || 1);
        // [v38 v38desk] r2: the empty foot gets a pencil bar of where the money came from (one hatched bar per row, the
        // biggest first) and the day's best earner circled, so a quiet page is never half blank
        if (ins.length && e.inTotal > 0) {
          const by = ty + 20, bw = PW - 70;
          star(g, X0, by - 1, 1); // the day's best earner gets a gold star and a double underline
          const bx = X0 + 15;
          txt(g, ins[0].label, bx, by, { color: GREEN, maxW: X1 - bx, maxLines: 1 });
          const lw = Math.min(X1, bx + tw(ins[0].label));
          penLine(g, bx - 2, by + 11, lw + 2, GREEN, 3); // underlined twice, he is pleased
          penLine(g, bx, by + 13, lw, GREEN, 4);
          // a pencilled stack of gold coins per earner (the biggest is the tallest), standing on a ruled line
          const gy = PH - 14; if (!quiet) penLine(g, X0 - 2, gy + 1, X0 + 66, PENCIL, 9);
          if (!quiet) ins.slice(0, 3).forEach((x, j) => {
            const n = Math.max(1, Math.round((x.v / ins[0].v) * 9)), sx = X0 + 2 + j * 22;
            for (let q = 0; q < n; q++) {
              const y = gy - 3 - q * 3, dx = (hsh(q, j, 61) < 0.3 ? 1 : 0) - (hsh(q, j, 62) < 0.2 ? 1 : 0);
              px(g, sx + dx + 1, y, '#8a5a10', 10, 1); px(g, sx + dx, y + 1, '#8a5a10', 1, 2); px(g, sx + dx + 11, y + 1, '#8a5a10', 1, 2);
              px(g, sx + dx + 1, y + 1, q === n - 1 ? '#ffe36a' : '#e8b830', 10, 1); px(g, sx + dx + 1, y + 2, '#c8901a', 10, 1);
              px(g, sx + dx + 2, y + 1, '#fff3a0', 2, 1);
            }
            px(g, sx, gy - 1, '#8a5a10', 12, 1);
          });
        }
      }
    } else {
      txt(g, 'MONEY OUT', X0, lineY(0) + 1, { font: 'bold', color: RED });
      txt(g, `day ${e.d}`, X1, 9, { align: 'right', color: PENCIL }); // [v37 desk] no 'tiny' on presented paper
      const outs = (e.exp || []).filter((x) => x.v > 0).sort((a, b) => b.v - a.v);
      let i = 1;
      for (const x of outs.slice(0, 6)) row(lineY(i++), x.label, `-${fmt(x.v)}`, RED, x.icon);
      if (!outs.length) { txt(g, 'Spent nothing!', X0 + 4, lineY(1) + 2, { color: PENCIL }); i = 2; }
      let ty = lineY(Math.max(i, 2)) + 3;
      penLine(g, PW - 52, ty - 4, X1, INK, 9);
      txt(g, 'total', X0 + 4, ty, { color: PENCIL });
      txt(g, e.outTotal ? `-${fmt(e.outTotal)}` : 'nil', X1, ty, { align: 'right', color: e.outTotal ? RED : PENCIL }); // [v38 v38desk] never '-0'
      // NET, double-underlined and circled
      ty = Math.max(ty + 22, PH - 44);
      const net = e.net || 0, nc = net >= 0 ? GREEN : RED;
      txt(g, 'NET', X0 + 2, ty + 2, { font: 'bold', color: INK });
      const s = sgn(net), w = tw(s, 'alagard');
      txt(g, s, X1 - 2, ty - 2, { align: 'right', color: nc, font: 'alagard' });
      penLoop(g, X1 - 2 - w / 2, ty + 5, w / 2 + 6, 10, nc);
      penLine(g, X0, ty + 20, X1 - 2, INK, 3); penLine(g, X0, ty + 22, X1 - 2, INK, 4);
    }
    return c;
  }
  if (sp.kind === 'day') {
    if (left) {
      head('The day');
      const dr = Math.round(((e.r1 ?? 0) - (e.r0 ?? 0)) * 10) / 10;
      const rows = [
        ['Coins', fmt(e.coins), INK, 'coins'],
        ['Rating', `${(e.r0 ?? 0).toFixed(1)} to ${(e.r1 ?? 0).toFixed(1)}`, dr > 0 ? GREEN : dr < 0 ? RED : INK, null],
        ['Bears served', fmt(e.served), INK, 'bear'],
        ['  happy', fmt(e.happy), GREEN, null],
        ['  rampages', fmt(e.rampages), e.rampages ? RED : INK, null],
        ['Avg stars', (e.stars || 0).toFixed(1), INK, null],
        ['Fish eaten', fmt(e.eaten), e.eaten ? RED : INK, 'fish'],
        ['Fish born', fmt(e.born), e.born ? GREEN : INK, null],
        ['In the pond', `${fmt(e.fish)}${e.cap ? `/${fmt(e.cap)}` : ''}`, INK, null],
      ];
      rows.forEach(([l, v, col, ic], i) => row(lineY(i) + 2, l, v, col, ic));
      if (!po.noGrade && e.grade) txt(g, `${e.grade}: ${gradeReason(e)}`, X0, PH - 30, { color: { 'A+': GREEN, A: GREEN, B: INK, C: PENCIL }[e.grade] || RED, maxW: X1 - X0, maxLines: 2, lineH: 12 }); // [v37 desk fixer] why that grade
    } else {
      txt(g, 'RESORT & CREW', X0, lineY(0) + 1, { font: 'bold', color: INK });
      let i = 1;
      const R = (l, v, col = INK) => { if (lineY(i) + 2 < GRADE_RECT.y - 14) { row(lineY(i) + 2, l, v, col); i++; } }; // [v37 desk fixer] rows stop above the grade box
      R('Resort', e.fac != null ? `${e.fac > 0 ? '+' : ''}${fmt(e.fac)}` : '-', e.fac > 0 ? GREEN : INK);
      R('Staff', e.staff ? `${fmt(e.staff.n)}${e.staff.hurt ? ` (${e.staff.hurt} hurt)` : ''}` : '-', e.staff?.hurt ? RED : INK);
      if (e.blood) R('Blood moon', 'survived', RED);
      for (const v of (e.events || []).slice(0, 3)) R(v.name, v.note || (v.ok === false ? 'flop' : 'ok'), v.ok === false ? RED : GREEN);
      if (!(e.events || []).length) R('Events', 'none');
      if ((e.disc || []).length) R(`New: ${(e.disc || []).join(', ')}`, null, GREEN);
      const prevBest = Math.max(0, ...(H || []).filter((x) => x !== e && (x.d ?? 0) < (e.d ?? 0)).map((x) => x.net || 0)); // [v37desk fix2] no crown on a failing day, or one that beat nothing
      for (const s of (e.stickers || []).filter((x) => x.id !== 'sticker_crown' || ((e.net || 0) > prevBest && !['D', 'F'].includes(e.grade))).slice(0, 2)) R(s.caption, null, GOLD);
      // the grade stamp [v37 desk fixer] twice the size, centred at the foot of the page; the quote wraps above it
      const gc = { 'A+': '#2f8a3a', A: '#2f8a3a', B: '#2a6a9a', C: '#a8862a', D: '#b8602a', F: '#b8282a' }[e.grade] || INK;
      if (po.noGrade) gradeBox(g, GRADE_RECT.x, GRADE_RECT.y, GRADE_RECT.w, GRADE_RECT.h); // [v37 desk] waiting for the stamp
      else stamp(g, GRADE_RECT.x, GRADE_RECT.y, GRADE_RECT.w, GRADE_RECT.h, e.grade || '?', gc, e.d || 1);
      if (e.comment) { // only when it fits whole: never cut off (he says it out loud when the stamp lands)
        const qy = lineY(i) + 3, n = Math.floor((GRADE_RECT.y - 2 - qy) / 13), q = `"${e.comment}"`;
        if (n >= 1 && pxWrap(q, X1 - X0, 'script').length <= n) txt(g, q, X0, qy, { color: PENCIL, maxW: X1 - X0, maxLines: n, lineH: 13 });
      }
    }
    return c;
  }
  // trend: the last days
  if (left) {
    head('Last days');
    const last = H.slice(-14);
    chart(g, X0, 32, PW - 8 - X0, 56, last.map((x) => x.coins), { col: GOLD, label: 'coins' });
    chart(g, X0, 104, PW - 8 - X0, 56, last.map((x) => x.r1), { col: '#2a6a9a', lo: 0, hi: 5, label: 'rating' });
  } else {
    txt(g, 'RECORDS', X0, lineY(0) + 1, { font: 'bold', color: INK });
    const totIn = H.reduce((s, x) => s + (x.inTotal || 0), 0), totOut = H.reduce((s, x) => s + (x.outTotal || 0), 0);
    const best = H.reduce((a, b) => (!a || (b.net || 0) > (a.net || 0) ? b : a), null);
    const worst = H.reduce((a, b) => (!a || (b.net || 0) < (a.net || 0) ? b : a), null);
    const served = H.reduce((s, x) => s + (x.served || 0), 0), ramp = H.reduce((s, x) => s + (x.rampages || 0), 0);
    const gp = { 'A+': 4.3, A: 4, B: 3, C: 2, D: 1, F: 0 };
    const gpa = H.length ? H.reduce((s, x) => s + (gp[x.grade] ?? 2), 0) / H.length : 0;
    const rows = [
      ['Days', fmt(H.length), INK], ['Money in', `+${fmt(totIn)}`, GREEN], ['Money out', `-${fmt(totOut)}`, RED],
      ['Best', best ? `D${best.d} ${sgn(best.net)}` : '-', GREEN], ['Worst', worst ? `D${worst.d} ${sgn(worst.net)}` : '-', RED],
      ['Bears', `${fmt(served)}`, INK], ['Rampages', fmt(ramp), ramp ? RED : INK],
      ['Grade avg', gpa >= 3.5 ? 'A' : gpa >= 2.5 ? 'B' : gpa >= 1.5 ? 'C' : gpa >= 0.5 ? 'D' : 'F', INK],
    ];
    rows.forEach(([l, v, col], i) => row(lineY(i + 1) + 2, l, v, col));
  }
  return c;
}
// [v37 desk fixer] the grade box on the day page (texels) and the reason line under the day's numbers
const GRADE_RECT = { x: 40, y: 120, w: 60, h: 54 };
function gradeReason(e) {
  if (e.off) return 'a day off. no fuss.';
  if (!e.served) return 'no bears, no takings';
  const p = [];
  if (e.rampages) p.push(`${e.rampages} rampage${e.rampages > 1 ? 's' : ''}`);
  const st = e.stars || 0;
  if (st && st < 2.5) p.push(`${st.toFixed(1)} stars`); else if (st >= 4) p.push('great stars');
  if (e.staff?.hurt) p.push('staff hurt');
  if ((e.inTotal || 0) < 60) p.push('thin takings');
  if (e.golden) p.push('golden fish');
  return p.slice(0, 2).join(', ') || 'a steady day';
}
// [v37 desk] an empty grade box, pencilled in dashes, waiting for the stamp
function gradeBox(g, x, y, w, h) {
  for (let i = 0; i < w; i++) if (i % 4 < 2) { px(g, x + i, y, PENCIL); px(g, x + i, y + h - 1, PENCIL); }
  for (let j = 0; j < h; j++) if (j % 4 < 2) { px(g, x, y + j, PENCIL); px(g, x + w - 1, y + j, PENCIL); }
  txt(g, 'GRADE', x + 4, y + h - 10, { font: 'bold', color: PENCIL });
  penLine(g, x + 4, y + h - 13, x + w - 6, '#8a8694', 13);
}
// a coffee ring left by the #1 BOSS mug: two broken pixel rings in stain brown
function coffeeRing(g, cx, cy, r, seed) {
  for (let i = 0; i < 160; i++) {
    const a = (i / 160) * Math.PI * 2;
    if (hsh(i, seed, 51) < 0.18) continue;
    const rr = r + (hsh(i >> 3, seed, 52) < 0.5 ? 0 : 1);
    px(g, Math.round(cx + Math.cos(a) * rr), Math.round(cy + Math.sin(a) * rr * 0.92), i % 9 < 6 ? '#cdb48a' : '#bca078');
    if (hsh(i, seed, 53) < 0.45) px(g, Math.round(cx + Math.cos(a) * (rr - 1)), Math.round(cy + Math.sin(a) * (rr - 1) * 0.92), '#d8c49c');
  }
}
// a rubber stamp: ragged ink box with the grade letter
function stamp(g, x, y, w, h, letter, col, seed) {
  const [c2, g2] = cv(w, h);
  g2.fillStyle = col;
  for (let i = 0; i < w; i++) { g2.fillRect(i, 0, 1, 2); g2.fillRect(i, h - 2, 1, 2); }
  for (let j = 0; j < h; j++) { g2.fillRect(0, j, 2, 1); g2.fillRect(w - 2, j, 2, 1); }
  if (h >= 40) { // [v37 desk fixer] the big box: the letter at double size
    const b = pxTextBuf(String(letter), { font: 'alagard', color: col }), z = 2;
    g2.drawImage(b.toCanvas(), 0, 0, b.w, b.h, Math.round(w / 2 + 1 - (b.w * z) / 2), 5 - 2 * z, b.w * z, b.h * z);
  } else txt(g2, letter, w / 2 + 1, 6, { font: 'alagard', color: col, align: 'center' });
  txt(g2, 'GRADE', w / 2, h - 9, { font: 'bold', color: col, align: 'center' }); // [v37 desk] was 'tiny'
  // ink wear: knock pixels out
  const id = g2.getImageData(0, 0, w, h), d = id.data;
  for (let i = 0; i < w * h; i++) if (d[i * 4 + 3] && hsh(i % w, (i / w) | 0, seed) < 0.16) d[i * 4 + 3] = 0;
  g2.putImageData(id, 0, 0);
  g.drawImage(c2, x, y);
}
function chart(g, x, y, w, h, vals, o) {
  // pencil frame + dotted grid
  for (let i = 0; i < w; i += 2) { px(g, x + i, y + h, PENCIL); if (i % 4 === 0) { px(g, x + i, y + h / 2, '#c6c9a8'); } }
  for (let j = 0; j < h; j += 2) px(g, x, y + j, PENCIL);
  txt(g, o.label, x + 3, y - 1, { font: 'bold', color: PENCIL }); // [v37 desk] was 'tiny'
  const vs = vals.filter((v) => v != null && Number.isFinite(v));
  if (vs.length < 2) { txt(g, 'line starts', x + 8, y + h / 2 - 8, { color: PENCIL }); txt(g, 'tomorrow', x + 14, y + h / 2 + 5, { color: PENCIL }); }
  let lo = o.lo ?? Math.min(...vs, 0), hi = o.hi ?? Math.max(...vs, 1);
  if (hi - lo < 1e-6) hi = lo + 1;
  const X = (i) => x + 3 + (vals.length <= 1 ? (w - 6) / 2 : (i / (vals.length - 1)) * (w - 8));
  const Y = (v) => y + h - 3 - ((v - lo) / (hi - lo)) * (h - 12);
  let p = null;
  vals.forEach((v, i) => {
    if (v == null || !Number.isFinite(v)) return;
    const q = [X(i), Y(v)];
    if (p) { bres(g, p[0], p[1], q[0], q[1], o.col); bres(g, p[0], p[1] + 1, q[0], q[1] + 1, o.col); }
    p = q;
  });
  vals.forEach((v, i) => { if (v != null && Number.isFinite(v)) { px(g, X(i) - 1, Y(v) - 1, INK, 3, 3); px(g, X(i), Y(v), '#f8f9e6'); } });
  if (vs.length) txt(g, o.lo === 0 ? vs[vs.length - 1].toFixed(1) : fmt(vs[vs.length - 1]), x + w - 2, y - 1, { font: 'bold', color: INK, align: 'right' }); // [v37 desk] was 'tiny'
}

function paintReviewSheets(e) {
  const sheets = [];
  const revs = e ? (e.reviews || []) : [];
  const sheet = (first) => {
    const [c, g] = cv(CW, CH);
    paperBG(g, CW, CH, { base: 0xf6f0e0, dark: 0xe8dfc8, light: 0xfdf9ee, edge: 0xd8ccae, rule: 0xc4d4e4, ruleY0: first ? 112 : 36, ruleStep: 14, seed: sheets.length + 7 });
    // punched holes under the clip
    for (const hx of [CW / 2 - 18, CW / 2 + 16]) { px(g, hx, 8, '#8a6438', 4, 3); px(g, hx + 1, 7, '#8a6438', 2, 5); }
    return [c, g];
  };
  const X0 = 9, X1 = CW - 9;
  let [c, g] = sheet(true);
  txt(g, 'REVIEWS', X0, 24, { font: 'bold', color: RED });
  txt(g, e ? `day ${e.d}` : '', X1, 22, { color: PENCIL, align: 'right' }); // [v37 desk] was 'tiny'
  const r1 = e?.r1 ?? 0, dr = Math.round(((e?.r1 ?? 0) - (e?.r0 ?? 0)) * 10) / 10;
  stars(g, X0, 38, r1, true);
  txt(g, r1.toFixed(1), X1, 36, { font: 'alagard', color: INK, align: 'right' });
  if (dr) txt(g, `${dr > 0 ? '+' : '-'}${Math.abs(dr).toFixed(1)}`, X1, 52, { font: 'bold', color: dr > 0 ? GREEN : RED, align: 'right' }); // [v37 desk] was 'tiny'
  // three counters: served / happy / rampage
  const cols = [['SERVED', e?.served || 0, INK], ['HAPPY', e?.happy || 0, GREEN], ['RAMPAGE', e?.rampages || 0, (e?.rampages || 0) ? RED : INK]];
  cols.forEach(([l, v, col], i) => {
    const cx = X0 + 20 + i * 42; // [v37 desk] 41 -> 42: room for the bold labels
    txt(g, fmt(v), cx, 62, { font: 'alagard', color: col, align: 'center' });
    txt(g, l, cx, 80, { font: 'bold', color: PENCIL, align: 'center' }); // [v37 desk] was 'tiny'
  });
  penLine(g, X0, 92, X1, PENCIL, 2);
  let y = 99;
  const put = (r) => {
    const lines = pxWrap(`"${r.t || '...'}"`, CW - 2 * X0 - 4, 'script').slice(0, 3);
    const need = 10 + lines.length * 13 + 4;
    if (y + need > CH - 6) { sheets.push(c); [c, g] = sheet(false); y = 22; }
    stars(g, X0, y, r.s || 0, false);
    txt(g, r.n || 'A bear', X1, y - 2, { color: PENCIL, align: 'right', maxW: 70, maxLines: 1 }); // [v37 desk] was 'tiny'
    y += 9;
    lines.forEach((L, i) => txt(g, L, X0 + 2, y + i * 13, { color: r.s >= 4 ? GREEN : r.s <= 2 ? RED : INK }));
    y += lines.length * 13 + 5;
  };
  if (!revs.length) {
    const ic = ['fox_smug', 'fox_wink', 'fox_proud'].find((n) => hasSprite(n));
    if (ic) icon(g, ic, CW / 2 - 12, 108);
    txt(g, 'No reviews.', CW / 2, 140, { align: 'center', color: PENCIL });
    txt(g, 'No bears.', CW / 2, 154, { align: 'center', color: PENCIL });
    txt(g, 'No problems?', CW / 2, 168, { align: 'center', color: RED });
  } else for (const r of revs) put(r);
  sheets.push(c);
  return sheets;
}

function paintNotepad(e, strokes = Infinity, pen = false) { // [v37 desk] strokes: how many tally strokes are drawn so far; [v37 desk fixer] pen: the pencil at the stroke
  const [c, g] = cv(NW, NH);
  paperBG(g, NW, NH, { base: 0xfdf3b0, dark: 0xf0e398, light: 0xfff9d0, edge: 0xe0cc80, rule: 0xd8c27a, ruleY0: 30, ruleStep: 13, seed: 11 });
  // the spiral's torn perforation along the top
  for (let x = 4; x < NW - 4; x += 8) { px(g, x, 3, '#b8a058', 3, 3); px(g, x + 1, 2, '#b8a058', 1, 5); }
  const X0 = 7, X1 = NW - 7;
  txt(g, 'FISH', X0, 13, { font: 'bold', color: INK });
  icon(g, 'fish', X1 - 14, 9);
  let tip = null;
  const tally = (y, n, col) => {
    // groups of five: four strokes and a slash
    let x = X0 + 34;
    const N = Math.min(n, 25);
    for (let i = 0; i < N; i++) {
      if (strokes-- <= 0) return; // [v37 desk] the tally is still being drawn
      const k = i % 5;
      if (k < 4) { bres(g, x + k * 3, y, x + k * 3 + (hsh(i, y) < 0.5 ? 0 : 1), y + 9, col); tip = [x + k * 3, y + 9]; }
      else { bres(g, x - 1, y + 7, x + 11, y + 1, col); tip = [x + 11, y + 1]; x += 16; }
      if (x > X1 - 8) break;
    }
    if (n > N || x > X1 - 8) txt(g, `${n}`, X1, y, { align: 'right', color: col });
    if (!n) txt(g, '0', X0 + 36, y, { color: PENCIL });
  };
  txt(g, 'ate', X0, 30, { color: RED }); tally(30, e?.eaten || 0, RED);
  txt(g, 'born', X0, 44, { color: GREEN }); tally(44, e?.born || 0, GREEN);
  penLine(g, X0, 59, X1, PENCIL, 6);
  txt(g, 'pond', X0, 66, { color: INK });
  txt(g, `${fmt(e?.fish)}${e?.cap ? `/${fmt(e.cap)}` : ''}`, X1, 66, { align: 'right', color: INK });
  // [v37 desk fixer] the pond as a doodle: a wobbly pencil shore, reeds, ripples, and one little fish per fish
  pondDoodle(g, NW >> 1, 92, 38, 13, e?.fish || 0);
  if (pen && tip) pencil(g, tip[0], tip[1]);
  return c;
}
const FISH_DOODLE = ['...###..', '#.###e#.', '########', '#.#####.', '...###..'];
function pondDoodle(g, cx, cy, rx, ry, fish) {
  const W = '#3a7ab8';
  let last = null;
  for (let i = 0; i <= 150; i++) { // a hand loop: the radius wanders, the end overshoots the start
    const a = (i / 140) * Math.PI * 2 + 0.3, w = 1 + (hsh(Math.floor(i / 9), 7, 3) - 0.5) * 0.12 + (i > 140 ? 0.08 : 0);
    const x = Math.round(cx + Math.cos(a) * rx * w), y = Math.round(cy + Math.sin(a) * ry * w);
    const k = `${x},${y}`;
    if (k !== last) px(g, x, y, PENCIL);
    last = k;
  }
  for (let j = 0; j < 7; j++) { // ripples
    const x = Math.round(cx - rx + 8 + hsh(j, 2, 9) * (rx * 2 - 18)), y = Math.round(cy - ry + 4 + hsh(j, 3, 9) * (ry * 2 - 8));
    px(g, x, y, W, 3, 1); px(g, x + 4, y - 1, W, 2, 1);
  }
  const n = Math.min(10, Math.max(0, Math.round(fish)));
  for (let f = 0; f < n; f++) {
    const row = f % 2, col = f >> 1, fx = cx - 28 + col * 12 + row * 5, fy = cy - 7 + row * 8, flip = hsh(f, 4, 9) < 0.4;
    FISH_DOODLE.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, fx + (flip ? 7 - i : i), fy + j, ch === 'e' ? '#fff9d0' : '#d8742a'); }));
    px(g, fx + (flip ? 1 : 6), fy + 1, '#23305a');
  }
  if (fish > 10) txt(g, `+${fmt(fish - 10)}`, cx + rx - 2, cy + ry - 5, { color: PENCIL, align: 'right' });
  if (!n) txt(g, 'empty', cx, cy - 5, { color: PENCIL, align: 'center' });
  for (const [x0, h] of [[cx - rx - 3, 9], [cx - rx, 12], [cx - rx + 3, 8], [cx + rx - 1, 10], [cx + rx + 2, 7]]) { // reeds with cattails
    bres(g, x0, cy + 3, x0 + (hsh(x0, 1, 9) < 0.5 ? 0 : 1), cy + 3 - h, GREEN);
    px(g, x0, cy + 1 - h, '#7a5030', 2, 3);
  }
}
// the pencil, tip on the stroke it just made
function pencil(g, x, y) {
  const C = ['#3a3a40', '#e8c890', '#e8c890', '#f0c040', '#f0c040', '#f0c040', '#f0c040', '#f0c040', '#f0c040', '#f0c040', '#f0c040', '#f0c040', '#f0c040', '#a8a8b0', '#a8a8b0', '#e88a8a', '#e88a8a'];
  C.forEach((col, i) => {
    const px0 = x + 1 + i, py0 = y - 1 - Math.round(i * 0.7);
    px(g, px0, py0, col);
    if (i > 0) { px(g, px0, py0 - 1, col); px(g, px0 + 1, py0 - 1, i > 2 && i < 13 ? '#b88a20' : col); }
  });
}

function paintTag(kind, val, sub) {
  const [c, g] = cv(TW, TH);
  // a luggage tag: clipped corners at the left, a hole with a ring, string goes off left
  paperBG(g, TW, TH, { base: 0xe8d4a4, dark: 0xd8c08c, light: 0xf4e4bc, edge: 0xb89a62, seed: 21 });
  const cut = (x, y) => g.clearRect(x, y, 1, 1);
  for (let i = 0; i < 6; i++) for (let j = 0; j < 6 - i; j++) { cut(i, j); cut(i, TH - 1 - j); }
  px(g, 5, TH / 2 - 2, '#8a6a3a', 4, 4); px(g, 6, TH / 2 - 1, '#3a2a18', 2, 2);
  const col = kind === 'IN' ? GREEN : kind === 'OUT' ? RED : (val >= 0 ? GREEN : RED);
  txt(g, kind, 14, 5, { font: 'tiny', color: PENCIL });
  const s = kind === 'IN' ? `+${fmt(val)}` : kind === 'OUT' ? `-${fmt(val)}` : sgn(val);
  txt(g, s, TW - 4, 13, { font: tw(s, 'alagard') < TW - 18 ? 'alagard' : 'script', color: col, align: 'right' });
  if (sub) txt(g, sub, TW - 4, 5, { font: 'tiny', color: INK, align: 'right' });
  return c;
}
function paintTagRest() {
  const [c, g] = cv(TW / 2, TH / 2);
  paperBG(g, TW / 2, TH / 2, { base: 0xe8d4a4, dark: 0xd8c08c, light: 0xf4e4bc, edge: 0xb89a62, seed: 22 });
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3 - i; j++) { g.clearRect(i, j, 1, 1); g.clearRect(i, TH / 2 - 1 - j, 1, 1); }
  px(g, 3, 8, '#3a2a18', 2, 2);
  // a fat coin mark
  const C = ['.###.', '#####', '##.##', '#####', '.###.'];
  C.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#') px(g, 13 + i, 6 + j, i < 2 && j < 2 ? '#e8b830' : '#b07a18'); }));
  return c;
}

function paintCover() {
  // 75 x 95 at 2 texels per pixel: green leather, gold tooling, brass corners, the title plate
  const W = 75, H = 95;
  const [c, g] = cv(W, H);
  const id = g.createImageData(W, H), d = id.data;
  const L = [0x2f5a3a, 0x284e32, 0x37663f, 0x223f2a];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const r = hsh(x >> 1, y >> 1, 31), r2 = hsh(x, y, 32);
    let col = r < 0.18 ? L[1] : r > 0.86 ? L[2] : L[0];
    if (r2 < 0.03) col = L[3];
    const ed = Math.min(x, y, W - 1 - x, H - 1 - y);
    if (ed === 0) col = 0x1a3020; else if (ed === 1) col = L[1];
    if (ed === 4 && (x + y) % 3 !== 0) col = 0xc8a040; // gold tooling, dotted
    if (x === 2 && y > 2 && y < H - 3) col = 0x1e3a26; // spine hinge groove
    const i = (y * W + x) * 4; const [R, G, B] = rgbOf(col);
    d[i] = R; d[i + 1] = G; d[i + 2] = B; d[i + 3] = 255;
  }
  g.putImageData(id, 0, 0);
  // brass corners (outer corners only: right side)
  const corner = (cx, cy, fx, fy) => {
    for (let j = 0; j < 9; j++) for (let i = 0; i < 9 - j; i++) {
      const x = cx + i * fx, y = cy + j * fy;
      const edge = i + j === 8 || i === 0 || j === 0;
      px(g, x, y, edge ? '#8a6420' : (i + j < 4 ? '#ffe08a' : '#d8a83a'));
    }
    px(g, cx + 3 * fx, cy + 3 * fy, '#5a3a10');
  };
  corner(W - 1, 0, -1, 1); corner(W - 1, H - 1, -1, -1);
  // title plate
  const pw = 40, ph = 22, x0 = ((W - pw) >> 1) + 2, y0 = 26;
  px(g, x0 - 1, y0 - 1, '#8a6420', pw + 2, ph + 2); px(g, x0, y0, '#1f3b27', pw, ph);
  for (let i = 0; i < pw; i += 2) { px(g, x0 + i, y0 + 1, '#c8a040'); px(g, x0 + i + 1, y0 + ph - 2, '#c8a040'); }
  txt(g, 'LEDGER', x0 + pw / 2, y0 + 8, { font: 'tiny', color: '#e8c050', align: 'center' });
  txt(g, 'R.FOX', x0 + pw / 2 + 1, 60, { font: 'tiny', color: '#b08a34', align: 'center' });
  // scuffs
  for (const [x, y] of [[20, 70], [52, 80], [30, 14], [61, 56]]) { px(g, x, y, '#4a7a52', 3, 1); px(g, x + 1, y + 1, '#4a7a52', 2, 1); }
  return c;
}

// the CRT: DOS blue, the headline numbers (page 0) or the trend lines (page 1)
function paintCRT(g, e, H, t, page, k, flash, tear) {
  const W = SW, Hh = SH;
  g.fillStyle = '#16228a'; g.fillRect(0, 0, W, Hh);
  if (!e) { txt(g, 'NO BOOKS YET', W / 2, Hh / 2 - 4, { font: 'bold', color: '#f4f4ff', align: 'center' }); return; }
  // title bar
  g.fillStyle = '#55e8f0'; g.fillRect(0, 0, W, 9);
  txt(g, 'BOOKS.EXE', 3, 2, { font: 'tiny', color: '#0a0c2a' });
  txt(g, `DAY ${e.d} ${WD3(e.wd)}`, W - 3, 2, { font: 'tiny', color: '#0a0c2a', align: 'right' });
  const fl = (key) => flash && flash.key === key && Math.floor(t * 8) % 2 === 0;
  if (page === 0) {
    const net = Math.round((e.net || 0) * k);
    txt(g, 'NET', 5, 14, { font: 'tiny', color: fl('net') ? '#ffe85a' : '#a8b0ff' });
    txt(g, sgn(net), 5, 22, { font: 'alagard', color: fl('net') ? '#ffffff' : net >= 0 ? '#6af07a' : '#ff6a6a' });
    // grade box
    const gc = { 'A+': '#6af07a', A: '#6af07a', B: '#5ae0e8', C: '#ffe85a', D: '#ff9a4a', F: '#ff5a5a' }[e.grade] || '#f4f4ff';
    const bx = W - 34, by = 13;
    g.fillStyle = gc; g.fillRect(bx, by, 30, 30); g.fillStyle = '#16228a'; g.fillRect(bx + 2, by + 2, 26, 26);
    if (k > 0.6) { const b = pxTextBuf(String(e.grade || '?'), { font: 'alagard', color: gc }); g.drawImage(b.toCanvas(), 0, 0, b.w, b.h, bx + 15 - b.w, by + 2, b.w * 2, b.h * 2); }
    txt(g, 'GRADE', bx + 15, by + 32, { font: 'tiny', color: '#a8b0ff', align: 'center' });
    // coins + mini net columns for the last week
    txt(g, 'COINS', 5, 42, { font: 'tiny', color: fl('coins') ? '#ffe85a' : '#a8b0ff' });
    txt(g, fmt(Math.round((e.coins || 0) - (1 - k) * (e.net || 0))), 5, 50, { font: 'bold', color: '#ffe85a' });
    const last = H.slice(-8), m = Math.max(1, ...last.map((x) => Math.abs(x.net || 0)));
    const z = 66;
    for (let i = 0; i < 74; i += 2) px(g, 46 + i, z, '#5a66c8');
    last.forEach((x, i) => {
      const h = Math.round((Math.abs(x.net || 0) / m) * 9 * clamp(k * 1.6 - i * 0.08, 0, 1));
      g.fillStyle = (x.net || 0) >= 0 ? '#6af07a' : '#ff6a6a';
      if ((x.net || 0) >= 0) g.fillRect(48 + i * 9, z - h, 6, h); else g.fillRect(48 + i * 9, z + 1, 6, h);
    });
  } else {
    const last = H.slice(-14);
    const line = (vals, y0, h, col, lo, hi) => {
      const vs = vals.filter((v) => Number.isFinite(v));
      if (vs.length < 2) { txt(g, 'LINE STARTS TOMORROW', W / 2, y0 + h / 2 - 2, { font: 'tiny', color: '#8890e8', align: 'center' }); return; }
      lo ??= Math.min(...vs); hi ??= Math.max(...vs); if (hi - lo < 1e-6) hi = lo + 1;
      let p = null;
      vals.forEach((v, i) => {
        const q = [4 + (vals.length < 2 ? 58 : (i / (vals.length - 1)) * (W - 10)), y0 + h - ((v - lo) / (hi - lo)) * h];
        if (p) bres(g, p[0], p[1], q[0], q[1], col);
        p = q;
      });
    };
    txt(g, 'COINS', 4, 12, { font: 'tiny', color: '#ffe85a' });
    txt(g, fmt(e.coins), W - 4, 12, { font: 'tiny', color: '#ffe85a', align: 'right' });
    line(last.map((x) => x.coins), 20, 18, '#ffe85a');
    txt(g, 'RATING', 4, 43, { font: 'tiny', color: '#5ae0e8' });
    txt(g, (e.r1 ?? 0).toFixed(1), W - 4, 43, { font: 'tiny', color: '#5ae0e8', align: 'right' });
    line(last.map((x) => x.r1), 51, 18, '#5ae0e8', 0, 5);
  }
  if (Math.floor(t * 2) % 2) px(g, W - 7, Hh - 5, '#f4f4ff', 4, 2);
  // scanlines (every other row a step darker) + glass glint
  g.fillStyle = 'rgba(0,0,20,0.22)';
  for (let y = 1; y < Hh; y += 2) g.fillRect(0, y, W, 1);
  px(g, 4, 3, 'rgba(255,255,255,0.0)');
  if (tear > 0) { const y = Math.floor(hsh(Math.floor(t * 30), 1) * Hh); const im = g.getImageData(0, y, W, 6); g.putImageData(im, Math.round((hsh(y, 2) - 0.5) * 16 * tear), y); }
}

// ------------------------------------------------------------------ voxel props (design scale = presented size)
function vmesh(v, mat, pivot = [0, 0, 0]) {
  const m = new THREE.Mesh(v.build({ scale: VS, pivot }), mat);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function plane(w, h, map, orient) {
  const geo = new THREE.PlaneGeometry(w, h);
  if (orient === 'up') geo.rotateX(-Math.PI / 2); // normal +Y, texture top -> -Z
  else if (orient === 'down') geo.applyMatrix4(new THREE.Matrix4().set(-1, 0, 0, 0, 0, 0, -1, 0, 0, -1, 0, 0, 0, 0, 0, 1)); // normal -Y, top -Z, right -X
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map, color: 0xffffff }));
  m.receiveShadow = false;
  return m;
}
const LEATHER = [0x2f5a3a, 0x284e32, 0x37663f], PAGE = [0xeee2c0, 0xdccca0, 0xf4ead0];
function bookModels() {
  const st = new VoxelModel(), leaf = new VoxelModel();
  const lc = (x, z) => LEATHER[hsh(x, z, 1) < 0.2 ? 1 : hsh(x, z, 2) > 0.85 ? 2 : 0];
  for (let x = -1; x <= 28; x++) for (let z = -19; z <= 18; z++) { st.set(x, 0, z, lc(x, z)); leaf.set(x, 2, z, lc(x, z + 50)); }
  for (let x = 0; x <= 27; x++) for (let z = -18; z <= 17; z++) for (let y = 0; y < 2; y++) {
    st.set(x, 1 + y, z, PAGE[y]);
    leaf.set(x, y, z, PAGE[1 - y]);
  }
  for (let z = -19; z <= 18; z++) { for (let y = 1; y <= 2; y++) st.set(-1, y, z, 0x223f2a); for (let y = 0; y <= 1; y++) leaf.set(-1, y, z, 0x223f2a); }
  // brass corners on both covers (outer corners), a red ribbon out of the bottom edge
  for (const [x, z] of [[27, -19], [28, -19], [28, -18], [27, 18], [28, 18], [28, 17]]) { st.set(x, 0, z, 0xd8a83a); leaf.set(x, 2, z, 0xe8b84a); }
  for (let z = 18; z <= 21; z++) st.set(12, 3, z, z % 2 ? 0xc8282a : 0xa81a22);
  st.set(13, 3, 21, 0xa81a22);
  return { st, leaf };
}
function clipboardModel() {
  const v = new VoxelModel();
  for (let x = -13; x <= 12; x++) for (let z = -17; z <= 16; z++) {
    const corner = (x === -13 || x === 12) && (z === -17 || z === 16);
    if (corner) continue;
    const ed = x === -13 || x === 12 || z === -17 || z === 16;
    v.set(x, 0, z, ed ? 0x8a5a2a : hsh(x, z, 41) < 0.14 ? 0x9a6a34 : 0xa8763e);
  }
  // the clip: a chrome plate, a rolled lever, two rivets
  for (let x = -5; x <= 4; x++) for (let z = -17; z <= -14; z++) v.set(x, 1, z, z === -14 ? 0x80869a : x === -5 || x === 4 ? 0x9aa0b0 : 0xc8ccd8);
  for (let x = -4; x <= 3; x++) { v.set(x, 2, -16, x === -4 || x === 3 ? 0x80869a : 0xe4e8f0); v.set(x, 2, -17, 0x9aa0b0); }
  v.set(-3, 2, -15, 0x5a5e6a); v.set(2, 2, -15, 0x5a5e6a);
  return v;
}
function notepadModel() {
  const v = new VoxelModel();
  for (let x = -9; x <= 8; x++) for (let z = -12; z <= 11; z++) { v.set(x, 0, z, 0x6a5a48); v.set(x, 1, z, z === 11 || x === 8 ? 0xe8dc98 : 0xf4e8a8); }
  for (let x = -8; x <= 7; x += 2) { v.set(x, 2, -12, 0xb8bcc8); v.set(x, 3, -11, 0xdce0e8); v.set(x, 2, -10, 0x80869a); }
  return v;
}
function jarModel() {
  // glass: only the back wall, the silhouette edges and a few glints are drawn, so the coins inside show
  const v = new VoxelModel();
  const G = 0x9fd4dc, GD = 0x6fb0bc, GB = 0x4f8f9c, GL = 0xe6fbff;
  const R = 9;
  for (let x = -R; x <= R; x++) for (let z = -R; z <= R; z++) {
    const r = Math.hypot(x, z);
    if (r <= R - 0.3) v.set(x, 0, z, r > R - 1.5 ? GD : GB);
  }
  for (let y = 1; y <= 17; y++) {
    const rr = y >= 16 ? R - 1 : R;
    for (let x = -rr; x <= rr; x++) for (let z = -rr; z <= rr; z++) {
      const r = Math.hypot(x, z);
      if (r > rr + 0.4 || r < rr - 0.6) continue;
      const front = z > 2, side = Math.abs(x) >= rr - 2;
      if (front && !side) { if (x === -4 && y > 3 && y < 14) v.set(x, y, z, GL); else if (x === -3 && y > 6 && y < 10) v.set(x, y, z, GL); continue; }
      v.set(x, y, z, z < -2 ? (y % 5 === 0 ? GD : GB) : side && x < 0 ? GL : G);
    }
  }
  // neck, rim, twine
  for (let y = 18; y <= 20; y++) for (let x = -7; x <= 7; x++) for (let z = -7; z <= 7; z++) {
    const r = Math.hypot(x, z);
    if (r > 7.4 || r < 6.2) continue;
    if (y === 19) { v.set(x, y, z, (x + z) % 2 ? 0x9a7040 : 0x7a5430); continue; }
    v.set(x, y, z, y === 20 ? (z < 0 ? GD : GL) : (z > 2 && Math.abs(x) < 5 ? null : G));
  }
  return v;
}
function coinGeo() {
  const v = new VoxelModel();
  for (let x = -1; x <= 1; x++) for (let z = -1; z <= 1; z++) v.set(x, 0, z, x === 0 && z === 0 ? 0xfff0a0 : (x + z) < 0 ? 0xffd23f : 0xe0a020);
  for (const [x, z] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) v.set(x, 0, z, 0xd09018);
  return v.build({ scale: VS * 0.9, pivot: [0.5, 0.5, 0.5] });
}
function decorModel() {
  // keyboard, the #1 BOSS mug, a pencil and a crumpled note; FV-ish voxels (VS), origin = desk-top point
  const v = new VoxelModel();
  const K = 0x6c665a, KL = 0x8c867a, B = 0xe4d8ba, BD = 0xc8b894;
  // keyboard 30 x 10 at (0,0) centre
  for (let x = -15; x <= 14; x++) for (let z = -5; z <= 4; z++) {
    v.set(x, 0, z, z === -5 ? BD : B);
    if (z > -5 && z < 4 && x > -15 && x < 14 && (x + z) % 2 === 0) v.set(x, 1, z, z === 3 && x > -6 && x < 6 ? KL : K);
  }
  for (let x = -15; x <= 14; x++) v.set(x, 1, -5, BD);
  return v;
}
function mugModel() {
  const v = new VoxelModel();
  for (let y = 0; y <= 8; y++) for (let x = -4; x <= 3; x++) for (let z = -4; z <= 3; z++) {
    const r = Math.hypot(x + 0.5, z + 0.5);
    if (r > 4.1) continue;
    if (y > 0 && r < 3) { if (y === 6) v.set(x, y, z, 0x4a2a14); continue; }
    v.set(x, y, z, y === 8 ? 0xf06a5a : (x + z) < -3 ? 0xe84a42 : 0xd83a32);
  }
  for (let y = 2; y <= 6; y++) v.set(0, y, 4, y === 2 || y === 6 ? 0xffd23f : (y === 4 ? 0xffd23f : 0xd83a32));
  for (const [x, y] of [[4, 2], [5, 3], [5, 4], [5, 5], [4, 6]]) v.set(x, y, 0, 0xd83a32);
  return v;
}
function pencilModel() {
  const v = new VoxelModel();
  for (let x = 0; x <= 14; x++) v.set(x, 0, 0, x === 0 ? 0x2a2a2a : x === 1 ? 0xe8c8a0 : x >= 13 ? 0xf0a0a0 : x === 12 ? 0xc0c4cc : (x % 3 ? 0xffd23f : 0xe8b830));
  return v;
}

// ------------------------------------------------------------------ the scene
class DeskReport {
  constructor(sys, o) {
    this.sys = sys; this.o = o; this.g = sys.game;
    this.mode = o.mode === 'evening' ? 'evening' : 'visit';
    this.H = o.history || [];
    this.index = clamp(o.index ?? this.H.length - 1, 0, Math.max(0, this.H.length - 1));
    this.e = this.H[this.index] || null;
    this.t = 0;
    this.closed = false;
    this.room = sys.room; this.O = this.room.office; this.fox = sys.fox;
    this.items = [];
    this.focus = null; // the item lifted to the camera
    this.hover = null;
    this.crtPage = 0; this.crtK = 0; this.flash = null; this.tearK = 0;
    this.mat = this.O.lamp.children[0]?.material || new THREE.MeshLambertMaterial({ vertexColors: true });
    this.group = new THREE.Group(); this.group.name = 'deskReport';
    this.room.group.add(this.group);
    this.saved = {
      junk: this.O.junk.visible,
      chair: this.O.chair.position.clone(),
      screenMap: this.O.screenMesh.material.map,
      lampLight: this.O.lampLight.position.clone(),
    };
    this.O.lampLight.position.set(3.42, OFFICE.top + 0.44, -1.16); // a softer hot spot: the desk, not the lamp's own brass
    this.build();
    this.enter();
    this.bindInput();
  }

  sfx(n, v = 0.35, o = {}) { try { this.o.sfx?.(n, { volume: v, ...o }); } catch { /* optional */ } }

  // ---------------------------------------------------------------- build
  build() {
    const top = OFFICE.top, G = this.group, mat = this.mat;
    this.O.junk.visible = false;
    // decor: keyboard, mug, pencil
    const deco = new THREE.Group();
    const kb = vmesh(decorModel(), mat, [0.5, 0, 0.5]); kb.position.set(3.0, top, -1.075); kb.rotation.y = 0.03;
    const mug = vmesh(mugModel(), mat, [0.5, 0, 0.5]); mug.position.set(3.15, top, -1.43); mug.rotation.y = -0.5;
    const pen = vmesh(pencilModel(), mat, [0, 0, 0.5]); pen.position.set(2.86, top, -1.03); pen.rotation.y = 0.7;
    deco.add(kb, mug, pen);
    G.add(deco);
    this.deco = deco;
    // the lamp's light on the desk: a stepped pool (three hard rings, the outer one dithered)
    {
      const [c, g] = cv(64, 40);
      for (let y = 0; y < 40; y++) for (let x = 0; x < 64; x++) {
        const d = Math.hypot((x - 32) / 32, (y - 20) / 20);
        const a = d < 0.42 ? 0.2 : d < 0.72 ? 0.12 : d < 1 && (x + y) % 2 === 0 ? 0.08 : 0;
        if (a) { g.fillStyle = `rgba(255,214,140,${a})`; g.fillRect(x, y, 1, 1); }
      }
      const pool = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.36).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: tex(c), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
      pool.position.set(3.44, top + 0.002, -1.3);
      G.add(pool);
      this.pool = pool;
    }
    this.buildLedger();
    this.buildJar();
    this.buildClipboard();
    this.buildNotepad();
    this.buildCRT();
    // the lamp: the office's own banker's lamp
    this.items.push({ id: 'lamp', label: this.mode === 'evening' ? 'Lights out' : 'Get up', obj: this.O.lamp, fixed: true, click: () => this.lightsOut() });
  }

  addItem(it) {
    it.root.position.copy(it.rest.p); it.root.rotation.set(0, it.rest.yaw, 0); it.root.scale.setScalar(it.rest.s);
    this.group.add(it.root);
    it.k = 0; it.lift = 0; it.wob = 0;
    it.hull = this.makeHull(it.root);
    this.items.push(it);
    return it;
  }

  // outline highlight: back-face hulls of every voxel mesh in the item, pushed out a few millimetres
  makeHull(root) {
    const hulls = [];
    const hm = new THREE.MeshBasicMaterial({ color: 0xffe9a0, side: THREE.BackSide });
    root.traverse((m) => {
      if (!m.isMesh || m.userData.noHull || m.geometry.type === 'PlaneGeometry') return;
      const geo = m.geometry.clone();
      geo.computeBoundingBox();
      const b = geo.boundingBox, c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3());
      const pad = 0.006;
      geo.translate(-c.x, -c.y, -c.z);
      geo.scale((s.x + pad * 2) / Math.max(1e-4, s.x), (s.y + pad * 2) / Math.max(1e-4, s.y), (s.z + pad * 2) / Math.max(1e-4, s.z));
      geo.translate(c.x, c.y, c.z);
      const h = new THREE.Mesh(geo, hm);
      h.visible = false; h.userData.noHull = true; h.userData.hull = true;
      m.add(h);
      hulls.push(h);
    });
    return hulls;
  }

  buildLedger() {
    const { st, leaf } = bookModels();
    const root = new THREE.Group();
    const stM = vmesh(st, this.mat);
    root.add(stM);
    const YM = 3 * VS; // the open book's page plane (the spine pivot)
    const leafG = new THREE.Group(); leafG.position.set(0, YM, 0);
    const leafM = vmesh(leaf, this.mat); leafM.position.y = 0;
    leafG.add(leafM);
    const pw = PW * TX, ph = PH * TX;
    // the cover's painted top
    const coverTex = tex(paintCover());
    const cover = plane(0.36, 0.456, coverTex, 'up'); cover.position.set(0.168, 3 * VS + 0.0004, -0.006);
    leafG.add(cover);
    const leftP = plane(pw, ph, null, 'down'); leftP.position.set(pw / 2, -0.0008, -0.006); leafG.add(leftP);
    const rightP = plane(pw, ph, null, 'up'); rightP.position.set(pw / 2, YM + 0.0008, -0.006); root.add(rightP);
    const flip = new THREE.Group(); flip.position.set(0, YM + 0.0014, 0); flip.visible = false;
    const fF = plane(pw, ph, null, 'up'); fF.position.set(pw / 2, 0.0003, -0.006);
    const fB = plane(pw, ph, null, 'down'); fB.position.set(pw / 2, -0.0003, -0.006);
    flip.add(fF, fB);
    root.add(leafG, flip);
    const it = this.addItem({
      id: 'ledger', label: 'The ledger', root, flat: true,
      rest: { p: new THREE.Vector3(3.36, OFFICE.top, -1.2), yaw: 0.14, s: 0.5 },
      present: { ox: 0, oy: 6 },
      click: () => this.toggle(this.ledger),
    });
    Object.assign(it, { leafG, leftP, rightP, flip, fF, fB, open: 0, openGoal: 0 });
    this.ledger = it;
    this.spreads = ledgerSpreads(this.H);
    this.pageCache = new Map();
    this.spread = Math.max(0, this.index * 2);
    this.showSpread(this.spread);
  }
  pageTex(i, side) {
    const key = `${i}${side}`;
    let t = this.pageCache.get(key);
    if (!t) {
      const sp = this.spreads[i] || null;
      t = tex(paintLedgerPage(sp, side, this.H));
      this.pageCache.set(key, t);
    }
    return t;
  }
  setMap(mesh, t) { if (mesh.material.map !== t) { mesh.material.map = t; mesh.material.needsUpdate = true; } }
  showSpread(i) {
    const L = this.ledger;
    this.setMap(L.leftP, this.pageTex(i, 'L'));
    this.setMap(L.rightP, this.pageTex(i, 'R'));
  }
  flipTo(dir) {
    const L = this.ledger, n = this.spreads.length;
    const to = this.spread + dir;
    if (L.flipping || to < 0 || to >= n) { if (!L.flipping) { this.wobble(L, 0.6); this.sfx('book_tab', 0.3); } return; }
    L.flip.visible = true;
    if (dir > 0) {
      this.setMap(L.fF, this.pageTex(this.spread, 'R'));
      this.setMap(L.fB, this.pageTex(to, 'L'));
      this.setMap(L.rightP, this.pageTex(to, 'R'));
      L.flipping = { k: 0, from: 0, to: Math.PI, done: () => this.setMap(L.leftP, this.pageTex(to, 'L')) };
    } else {
      this.setMap(L.fB, this.pageTex(this.spread, 'L'));
      this.setMap(L.fF, this.pageTex(to, 'R'));
      this.setMap(L.leftP, this.pageTex(to, 'L'));
      L.flipping = { k: 0, from: Math.PI, to: 0, done: () => this.setMap(L.rightP, this.pageTex(to, 'R')) };
    }
    L.flip.rotation.z = L.flipping.from;
    this.spread = to;
    this.sfx('page_flip', 0.4, { pitch: 0.9 + Math.random() * 0.2 });
  }

  buildJar() {
    const root = new THREE.Group();
    root.add(vmesh(jarModel(), this.mat, [0.5, 0, 0.5]));
    // coins: an instanced heap inside + the ones in the air
    const N = 72;
    const coins = new THREE.InstancedMesh(coinGeo(), this.mat, N);
    coins.castShadow = true; coins.userData.noHull = true; coins.frustumCulled = false;
    root.add(coins);
    const slots = [];
    for (let i = 0; i < N; i++) {
      const L = Math.floor(i / 7), j = i % 7;
      const a = j * (Math.PI * 2 / 6) + L * 0.6 + hsh(i, 1) * 0.4, r = j === 0 ? hsh(i, 2) * 0.012 : 0.048 + hsh(i, 3) * 0.018;
      slots.push({ x: Math.cos(a) * r, y: VS + 0.007 + L * 0.0115 + hsh(i, 4) * 0.003, z: Math.sin(a) * r * 0.9, rx: (hsh(i, 5) - 0.5) * 0.5, rz: (hsh(i, 6) - 0.5) * 0.5, ry: hsh(i, 7) * 6 });
    }
    // tag on a string, turned to the camera
    const tagRest = tex(paintTagRest());
    const tag = plane(TW * TX, TH * TX, tagRest);
    tag.position.set(0.035, 0.205, 0.118); tag.rotation.set(-PITCH, 0, 0.08);
    root.add(tag);
    const twine = new THREE.Mesh(new THREE.BoxGeometry(0.004, 0.004, 0.035), new THREE.MeshLambertMaterial({ color: 0x8a6438 }));
    twine.position.set(-0.025, 0.23, 0.095); twine.rotation.set(0.5, 0.6, 0); twine.userData.noHull = true;
    root.add(twine);
    const it = this.addItem({
      id: 'jar', label: 'Coin jar', root, upright: true,
      rest: { p: new THREE.Vector3(3.43, OFFICE.top, -1.47), yaw: -0.15, s: 0.5 },
      present: { ox: 0, oy: -62, k: 2, h: 0.33 },
      click: () => this.toggle(this.jar),
    });
    const e = this.e;
    const inT = e?.inTotal || 0, outT = e?.outTotal || 0;
    const nice = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000];
    const unit = nice.find((u) => Math.max(inT, outT) / u <= 30) || 10000;
    const base = 8;
    const nIn = Math.min(N - base - 4, Math.ceil(inT / unit)), nOut = Math.min(base + nIn - 2, Math.ceil(outT / unit));
    Object.assign(it, { coins, slots, tag, tagRest, tagTex: null, N, unit, base, nIn, nOut, inT, outT, shown: base, fly: [], pour: null, poured: false });
    this.jar = it;
    this.layoutCoins();
  }
  layoutCoins() {
    const J = this.jar, m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3();
    let n = 0;
    for (let i = 0; i < J.shown; i++) {
      const S = J.slots[i];
      e.set(S.rx, S.ry, S.rz); q.setFromEuler(e); p.set(S.x, S.y, S.z);
      J.coins.setMatrixAt(n++, m.compose(p, q, s));
    }
    for (const f of J.fly) {
      e.set(f.rx, f.ry, f.rz); q.setFromEuler(e); p.set(f.x, f.y, f.z);
      J.coins.setMatrixAt(n++, m.compose(p, q, s.setScalar(f.sc ?? 1)));
      s.setScalar(1);
    }
    J.coins.count = n;
    J.coins.instanceMatrix.needsUpdate = true;
  }
  setTag(kind, val, sub) {
    const J = this.jar;
    J.tagTex?.dispose();
    J.tagTex = tex(paintTag(kind, val, sub));
    this.setMap(J.tag, J.tagTex);
    J.tag.scale.setScalar(1);
  }
  startPour() {
    const J = this.jar;
    if (J.pour) return;
    if (J.poured) { this.wobble(J, 1); this.sfx('coins', 0.4); return; }
    J.pour = { phase: 'in', t: 0, spawned: 0, landed: 0, count: 0, outSpawned: 0, outCount: 0 };
    this.setTag('IN', 0);
  }
  tickJar(dt) {
    const J = this.jar, P = J.pour;
    let dirty = J.fly.length > 0;
    if (P) {
      P.t += dt;
      if (P.phase === 'in') {
        const rate = 0.05;
        while (P.spawned < J.nIn && P.t > P.spawned * rate) {
          const slot = J.slots[J.base + P.spawned];
          J.fly.push({ kind: 'in', x: (hsh(P.spawned, 8) - 0.5) * 0.05, y: 0.42 + hsh(P.spawned, 9) * 0.06, z: (hsh(P.spawned, 10) - 0.5) * 0.04, vy: 0, slot, rx: 0, ry: 0, rz: 0, spin: 8 + hsh(P.spawned, 11) * 8 });
          P.spawned++;
        }
        if (P.landed >= J.nIn && P.t > 0.3) { P.phase = 'hold'; P.t = 0; this.setTag('IN', J.inT); }
      } else if (P.phase === 'hold') {
        if (P.t > 0.7) { P.phase = J.nOut > 0 ? 'out' : 'net'; P.t = 0; if (J.nOut) { this.setTag('OUT', 0); this.sfx('whoosh', 0.25, { pitch: 1.3 }); } }
      } else if (P.phase === 'out') {
        const rate = 0.06;
        while (P.outSpawned < J.nOut && P.t > P.outSpawned * rate && J.shown > 0) {
          J.shown--;
          const S = J.slots[J.shown], side = hsh(P.outSpawned, 12) < 0.5 ? -1 : 1;
          J.fly.push({ kind: 'out', x: S.x, y: S.y, z: S.z, vx: side * (0.25 + hsh(P.outSpawned, 13) * 0.3), vy: 1.25 + hsh(P.outSpawned, 14) * 0.4, vz: 0.15, rx: S.rx, ry: S.ry, rz: S.rz, spin: 14, life: 0.9 });
          P.outSpawned++;
          P.outCount = Math.min(J.outT, Math.round((P.outSpawned / J.nOut) * J.outT));
          if (P.outSpawned % 2 === 1) this.sfx('coin', 0.22, { pitch: 1.2 + Math.random() * 0.3 });
          this.setTag('OUT', P.outCount);
        }
        if (P.outSpawned >= J.nOut && P.t > J.nOut * rate + 0.9) { P.phase = 'net'; P.t = 0; }
      } else if (P.phase === 'net') {
        this.setTag('NET', this.e?.net || 0, `${fmt(this.e?.coins)}`);
        this.sfx((this.e?.net || 0) >= 0 ? 'coins' : 'drop', 0.4);
        this.wobble(J, 0.8);
        J.pour = null; J.poured = true;
      }
      dirty = true;
    }
    // coins in the air
    for (let i = J.fly.length - 1; i >= 0; i--) {
      const f = J.fly[i];
      f.rx += f.spin * dt; f.rz += f.spin * 0.7 * dt;
      if (f.kind === 'in') {
        f.vy -= 3.2 * dt; f.y += f.vy * dt;
        f.x += (f.slot.x - f.x) * Math.min(1, dt * 6); f.z += (f.slot.z - f.z) * Math.min(1, dt * 6);
        if (f.y <= f.slot.y) {
          J.fly.splice(i, 1); J.shown++;
          const P2 = J.pour;
          if (P2) {
            P2.landed++;
            P2.count = Math.min(J.inT, Math.round((P2.landed / Math.max(1, J.nIn)) * J.inT));
            this.setTag('IN', P2.count);
            if (P2.landed % 2 === 1) this.sfx('coin', 0.25, { pitch: 0.9 + Math.random() * 0.5 });
          }
        }
      } else {
        f.life -= dt; f.vy -= 3.4 * dt;
        f.x += f.vx * dt; f.y += f.vy * dt; f.z += f.vz * dt;
        f.sc = clamp(f.life / 0.3, 0, 1);
        if (f.life <= 0) J.fly.splice(i, 1);
      }
    }
    if (dirty) this.layoutCoins();
  }

  buildClipboard() {
    const root = new THREE.Group();
    root.add(vmesh(clipboardModel(), this.mat, [0.5, 0, 0.5]));
    this.sheets = paintReviewSheets(this.e);
    this.sheetTex = this.sheets.map((c) => tex(c));
    this.sheetRest = tex(halfCanvas(this.sheets[0]));
    const sw = CW * TX, sh = CH * TX;
    const z0 = -0.2; // top edge of the sheets (under the clip)
    const under = plane(sw, sh, this.sheetTex[1] || null, 'up'); under.position.set(0, VS + 0.0003, z0 + sh / 2); under.visible = this.sheets.length > 1;
    const pivot = new THREE.Group(); pivot.position.set(0, VS + 0.0008, z0);
    const top = plane(sw, sh, this.sheetRest, 'up'); top.position.set(0, 0, sh / 2);
    const back = plane(sw, sh, tex(paintBlank(CW, CH)), 'down'); back.position.set(0, -0.0002, sh / 2);
    pivot.add(top, back);
    root.add(under, pivot);
    const it = this.addItem({
      id: 'clip', label: 'Reviews', root, flat: true,
      rest: { p: new THREE.Vector3(3.67, OFFICE.top, -1.17), yaw: -0.22, s: 0.5 },
      present: { ox: 0, oy: 0 },
      click: () => this.toggle(this.clip),
    });
    Object.assign(it, { under, pivot, top, sheet: 0, sheetFlip: null });
    this.clip = it;
  }
  nextSheet() {
    const C = this.clip, n = this.sheets.length;
    if (C.sheetFlip) return;
    if (n < 2) { this.wobble(C, 0.6); this.sfx('paper', 0.3); return; }
    if (C.sheet >= n - 1) { // riffle back to the first sheet
      C.sheet = 0; this.setMap(C.top, this.sheetTex[0]); C.under.material.map = this.sheetTex[1]; C.under.material.needsUpdate = true;
      this.sfx('book_riffle', 0.35); this.wobble(C, 0.8); return;
    }
    C.sheetFlip = { k: 0 };
    this.sfx('paper', 0.4, { pitch: 1.1 });
  }

  buildNotepad() {
    const root = new THREE.Group();
    root.add(vmesh(notepadModel(), this.mat, [0.5, 0, 0.5]));
    const c = paintNotepad(this.e);
    this.noteTex = tex(c); this.noteRest = tex(halfCanvas(c));
    const p = plane(NW * TX, NH * TX, this.noteRest, 'up'); p.position.set(0, 2 * VS + 0.0004, -0.144 + (NH * TX) / 2 + 0.012);
    root.add(p);
    this.notePlane = p;
    this.note = this.addItem({
      id: 'note', label: 'Fish count', root, flat: true,
      rest: { p: new THREE.Vector3(2.7, OFFICE.top, -1.06), yaw: 0.3, s: 0.5 },
      present: { ox: 0, oy: 0 },
      click: () => this.toggle(this.note),
    });
  }

  buildCRT() {
    const [c, g] = cv(SW, SH);
    this.crtC = c; this.crtG = g; this.crtTex = tex(c);
    this.O.screenMesh.material.map = this.crtTex; this.O.screenMesh.material.needsUpdate = true;
    this.items.push({ id: 'crt', label: 'Computer', obj: this.O.pc, fixed: true, click: () => { this.crtPage = (this.crtPage + 1) % 2; this.crtK = this.crtPage ? 1 : 0; this.tearK = 0.6; this.sfx('ev_key', 0.3, { pitch: 0.7 }); this.sfx('beep', 0.15, { pitch: 1.4 }); } });
    this.drawCRT();
  }
  drawCRT() {
    paintCRT(this.crtG, this.e, this.H, this.t, this.crtPage, this.crtPage ? 1 : ease(clamp(this.crtK, 0, 1)), this.flash, this.tearK);
    this.crtTex.needsUpdate = true;
  }

  // ---------------------------------------------------------------- camera + Reynard
  deskView() {
    const r = this.g.renderer;
    // ~1 texel per pixel at the usual 2-3x pixel scale; on a 1x screen just fit the desk
    const fit = Math.max(1.5 / Math.max(1, r.lowW), 0.86 / Math.max(1, r.lowH));
    const w = r.lowW <= 720 ? Math.max(TX, fit) : fit;
    return { target: new THREE.Vector3(3.2, OFFICE.top + 0.06, -1.27), wupp: w, pitch: PITCH, yaw: 0 };
  }
  // the chair rolls back to the right so the desk is clear; he sits with his back to us
  enter() {
    const f = this.fox;
    this.sys.setView(this.deskView(), 0.9);
    this.chairFrom = this.O.chair.position.clone();
    this.chairTo = new THREE.Vector3(4.6, 0, -0.3); // out of shot: he talks from the side
    this.roll = { k: 0, dur: 0.85 };
    this.sfx('bed_creak', 0.3, { pitch: 1.5 });
    if (f) f.play('sit', { fade: 0.2 });
    this.g.state.paused = true;
    // a little hop on each thing in turn, so you can see what can be picked up
    this.nudgeT = 2.2; this.nudgeI = 0;
  }
  tickRoll(dt) {
    const R = this.roll, f = this.fox;
    if (!R) return;
    R.k = Math.min(1, R.k + dt / R.dur);
    const e = easeIO(R.k);
    const p = this.O.chair.position.lerpVectors(R.back ? this.chairTo : this.chairFrom, R.back ? this.chairFrom : this.chairTo, e);
    if (f) { f.root.position.x = p.x; f.root.position.z = p.z; }
    this.O.seat.position.copy(p);
    if (R.k >= 1) { const done = R.done; this.roll = null; if (!R.back && f) f.play('sit_type', { fade: 0.3 }); done?.(); }
  }

  // ---------------------------------------------------------------- picking + input
  bindInput() {
    const cvs = this.g.renderer?.domElement || document.querySelector('canvas');
    this.canvas = cvs;
    this._move = (e) => this.onMove(e);
    this._key = (e) => this.onKey(e);
    cvs?.addEventListener('pointermove', this._move);
    addEventListener('keydown', this._key);
    ensureCSS();
    const lab = document.createElement('div');
    lab.className = 'dr-label hidden';
    (document.getElementById('ui') || document.body).appendChild(lab);
    this.labEl = lab;
  }
  local(e) {
    const r = this.canvas.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }
  ray(q) { return this.sys.rig.screenRay(q.x, q.y, this.g.renderer, new THREE.Ray()); }
  boxOf(it) {
    const o = it.obj || it.root;
    const b = new THREE.Box3();
    o.traverse((m) => { if (m.isMesh && !m.userData.hull && m.visible) { m.geometry.computeBoundingBox(); b.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld)); } });
    return b;
  }
  pick(q) {
    const ray = this.ray(q), hit = new THREE.Vector3();
    let best = null, bd = Infinity;
    for (const it of this.items) {
      if (this.focus && it !== this.focus) continue;
      const b = this.boxOf(it);
      if (ray.intersectBox(b, hit)) { const d = hit.distanceTo(ray.origin); if (d < bd) { bd = d; best = it; } }
    }
    return best;
  }
  // which half of the open ledger (or which part of a focused thing) is under the pointer
  pageSide(q) {
    const L = this.ledger;
    const rc = new THREE.Raycaster(); rc.ray.copy(this.ray(q));
    if (rc.intersectObject(L.rightP, false).length) return 1;
    if (rc.intersectObject(L.leftP, false).length) return -1;
    return 0;
  }
  busy() { return this.closed || this.outro || this.roll || this.sys.camK != null; }
  onMove(e) {
    if (this.closed || e.pointerType === 'touch') return;
    const q = this.local(e);
    let it = this.busy() ? null : this.pick(q), label = it?.label || null;
    if (it && this.focus === it) {
      if (it === this.ledger && it.open > 0.95) {
        const s = this.pageSide(q);
        label = s > 0 ? (this.spread < this.spreads.length - 1 ? 'Next page' : null) : s < 0 ? (this.spread > 0 ? 'Back a page' : null) : null;
        if (!s) it = null;
      } else if (it === this.clip) label = this.sheets.length > 1 ? 'Next sheet' : null;
      else if (it === this.jar) label = this.jar.poured ? 'Shake it' : null;
      else label = null;
    }
    if (it !== this.hover) {
      if (this.hover) this.setHull(this.hover, false);
      this.hover = it;
      if (it) { this.setHull(it, !this.focus); if (!this.focus) { it.wob = 1; this.sfx('tick', 0.12, { pitch: 1.3 }); } }
    }
    this.canvas.style.cursor = it ? 'pointer' : (this.focus ? 'pointer' : '');
    this.setLabel(label, q);
  }
  setHull(it, on) {
    if (it.fixed) { // the PC and the lamp: hulls made on demand
      it.hull ||= this.makeHull(it.obj);
    }
    for (const h of it.hull || []) h.visible = on;
  }
  setLabel(text, q) {
    const el = this.labEl;
    if (!el) return;
    if (!text) { el.classList.add('hidden'); this.labText = null; return; }
    if (text !== this.labText) {
      this.labText = text;
      const r = this.g.renderer, k = Math.max(2, Math.round((r.pixelScale || 2) / (r.dpr || 1)));
      el.replaceChildren(pxTextCanvas(text, { font: 'bold', color: '#fff2d0', outline: '#2a1408', shadow: '#2a1408', scale: k }));
      el.classList.remove('hidden');
      el.classList.remove('pop'); void el.offsetWidth; el.classList.add('pop');
    }
    el.style.left = `${Math.round(q.x)}px`; el.style.top = `${Math.round(q.y - 22)}px`;
  }
  onKey(e) {
    if (this.closed) return;
    if (e.key === 'Escape') {
      if (this.focus) { e.preventDefault(); e.stopPropagation(); this.putBack(); }
      else if (this.mode === 'visit') { e.preventDefault(); this.finish('close'); }
    } else if (this.focus === this.ledger && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { e.preventDefault(); this.flipTo(e.key === 'ArrowRight' ? 1 : -1); }
  }
  /** homePC.onDown: every canvas press while the desk is up */
  onDown(e) {
    if (this.closed) return false;
    if (this.busy()) return true;
    const q = this.local(e);
    const it = this.pick(q);
    if (this.focus) {
      if (it !== this.focus) { this.putBack(); return true; }
      if (it === this.ledger) { const s = this.pageSide(q); if (s) this.flipTo(s); else this.putBack(); return true; }
      if (it === this.clip) { this.nextSheet(); return true; }
      if (it === this.jar) { this.startPour(); return true; }
      this.putBack();
      return true;
    }
    if (!it) { this.g.ui?.advanceBubble?.(); return true; }
    this.sfx('click', 0.3);
    this.setLabel(null);
    it.click?.();
    this.nudgeT = 1e9;
    return true;
  }

  // ---------------------------------------------------------------- lift to the camera / put back
  toggle(it) { if (this.focus === it) this.putBack(); else this.lift(it); }
  lift(it) {
    if (this.focus) return;
    this.focus = it;
    this.setHull(it, false);
    it.goal = 1;
    this.sfx(it === this.ledger ? 'book_drop' : it === this.jar ? 'clink' : 'paper', 0.3, { pitch: 1.2 });
    this.sfx('whoosh', 0.18, { pitch: 1.4 });
    if (it === this.ledger) { it.openGoal = 1; this.later(0.32, () => this.sfx('book_open', 0.4)); }
    if (it === this.clip) { this.setMap(it.top, this.sheetTex[it.sheet]); }
    if (it === this.note) this.setMap(this.notePlane, this.noteTex);
    if (it === this.jar) { this.later(0.5, () => this.startPour()); }
  }
  putBack() {
    const it = this.focus;
    if (!it) return;
    it.goal = 0;
    if (it === this.ledger) { it.openGoal = 0; this.sfx('book_close', 0.35); }
    else this.sfx('drop', 0.22, { pitch: 1.4 });
    this.focus = null;
    this.setLabel(null);
  }
  later(sec, fn) { (this.timers ||= []).push({ t: sec, fn }); }
  wobble(it, k = 1) { it.wob = Math.max(it.wob || 0, k); }

  // the pose in front of the camera: texels land on whole low-res pixels
  presentPose(it) {
    const rig = this.sys.rig, r = this.g.renderer, w = rig.wupp, yaw = rig.yaw, p = rig.pitch;
    const q = clamp(Math.round(2 * (r.dpr || 1) / Math.max(1, r.pixelScale)), 1, 3);
    const dir = new THREE.Vector3(Math.sin(yaw) * Math.cos(p), Math.sin(p), Math.cos(yaw) * Math.cos(p));
    const R = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    const U = new THREE.Vector3().crossVectors(dir, R).normalize();
    // whole pixels per texel (q * kk), as big as fits: the item's screen height stays under 80% of the view
    let kk = it.present?.k || 1;
    const hh = it.present?.h || 0.45;
    while (kk > 1 && (hh * q * kk) / TX > r.lowH * 0.8) kk--;
    const s = (q * w * kk) / TX;
    const ox = (it.present?.ox || 0) * q * kk, oy = (it.present?.oy || 0) * q * kk;
    const P = rig.target.clone().addScaledVector(dir, 2.4).addScaledVector(R, ox * w).addScaledVector(U, oy * w);
    const a = P.dot(R) / w, b = P.dot(U) / w;
    P.addScaledVector(R, (Math.round(a) - a) * w).addScaledVector(U, (Math.round(b) - b) * w);
    const quat = new THREE.Quaternion().setFromEuler(it.upright ? new THREE.Euler(0, yaw, 0, 'YXZ') : new THREE.Euler(Math.PI / 2 - p, yaw, 0, 'YXZ'));
    return { P, quat, s };
  }
  tickItems(dt) {
    const T = this.t;
    for (const it of this.items) {
      if (it.fixed) {
        // hover hop for the PC and the lamp (their own groups: offset and restore)
        if (it.obj) {
          it.lift = (it.lift || 0) + ((this.hover === it ? 1 : 0) - (it.lift || 0)) * Math.min(1, dt * 12);
          it.wob = Math.max(0, (it.wob || 0) - dt * 2.5);
          it.base ||= { y: it.obj.position.y, rz: it.obj.rotation.z };
          if (!(it.id === 'crt' && this.O.pc.position.y !== it.base.y && (it.lift || 0) < 0.01)) {
            it.obj.position.y = it.base.y + it.lift * 0.012;
            it.obj.rotation.z = it.base.rz + Math.sin(T * 26) * 0.04 * it.wob;
          }
        }
        continue;
      }
      it.goal ??= 0;
      const sp = it.goal ? 2.2 : 2.6;
      it.k = clamp(it.k + (it.goal ? dt : -dt) * sp, 0, 1);
      const k = easeIO(it.k);
      it.lift += ((this.hover === it && !this.focus ? 1 : 0) - it.lift) * Math.min(1, dt * 12);
      it.wob = Math.max(0, it.wob - dt * 2.2);
      const rest = it.rest, root = it.root;
      const rq = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, rest.yaw, 0));
      const wob = Math.sin(T * 24) * 0.05 * it.wob;
      if (it.k <= 0) {
        root.position.set(rest.p.x, rest.p.y + it.lift * 0.014 + Math.abs(wob) * 0.1, rest.p.z);
        root.quaternion.copy(rq).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(wob * 0.5, 0, wob)));
        root.scale.setScalar(rest.s);
      } else {
        const P = this.presentPose(it);
        const pos = new THREE.Vector3().lerpVectors(rest.p, P.P, k);
        pos.y += Math.sin(k * Math.PI) * 0.18;
        root.position.copy(pos);
        root.quaternion.slerpQuaternions(rq, P.quat, k);
        if (wob) root.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, wob * 0.4)));
        root.scale.setScalar(rest.s + (P.s - rest.s) * k);
      }
      // swap the paper's desk copy for the readable one while it's up
      if (it === this.clip && it.k <= 0 && it.top.material.map !== this.sheetRest && it.sheet === 0) this.setMap(it.top, this.sheetRest);
      if (it === this.note && it.k <= 0) this.setMap(this.notePlane, this.noteRest);
      if (it === this.clip && it.k <= 0 && it.sheet && !it.sheetFlip) { it.sheet = 0; this.setMap(it.top, this.sheetRest); if (this.sheetTex[1]) this.setMap(it.under, this.sheetTex[1]); }
      if (it === this.jar) {
        if (it.k > 0.6 && !it.tagTex) this.setTag(it.poured ? 'NET' : 'IN', it.poured ? this.e?.net || 0 : 0, it.poured ? fmt(this.e?.coins) : '');
        if (it.k <= 0 && it.tagTex) { it.tagTex.dispose(); it.tagTex = null; this.setMap(it.tag, it.tagRest); }
      }
    }
    // the ledger's cover and page flips
    const L = this.ledger;
    if (L) {
      L.open += ((L.openGoal && L.k > 0.45 ? 1 : 0) - L.open) * Math.min(1, dt * 7);
      if (Math.abs(L.open - (L.openGoal ? 1 : 0)) < 0.002) L.open = L.openGoal && L.k > 0.45 ? 1 : L.open < 0.5 ? 0 : 1;
      L.leafG.rotation.z = Math.PI * ease(clamp(L.open, 0, 1));
      const F = L.flipping;
      if (F) {
        F.k = Math.min(1, F.k + dt / 0.42);
        L.flip.rotation.z = F.from + (F.to - F.from) * easeIO(F.k);
        L.flip.position.y = 3 * VS + 0.0014 + Math.sin(F.k * Math.PI) * 0.01;
        if (F.k >= 1) { L.flipping = null; L.flip.visible = false; F.done(); }
      }
    }
    // the clipboard's top sheet flipping over the clip
    const C = this.clip;
    if (C?.sheetFlip) {
      const S = C.sheetFlip;
      S.k = Math.min(1, S.k + dt / 0.45);
      C.pivot.rotation.x = -2.9 * easeIO(S.k);
      if (S.k >= 1) {
        C.sheetFlip = null; C.sheet++;
        C.pivot.rotation.x = 0;
        this.setMap(C.top, this.sheetTex[C.sheet]);
        const nx = this.sheetTex[C.sheet + 1];
        C.under.material.map = nx || this.sheetTex[0]; C.under.material.needsUpdate = true;
      }
    }
  }

  // ---------------------------------------------------------------- per frame (homePC.update)
  update(dt) {
    if (this.closed) return;
    this.t += dt;
    for (let i = (this.timers || []).length - 1; i >= 0; i--) { const tm = this.timers[i]; tm.t -= dt; if (tm.t <= 0) { this.timers.splice(i, 1); tm.fn(); } }
    this.tickRoll(dt);
    this.tickItems(dt);
    if (this.jar) this.tickJar(dt);
    this.crtK = Math.min(1, this.crtK + dt / 1.1);
    this.tearK = Math.max(0, this.tearK - dt * 2.5);
    if (this.flash && (this.flash.t -= dt) <= 0) this.flash = null;
    this.crtT = (this.crtT || 0) - dt;
    if (this.crtT <= 0) { this.crtT = 1 / 12; this.drawCRT(); }
    // nudges: until something is picked up, things hop one by one
    if (!this.focus && !this.outro) {
      this.nudgeT -= dt;
      if (this.nudgeT <= 0) {
        const order = [this.ledger, this.jar, this.clip, this.note];
        const it = order[this.nudgeI++ % order.length];
        if (it) { this.wobble(it, 0.7); this.sfx('tick', 0.08, { pitch: 1.6 }); }
        this.nudgeT = this.nudgeI % order.length === 0 ? 5 : 0.5;
      }
    }
    if (this.outro) this.tickOutro(dt);
  }

  // ---------------------------------------------------------------- Reynard's react() hooks
  highlight(key, sec = 2.2) {
    const k = String(key || '');
    this.flash = { key: k.startsWith('in:') || k.startsWith('out:') || k === 'money' ? 'net' : k, t: sec };
    const it = k === 'coins' ? this.jar : k === 'rating' || k === 'bears' ? this.clip : k === 'fish' ? this.note : this.ledger;
    if (it && it !== this.focus) this.wobble(it, 1);
  }
  glitch(k = 1) { this.tearK = Math.max(this.tearK, k); for (const it of this.items) if (!it.fixed && it !== this.focus) this.wobble(it, k); }
  /** where Reynard's lines float while his chair is rolled out of shot (homePC.say) */
  speakAt(v) { return v.set(3.84, OFFICE.top + 0.5, -1.02); }
  freeRect() { return { x: 0, y: 0, w: innerWidth, h: innerHeight }; }

  // ---------------------------------------------------------------- the lamp
  lightsOut() {
    if (this.outro) return;
    const f = this.fox;
    if (this.focus) this.putBack();
    this.setLabel(null);
    if (this.mode !== 'evening') { this.finish('close'); return; }
    // a yawn, the pull chain, the desk goes dark, then the room takes over (Bedtime)
    try { f?.setExpression?.('sleepy', { hold: 2.2 }); } catch { /* optional */ }
    this.sfx('fox_yawn', 0.45);
    this.later(1.0, () => { this.sfx('bed_click', 0.5, { pitch: 1.3 }); this.O.setDeskLamp(false); this.pool.visible = false; this.wobble(this.items.find((i) => i.id === 'lamp'), 0.8); });
    this.later(1.55, () => this.finish('bed'));
    this.outro = { phase: 'wait' };
  }
  finish(how) {
    if (this.ending) return;
    this.ending = how;
    this.outro = { phase: 'close', t: 0 };
    this.sfx('iris', 0.3);
  }
  // iris closed on the lamp, put the room back the way it was, open on the office
  tickOutro(dt) {
    const O = this.outro;
    if (O.phase === 'wait') return;
    const r = this.g.renderer, R = Math.hypot(innerWidth, innerHeight);
    O.t += dt;
    if (O.phase === 'close') {
      const k = Math.min(1, O.t / 0.5);
      const lp = this.sys.rig.worldToScreen(new THREE.Vector3(this.O.lamp.position.x, OFFICE.top + 0.25, this.O.lamp.position.z), r);
      r.setIris(lp.x, lp.y, R * (1 - k) * (1 - k) + 1);
      if (k >= 1) {
        this.restore();
        this.sys.setView(this.sys.viewOf('camOffice'));
        O.phase = 'open'; O.t = 0;
      }
    } else if (O.phase === 'open') {
      const k = Math.min(1, O.t / 0.55);
      r.setIris(innerWidth / 2, innerHeight / 2, R * k * k);
      if (k >= 1) {
        r.setIris(0, 0, -1);
        O.phase = 'done';
        const how = this.ending;
        if (how === 'bed') this.o.onBed?.(); else this.o.onClose?.();
      }
    }
  }

  // put the room back: chair at the desk, junk out, the CRT's own screen, the lamp where it was
  restore() {
    if (this.restored) return;
    this.restored = true;
    const O = this.O, f = this.fox;
    O.chair.position.copy(this.saved.chair);
    O.seat.position.copy(this.saved.chair);
    if (f) { f.root.position.x = this.saved.chair.x; f.root.position.z = this.saved.chair.z; }
    O.junk.visible = this.saved.junk;
    O.lampLight.position.copy(this.saved.lampLight);
    O.screenMesh.material.map = this.saved.screenMap; O.screenMesh.material.needsUpdate = true;
    for (const it of this.items) if (it.fixed && it.base) { it.obj.position.y = it.base.y; it.obj.rotation.z = it.base.rz; }
    for (const it of this.items) for (const h of it.hull || []) h.visible = false;
    this.group.visible = false;
    if (this.canvas) this.canvas.style.cursor = '';
    this.setLabel(null);
  }

  close() {
    return new Promise((res) => { this.destroy(); res(); });
  }
  destroy() {
    if (this.closed) return;
    this.restore();
    this.closed = true;
    this.canvas?.removeEventListener('pointermove', this._move);
    removeEventListener('keydown', this._key);
    this.labEl?.remove();
    try { this.g.renderer.setIris(0, 0, -1); } catch { /* ignore */ }
    // free what we made (the room's shared material stays)
    for (const it of this.items) for (const h of it.hull || []) { h.geometry.dispose(); h.removeFromParent(); }
    this.group.traverse((m) => {
      if (!m.isMesh) return;
      m.geometry.dispose();
      if (m.material !== this.mat) { m.material.map?.dispose?.(); m.material.dispose(); }
    });
    this.group.removeFromParent();
    for (const t of this.pageCache?.values() || []) t.dispose();
    for (const t of this.sheetTex || []) t.dispose();
    this.crtTex?.dispose();
    this.noteTex?.dispose();
  }
}

function paintBlank(w, h) { const [c, g] = cv(w, h); paperBG(g, w, h, { base: 0xece4d0, dark: 0xded4bc, light: 0xf6f0e2, edge: 0xd0c4a6, seed: 33 }); return c; }

let cssDone = false;
function ensureCSS() {
  if (cssDone) return;
  cssDone = true;
  const s = document.createElement('style');
  s.textContent = `
.dr-label{position:absolute;z-index:60;pointer-events:none;transform:translate(-50%,-100%);image-rendering:pixelated}
.dr-label.hidden{display:none}
.dr-label canvas{display:block;image-rendering:pixelated}
.dr-label.pop{animation:dr-pop .22s steps(4) both, dr-bob 1.2s steps(2) .22s infinite}
@keyframes dr-pop{0%{transform:translate(-50%,-60%) scale(.6)}60%{transform:translate(-50%,-112%) scale(1.08)}100%{transform:translate(-50%,-100%) scale(1)}}
@keyframes dr-bob{0%,100%{transform:translate(-50%,-100%)}50%{transform:translate(-50%,calc(-100% - 2px))}}
`;
  document.head.appendChild(s);
}

export function openDeskReport(sys, opts = {}) { return new DeskReport(sys, opts); }

// [v37 desk] the v37 desk scene (desk37.js) builds on the v36 one
export {
  DeskReport, TX, VS, PITCH, PW, PH, CW, CH, NW, NH, clamp, fmt, sgn, ease, easeIO, WD3, hsh, rgbOf, INK, RED, GREEN, PENCIL, GOLD,
  cv, tex, txt, tw, px, penLine, bres, penLoop, star, stars, paperBG, icon, ledgerSpreads, paintLedgerPage, coffeeRing, stamp, chart,
  paintReviewSheets, paintNotepad, vmesh, plane, bookModels, coinGeo, paintBlank,
  GRADE_RECT, gradeReason, // [v37 desk fixer]
};
