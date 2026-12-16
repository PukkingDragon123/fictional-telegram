// [v31 kinetic] Quest toasts (src/game/Quests.js calls showQuestToast): no boxes, the notebook's
// news floats over the pond in the kinetic pixel text (src/ui/kinetic/floatText.js).
//
//   kind 'new'          NEW QUEST + the quest title + the first step
//   kind 'side'         an ERRAND from a neighbour + its intro line
//   kind 'quest'        QUEST COMPLETE! (a shout) + the title + the reward in gold
//   kind 'chapter'      a big title card: CHAPTER N / the chapter's name / its tagline
//   kind 'chapterDone'  CHAPTER N COMPLETE in gold + the reward
//   kind 'daily'        TODAY'S GOALS + the three goals
//   kind 'dailyDone'    a goal ticked + its coins
// Toasts queue up so two never talk over each other.
import { floatAt, floatTitle, floatSize } from './kinetic/floatText.js';
import { noticePanel } from './kinetic/dialogue.js'; // [v31 dialogue]

const wait = (s) => new Promise((r) => setTimeout(r, s * 1000));
let chain = Promise.resolve();
let queued = 0;

function rewardText(game, R) {
  try { return game.quests?.rewardText?.(R) || ''; } catch { return ''; }
}

let G = null;
function play(game, t) {
  G = game;
  const R = t.reward;
  switch (t.kind) {
    case 'new':
      game.audio?.play?.('stamp', { volume: 0.35 });
      return centred([
        { text: 'NEW QUEST', font: 'tiny', k: 2, fill: '#ffe066' },
        { text: t.title, font: 'bold', k: 2, style: 'excited', delay: 0.2 },
        { text: t.line, font: 'body', delay: 0.6 },
      ], 3600);
    case 'side':
      game.audio?.play?.('paper', { volume: 0.35 });
      return centred([
        { text: 'ERRAND', font: 'tiny', k: 2, fill: '#9de8ff' },
        { text: t.title, font: 'bold', k: 1, style: 'happy', delay: 0.2 }, // [v35 ui-hud] k 1: an errand is small news
        { text: t.line, font: 'body', delay: 0.5 },
      ], 3000);
    case 'sides': { // [v35 ui-hud] errands that arrive together share one card
      const list = t.list || [];
      if (list.length < 2) return list[0] ? play(game, list[0]) : null;
      game.audio?.play?.('paper', { volume: 0.4 });
      const shown = list.slice(0, 3), more = list.length - shown.length;
      return centred([
        { text: `${list.length} NEW ERRANDS`, font: 'tiny', k: 2, fill: '#9de8ff' },
        ...shown.map((e, i) => ({ text: '• ' + e.title, font: 'bold', style: 'happy', delay: 0.2 + i * 0.15 })),
        { text: more > 0 ? `+${more} more in the notebook` : 'The notebook has the details', font: 'body', delay: 0.7 },
      ], 3000);
    }
    case 'quest': {
      const rw = rewardText(game, R);
      game.audio?.play?.('stamp', { volume: 0.45 });
      return centred([
        { text: 'QUEST COMPLETE!', font: 'bold', k: 2, style: 'shout' },
        { text: t.title, font: 'body', delay: 0.35 },
        rw ? { text: '+ ' + rw, font: 'bold', style: 'gold', delay: 0.7 } : null,
      ], 3400);
    }
    case 'dailyDone': {
      const rw = rewardText(game, R);
      return centred([
        { text: '✓ ' + t.title, font: 'body', style: 'happy' },
        rw ? { text: '+ ' + rw, font: 'bold', style: 'gold', delay: 0.3 } : null,
      ], 2600, 0.2);
    }
    case 'daily':
      return centred([
        { text: t.title, font: 'tiny', k: 2, fill: '#ffe066' },
        ...(t.lines || []).map((l, i) => ({ text: '• ' + l, font: 'body', delay: 0.3 + i * 0.25 })),
      ], 4200);
    case 'chapter': {
      const h = floatTitle({ kicker: `CHAPTER ${t.n}`, title: t.title, sub: t.line, style: 'shout', y: 0.24, ms: 3600 });
      return Promise.race([h.done, wait(6)]);
    }
    case 'chapterDone': {
      const rw = R?.text || rewardText(game, R);
      const h = floatTitle({ kicker: `CHAPTER ${t.n} COMPLETE`, title: t.title, sub: rw ? 'Unlocked: ' + rw : '', style: 'gold', y: 0.24, ms: 3200 });
      game.particles?.confetti?.(game.fox?.x || 0, (game.fox?.y || 0) + 1.6, game.fox?.z || 0, 50);
      return Promise.race([h.done, wait(6)]);
    }
    default:
      return centred([{ text: t.title, font: 'bold', k: 2 }, { text: t.line, font: 'body', delay: 0.3 }], 3000);
  }
}

// [v35 ui-hud] where the news panel may go (art px). Centred on the screen, as wide as the gap between
// the left HUD (coins, notebook, quest slip) and the right (watch, book) allows, and under the top-centre
// pieces (creature-cam chip, BLUEPRINT stamp). With no room between the corners (phones) it goes under them.
function hudZone(W, H, S) {
  const vw = W * S, vh = H * S, gap = 10;
  const rect = (sel) => {
    const e = typeof document !== 'undefined' && document.querySelector(sel);
    if (!e) return null;
    const b = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return b.width < 2 || b.height < 2 || cs.visibility === 'hidden' || +cs.opacity < 0.05 || b.top > vh * 0.45 ? null : b;
  };
  const all = (sels) => sels.map(rect).filter(Boolean);
  const Lh = all(['.hud2', '.qn', '.qn-peek']), Rh = all(['.bigclock-host', '#b-menu']), Th = all(['.trackchip.on', '.bp-stamp']);
  const left = Math.max(0, ...Lh.map((b) => b.right)), right = Math.min(vw, ...Rh.map((b) => b.left));
  let top = Math.max(0, ...Th.map((b) => b.bottom)) + gap;
  let maxW = Math.floor((Math.min(vw / 2 - left, right - vw / 2) - gap) * 2 / S);
  if (maxW < 150) { top = Math.max(top, ...[...Lh, ...Rh].map((b) => b.bottom + gap)); maxW = W - 16; }
  return { maxW: Math.min(maxW, 300), top: Math.ceil(top / S) };
}

// lines centred under each other near the top of the screen, always on their pixel panel: the lines
// are held together and leave together, and the panel only goes once the last letter has left, so
// news never floats loose over the world. A cutscene starting mid-toast clears it at once.
// [v35 ui-hud] the panel sits in hudZone(), clear of every HUD piece (it was 280+ art px wide at 13% down,
// over the quest slip and the clock); `y` is kept for callers but the zone decides
async function centred(lines, ms, y = 0.13) { // eslint-disable-line no-unused-vars
  const game = G;
  const { W, H, S } = floatSize();
  const Z = hudZone(W, H, S || 1);
  const L = lines.filter((x) => x && x.text);
  let top = Z.top + 8;
  const hs = [];
  for (const l of L) {
    const k = l.k || 1;
    const maxW = Math.max(40, Math.floor((Z.maxW - 22) / k));
    const look = { font: l.font || 'body', k, ...(l.fill ? { fill: l.fill } : {}), maxW };
    const yy = top;
    const h = floatAt({ text: l.text, style: l.style || 'say', k, hold: true, delay: l.delay || 0, look, fixed: (it) => [Math.round(W / 2 - it.W / 2), yy] });
    hs.push(h);
    top += h.height + 3;
  }
  // [v31 dialogue] the news sits on a pixel panel, never as loose words on the world
  const top0 = Z.top + 8, boxW = Math.min(Z.maxW, Math.max(...hs.map((h) => h.width || 0)) + 22), boxH = top - top0 + 10; // [v35 ui-hud]
  let gone = 0; // [v35 ui-hud] the panel never stays up empty (e.g. after clearFloats): it goes with the last line
  for (const h of hs) h.done?.then(() => { gone++; });
  const off = noticePanel(() => (gone >= hs.length ? null : { x: Math.round(W / 2 - boxW / 2), y: top0 - 8, w: boxW, h: boxH }));
  const cine = () => !!(game?.director?.active || game?.cutscene?.active);
  // [v35 ui-hud] by the clock: counting 0.1 s ticks ran long whenever frames were slow (a 3 s hold took 20 s+)
  const until = async (p, s) => { let end = false; p.then(() => { end = true; }); const t1 = performance.now() + s * 1000; while (!end && !cine() && performance.now() < t1) await wait(0.1); };
  const chars = L.reduce((n, l) => n + String(l.text).length, 0);
  await until(Promise.all(hs.map((h) => h.typed)), 2 + chars / 20);
  if (!cine()) await until(new Promise(() => {}), ms / 1000);
  for (const h of hs) h.dismiss();
  await Promise.race([Promise.all(hs.map((h) => h.done)), wait(1.5)]);
  off();
}

/** a toast is playing or waiting (the director holds its scenes until they're done) */
export function questToastBusy() { return queued > 0; }

// never over a cinematic: wait (up to a minute) for the director's scene to end
async function idle(game) {
  for (let i = 0; i < 600 && (game.director?.active || game.cutscene?.active); i++) await wait(0.1);
}

// [v35 ui-hud] errands queued before their card starts playing join it ("3 NEW ERRANDS"), so a batch of
// unlocks is one short card, not a minute-long chain over the HUD
let sideBatch = null;
export function showQuestToast(game, t) {
  if (!t) return;
  if (t.kind === 'side') {
    if (sideBatch) { sideBatch.push(t); return; }
    if (queued > 6) return;
    sideBatch = [t];
    t = { kind: 'sides', list: sideBatch };
  }
  if (queued > 6) return; // a flood (old saves catching up): drop the rest
  queued++;
  const card = t;
  chain = chain.then(() => idle(game)).then(() => { if (card.kind === 'sides' && sideBatch === card.list) sideBatch = null; return play(game, card); }).catch((e) => console.warn('[questToast]', e)).then(() => { queued--; return wait(0.15); });
}

