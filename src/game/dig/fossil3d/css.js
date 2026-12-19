// [v36 fossil3d] The little bit of DOM the 3D fossil scenes keep: floating words in the menu font
// (hover names, the site name), a hand-painted paper luggage tag for a find, and the back arrow.
// Everything is pixel art: hard outlines, integer-scaled painted canvases, no blur or soft shadow.
let done = false;
export function injectF3dCSS() {
  if (done) return;
  done = true;
  const s = document.createElement('style');
  s.id = 'f3d-css';
  s.textContent = `
.f3d { position: fixed; inset: 0; pointer-events: auto; touch-action: none; user-select: none; -webkit-user-select: none; }
.f3d-labels { position: absolute; inset: 0; pointer-events: none; }
body.f3d-on .qn, body.f3d-on .hud, body.f3d-on .dt, body.f3d-on .toolbar, body.f3d-on .campad { visibility: hidden !important; pointer-events: none !important; }
.f3d-back { position: absolute; left: 18px; top: 18px; z-index: 2; }
.f3d-backbtn { cursor: pointer; }
.f3d-backbtn:hover { transform: translateY(-2px); }
.f3d-backbtn:active { transform: translateY(1px) scale(0.94, 1.04); }
.f3d-word { position: absolute; transform: translate(-50%, -100%); white-space: nowrap; text-align: center;
  font-family: var(--font2); font-size: 26px; line-height: 1; color: #fff4d6; letter-spacing: 1px;
  text-shadow: 2px 0 0 #2a1a10, -2px 0 0 #2a1a10, 0 2px 0 #2a1a10, 0 -2px 0 #2a1a10, 2px 2px 0 #2a1a10, -2px 2px 0 #2a1a10, 2px -2px 0 #2a1a10, -2px -2px 0 #2a1a10, 0 4px 0 #2a1a10, 2px 4px 0 #2a1a10, -2px 4px 0 #2a1a10;
  animation: f3dPop 0.22s steps(4) both; }
.f3d-word small { display: block; margin-top: 5px; font-family: var(--font); font-size: 18px; color: #ffd77a; letter-spacing: 0; }
.f3d-word.out { animation: f3dOut 0.18s steps(3) both; }
.f3d-word.f3d-site { font-size: 44px; color: #fff0c8; transform: translate(-50%, 0); }
.f3d-word.f3d-site small { font-size: 20px; }
.f3d-word.f3d-cta { font-size: 24px; color: #ffe27a; animation: f3dPop 0.22s steps(4) both, f3dBob 1.2s steps(6) 0.3s infinite; }
.f3d-word.f3d-cta.bad { color: #ff9a8a; }
.f3d-word kbd, .f3d-tag kbd { display: inline-block; margin-left: 6px; padding: 2px 5px 1px; font-family: var(--font); font-size: 15px; line-height: 1; color: #3a2614;
  background: #f4e6c4; box-shadow: 0 0 0 2px #2a1a10, 0 3px 0 2px #2a1a10, inset 0 -3px 0 #c8a870; text-shadow: none; vertical-align: 3px; }
@keyframes f3dPop { 0% { opacity: 0; margin-top: 10px; } 60% { opacity: 1; margin-top: -4px; } 100% { opacity: 1; margin-top: 0; } }
@keyframes f3dOut { to { opacity: 0; margin-top: -8px; } }
@keyframes f3dBob { 0%, 100% { margin-top: 0; } 50% { margin-top: -4px; } }

/* the paper luggage tag on a find: painted paper (canvas) behind pixel-font ink */
.f3d-tag { position: absolute; transform: translate(0, -50%); width: 340px; min-height: 150px; padding: 18px 22px 20px 64px; box-sizing: border-box; pointer-events: auto;
  background-size: 100% 100%; image-rendering: pixelated; color: #3a2614; font-family: var(--font); font-size: 17px; line-height: 1.15;
  animation: f3dTag 0.42s steps(7) both; transform-origin: 30px 50%; }
@keyframes f3dTag { 0% { opacity: 0; transform: translate(0, -50%) rotate(-14deg) scale(0.6); } 50% { opacity: 1; transform: translate(0, -50%) rotate(4deg) scale(1.04); } 100% { transform: translate(0, -50%) rotate(-2deg); } }
.f3d-tag.left { transform-origin: 290px 50%; animation-name: f3dTagL; }
@keyframes f3dTagL { 0% { opacity: 0; transform: translate(-100%, -50%) rotate(14deg) scale(0.6); } 50% { opacity: 1; transform: translate(-100%, -50%) rotate(-4deg) scale(1.04); } 100% { transform: translate(-100%, -50%) rotate(2deg); } }
.f3d-word.f3d-tag { white-space: normal; text-shadow: none; letter-spacing: 0; text-align: left; }
.f3d-tag .nm { font-family: var(--font2); font-size: 27px; line-height: 1; color: #2a1a10; }
.f3d-tag .rr { display: inline-block; margin: 6px 0 2px; padding: 3px 7px 1px; font-family: var(--font2); font-size: 16px; color: #fff; text-shadow: 2px 2px 0 #2a1a10; box-shadow: 0 0 0 2px #2a1a10; }
.f3d-tag .er { margin-top: 4px; color: #6a4a2a; }
.f3d-tag .st { position: absolute; right: 20px; bottom: 18px; padding: 4px 7px 2px; font-family: var(--font2); font-size: 19px; transform: rotate(-6deg); box-shadow: 0 0 0 3px currentColor; background: transparent; }
.f3d-tag .go { margin-top: 10px; color: #7a3a1a; font-family: var(--font2); font-size: 20px; }
.f3d-tag .go, .f3d-tag .er { padding-right: 92px; }
`;
  document.head.appendChild(s);
}

/** paint a paper luggage tag (w x h art pixels): notched end with a brass eyelet + string, fibre speckle, ink edge */
let tagCache = new Map();
export function tagURL(w = 150, h = 62, seed = 3) {
  const k = `${w}x${h}:${seed}`;
  if (tagCache.has(k)) return tagCache.get(k);
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  const hs = (x, y) => { let n = (Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(seed, 1442695041)) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
  const inside = (x, y) => { const notch = 14; const d = Math.min(y, h - 1 - y); return x >= 0 && x < w && y >= 0 && y < h && (x >= notch || x >= notch - d) && !(x > w - 3 && (y < 2 || y > h - 3)); };
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (!inside(x, y)) continue;
    const edge = !inside(x - 1, y) || !inside(x + 1, y) || !inside(x, y - 1) || !inside(x, y + 1);
    let col = '#f4e6c4';
    const n = hs(x, y);
    if (n < 0.06) col = '#e4d0a4'; else if (n > 0.97) col = '#fff6dc';
    if (y >= h - 4) col = (x + y) % 2 ? '#d8c08e' : '#e4d0a4'; // the tag's shaded underside, dithered
    if (x < 30 && y > 3 && y < h - 4 && (x === 29)) col = '#d8c08e'; // the reinforced end's fold
    if (edge) col = '#2a1a10';
    g.fillStyle = col; g.fillRect(x, y, 1, 1);
  }
  // the brass eyelet
  const ey = Math.floor(h / 2), ex = 20;
  for (let y = -4; y <= 4; y++) for (let x = -4; x <= 4; x++) {
    const r = Math.hypot(x, y);
    if (r > 4.4) continue;
    g.fillStyle = r < 1.9 ? '#2a1a10' : r < 2.7 ? '#a8822a' : r > 3.6 ? '#6a4a1a' : (x + y < 0 ? '#fff0a0' : '#e0b44a');
    g.fillRect(ex + x, ey + y, 1, 1);
  }
  // a string looping out of the eyelet to the left
  for (let x = 0; x < ex - 2; x++) { const y = ey - 1 + Math.round(Math.sin(x * 0.35) * 1.2); g.fillStyle = '#2a1a10'; g.fillRect(x, y - 1, 1, 3); g.fillStyle = x % 3 ? '#e8d8a8' : '#c8b480'; g.fillRect(x, y, 1, 1); }
  const url = c.toDataURL();
  tagCache.set(k, url);
  return url;
}
