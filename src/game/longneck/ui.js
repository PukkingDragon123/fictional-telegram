// [v26 turtle] Old Longneck's UI: the slow speech bubble (the game's own pixel
// bubbles, typing at a glacial pace and keeping what he already said), the
// "still talking" pip under Reynard's quest notebook and the transcript scroll.
import { N_WORDS, N_TOKENS, N_PARAS, transcript, wordsIn } from './speech.js';
import { LONG_TALK_DAYS } from '../../data/longneck.js';
import { FACE3D } from '../../ui/faceHook.js'; // [v26 faces3d]
import { injectPanelKit, pkX, pkWire } from '../../ui/physical/panelKit.js'; // [v35 ui-panels]
import { injectPaperCSS } from '../../ui/paper.js'; // [v35 ui-panels]
import { fkBtn, fkWire, ico as ico2 } from '../../ui/papers/fieldkit.js'; // [v36 ui-papers]

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

// ------------------------------------------------------------------ slow bubbles
/** The Bubbles record behind a handle (internal; null if the bubble is gone). */
export function bubbleOf(h) {
  const b = h?.el?.querySelector?.('.bb-content')?._bb;
  return b && !b.closing && h.el.isConnected ? b : null;
}
/** Retype a bubble: the first `keep` characters stay up, the rest type in at `cps` characters a second. */
export function slowText(h, text, keep = 0, cps = 2.4) {
  if (!h) return;
  h.setText(text);
  const b = bubbleOf(h);
  if (!b) return;
  const n = Math.max(0, Math.min(keep, b.chars.length));
  for (let i = 0; i < n; i++) b.chars[i].el?.classList.add('on', 'ln-old');
  b.revealed = n; b.shown = n; b.cps = cps; b.typed = n >= b.chars.length;
  b.dur = 1e9; b.__ln = 1;
}
/** Any bubble with this key that someone else opened types at `cps` instead (his lines from other systems). */
export function slowAll(game, key, cps = 6) {
  const L = game.ui?.bubbles?.list;
  if (!L) return;
  for (const b of L) {
    if (b.key !== key || b.__ln || b.closing) continue;
    b.__ln = 1;
    if (b.cps > cps) { b.cps = cps; b.dur = Math.max(b.dur || 0, (b.chars?.length || 0) / cps + 2.2); }
  }
}
/** game.say with a slow typist; resolves after the text is out plus `hold` seconds. */
export function slowSay(game, anchor, text, { cps = 3, hold = 1.2, key = 'npclongneck', size = 'm', mood = 'normal', keepOpen = false } = {}) {
  const h = game.say(anchor, text, { key, size, mood, dur: 1e9 });
  if (!h) return { h: null, done: Promise.resolve(), secs: 0 };
  slowText(h, text, Math.min(1, text.length), cps); // the first character shows at once (no empty bubble)
  const b = bubbleOf(h);
  if (b) b.__ln = 1;
  const secs = text.length / cps + hold;
  const done = new Promise((r) => setTimeout(r, secs * 1000)).then(() => { if (!keepOpen) h.close(); });
  return { h, done, secs };
}

// ------------------------------------------------------------------ styles
let cssDone = false;
function css() {
  if (cssDone || typeof document === 'undefined') return;
  cssDone = true;
  const s = document.createElement('style');
  s.dataset.v26 = 'turtle';
  s.textContent = `
.bb-ch.ln-old > span { animation: none !important; }
.lnp { position: absolute; left: 14px; top: calc(228px + env(safe-area-inset-top, 0px)); z-index: 19; width: 168px;
  padding: 5px 7px 6px 34px; background: #f4e8c8; color: #3b2414; border: 2px solid #3b2414; border-radius: 3px;
  box-shadow: 0 3px 0 rgba(30, 16, 8, .45); font-family: var(--font-body, 'TBME Body'); font-size: 13px; line-height: 13px;
  pointer-events: auto; cursor: pointer; user-select: none; -webkit-user-select: none; -webkit-tap-highlight-color: transparent;
  transform-origin: 20% 0; animation: lnp-in .45s cubic-bezier(.3, 1.4, .5, 1) both; }
.lnp:hover { animation: lnp-sway .9s ease-in-out; }
.lnp:active { translate: 0 2px; }
@keyframes lnp-in { 0% { transform: translateX(-180px) rotate(-10deg); } 100% { transform: none; } }
@keyframes lnp-sway { 0%, 100% { rotate: 0deg; } 30% { rotate: -3deg; } 65% { rotate: 2deg; } }
.lnp canvas { position: absolute; left: 4px; top: 5px; width: 24px; height: 28px; image-rendering: pixelated; }
.lnp b { font-family: var(--font-title, 'TBME Title'); font-weight: normal; font-size: 13px; }
.lnp .lnp-t { white-space: nowrap; overflow: hidden; }
.lnp .lnp-dots::after { content: ''; animation: lnp-dots 3s steps(1) infinite; }
@keyframes lnp-dots { 0% { content: ''; } 25% { content: '.'; } 50% { content: '..'; } 75% { content: '...'; } }
.lnp .lnp-bar { position: relative; height: 8px; margin: 4px 0 3px; border: 2px solid #3b2414; background: #d8c8a0; }
.lnp .lnp-bar i { position: absolute; left: 0; top: 0; bottom: 0; background: #5a8a3a; }
.lnp .lnp-bar s { position: absolute; top: -2px; bottom: -2px; width: 2px; background: #3b2414; }
.lnp .lnp-n { font-size: 11px; color: #6a4a2a; white-space: nowrap; }
body.feast-cam .lnp, body.lab-mode .lnp, body.pc-mode .lnp, body.lt-pc .lnp, body.home-mode .lnp { display: none; }
.lnt-dim { position: fixed; inset: 0; z-index: 80; background: rgba(20, 12, 8, .55); }
.lnt { position: fixed; z-index: 81; left: 50%; top: 50%; width: min(440px, calc(100vw - 32px)); max-height: calc(100vh - 40px);
  transform: translate(-50%, -50%); display: flex; flex-direction: column; color: #3b2414; font-family: var(--font-body, 'TBME Body');
  animation: lnt-in .35s cubic-bezier(.3, 1.3, .5, 1) both; }
@keyframes lnt-in { 0% { transform: translate(-50%, -50%) scaleY(.08); } 100% { transform: translate(-50%, -50%); } }
.lnt-rod { height: 14px; margin: 0 -10px; background: #8a5a30; border: 2px solid #3b2414; border-radius: 7px; box-shadow: inset 0 -4px 0 #6a4224, inset 0 3px 0 #a8743e; flex: none; }
.lnt-paper { background: #f1e3bd; border: 2px solid #3b2414; border-top: 0; border-bottom: 0; padding: 12px 18px 12px; overflow: auto; min-height: 0; }
.lnt h2 { margin: 0; font-family: var(--font-title, 'TBME Title'); font-weight: normal; font-size: 26px; line-height: 28px; text-align: center; color: #3b2414; }
.lnt .lnt-sub { text-align: center; font-size: 13px; color: #7a5a36; margin: 2px 0 10px; }
.lnt .lnt-body p { margin: 0 0 10px; font-size: 15px; line-height: 19px; }
.lnt .lnt-body p .lnt-new { background: #5a8a3a; color: #f1e3bd; padding: 0 2px; }
.lnt .lnt-body .lnt-todo { color: #9a7a52; letter-spacing: 2px; }
.lnt .lnt-btns { display: flex; gap: 8px; justify-content: center; margin-top: 8px; }
/* [v35 ui-panels] kit buttons opt out */ .lnt button:not(.pk-x):not(.pk-btn):not(.fk-btn) { font: inherit; font-family: var(--font-title, 'TBME Title'); font-size: 15px; color: #3b2414; background: #e2c88c; border: 2px solid #3b2414;
  border-radius: 3px; padding: 4px 12px 5px; box-shadow: 0 3px 0 #3b2414; cursor: pointer; }
.lnt button:not(.pk-x):not(.pk-btn):not(.fk-btn):active { translate: 0 2px; box-shadow: 0 1px 0 #3b2414; }
/* [v35 ui-panels] the scroll as a physical object: painted rods with brass finials, a parchment tile, pixel-size type, kit buttons */
.lnt { width: min(560px, calc(100vw - 48px)); animation: lnt-in .3s steps(6) both; }
.lnt-rod.pk-rod { height: 20px; margin: 0 -16px; border: 0; border-radius: 0; box-shadow: none; position: relative; z-index: 1; }
.lnt-rod.pk-rod:first-child { margin-bottom: -4px; }
.lnt-rod.pk-rod:last-child { margin-top: -4px; }
.lnt-paper.paper { border: 2px solid #2a1a14; border-top: 0; border-bottom: 0; padding: 16px 22px 14px; box-shadow: inset 4px 0 0 rgba(110, 70, 30, .22), inset -4px 0 0 rgba(110, 70, 30, .22), 6px 0 0 rgba(20, 10, 4, .35); }
.lnt h2 { font-size: 42px; line-height: 42px; color: #3b2414; text-shadow: 2px 2px 0 #e0c088; }
.lnt .lnt-sub { font-size: 18px; line-height: 20px; margin: 4px 0 12px; padding-bottom: 8px; border-bottom: 2px dashed #b08a58; }
.lnt .lnt-body p { font-size: 20px; line-height: 24px; margin: 0 0 12px; }
.lnt .lnt-body p .lnt-new { padding: 0 3px; }
.lnt .lnt-btns { gap: 12px; margin-top: 10px; }
.lnt .lnt-btns .pk-btn { height: 42px; padding: 0 10px; border-radius: 0; box-shadow: none; font-size: 20px; }
.lnt .lnt-btns .pk-btn.go { color: #fff7e0; }
.lnt .lnt-btns .pk-btn.wood { color: #fff3d0; }
.lnt .lnt-btns .pk-btn:active { translate: none; box-shadow: none; }
.lnt > .pk-x { position: absolute; right: -24px; top: -10px; z-index: 3; }
/* [v36 ui-papers] the transcript scroll, sized to its words */
.lnt.lnt36 { width: min(600px, calc(100vw - 48px)); }
.lnt36 .lnt-paper { display: flex; flex-direction: column; min-height: 0; padding: 18px 26px 16px; }
.lnt36 .lnt-head { display: flex; align-items: center; gap: 16px; }
.lnt36 .lnt-por { flex: none; width: 78px; height: 88px; display: grid; place-items: center; overflow: hidden; background: #7aa8a0; box-shadow: inset 0 0 0 3px #2a1a14, inset 0 -18px 0 #5a8a80, inset 0 -21px 0 #2a1a14, 4px 4px 0 rgba(30, 16, 8, .3); }
.lnt36 .lnt-por canvas { width: 72px; height: 84px; image-rendering: pixelated; margin-top: 4px; }
.lnt36 .lnt-ht { text-align: left; }
.lnt36 h2 { text-align: left; }
.lnt36 .lnt-sub { text-align: left; font-size: 21px; line-height: 22px; margin: 4px 0 0; padding: 0; border: 0; color: #7a5a36; }
.lnt36 .lnt-meta { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin: 14px 0 10px; padding: 8px 10px; background: rgba(255, 246, 220, .55); box-shadow: 0 0 0 3px #b08a58; }
.lnt36 .lnt-days { display: flex; gap: 10px; }
.lnt36 .lnt-day { display: flex; flex-direction: column; align-items: center; gap: 2px; font-size: 21px; line-height: 20px; color: #9a7a52; }
.lnt36 .lnt-day em { font-style: normal; }
.lnt36 .lnt-day img { image-rendering: pixelated; filter: grayscale(1) opacity(.45); }
.lnt36 .lnt-day.on img { filter: none; }
.lnt36 .lnt-day.on { color: #3b2414; }
.lnt36 .lnt-day.now img { animation: lnt-sun 2.4s steps(8) infinite; }
.lnt36 .lnt-wc { display: grid; grid-template-columns: auto auto; align-items: baseline; column-gap: 6px; row-gap: 6px; justify-items: start; }
.lnt36 .lnt-wc b { font-family: var(--font-title, 'TBME Title'); font-weight: 400; font-size: 42px; line-height: 38px; color: #3b6a2a; }
.lnt36 .lnt-wc span { font-size: 21px; color: #7a5a36; }
.lnt36 .lnt-g { grid-column: 1 / -1; position: relative; width: 180px; height: 15px; background: #6a4a32; box-shadow: 0 0 0 3px #2a1a14, inset 0 3px 0 #4e3424; }
.lnt36 .lnt-g i { position: absolute; left: 0; top: 0; bottom: 0; min-width: 3px; background: repeating-linear-gradient(90deg, #6cc04a 0 9px, #3f8a30 9px 12px); box-shadow: inset 0 3px 0 #b4ec84; }
.lnt36 .lnt-lessons { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin: 2px 0 12px; }
.lnt36 .lnt-ll { font-size: 21px; color: #7a5a36; margin-right: 6px; text-transform: uppercase; letter-spacing: 1px; }
.lnt36 .lnt-les { min-width: 40px; padding: 2px 6px 3px; text-align: center; font-family: var(--font-title, 'TBME Title'); font-size: 21px; line-height: 22px; }
.lnt36 .lnt-les.heard { color: #fff4dc; background: #3f7a34; box-shadow: 0 0 0 3px #2a1a14, 3px 3px 0 3px rgba(30, 16, 8, .25); }
.lnt36 .lnt-les.now { color: #3b2414; background: #ffd860; box-shadow: 0 0 0 3px #2a1a14, 3px 3px 0 3px rgba(30, 16, 8, .25); animation: lnt-now 1.2s steps(2) infinite; }
.lnt36 .lnt-les.todo { color: #a8906c; background: transparent; box-shadow: 0 0 0 3px transparent; outline: 3px dashed #c4a676; outline-offset: -3px; }
.lnt36 .lnt-body { overflow-y: auto; min-height: 0; flex: 0 1 auto; scrollbar-width: none; padding: 2px 4px 0 0; }
.lnt36 .lnt-body::-webkit-scrollbar { display: none; }
.lnt36 .lnt-body p { font-size: 21px; line-height: 26px; margin: 0 0 12px; }
.lnt36 .lnt-no { display: inline-block; min-width: 32px; margin-right: 8px; padding: 0 4px; text-align: center; font-family: var(--font-title, 'TBME Title'); font-weight: 400; color: #a0361e; box-shadow: 0 0 0 3px #a0361e; }
.lnt36 .lnt-body p .lnt-new { padding: 0 3px; animation: lnt-ink .6s steps(3) both; }
.lnt36 .lnt-pen { display: inline-block; width: 3px; height: 20px; margin-left: 4px; vertical-align: -3px; background: #3b2414; animation: lnt-caret 1s steps(1) infinite; }
.lnt36 .lnt-lines { display: grid; gap: 14px; margin: 2px 0 14px 44px; }
.lnt36 .lnt-lines i { display: block; height: 3px; background: repeating-linear-gradient(90deg, #c4a676 0 12px, transparent 12px 18px); }
.lnt36 .lnt-foot { margin-top: 4px; font-size: 21px; line-height: 24px; color: #8a6a44; text-align: center; }
.lnt36 .lnt-btns { gap: 16px; margin-top: 14px; align-items: flex-end; }
@keyframes lnt-sun { 50% { rotate: 45deg; } }
@keyframes lnt-now { 50% { translate: 0 -2px; } }
@keyframes lnt-ink { 0% { background: transparent; color: #3b2414; } 100% { } }
@keyframes lnt-caret { 50% { opacity: 0; } }
@media (max-height: 560px) { .lnt36 .lnt-meta { margin: 8px 0 6px; } .lnt36 .lnt-por { width: 60px; height: 68px; } .lnt36 .lnt-por canvas { width: 54px; height: 63px; } }
@media (max-width: 600px) { .lnp { top: calc(206px + env(safe-area-inset-top, 0px)); width: 140px; font-size: 12px; } }
`;
  document.head.appendChild(s);
}

// [v26 faces3d] the pip's portrait is the real 3D Longneck rig (NpcTalk3D snapshot, 24 x 28 px = its CSS box), never 2D
function drawHead(cv) {
  const k = Math.max(1, Math.min(3, Math.round(window.devicePixelRatio || 1)));
  const src = FACE3D.canvas?.({ who: 'npc', npc: 'longneck', frame: 'bust' }, 24 * k, 28 * k);
  cv.width = 24 * k; cv.height = 28 * k;
  if (src) cv.getContext('2d').drawImage(src, 0, 0);
}

// ------------------------------------------------------------------ the pip
export class TalkPip {
  constructor(game, { onTap } = {}) {
    this.game = game;
    this.onTap = onTap;
    this.el = null;
    this.key = '';
  }
  ensure() {
    if (this.el) return this.el;
    const root = this.game.ui?.root || document.getElementById('ui');
    if (!root) return null;
    css();
    const el = document.createElement('div');
    el.className = 'lnp';
    el.setAttribute('role', 'button');
    el.setAttribute('aria-label', 'Old Longneck is still talking. Tap to read what he said so far.');
    el.innerHTML = `<canvas width="24" height="28"></canvas><div class="lnp-t"><b>Old Longneck</b></div><div class="lnp-t">is still talking<span class="lnp-dots"></span></div><div class="lnp-bar"><i></i>${[1, 2].map((k) => `<s style="left:calc(${(100 * k) / LONG_TALK_DAYS}% - 1px)"></s>`).join('')}</div><div class="lnp-n"></div>`;
    drawHead(el.querySelector('canvas'));
    el.addEventListener('pointerdown', (e) => e.stopPropagation());
    el.addEventListener('click', (e) => { e.stopPropagation(); this.game.audio?.play?.('page', { volume: 0.4 }); this.onTap?.(); });
    root.appendChild(el);
    this.el = el;
    return el;
  }
  set(show, { n = 0, day = 1 } = {}) {
    if (!show) { this.hide(); return; }
    const el = this.ensure();
    if (!el) return;
    if (el.style.display === 'none') el.style.display = '';
    const key = `${n}|${day}`;
    if (key === this.key) return;
    this.key = key;
    const w = wordsIn(n);
    el.querySelector('.lnp-bar i').style.width = `${Math.round((100 * n) / N_TOKENS)}%`;
    el.querySelector('.lnp-n').textContent = `word ${w}/${N_WORDS} · day ${day} of ${LONG_TALK_DAYS}`;
  }
  hide() {
    if (!this.el || this.el.style.display === 'none') return;
    this.el.style.display = 'none';
    this.key = '';
  }
  dispose() { this.el?.remove(); this.el = null; }
}

// ------------------------------------------------------------------ the transcript scroll
/** Opens the scroll; returns { close }. n = tokens said, done = finished. */
export function openTranscript(game, { n, day, done, onLook } = {}) {
  css();
  injectPanelKit(); injectPaperCSS(); // [v35 ui-panels]
  // [v36 ui-papers] a scroll that fits what he has said: his portrait, the three days as sun tokens, a word gauge,
  // the lessons as a row of numbered tabs (heard / now / still to come), and pencil lines for the rest of the
  // paragraph he is on. No wide empty sheet; plank buttons.
  const paras = transcript(n);
  const last = paras.length - 1;
  const ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X'];
  const body = paras.map((p, i) => {
    const mark = `<b class="lnt-no">${ROMAN[i] || i + 1}</b>`;
    if (i !== last || done) return `<p>${mark}${esc(p)}</p>`;
    const k = p.lastIndexOf(' ');
    return `<p>${mark}${esc(p.slice(0, k + 1))}<span class="lnt-new">${esc(p.slice(k + 1))}</span><span class="lnt-pen"></span></p>
      <div class="lnt-lines" aria-hidden="true"><i style="width:72%"></i><i style="width:46%"></i></div>`;
  }).join('') || '<p class="lnt-todo">. . .</p>';
  const w = wordsIn(n);
  const sun = (k) => `<span class="lnt-day${k <= day || done ? ' on' : ''}${k === day && !done ? ' now' : ''}">${ico2('sun')}<em>Day ${k}</em></span>`;
  const lessons = Array.from({ length: N_PARAS }, (_, i) => {
    const st = done || i < last ? 'heard' : i === last ? 'now' : 'todo';
    return `<span class="lnt-les ${st}" title="${st === 'heard' ? 'Heard' : st === 'now' ? 'He is on this one' : 'Still to come'}">${ROMAN[i] || i + 1}</span>`;
  }).join('');
  const dim = document.createElement('div');
  dim.className = 'lnt-dim';
  const el = document.createElement('div');
  el.className = 'lnt lnt36';
  el.setAttribute('role', 'dialog');
  el.innerHTML = `<div class="lnt-rod pk-rod"></div><div class="lnt-paper paper paper--parchment">
      <div class="lnt-head"><div class="lnt-por"><canvas width="24" height="28"></canvas></div>
        <div class="lnt-ht"><h2>The Long Talk</h2><div class="lnt-sub">Old Longneck, Mistfall Hollow</div></div></div>
      <div class="lnt-meta"><div class="lnt-days">${[1, 2, 3].slice(0, LONG_TALK_DAYS).map(sun).join('')}</div>
        <div class="lnt-wc"><b>${w}</b><span>/ ${N_WORDS} words</span><span class="lnt-g"><i style="width:${Math.round((100 * w) / N_WORDS)}%"></i></span></div></div>
      <div class="lnt-lessons"><span class="lnt-ll">Lessons</span>${lessons}</div>
      <div class="lnt-body">${body}</div>
      ${done ? '' : '<div class="lnt-foot">He talks slowly. Come back tomorrow for more.</div>'}
      <div class="lnt-btns">${onLook && !done ? fkBtn('go', 'Go look', { icon: 'eye', attrs: 'data-a="look"' }) : ''}${fkBtn('wood', 'Close', { attrs: 'data-a="close"' })}</div></div><div class="lnt-rod pk-rod"></div>${pkX()}`;
  el.querySelector('.pk-x').dataset.a = 'close';
  pkWire(el, (k, o) => game.audio?.play?.(k, o));
  game.audio?.play?.('page', { volume: 0.35 });
  document.body.append(dim, el);
  fkWire(el, (k, o) => game.audio?.play?.(k, o));
  // his portrait: the 3D rig's bust, at device pixels
  try { const cv = el.querySelector('.lnt-por canvas'); const k = Math.max(1, Math.min(3, Math.round(window.devicePixelRatio || 1))); const src = FACE3D.canvas?.({ who: 'npc', npc: 'longneck', frame: 'bust' }, 24 * k * 3, 28 * k * 3); if (src) { cv.width = src.width; cv.height = src.height; cv.getContext('2d').drawImage(src, 0, 0); } else drawHead(cv); } catch { /* portrait optional */ }
  const scroll = el.querySelector('.lnt-body');
  scroll.scrollTop = scroll.scrollHeight;
  let open = true;
  const close = () => {
    if (!open) return;
    open = false;
    dim.remove(); el.remove();
    window.removeEventListener('keydown', onKey, true);
    game.audio?.play?.('page', { volume: 0.3 });
  };
  const onKey = (e) => { if (e.key === 'Escape') { e.stopPropagation(); close(); } };
  window.addEventListener('keydown', onKey, true);
  for (const x of [dim, el]) x.addEventListener('pointerdown', (e) => e.stopPropagation());
  dim.addEventListener('click', (e) => { e.stopPropagation(); close(); });
  el.addEventListener('click', (e) => {
    e.stopPropagation();
    const a = e.target.closest('[data-a]')?.dataset.a;
    if (a === 'close') close();
    else if (a === 'look') { close(); onLook?.(); }
  });
  return { close, el };
}
