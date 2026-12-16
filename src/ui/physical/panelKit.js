// [v35 ui-panels] The physical panel kit: one shared look for the smaller full panels that
// used to be flat web boxes (Snapp's lab bench, the Bear Mine, the Long Talk, ...).
// Everything is built from the game's own 9-slice pixel frames (src/ui/frames.js) plus a few
// hand-placed pixel pieces painted here (brass screws, the round red close knob):
//
//   .pk-board         a framed wooden board (frames 'wood'), corner screws via pkScrews()
//   .pk-plaque        the nameplate on top of a board (frames 'plaque', cream title, hard shadow)
//   .pk-sheet         a parchment sheet inside the board (frames 'parchment')
//   .pk-tab(.on)      folder tabs (frames 'tab' / 'tab_active'); hover lifts, press squashes
//   .pk-btn           painted plank buttons (frames button_*); .go .stop .gold .wood, [disabled]
//   .pk-x             the round red close knob (hover wiggles, press squashes)
//   .pk-say           a speech bubble (frames 'bubble_bw') with a tail (.up / .left)
//   .pk-slate         a dark inset slot (frames 'slot_brass') for portraits and pictures
//   .pk-pop           pop-in (stepped)
//   .pk-rod           a scroll rod with brass finials (top and bottom of a hanging scroll)
//   pkEmpty({ icon, title, text })   an empty state: a pinned sticky note with a big painted icon
//   pkWire(root, sfx)  hover ticks on every kit button inside root (click sounds stay with the panel)
//
// Pixel rules: whole-number scales only (2x frames), image-rendering: pixelated, hard 2 px offset
// shadows, no blur, no smooth gradients, no rounded corners.
import { frameStyle, injectFrameCSS } from '../frames.js';
import { spriteImg, hasSprite } from '../sprites.js';

const INK = [42, 26, 20];
function paint(w, h, fn) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  const img = g.createImageData(w, h);
  const set = (x, y, col) => { if (x < 0 || y < 0 || x >= w || y >= h || !col) return; const i = (y * w + x) * 4; img.data[i] = col[0]; img.data[i + 1] = col[1]; img.data[i + 2] = col[2]; img.data[i + 3] = 255; };
  fn(set);
  g.putImageData(img, 0, 0);
  return c.toDataURL('image/png');
}
const hex = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

// the round close knob: 15 x 15 art px, a red enamel button with a cream cross, rim light top-left,
// a darker lip at the bottom (it sits ON the board). Row spans hand-set (no circle maths).
const KNOB_ROWS = [[5, 9], [3, 11], [2, 12], [1, 13], [1, 13], [0, 14], [0, 14], [0, 14], [0, 14], [0, 14], [1, 13], [1, 13], [2, 12], [3, 11], [5, 9]];
function knobURL(base, hi, lo, lip, cross) {
  const B = hex(base), H = hex(hi), L = hex(lo), P = hex(lip), X = hex(cross);
  return paint(15, 16, (set) => {
    // lip (one px lower, darker)
    KNOB_ROWS.forEach(([a, b], y) => { for (let x = a; x <= b; x++) set(x, y + 1, INK); });
    KNOB_ROWS.forEach(([a, b], y) => {
      for (let x = a; x <= b; x++) {
        const edge = x === a || x === b || y === 0 || y === 14 || (y > 0 && (x < KNOB_ROWS[y - 1][0] || x > KNOB_ROWS[y - 1][1])) || (y < 14 && (x < KNOB_ROWS[y + 1][0] || x > KNOB_ROWS[y + 1][1]));
        let c = B;
        if (edge) c = INK;
        else if (y >= 11 || (y >= 9 && (x <= a + 1 || x >= b - 1))) c = P;
        else if (y >= 8 && x >= b - 2) c = L;
        else if ((y <= 3 && x <= 7) || (y <= 5 && x <= a + 2)) c = H;
        set(x, y, c);
      }
    });
    // the cross (2 px strokes) with a 1 px dark under-shadow
    for (let k = 0; k < 6; k++) {
      const p = [[4 + k, 4 + k], [5 + k, 4 + k], [10 - k, 4 + k], [9 - k, 4 + k]];
      for (const [x, y] of p) set(x, y + 1, L);
    }
    for (let k = 0; k < 6; k++) {
      const p = [[4 + k, 4 + k], [5 + k, 4 + k], [10 - k, 4 + k], [9 - k, 4 + k]];
      for (const [x, y] of p) set(x, y, X);
    }
  });
}
// a brass screw head, 5 x 5 art px, slot at a random-looking angle per corner
function screwURL(slot) {
  const O = hex('#3a2410'), B = hex('#c9a04e'), H = hex('#f4dc92'), S = hex('#7a5a22');
  return paint(5, 5, (set) => {
    const rows = [[1, 3], [0, 4], [0, 4], [0, 4], [1, 3]];
    rows.forEach(([a, b], y) => { for (let x = a; x <= b; x++) set(x, y, x === a || x === b || y === 0 || y === 4 ? O : B); });
    set(1, 1, H); set(2, 1, H); set(1, 2, H);
    for (const [x, y] of slot) set(x, y, S);
  });
}

// a scroll rod: a turned wooden dowel (tile 16 x 10 art px, grain flecks hand-set) and two brass
// finials (8 x 10, row spans hand-set), mirrored for the right end.
function rodURLs() {
  const O = INK, H = hex('#d29a5e'), M = hex('#a8743e'), D = hex('#7e5230'), S = hex('#5a3820');
  const mid = paint(16, 10, (set) => {
    for (let x = 0; x < 16; x++) {
      set(x, 2, O); set(x, 3, H); set(x, 4, M); set(x, 5, M); set(x, 6, D); set(x, 7, S); set(x, 8, O);
    }
    for (const [x, y] of [[2, 4], [3, 4], [9, 5], [10, 5], [11, 5], [6, 6], [13, 4], [14, 6]]) set(x, y, D);
    for (const [x, y] of [[5, 3], [12, 3]]) set(x, y, M);
  });
  const ROWS = [[2, 5], [1, 6], [0, 7], [0, 7], [0, 7], [0, 7], [0, 7], [0, 7], [1, 6], [2, 5]];
  const B = hex('#c9a04e'), BH = hex('#f4dc92'), BD = hex('#8a6a28');
  const cap = (flip) => paint(10, 10, (set) => {
    const X = (x) => (flip ? 9 - x : x);
    ROWS.forEach(([a, b], y) => {
      for (let x = a; x <= b; x++) {
        const edge = x === a || x === b || y === 0 || y === 9 || (y > 0 && (x < ROWS[y - 1][0] || x > ROWS[y - 1][1])) || (y < 9 && (x < ROWS[y + 1][0] || x > ROWS[y + 1][1]));
        let c = B;
        if (edge) c = O;
        else if (y >= 6 || x >= b - 1) c = BD;
        else if (y <= 2 || x <= a + 1) c = BH;
        set(X(x), y, c);
      }
    });
    // the collar where the finial meets the dowel
    for (let y = 2; y <= 8; y++) { set(X(8), y, O); set(X(9), y, y === 2 || y === 8 ? O : y <= 4 ? BH : BD); }
    set(X(4), 3, hex('#fff6c8'));
  });
  return { mid, l: cap(false), r: cap(true) };
}

let injected = false;
export function injectPanelKit() {
  if (injected || typeof document === 'undefined') return;
  injected = true;
  try { injectFrameCSS(); } catch { /* the frames are optional */ }
  const F = (n, s = 2) => { try { return frameStyle(n, s); } catch { return ''; } };
  const knob = knobURL('#d9453b', '#ff9a7a', '#b0303a', '#80202e', '#fff3dc');
  const knobHi = knobURL('#ef5a46', '#ffc0a0', '#c8383e', '#8e2632', '#ffffff');
  const rod = rodURLs();
  const screws = [screwURL([[1, 2], [2, 2], [3, 2]]), screwURL([[2, 1], [2, 2], [2, 3]]), screwURL([[1, 1], [2, 2], [3, 3]]), screwURL([[3, 1], [2, 2], [1, 3]])];
  const css = `
.pk-board { position: relative; box-sizing: border-box; ${F('wood')}; background: none; box-shadow: 0 6px 0 rgba(26, 14, 6, .55); color: #2a1a14; font-family: var(--font); }
.pk-board > .pk-screw { position: absolute; width: 10px; height: 10px; background: url("${screws[0]}") 0 0 / 100% 100% no-repeat; image-rendering: pixelated; pointer-events: none; z-index: 2; }
.pk-board > .pk-screw.tl { left: -10px; top: -10px; }
.pk-board > .pk-screw.tr { right: -10px; top: -10px; background-image: url("${screws[1]}"); }
.pk-board > .pk-screw.bl { left: -10px; bottom: -10px; background-image: url("${screws[2]}"); }
.pk-board > .pk-screw.br { right: -10px; bottom: -10px; background-image: url("${screws[3]}"); }
.pk-plaque { display: inline-flex; align-items: center; gap: 8px; box-sizing: border-box; ${F('plaque')}; background: none; margin: 0; padding: 0 6px;
  font-family: var(--font2); font-weight: 400; font-size: 21px; line-height: 1; color: #fff3d0; text-shadow: 2px 2px 0 #2a1a0c; white-space: nowrap; }
.pk-plaque img { image-rendering: pixelated; }
.pk-sheet { position: relative; box-sizing: border-box; ${F('parchment')}; background: none; color: #2a1a14; }
.pk-tab { appearance: none; position: relative; display: inline-flex; align-items: center; gap: 5px; margin: 0; padding: 0 4px 2px; cursor: pointer; ${F('tab')}; background: none;
  font-family: var(--font2); font-size: 18px; line-height: 1; color: #6a4a2a; transform-origin: 50% 100%; transition: transform .08s steps(2); }
.pk-tab img { image-rendering: pixelated; }
.pk-tab:hover { transform: translateY(-2px); color: #2a1a14; }
.pk-tab:active { transform: translateY(1px) scaleY(.92); }
.pk-tab.on { ${F('tab_active')}; background: none; color: #2a1a14; transform: translateY(2px); z-index: 2; cursor: default; }
.pk-btn { appearance: none; position: relative; display: inline-flex; align-items: center; justify-content: center; gap: 6px; margin: 0; padding: 0 6px; min-height: 0; cursor: pointer; ${F('button_gold')}; background: none;
  font-family: var(--font2); font-size: 20px; line-height: 1; color: #4a2a0a; text-shadow: 1px 1px 0 #fff3a3; white-space: nowrap; transform-origin: 50% 100%; transition: transform .08s steps(2); }
.pk-btn img { image-rendering: pixelated; }
.pk-btn.go { ${F('button_green')}; background: none; color: #fff7e0; text-shadow: 2px 2px 0 #1f3f2c; }
.pk-btn.go:hover:not([disabled]) { ${F('button_green_hover')}; background: none; }
.pk-btn.stop { ${F('button_red')}; background: none; color: #fff3e8; text-shadow: 2px 2px 0 #4e1422; }
.pk-btn.wood { ${F('plaque')}; background: none; color: #fff3d0; text-shadow: 2px 2px 0 #2a1a0c; }
.pk-btn:hover:not([disabled]) { transform: translateY(-2px); }
.pk-btn:active:not([disabled]) { transform: translateY(2px) scaleY(.9); }
.pk-btn.go:active:not([disabled]) { ${F('button_green_down')}; background: none; }
.pk-btn[disabled] { ${F('button_disabled')}; background: none; color: #4c4c54; text-shadow: 1px 1px 0 #d8d8dc; cursor: default; }
.pk-btn.sm { font-size: 17px; padding: 0 3px; }
.pk-x { appearance: none; flex: none; width: 30px; height: 32px; margin: 0; padding: 0; border: 0; cursor: pointer; background: url("${knob}") 0 0 / 100% 100% no-repeat; image-rendering: pixelated; transform-origin: 50% 60%; }
.pk-x:hover { background-image: url("${knobHi}"); animation: pk-wig .3s steps(3) both; }
.pk-x:active { transform: translateY(2px) scale(.9, .82); animation: none; }
@keyframes pk-wig { 0% { transform: rotate(0); } 33% { transform: rotate(-12deg); } 66% { transform: rotate(10deg); } 100% { transform: rotate(0); } }
.pk-say { position: relative; box-sizing: border-box; ${F('bubble_bw')}; background: none; padding: 0 4px; font-family: var(--font2); font-size: 18px; line-height: 1.15; color: #2a1a14; text-align: center; }
.pk-say::after { content: ''; position: absolute; left: 22px; bottom: -22px; ${F('bubble_tail')}; }
.pk-say.up::after { bottom: auto; top: -20px; transform: scaleY(-1); }
.pk-say.left::after { left: -18px; bottom: 6px; transform: rotate(90deg); }
.pk-slate { box-sizing: border-box; ${F('slot_brass')}; background: none; }
.pk-pop { animation: pk-pop .28s steps(5) both; }
@keyframes pk-pop { 0% { transform: scale(.7) translateY(18px); opacity: 0; } 60% { transform: scale(1.04) translateY(-3px); opacity: 1; } 100% { transform: none; } }
.pk-out { animation: pk-out .18s steps(3) both; }
@keyframes pk-out { to { transform: scale(.85) translateY(14px); opacity: 0; } }
.pk-empty { display: flex; flex-direction: column; align-items: center; gap: 4px; box-sizing: border-box; ${F('sticky_note')}; background: none; padding: 6px 10px 4px; margin: 16px auto; max-width: 340px;
  transform: rotate(-1.5deg); color: #5a3a10; text-align: center; box-shadow: 3px 4px 0 rgba(60, 30, 4, .3); }
.pk-empty .pk-pin { position: absolute; left: 50%; top: -6px; width: 10px; height: 10px; margin-left: -5px; background: #d9453b; box-shadow: 0 0 0 2px #2a1a14, inset -2px -2px 0 #80202e, inset 2px 2px 0 #ff9a7a; }
.pk-empty .pk-art { display: block; margin: 4px 0 2px; }
.pk-empty .pk-art img { image-rendering: pixelated; display: block; }
.pk-empty b { font-family: var(--font2); font-weight: 400; font-size: 21px; color: #6a3a14; }
.pk-empty span { font-family: var(--font); font-size: 18px; line-height: 1.2; }
.pk-rod { flex: none; height: 20px; background: url("${rod.l}") left center / 20px 20px no-repeat, url("${rod.r}") right center / 20px 20px no-repeat, url("${rod.mid}") 0 center / 32px 20px repeat-x; image-rendering: pixelated; }
@media (prefers-reduced-motion: reduce) { .pk-pop, .pk-out, .pk-x:hover { animation: none !important; } }
`;
  const st = document.createElement('style');
  st.id = 'pk-kit-css';
  st.textContent = css;
  document.head.appendChild(st);
}

export const pkScrews = () => '<i class="pk-screw tl"></i><i class="pk-screw tr"></i><i class="pk-screw bl"></i><i class="pk-screw br"></i>';
export const pkX = (title = 'Close') => `<button type="button" class="pk-x" title="${title}" aria-label="${title}"></button>`;

// an empty state: a pinned sticky note with a big painted icon and a line or two
export function pkEmpty({ icon = null, scale = 3, title = '', text = '' } = {}) {
  const art = icon && hasSprite(icon) ? `<span class="pk-art">${spriteImg(icon, scale)}</span>` : '';
  return `<div class="pk-empty" style="position:relative"><i class="pk-pin"></i>${art}${title ? `<b>${title}</b>` : ''}${text ? `<span>${text}</span>` : ''}</div>`;
}

// hover ticks on the kit's buttons (once per element; delegated)
export function pkWire(root, sfx) {
  if (!root || root._pkWired) return;
  root._pkWired = true;
  let last = null;
  root.addEventListener('pointerover', (e) => {
    const b = e.target.closest?.('.pk-btn:not([disabled]), .pk-tab:not(.on), .pk-x');
    if (!b || b === last) return;
    last = b;
    try { sfx?.('hover', { volume: 0.18 }); } catch { /* optional */ }
  });
  root.addEventListener('pointerout', (e) => { if (last && !last.contains(e.relatedTarget)) last = null; });
}
