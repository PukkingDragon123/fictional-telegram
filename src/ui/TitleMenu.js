// TitleMenu: the title screen's menu, made of things that live in the valley.
// [v33 title] + a CREDITS plank: the credits roll over the title cinematic (src/game/title/titleCredits.js).
// A wooden logo board hangs on two ropes (somebody took a bite out of its
// corner), and a little trail signpost holds arrow planks: Continue (the last
// save played, with its day), New game (opens the three save boxes, see
// SaveBoxes.js) and Settings (a whole page, SettingsScreen.js), plus a tin sound
// tag nailed to the post. A pointing paw follows the plank you're on.
// Everything is pixel art painted on canvases (labels straight from the TBME
// Goofy bitmap glyphs: crisp, no font loading, there on the first frame).
// [v27 title] The logo is now the title as floating voxel words with butterflies and a
// hungry bear (TitleWords.js); the hanging board stays as the no-WebGL fallback.
//
//   const m = showTitleMenu(root, {
//     onStart({ slot, mode }),      // mode 'continue' | 'new' (after the exit animation, ~0.35 s)
//     sfx(name, opts),              // optional: audio.play-style
//     onSound(on), isMuted(),       // optional: the sound tag
//   });
//   m.close();                      // animated, idempotent
import './titlemenu.css';
import { anySave, lastSlot, slotMeta, slotInfo } from '../game/saveSlots.js';
import { INK, cv, scaleEl, wood, arrowPlank, board, WOOD, measure, FONTS, h1 } from './titleArt.js'; // [v35 ui-hud] + measure, FONTS, h1 (credit slip)
import { paperProp, openPondTimes } from './PondTimes.js'; // [v33 title] THE POND TIMES: the newspaper of recent updates
import { createTitleWords, wordsMetrics } from './TitleWords.js'; // [v27 title] the title as floating voxel words (the board is the no-WebGL fallback)
import { tiltCanvas, tapeURL } from './kit/hudArt.js'; // [v35 ui-hud] leans painted into the art, not CSS-rotated
const tilt = (c, deg) => { try { return tiltCanvas(c, deg); } catch { return c; } };

// [v35 ui-hud] the font credit as a little paper slip in the bitmap caps (was plain 13px web text at 70%)
function creditSlip() {
  const L = ['FONT: TBME GOOFY, MADE FROM CHEWY', 'BY FONT DINER / SIDESHOW (APACHE 2.0)'];
  const bms = L.map((t) => measure(FONTS.small, t));
  const W = Math.max(...bms.map((b) => b.w)) + 10, H = bms.reduce((a, b) => a + b.h, 0) + 3 + 9;
  const c = cv(W, H), g = c.getContext('2d');
  const R = (col, x, y, w = 1, h = 1) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
  R(INK, 1, 0, W - 2, H); R(INK, 0, 1, W, H - 2);
  R('#fbf4e2', 1, 1, W - 2, H - 2);
  R('#e0d0aa', 1, H - 2, W - 2, 1); R('#fffaf0', 1, 1, W - 2, 1);
  for (let i = 0; i < W * H / 9; i++) { const x = 2 + Math.floor(h1(i * 3.1) * (W - 4)), y = 2 + Math.floor(h1(i * 7.7 + 2) * (H - 5)); R(h1(i) > 0.5 ? '#f0e6cc' : '#efe2c0', x, y); }
  let y = 5;
  bms.forEach((b, n) => {
    const x = Math.round((W - b.w) / 2);
    b.rows.forEach((row, v) => { for (let u = 0; u < row.length; u++) if (row[u] === '#') R(n ? '#6a4224' : '#3a2414', x + u, y + v); });
    y += b.h + 3;
  });
  return c;
}

function soundTag(on) {
  const c = cv(15, 15), g = c.getContext('2d');
  // a tin plate with a rolled rim
  g.fillStyle = INK; g.fillRect(1, 0, 13, 15); g.fillRect(0, 1, 15, 13);
  g.fillStyle = '#9aa6b4'; g.fillRect(1, 1, 13, 13);
  g.fillStyle = '#c8d2dc'; g.fillRect(2, 2, 11, 1); g.fillRect(2, 2, 1, 10);
  g.fillStyle = '#6a7686'; g.fillRect(2, 12, 11, 1); g.fillRect(12, 3, 1, 10);
  const SP = on ? ['...k.....', '..kk..k..', 'kkkk...k.', 'kkkk.k..k', 'kkkk.k..k', 'kkkk...k.', '..kk..k..', '...k.....']
    : ['...k.....', '..kk.....', 'kkkk.r.r.', 'kkkk..r..', 'kkkk..r..', 'kkkk.r.r.', '..kk.....', '...k.....'];
  SP.forEach((row, y) => { for (let x = 0; x < row.length; x++) if (row[x] !== '.') { g.fillStyle = row[x] === 'r' ? '#d8402e' : INK; g.fillRect(3 + x, 4 + y, 1, 1); } });
  return c;
}

function postTile() {
  const c = cv(7, 24), g = c.getContext('2d');
  wood(g, 0, 0, 7, 24, 9, { base: [138, 88, 50], dark: [98, 60, 34], light: [176, 120, 70] });
  g.fillStyle = INK; g.fillRect(0, 0, 1, 24); g.fillRect(6, 0, 1, 24);
  g.fillStyle = 'rgba(255,200,140,0.45)'; g.fillRect(5, 0, 1, 24); // the sun on its right side
  return c;
}

// Reynard's paw (black sock, orange fur) pointing at the plank you're on
function pawPointer() {
  const rows = ['....kkkk....', '..kkoooOkkkk', '.koooooooook', 'kssoookkkkkk', 'ksssooook...', 'kssssooook..', '.kssssook...', '..kkkkkk....'];
  const P = { k: INK, o: '#ee7a36', O: '#ffb070', s: '#3a2c40' };
  const c = cv(12, 8), g = c.getContext('2d');
  rows.forEach((r, y) => { for (let x = 0; x < r.length; x++) if (P[r[x]]) { g.fillStyle = P[r[x]]; g.fillRect(x, y, 1, 1); } });
  return c;
}

// [v33 title] a little gold star for the credits plank
function starIcon() {
  const rows = ['....k....', '...kwk...', '...kyk...', 'kkkkwykkk', 'kwyyyyyyk', '.kyyyyyk.', '..kyyyk..', '.kyykyyk.', 'kyyk.kyyk', 'kkk...kkk'];
  const P = { k: INK, y: '#ffd23f', w: '#fffbe0' };
  const c = cv(9, 10), g = c.getContext('2d');
  rows.forEach((r, y) => { for (let x = 0; x < r.length; x++) if (P[r[x]]) { g.fillStyle = P[r[x]]; g.fillRect(x, y, 1, 1); } });
  return c;
}

// [v33 menu] a little bluegill for the FISH plank
function fishIcon() {
  const rows = ['....kkk....', 'k..kbbbk...', 'kk.kbbbbkk.', 'kbkbbbbbwkk', 'kbbbbbbbkyk', 'kbkbbbbbyyk', 'kk.kyyyykk.', 'k...kkkk...'];
  const P = { k: INK, b: '#4a7ac8', y: '#f0a830', w: '#ffffff' };
  const c = cv(11, 8), g = c.getContext('2d');
  rows.forEach((r, y) => { for (let x = 0; x < r.length; x++) if (P[r[x]]) { g.fillStyle = P[r[x]]; g.fillRect(x, y, 1, 1); } });
  return c;
}

// a tiny gear for the settings plank
function gearIcon() {
  const rows = ['...k.k...', '..kskskk.', '.kssssssk', 'kssk.kssk', '.ks...sk.', 'kssk.kssk', '.kssssssk', '..kskskk.', '...k.k...'];
  const P = { k: INK, s: '#d8dde6' };
  const c = cv(9, 9), g = c.getContext('2d');
  rows.forEach((r, y) => { for (let x = 0; x < r.length; x++) if (P[r[x]]) { g.fillStyle = P[r[x]]; g.fillRect(x, y, 1, 1); } });
  return c;
}

export function showTitleMenu(root, { onStart, sfx, onSound, isMuted } = {}) {
  root = root || document.body;
  const play = (name, o) => { try { sfx?.(name, o); } catch { /* optional */ } };
  let soundOn = !(isMuted?.() ?? false);
  let closed = false, away = false, sub = null, rain = null; // [v33 menu] rain: the FISH plank's fish
  const S = window.innerWidth < 560 || window.innerHeight < 520 ? 2 : 3;

  const logo = board(['THE BEAR', 'MUST EAT'], { bite: true, pad: 11 });
  const el = document.createElement('div');
  el.className = 'tm';
  el.style.setProperty('--s', `${S}px`);
  el.style.setProperty('--bh', `${logo.height * S}px`);
  scaleEl(logo, S);
  el.innerHTML = `
    <div class="tm-sign" style="--w:${logo.width * S}px">
      <i class="tm-rope tm-rope--l"></i><i class="tm-rope tm-rope--r"></i>
      <h1 class="tm-logo" aria-label="The Bear Must Eat"></h1>
    </div>
    <nav class="tm-post" aria-label="Menu">
      <i class="tm-pole"></i>
      <div class="tm-planks"></div>
      <i class="tm-paw" aria-hidden="true"></i>
      <button class="tm-snd" aria-label="Sound" title="Sound"></button>
    </nav>
    <div class="tm-credit" role="note" aria-label="Font: TBME Goofy, made from Chewy by Font Diner / Sideshow (Apache 2.0)"></div>`; // [v35 ui-hud] a taped paper slip (creditSlip)
  try { el.style.setProperty('--tm-tape', `url(${tapeURL(18, 6, 4, 1)})`); el.querySelector('.tm-credit').appendChild(scaleEl(creditSlip(), 2)); } catch (e) { console.warn('credit slip', e); } // [v35 ui-hud]
  el.querySelector('.tm-logo').appendChild(logo);
  el.querySelector('.tm-pole').style.backgroundImage = `url(${postTile().toDataURL()})`;
  el.querySelector('.tm-paw').appendChild(scaleEl(pawPointer(), S));
  const planks = el.querySelector('.tm-planks');
  const btn = (choice, label, sub, seed, tint, icon) => {
    const b = document.createElement('button');
    b.className = 'tm-btn';
    b.dataset.c = choice;
    b.setAttribute('aria-label', label + (sub ? ` (${sub})` : ''));
    const paint = (lb, sb, tn) => {
      const c = arrowPlank(lb, sb, { seed, tint: tn, icon, minW: 64 });
      scaleEl(c, S);
      b.replaceChildren(c);
      b.setAttribute('aria-label', lb + (sb ? ` (${sb})` : ''));
    };
    paint(label, sub, tint);
    b.repaint = paint;
    b.style.setProperty('--d', `${1.05 + planks.children.length * 0.13}s`);
    b.style.setProperty('--ph', `${planks.children.length * 1.7}s`);
    planks.appendChild(b);
    return b;
  };
  const has = anySave();
  const last = lastSlot();
  const contSub = (m) => `SAVE ${last}${m ? ` - DAY ${m.day}` : ''}`;
  const contBtn = has ? btn('continue', 'CONTINUE', contSub(slotMeta(last)), 4, WOOD.green) : null;
  if (contBtn && !slotMeta(last)) slotInfo(last).then((i) => { if (!closed && i.meta) contBtn.repaint('CONTINUE', contSub(i.meta), WOOD.green); });
  btn('new', 'NEW GAME', has ? 'PICK A BOX' : null, 7, has ? null : WOOD.green);
  btn('settings', 'SETTINGS', null, 11, WOOD.dark, gearIcon());
  btn('credits', 'CREDITS', null, 13, WOOD.dark, starIcon()); // [v33 title] the credits roll over the title scene
  btn('fish', 'FISH', null, 17, WOOD.dark, fishIcon()); // [v33 menu] it rains fish (src/ui/fishRain.js)
  if (window.tbmeDesktop?.quit) btn('quit', 'QUIT', null, 19, WOOD.dark); // [v33 steam] desktop build only (desktop/preload.js)
  // [v33 title] THE POND TIMES, folded and pinned to the post next to the planks (its headline: the newest update)
  const paper = document.createElement('button');
  paper.className = 'tm-paper';
  paper.setAttribute('aria-label', 'The Pond Times: recent updates');
  paper.title = 'The Pond Times';
  paper.appendChild(scaleEl(tilt(paperProp(), 4), S)); // [v35 ui-hud] the 4deg lean is painted (was CSS rotate: 4deg)
  el.querySelector('.tm-post').appendChild(paper);
  root.appendChild(el);
  // [v27 title] floating words instead of the hanging board (they size the .tm-logo box themselves)
  const boardVars = [el.style.getPropertyValue('--bh'), el.querySelector('.tm-sign').style.getPropertyValue('--w')];
  const mountWords = () => {
    // [v33 title] the 3D logo out of the valley's own land (src/game/title/logo3d.js), once the title scene has built it
    const l3 = window.__tbmeLogo3d;
    if (l3) {
      const { V } = wordsMetrics();
      // bigger than the words: the island needs ~3 screen px per voxel to show its grass and strata
      const k = Math.min(1.7, (window.innerWidth - 24) / ((83 + 6) * V));
      const logo = el.querySelector('.tm-logo'), bw = Math.round((83 + 6) * V * k), bh = Math.round((37 + 6) * V * k);
      logo.style.width = `${bw}px`; logo.style.height = `${bh}px`;
      el.querySelector('.tm-sign').style.setProperty('--w', `${bw}px`);
      el.style.setProperty('--bh', `${bh}px`);
      el.classList.add('tm--words', 'tm--logo3d');
      l3.attach(logo);
      l3.show(true);
      return { leave: () => l3.show(false) };
    }
    const w = createTitleWords(el, { sfx: play });
    el.classList.toggle('tm--words', !!w);
    if (!w) { el.style.setProperty('--bh', boardVars[0]); el.querySelector('.tm-sign').style.setProperty('--w', boardVars[1]); el.querySelector('.tm-logo').removeAttribute('style'); }
    return w;
  };
  let words = mountWords();
  // [v33 title] the 3D logo is ready: the floating words float off, the island rises in their place
  const onLogo3d = () => { if (closed || away || !window.__tbmeLogo3d) return; const old = words; words = null; old?.leave?.(); setTimeout(() => { if (!closed && !away && !words) words = mountWords(); }, 260); };
  window.addEventListener('tbme-logo3d-ready', onLogo3d);

  const snd = el.querySelector('.tm-snd');
  const paintSnd = () => {
    snd.replaceChildren(scaleEl(tilt(soundTag(soundOn), -5), S)); // [v35 ui-hud] painted lean (was CSS rotate(-5deg))
    snd.classList.toggle('is-off', !soundOn);
  };
  paintSnd();
  snd.addEventListener('click', (e) => {
    e.stopPropagation();
    soundOn = !soundOn;
    paintSnd();
    snd.classList.remove('tm-pop'); void snd.offsetWidth; snd.classList.add('tm-pop');
    try { onSound?.(soundOn); } catch { /* optional */ }
    if (soundOn) play('click');
  });

  // the paw follows the plank under the pointer / in focus
  const paw = el.querySelector('.tm-paw');
  const pointAt = (b) => {
    if (!b) { paw.classList.remove('is-on'); return; }
    paw.style.setProperty('--py', `${b.offsetTop + planks.offsetTop + b.offsetHeight / 2}px`);
    paw.style.setProperty('--px', `${planks.offsetLeft + b.offsetWidth}px`);
    paw.classList.add('is-on');
  };

  const choose = (choice) => {
    if (closed) return;
    play('click');
    close();
    setTimeout(() => onStart?.(choice), 340);
  };
  // the boxes / settings slide in over the pond; the signpost steps aside meanwhile
  const stepAside = (on) => {
    away = on; el.classList.toggle('tm--away', on); if (on) pointAt(null);
    if (on) { words?.leave(); words = null; } else if (!closed && !words) words = mountWords(); // [v27 title] the words float off and back
  };
  function openBoxes() {
    stepAside(true);
    import('./SaveBoxes.js').then(({ openSaveBoxes }) => {
      if (closed) return;
      sub = openSaveBoxes(document.body, {
        sfx: play,
        onPick: (pick) => { sub = null; choose(pick); },
        onBack: () => { sub = null; stepAside(false); refocus('new'); },
      });
    }).catch((e) => { console.warn('save boxes failed', e); stepAside(false); });
  }
  function openSettingsPage() {
    stepAside(true);
    import('./SettingsScreen.js').then(({ openSettings }) => {
      if (closed) return;
      sub = openSettings({
        sfx: play,
        onClose: () => {
          sub = null;
          stepAside(false);
          soundOn = !(isMuted?.() ?? false); paintSnd();
          // saves may be gone ("delete all saves")
          if (contBtn && !anySave()) { contBtn.remove(); planks.querySelector('[data-c="new"]').repaint('NEW GAME', null, WOOD.green); }
          refocus('settings');
        },
      });
    }).catch((e) => { console.warn('settings failed', e); stepAside(false); });
  }
  // [v33 title] the credits roll (src/game/title/titleCredits.js): the signpost steps aside meanwhile
  function openCreditsRoll() {
    stepAside(true);
    import('../game/title/titleCredits.js').then(({ playCredits }) => {
      if (closed) return;
      sub = playCredits({ sfx: play, onClose: () => { sub = null; if (!closed) { stepAside(false); refocus('credits'); } } });
    }).catch((e) => { console.warn('credits failed', e); stepAside(false); });
  }
  // [v33 title] the newspaper opens over the pond; the signpost steps aside meanwhile
  function openPaper() {
    stepAside(true);
    sub = openPondTimes({ sfx: play, onClose: () => { sub = null; if (!closed) { stepAside(false); paper.focus({ preventScroll: true }); } } });
  }
  paper.addEventListener('pointerenter', () => { if (!away) play('paper', { volume: 0.35, pitch: 1.2 + Math.random() * 0.3 }); });
  paper.addEventListener('click', () => { if (away || closed) return; paper.classList.remove('is-hit'); void paper.offsetWidth; paper.classList.add('is-hit'); openPaper(); });
  const refocus = (c) => { const b = planks.querySelector(`[data-c="${c}"]`); b?.focus({ preventScroll: true }); pointAt(b); };

  for (const b of el.querySelectorAll('.tm-btn')) {
    b.addEventListener('pointerenter', () => { if (away) return; play('hover', { volume: 0.6 }); pointAt(b); });
    b.addEventListener('focus', () => { if (!away) pointAt(b); });
    b.addEventListener('click', () => {
      if (away || closed) return;
      const c = b.dataset.c;
      b.classList.remove('is-hit'); void b.offsetWidth; b.classList.add('is-hit');
      if (c === 'continue') choose({ slot: last, mode: 'continue' });
      else if (c === 'new') { play('click'); openBoxes(); }
      else if (c === 'settings') { play('click'); openSettingsPage(); }
      else if (c === 'credits') { play('click'); openCreditsRoll(); } // [v33 title]
      else if (c === 'quit') { play('click'); setTimeout(() => window.tbmeDesktop?.quit?.(), 180); } // [v33 steam]
      else if (c === 'fish') { // [v33 menu] it rains fish: every press drops another dozen
        import('./fishRain.js').then(({ fishRain }) => {
          if (closed) return;
          if (!rain) rain = fishRain({ sfx: (n, o) => play(n, o) });
          rain.drop(12);
        }).catch((e) => console.warn('fish rain failed', e));
      }
    });
  }
  planks.addEventListener('pointerleave', () => { if (!planks.contains(document.activeElement)) pointAt(null); });
  const onKey = (e) => {
    if (away || closed) return;
    const list = [...planks.querySelectorAll('.tm-btn')];
    const i = list.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      const n = i < 0 ? 0 : (i + (e.key === 'ArrowDown' ? 1 : -1) + list.length) % list.length;
      list[n].focus({ preventScroll: true });
      play('hover', { volume: 0.5 });
    } else if ((e.key === 'Enter' || e.key === ' ') && i < 0 && document.activeElement?.tagName !== 'BUTTON') {
      e.preventDefault();
      list[0]?.click();
    }
  };
  window.addEventListener('keydown', onKey);

  function close() {
    if (closed) return;
    closed = true;
    window.removeEventListener('keydown', onKey);
    sub?.close?.();
    rain?.destroy(); rain = null; // [v33 menu]
    words?.leave(); words = null; // [v27 title]
    window.removeEventListener('tbme-logo3d-ready', onLogo3d); // [v33 title]
    el.classList.add('tm--out');
    setTimeout(() => el.remove(), 420);
  }
  return { close, el };
}
