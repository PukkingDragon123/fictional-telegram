// [v40 hud] The camera pad's icons, painted pixel by pixel at 17x17 art px (shown at 2 CSS px per art px):
// a brass magnifier with a blue lens (+ / -), a brass turn arrow (left / right) and a little log cabin
// with a red shingle roof, a smoking stone chimney, a lit window and a plank door (back to the pond).
// Every icon has a 1 px ink outline and 2-3 tone shading lit from the top left.
//
//   camIconImg(name)  -> '<img ...>' HTML ('zin' | 'zout' | 'rl' | 'rr' | 'home')
import { artURL } from './hudArt.js';

const PAL = {
  o: '#2a1a14',
  // brass
  H: '#fff3a3', B: '#ffd23f', b: '#e5a320', d: '#b0661a',
  // lens
  w: '#ffffff', g: '#cfeeff', G: '#8ccbef', n: '#4f93c8', k: '#1d2f52',
  // wood
  L: '#c98f55', M: '#a86d38', D: '#6b4220', Q: '#55331a', q: '#3b2414',
  // roof
  h: '#f0745a', R: '#c8302a', r: '#8e2018',
  // window glow, chimney stone, smoke, grass
  y: '#fff3a3', Y: '#ffc23f', S: '#b8b0a8', s: '#6e6868', c: '#e8e2d6', V: '#7cc04a', v: '#4a8a2a',
};

const LENS = [
  '....oooo.........',
  '..ooHHHHoo.......',
  '.oHHooooBBo......',
  '.oHowwggobo......',
  'oHowgkkgGobo.....',
  'oHogkkkkGobo.....',
  'oBogkkkkGodo.....',
  'oBoggkkGnodo.....',
  '.oBoGGnnodo......',
  '.obbooooddoo.....',
  '..ooddddoobo.....',
  '....oooo.obBo....',
  '.........oLLMo...',
  '..........oLMMDo.',
  '...........oLMMDo',
  '............oLMDo',
  '.............oooo',
];
const minus = () => LENS.map((r, y) => (y === 4 || y === 7 ? r.slice(0, 5) + (y === 4 ? 'gg' : 'gG') + r.slice(7) : r));

const CABIN = [
  '...........c.cc..',
  '..........oooooo.',
  '.......ooo.oSSo..',
  '......ohRRooSso..',
  '.....ohhRRRoSso..',
  '....ohhRRrRRoso..',
  '...ohhRRRRRRRo...',
  '..ohhRRrRRRrRRo..',
  '.ohrrrrrrrrrrrro.',
  'ooooooooooooooooo',
  '..oDooooDDDDDDo..',
  '..oLoyYoLooooLo..',
  '..oMoYYoMoQqoMo..',
  '..oLooooLoQyoLo..',
  '..oMMDMMMoQqoMo..',
  '..oLLLLLLoQqoLo..',
  'VVooooooooooooovV',
];

// the turn arrow: a 3 px brass band round 3/4 of a circle, shaded by its facing, with a hand-cut head
function arrowRows() {
  const N = 17, cx = 8.5, cy = 9.5, g = [];
  for (let y = 0; y < N; y++) g.push(Array(N).fill('.'));
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const dx = x + 0.5 - cx, dy = y + 0.5 - cy, r = Math.hypot(dx, dy);
    const a = (Math.atan2(dx, -dy) * 180) / Math.PI; // 0 = up, clockwise
    if (r < 3.4 || r > 6.6) continue;
    if (a > -4 && a < 100) continue; // the gap: top to three o'clock
    const lit = (-dx * 0.6 - dy * 0.8) / r; // facing the top left
    const rim = r > 5.6 ? 'out' : r < 4.4 ? 'in' : 'mid';
    g[y][x] = rim === 'out' ? (lit > 0.2 ? 'H' : lit > -0.4 ? 'b' : 'd') : rim === 'mid' ? (lit > 0.4 ? 'H' : lit > -0.3 ? 'B' : 'b') : lit > 0 ? 'b' : 'd';
  }
  // a big arrow head at the top end, pointing right (clockwise: the 'rr' key; 'rl' is this mirrored)
  const my = 4.5;
  for (let i = 0; i < 6; i++) {
    const hh = 4.6 * (1 - i / 5.6);
    for (let y = 0; y < 10; y++) {
      const dy = y + 0.5 - my;
      if (Math.abs(dy) > hh) continue;
      g[y][8 + i] = dy < -hh + 1.2 ? 'H' : dy < 0 ? 'B' : dy < hh - 1 ? 'b' : 'd';
    }
  }
  // ink outline round everything
  const out = g.map((r) => r.slice());
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    if (g[y][x] !== '.') continue;
    if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([u, v]) => { const c = g[y + v]?.[x + u]; return c && c !== '.' && c !== 'o'; })) out[y][x] = 'o';
  }
  return out.map((r) => r.join(''));
}

const cache = new Map();
function url(name) {
  if (cache.has(name)) return cache.get(name);
  let rows;
  if (name === 'zin') rows = LENS;
  else if (name === 'zout') rows = minus();
  else if (name === 'home') rows = CABIN;
  else { rows = arrowRows(); if (name === 'rl') rows = rows.map((r) => [...r].reverse().join('')); }
  const c = document.createElement('canvas');
  c.width = rows[0].length; c.height = rows.length;
  const g = c.getContext('2d');
  rows.forEach((r, y) => [...r].forEach((ch, x) => { const col = PAL[ch]; if (col) { g.fillStyle = col; g.fillRect(x, y, 1, 1); } }));
  const u = { src: artURL(c, 2), w: c.width * 2, h: c.height * 2 };
  cache.set(name, u);
  return u;
}

export function camIconImg(name) {
  const u = url(name);
  return `<img class="cp-ico" src="${u.src}" width="${u.w}" height="${u.h}" alt="" draggable="false">`;
}
