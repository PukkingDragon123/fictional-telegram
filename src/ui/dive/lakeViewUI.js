// [v36 lake] The bits of UI the underwater lake view needs, all pixel art drawn in code:
//   - the BACK UP pull: a twisted rope hanging down from the surface (off the top of the
//     screen) through a brass ring into a carved wooden tag, with a paper ESC tag tied on.
//     Hover: it rises a little on the rope. Press: a tug down. Release: back up you go.
//   - the dip: a low-res overlay (integer-scaled, nearest) that draws the ripple rings where
//     you tapped the lake and floods the screen with dithered lake water while the scene
//     swaps underneath, then drains away in Bayer steps.
//   - fish names: a floating pixel word over the fish under the cursor (no box).
import { PixelBuffer, hex, pxDraw, pxMeasure, pxTextCanvas } from '../kinetic/pxfont.js';

const css = `
body.dive-mode .qn, body.dive-mode .fogtag, body.dive-mode .campad { display: none !important; }
.lkv { position: fixed; inset: 0; z-index: 24; pointer-events: none; image-rendering: pixelated; }
.lkv canvas { image-rendering: pixelated; display: block; }
.lkv-pull { position: absolute; left: calc(22px + var(--safe-l, 0px)); top: 0; pointer-events: auto; cursor: pointer; padding: 0; border: 0; background: none;
  transform: translateY(var(--y, 0px)); transition: transform .12s steps(3); animation: lkv-in .5s steps(6) both; }
.lkv-pull canvas { pointer-events: none; }
.lkv-pull:hover { --y: calc(var(--s) * -3px); }
.lkv-pull:active, .lkv-pull.tug { --y: calc(var(--s) * 4px); transition-duration: .05s; }
.lkv-pull.bob { animation: lkv-in .5s steps(6) both, lkv-bob 1.8s steps(2) .5s infinite; }
.lkv-pull.bob:hover { animation: lkv-in .5s steps(6) both; }
@keyframes lkv-in { from { transform: translateY(-110%); } }
@keyframes lkv-bob { 50% { transform: translateY(calc(var(--y, 0px) + var(--s) * 1px)); } }
.lkv-fill { position: fixed; left: 0; top: 0; z-index: 140; pointer-events: none; image-rendering: pixelated; }
.lkv-name { position: absolute; transform: translate(-50%, -100%); pointer-events: none; animation: lkv-pop .18s steps(3) both; white-space: nowrap; display: flex; align-items: flex-end; }
.lkv-ch { display: block; image-rendering: pixelated; margin-right: -1px; animation: lkv-ch 1.1s steps(2) infinite; }
@keyframes lkv-ch { 50% { transform: translateY(var(--b)); } }
.tbme-reduce-motion .lkv-ch { animation: none; }
@keyframes lkv-pop { from { transform: translate(-50%, -60%); opacity: 0; } }
`;
let cssDone = false;
function addCSS() {
  if (cssDone) return;
  cssDone = true;
  const s = document.createElement('style');
  s.textContent = css;
  document.head.appendChild(s);
}

/** device px per art px: 2 at 720p, 3 at 1080p (whole numbers only) */
export const lkScale = () => Math.max(1, Math.round(Math.min(innerHeight / 360, innerWidth / 640)));

// ------------------------------------------------------------------ the BACK UP pull, texel by texel
const C = {
  ink: hex('#24140a'), rope0: hex('#5a3a1c'), rope1: hex('#a07a44'), rope2: hex('#d8b878'), rope3: hex('#f0dca8'),
  br0: hex('#5a3a10'), br1: hex('#a06a1a'), br2: hex('#e0b040'), br3: hex('#ffe9a0'),
  w0: hex('#4a2c16'), w1: hex('#6a4426'), w2: hex('#8a5a32'), w3: hex('#a8743e'), w4: hex('#c8945a'),
  carve: hex('#2e1a0c'), carveHi: hex('#d8a468'),
  p0: hex('#c8b890'), p1: hex('#efe2c0'), p2: hex('#fbf4e2'), pInk: hex('#3a2a1a'), thread: hex('#e8e0d0'),
  paint0: hex('#7a5a10'), paint1: hex('#e8c050'), paint2: hex('#fff0b0'), shadow: hex('#06121c', 110),
};
const h2 = (x, y) => { let n = (x * 374761393 + y * 668265263) | 0; n = (n ^ (n >>> 13)) * 1274126177; return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };

function paintPull() {
  const label = 'BACK UP';
  const tw = pxMeasure(label, 'alagard', 1);
  const PW = tw + 26, PH = 25; // the plank
  const W = PW + 6, ROPE = 22, H = ROPE + PH + 16;
  const P = new PixelBuffer(W, H);
  const cx = Math.floor(W / 2) - 1;
  // the rope: two strands twisted, from the top edge down to the ring
  for (let y = 0; y < ROPE - 2; y++) {
    P.set(cx - 2, y, C.rope0); P.set(cx + 3, y, C.rope0);
    for (let i = 0; i < 4; i++) {
      const k = (y + i * 3) % 6;
      P.set(cx - 1 + i, y, k < 2 ? C.rope3 : k < 4 ? C.rope2 : C.rope1);
    }
    if (y % 6 === 5) P.set(cx + 2, y, C.rope0);
  }
  // the brass ring (the rope is spliced round it)
  const ry = ROPE - 1;
  for (let y = -5; y <= 5; y++) for (let x = -5; x <= 5; x++) {
    const d = Math.hypot(x + 0.5 - 0.5, y);
    if (d > 5.2 || d < 2.6) continue;
    const X = cx + 1 + x, Y = ry + y;
    if (d > 4.5 || d < 3.2) { P.set(X, Y, C.br0); continue; }
    P.set(X, Y, x + y < -2 ? C.br3 : x + y < 2 ? C.br2 : C.br1);
  }
  // the splice: a whipping of thread
  for (let y = ROPE - 8; y < ROPE - 5; y++) for (let i = -1; i < 3; i++) P.set(cx + i, y, (y & 1) ? C.p1 : C.p0);
  // the plank: hand-cut outline (chipped corners, a wavy bottom edge)
  const px0 = 3, py0 = ROPE + 3;
  const inside = (x, y) => {
    if (x < 0 || x >= PW || y < 0 || y >= PH) return false;
    const bot = PH - 1 - (h2(x >> 2, 7) < 0.3 ? 1 : 0);
    if (y > bot) return false;
    if (x + y < 3 || (PW - 1 - x) + y < 2 || x + (PH - 1 - y) < 2 || (PW - 1 - x) + (PH - 1 - y) < 4) return false; // chipped corners
    if (y === 0 && h2(x >> 1, 3) < 0.18) return false; // nicks on the top edge
    return true;
  };
  // hard drop shadow first (2 px down-right), then the wood
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) if (inside(x, y)) { P.set(px0 + x + 2, py0 + y + 2, C.shadow); }
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) {
    if (!inside(x, y)) continue;
    const edge = !inside(x - 1, y) || !inside(x + 1, y) || !inside(x, y - 1) || !inside(x, y + 1);
    let c;
    if (edge) c = C.ink;
    else {
      // grain: long wavy streaks, quantised to the wood ramp, a knot near the right
      const g = Math.sin(y * 0.9 + Math.sin(x * 0.11 + y * 0.3) * 1.6) * 0.5 + (h2(x >> 3, y) - 0.5) * 0.5;
      const kd = Math.hypot((x - (PW - 9)) * 0.7, y - 15);
      let v = g + (kd < 3.2 ? -1.2 + kd * 0.25 : 0);
      c = v > 0.45 ? C.w4 : v > 0.05 ? C.w3 : v > -0.45 ? C.w2 : C.w1;
      if (kd < 1.3) c = C.w0;
      // bevel: lit top and left, dark bottom and right
      if (!inside(x, y - 2)) c = C.w4;
      if (!inside(x, y + 2) || !inside(x + 2, y)) c = C.w1;
      if (!inside(x, y + 1)) c = C.w0;
    }
    P.set(px0 + x, py0 + y, c);
  }
  // the eyelet the ring goes through
  for (let x = -2; x <= 3; x++) for (let y = 2; y <= 5; y++) {
    const X = px0 + Math.floor(PW / 2) - 1 + x - 1, Y = py0 + y;
    const rim = x === -2 || x === 3 || y === 2 || y === 5;
    P.set(X, Y, rim ? (y === 2 ? C.br3 : x === 3 || y === 5 ? C.br1 : C.br2) : C.ink);
  }
  // the up arrow, painted on in yellow (a little uneven, like a brush did it)
  const ax = px0 + 5, ay = py0 + 8;
  const ARW = ['....k....', '...kyk...', '..kyyyk..', '.kyyyyyk.', 'kkkyyykkk', '..kyysk..', '..kyysk..', '..kyysk..', '..kkkkk..'];
  ARW.forEach((r, j) => { for (let i = 0; i < r.length; i++) { const ch = r[i]; if (ch === '.') continue; P.set(ax + i, ay + j, ch === 'k' ? C.paint0 : ch === 's' ? C.paint1 : (j === 1 || (j === 2 && i === 3)) ? C.paint2 : C.paint1); } });
  // the words, carved: dark cut with a lit lower lip
  const tx = ax + 12, ty = py0 + 4;
  const ink = new PixelBuffer(tw + 2, 20);
  pxDraw(ink, label, 0, 2, { font: 'alagard', color: C.carve, spacing: 1 });
  for (let y = 0; y < ink.h; y++) for (let x = 0; x < ink.w; x++) if (ink.get(x, y) && !ink.get(x, y + 1)) P.set(tx + x, ty + y + 1, C.carveHi);
  for (let y = 0; y < ink.h; y++) for (let x = 0; x < ink.w; x++) if (ink.get(x, y)) P.set(tx + x, ty + y, C.carve);
  // the ESC tag tied to the bottom right corner with a thread
  const ex = px0 + PW - 17, ey = py0 + PH + 1;
  P.set(ex + 7, ey - 1, C.thread); P.set(ex + 7, ey, C.thread); P.set(ex + 8, ey + 1, C.thread);
  const EW = 15, EH = 10;
  for (let y = 0; y < EH; y++) for (let x = 0; x < EW; x++) {
    if ((x < 2 && y < 2 - x) || (x > EW - 3 && y < x - (EW - 3))) continue; // the clipped tag corners
    const edge = y === 0 || y === EH - 1 || x === 0 || x === EW - 1 || (x < 3 && y === 2 - x) || (x > EW - 4 && y === x - (EW - 3));
    P.set(ex + x + 1, ey + 2 + y, edge ? C.pInk : y > EH - 3 ? C.p0 : (h2(x, y) < 0.12 ? C.p1 : C.p2));
  }
  P.set(ex + 8, ey + 3, C.pInk); // the punched hole
  const eb = new PixelBuffer(16, 10);
  pxDraw(eb, 'ESC', 0, 1, { font: 'tiny', color: C.pInk });
  for (let y = 0; y < eb.h; y++) for (let x = 0; x < eb.w; x++) if (eb.get(x, y)) P.set(ex + 3 + x, ey + 3 + y, C.pInk);
  return { canvas: P.toCanvas(1), w: W, h: H };
}

// ------------------------------------------------------------------ the UI
export class LakeViewUI {
  constructor({ onBack, sfx }) {
    addCSS();
    this.sfx = sfx;
    const root = (this.root = document.createElement('div'));
    root.className = 'lkv';
    document.body.appendChild(root);
    const b = (this.pull = document.createElement('button'));
    b.type = 'button';
    b.className = 'lkv-pull bob';
    b.setAttribute('aria-label', 'Back up (Esc)');
    const art = paintPull();
    this.art = art;
    b.appendChild(art.canvas);
    this.fit();
    b.addEventListener('pointerenter', () => sfx?.('hover', { volume: 0.25, pitch: 0.8 }));
    b.addEventListener('pointerdown', (e) => { e.stopPropagation(); b.classList.add('tug'); sfx?.('rs_plank', { volume: 0.3 }); });
    b.addEventListener('pointerup', (e) => { e.stopPropagation(); b.classList.remove('tug'); });
    b.addEventListener('pointerleave', () => b.classList.remove('tug'));
    b.addEventListener('click', (e) => { e.stopPropagation(); onBack?.(); });
    root.appendChild(b);
    this.name = null;
    this._onResize = () => this.fit();
    window.addEventListener('resize', this._onResize);
  }
  fit() {
    const s = lkScale();
    this.pull.style.setProperty('--s', String(s));
    this.art.canvas.style.width = this.art.w * s + 'px';
    this.art.canvas.style.height = this.art.h * s + 'px';
    this.pull.style.top = `${-s * 4}px`;
  }
  /** the floating name over a fish (null hides it) */
  label(text, x, y, gold = false, yBelow = null) {
    if (!text) { this.name?.remove(); this.name = null; this.nameText = null; return; }
    if (this.nameText !== text) {
      this.name?.remove();
      // [v37 lake] (fixer) bigger (1.5x the UI scale, integer) and alive: every letter its own little canvas,
      // bobbing a pixel in a wave across the name
      const s = Math.max(2, Math.round(lkScale() * 1.5));
      const d = document.createElement('div');
      d.className = 'lkv-name';
      [...text].forEach((ch, k) => {
        if (ch === ' ') { const sp = document.createElement('span'); sp.style.width = 3 * s + 'px'; sp.style.display = 'inline-block'; d.appendChild(sp); return; }
        const c = pxTextCanvas(ch, { font: 'bold', color: gold ? '#ffd860' : '#fff6d8', outline: '#0b1e28', shadow: '#0b1e28' });
        c.style.width = c.width * s + 'px'; c.style.height = c.height * s + 'px';
        c.className = 'lkv-ch';
        c.style.setProperty('--b', -s + 'px');
        c.style.animationDelay = (k * 0.07).toFixed(2) + 's';
        d.appendChild(c);
      });
      this.root.appendChild(d);
      this.name = d; this.nameText = text;
    }
    this.name.style.left = Math.round(x) + 'px';
    this.name.style.top = Math.round(y) + 'px';
    // [v37 lake] (fix2) never over the BACK UP rope or its ESC tag: then the name sits under the fish instead
    if (yBelow != null && this.pull.style.visibility !== 'hidden') {
      const a = this.name.getBoundingClientRect(), b = this.pull.getBoundingClientRect();
      if (a.left < b.right + 4 && a.right > b.left - 4 && a.top < b.bottom + 4 && a.bottom > b.top - 4) this.name.style.top = Math.round(yBelow + a.height) + 'px';
    }
  }
  hidePull(h) { this.pull.style.visibility = h ? 'hidden' : ''; }
  dispose() {
    window.removeEventListener('resize', this._onResize);
    this.root.remove();
  }
}

// ------------------------------------------------------------------ the dip: ripple rings + a dithered flood
const BAY = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const WC = { foam: hex('#e6f6f0'), lite: hex('#7cc8d8'), mid: hex('#2e86a8'), deep: hex('#1f5f86'), dark: hex('#174a6a'), ring0: hex('#ffffff'), ring1: hex('#a8e0ea') };
export class DipOverlay {
  constructor() {
    addCSS();
    const c = (this.canvas = document.createElement('canvas'));
    c.className = 'lkv-fill';
    document.body.appendChild(c);
    this.fit();
  }
  fit() {
    const s = lkScale() * 2; // chunky water pixels: 4 device px at 720p
    this.s = s;
    const w = Math.ceil(innerWidth / s), h = Math.ceil(innerHeight / s);
    if (this.buf?.w !== w || this.buf?.h !== h) {
      this.buf = new PixelBuffer(w, h);
      this.canvas.width = w; this.canvas.height = h;
      this.img = new ImageData(new Uint8ClampedArray(this.buf.bytes.buffer), w, h);
    }
    this.canvas.style.width = w * s + 'px';
    this.canvas.style.height = h * s + 'px';
    this.ctx = this.canvas.getContext('2d');
  }
  /**
   * draw one frame. (x, y) CSS px of the ripple centre; rings: 0.. time since the splash (s);
   * flood: radius 0..1 of the dithered water disc (1 = the whole screen); cov 0..1 overall
   * coverage (1 = every pixel inside the disc, 0 = none, for the drain); t: time (s)
   */
  draw({ x, y, rings = -1, flood = 0, cov = 1, t = 0 }) {
    // [v37 lake] (fixer) hand-drawn water, not a checker: a solid pool in three concentric tones with a wobbly
    // foam lip, dashed ripple arcs rolling out, a splash crown and thrown droplets at the start; as it clears
    // (cov 1 -> 0) bubbles open holes in it (each with a foam rim) until the lake shows through
    const B = this.buf, s = this.s, W = B.w, H = B.h, D = B.data;
    D.fill(0);
    const cx = x / s, cy = y / s;
    const Rmax = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy) / 0.62) + 4;
    const Rf = flood * Rmax;
    if (Rf > 0 && cov > 0) {
      if (!this.holes || this.holes.w !== W || this.holes.h !== H) {
        let q = 7;
        const R = () => { q = (q * 16807) % 2147483647; return q / 2147483647; };
        const list = [];
        for (let k = 0; k < 44; k++) list.push({ x: R() * W, y: R() * H, d: R() * 0.55, k: 0.16 + R() * 0.2 });
        this.holes = { w: W, h: H, list };
      }
      const open = 1 - cov;
      const act = [];
      for (const h of this.holes.list) if (open > h.d) act.push({ x: h.x, y: h.y, r: (open - h.d) * h.k * Rmax * 1.5 });
      const rip = [];
      for (let k = 0; k < 5; k++) rip.push(((t * 26 + k * Rmax / 5) % Rmax));
      for (let j = 0; j < H; j++) {
        const dy = (j - cy) / 0.62;
        for (let i = 0; i < W; i++) {
          const dx = i - cx, d = Math.hypot(dx, dy), a = Math.atan2(dy, dx);
          const wob = Math.sin(a * 7 + t * 5) * 1.3 + Math.sin(a * 13 - t * 3) * 0.6;
          if (d > Rf + wob) continue;
          let hd = 1e9;
          for (const h of act) { const q = Math.hypot(i - h.x, j - h.y) - h.r; if (q < hd) hd = q; }
          if (hd < 0) continue;
          const dn = d / Rmax + Math.sin(a * 5 + t) * 0.02;
          let c = dn < 0.3 ? WC.lite : dn < 0.62 ? WC.mid : WC.deep;
          for (let k = 0; k < rip.length; k++) {
            if (Math.abs(d - rip[k]) < 0.7 && Math.sin(a * 9 + k * 2.1 + d * 0.05) > 0.15) { c = WC.ring1; break; }
          }
          if (d > Rf + wob - 2) c = WC.foam;
          else if (hd < 1.2) c = WC.foam;
          else if (hd < 2.2) c = WC.ring1;
          D[j * W + i] = c;
        }
      }
    }
    if (rings >= 0) {
      for (let k = 0; k < 3; k++) {
        const r = (rings - k * 0.16) * 70;
        if (r <= 1 || r > Rmax) continue;
        const fade = 1 - r / (Rmax * 0.9);
        if (fade <= 0) continue;
        const n = Math.ceil(r * 7);
        for (let q = 0; q < n; q++) {
          const a = (q / n) * Math.PI * 2;
          if (Math.sin(a * 11 + k * 1.7) < 0.75 - fade * 1.6) continue; // the ring breaks into dashes as it fades
          const i = Math.round(cx + Math.cos(a) * r), j = Math.round(cy + Math.sin(a) * r * 0.62);
          if (i < 0 || j < 0 || i >= W || j >= H) continue;
          D[j * W + i] = WC.ring0;
          if (j + 1 < H && D[(j + 1) * W + i] !== WC.ring0) D[(j + 1) * W + i] = WC.ring1;
        }
      }
      if (rings < 0.85) {
        // the splash: a crown of spikes round the entry and droplets thrown up and falling back
        const hc = Math.max(0, Math.sin(Math.min(1, rings / 0.55) * Math.PI)) * 10;
        const put = (i, j, c) => { i = Math.round(i); j = Math.round(j); if (i >= 0 && j >= 0 && i < W && j < H) D[j * W + i] = c; };
        for (let q = 0; q < 26; q++) {
          const a = (q / 26) * Math.PI * 2, hq = hc * (0.55 + 0.45 * Math.abs(Math.sin(q * 2.7)));
          const bx = cx + Math.cos(a) * 7, by = cy + Math.sin(a) * 7 * 0.62;
          for (let k = 0; k < hq; k++) { put(bx, by - k, k > hq - 1.5 ? WC.ring0 : WC.foam); if (Math.cos(a) < 0) put(bx - 1, by - k, WC.ring1); }
        }
        for (let q = 0; q < 18; q++) {
          const a = -Math.PI / 2 + Math.sin(q * 12.9898) * 1.25, v = 42 + Math.abs(Math.sin(q * 78.233)) * 46, tt = rings;
          const px = cx + Math.cos(a) * v * tt, py = cy + Math.sin(a) * v * tt + 120 * tt * tt;
          if (py > cy + 4) continue;
          put(px, py, WC.ring0); put(px + 1, py, WC.foam); put(px, py + 1, WC.ring1); put(px + 1, py + 1, WC.lite);
        }
      }
    }
    this.ctx.putImageData(this.img, 0, 0);
  }
  clear() { this.buf.data.fill(0); this.ctx.putImageData(this.img, 0, 0); }
  dispose() { this.canvas.remove(); }
}
