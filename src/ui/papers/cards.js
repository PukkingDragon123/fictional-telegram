// [v36 ui-papers] The little paper cards the player taps open all the time, rebuilt as physical
// field cards (fieldkit.js): the building sheet (UI.showStructureInfo), crop / storage / hutch /
// nest / bug-hotel cards and the new-species discovery. Each function is the body of the UI method
// of the same name (UI.js delegates here); behaviour and buttons are unchanged.
import { fkBtn, fkWire, fkRelabel, fkHead, fkTags, fkSlots, fkNote, fkRule, fkActs, fkGauge, ico, esc, sketchImg, sketchURL } from './fieldkit.js';
import { hasSprite } from '../sprites.js';
import { stamp } from '../paper.js';
import { WANT_INFO } from '../../data/bears.js';
import { FOOD_ITEMS, STORAGE } from '../../data/foods.js';
import { CROPS, STAGE_NAMES, CROP_STAGES } from '../../data/crops.js';
import { BREEDS } from '../../data/livestock.js';
import { EFFECTS } from '../../data/bugs.js';
import { fishIconURL } from '../../game/fishSprites.js';

const $ = (sel, root) => root.querySelector(sel);
const W = 560;
const sfxOf = (ui) => (n, o) => { try { ui.game.audio.play(n, o); } catch { /* optional */ } };
const okBtn = (label = 'OK') => fkBtn('go', label, { id: 'm-ok', icon: 'check' });
const field = (ui, html, onBind, extra = {}) => ui.showModal(html, {
  cls: `pp-field ${extra.cls || ''}`, width: extra.width || W,
  onBind: (c) => {
    fkWire(c, sfxOf(ui));
    const ok = $('#m-ok', c);
    if (ok) ok.onclick = () => { ui.click(); ui.closeModal(); };
    onBind?.(c);
  },
});
const pct = (v) => `${Math.max(0, Math.min(100, Math.round(v * 100)))}%`;

// ------------------------------------------------------------------ the building sheet (tap ANY building)
export function structureInfo(ui, s, { sell = false } = {}) {
  const game = ui.game, d = s.def;
  const bm = game.buildMove;
  const refund = bm ? bm.refund(s) : Math.floor((s.paid || 0) * 0.5);
  const lodge = d.beavers ? (game.beavers?.list || []).filter((b) => b.lodge === s).length : 0;
  const tags = [];
  if (!s.built) tags.push({ icon: ico('hammer', 2), value: pct(s.progress), label: 'Building', gauge: s.progress, gtone: 'gold' });
  if (d.food) {
    const W2 = WANT_INFO[d.food.kind];
    const fr = (s.stock || 0) / (d.food.max || 1);
    tags.push({ icon: ico(W2?.icon || 'food', 2), value: `${Math.floor(s.stock || 0)}<small>/${d.food.max}</small>`, label: W2 ? W2.name : d.food.kind, gauge: fr });
  }
  if (d.beauty) tags.push({ icon: ico('beauty', 2), value: `+${d.beauty}`, label: 'Beauty', tone: 'good' });
  if (d.maxHp < 90 || s.maxHp < 90) { const hp = Math.max(0, s.hp / s.maxHp); tags.push({ icon: ico('hammer', 2), value: pct(hp), label: 'Condition', gauge: hp }); }
  if (d.gate) tags.push({ icon: ico('gate', 2), value: s.open ? 'Open' : 'Shut', label: 'Gate', tone: s.open ? 'good' : 'bad' });
  if (lodge) tags.push({ icon: ico('home', 2), value: `${lodge}`, label: lodge > 1 ? 'Beavers' : 'Beaver' });
  tags.push({ icon: ico('coin', 2), value: `${refund}`, label: 'Sells for', tone: 'gold' });
  const html = `
    ${fkHead({ icon: ico(d.icon, 3), title: d.name, sub: esc(d.desc) })}
    ${fkTags(tags)}
    <div class="fk-staff"></div>
    ${fkActs(`${d.gate ? fkBtn('brass', s.open ? 'Close gate' : 'Open gate', { id: 'm-gate', icon: 'gate' }) : ''}${fkBtn('sell', `Sell +${refund}`, { id: 'm-del', icon: 'coin' })}${okBtn()}`)}`;
  field(ui, html, (c) => {
    // the building tap card is gone (BuildMove.MOVE_UI): selling asks right here, a second press sells
    const del = $('#m-del', c);
    const arm = () => {
      if (del.dataset.armed) return;
      del.dataset.armed = '1';
      fkRelabel(del, `Sure? +${refund}`);
      del.classList.add('fk-armed');
      if (lodge) del.closest('.fk-acts')?.insertAdjacentHTML('beforebegin', `<div class="fk-warn">${ico('warning', 2)}<b>The ${lodge} beaver${lodge > 1 ? 's' : ''} inside move out!</b></div>`);
    };
    del.onclick = () => {
      if (!del.dataset.armed) { ui.click(); arm(); game.audio.play('stamp', { volume: 0.3, pitch: 1.2 }); return; }
      game.audio.play('coins', { volume: 0.35 });
      ui.closeModal();
      if (bm) bm.sell(s); else game.demolishAt(s.x, s.z);
    };
    if (sell) arm();
    // workers / residents / upgrades (StaffUI.decorateCard) on a pinned roster slip
    const reopen = () => { if (!s.removed) ui.showStructureInfo(s); };
    const host = $('.fk-staff', c);
    game.staff?.decorateCard?.(host, s, { closeCard: () => ui.closeModal(), renderCard: () => { ui.closeModal(); reopen(); } });
    const sb = $('.st-bm', host);
    if (sb) dressStaff(sb, ui); else host.remove();
    const g = $('#m-gate', c);
    if (g) g.onclick = () => { ui.click(); game.audio.play('gate', { volume: 0.4 }); game.tapStructure(s); ui.closeModal(); };
  });
}
// the staff buttons become small planks (same data-sa hooks, StaffUI's own click handler still runs)
const SA = { interview: ['brass', 'st_clip'], assign: ['wood', 'staff'], slots: ['wood', 'coin'], comfort: ['wood', 'coin'], beds: ['wood', 'coin'] };
function dressStaff(sb, ui) {
  sb.querySelectorAll('button.st-bmb').forEach((b) => {
    const a = b.dataset.sa;
    let [kind, icon] = SA[a] || ['wood', ''];
    if (a === 'assign' && /MOVE/i.test(b.textContent)) icon = 'home';
    const label = b.textContent.replace(/\s+/g, ' ').trim();
    const tmp = document.createElement('div');
    tmp.innerHTML = fkBtn(kind, label, { icon: hasSprite(icon) ? icon : '', size: 's', attrs: `data-sa="${esc(a)}"${b.title ? ` title="${esc(b.title)}"` : ''}` });
    b.replaceWith(tmp.firstElementChild);
  });
  sb.insertAdjacentHTML('afterbegin', `<div class="st-bm-head">${ico('clipboard', 2)}<span>Staff roster</span></div>`);
  fkWire(sb, sfxOf(ui));
}

// ------------------------------------------------------------------ crops
// hand-placed growth stages (k ink, d dark leaf, g leaf, G leaf light, s seed, S seed shade, h shine)
const STAGE_ART = {
  seed: [
    '............',
    '............',
    '............',
    '............',
    '............',
    '............',
    '....kkkk....',
    '...kshssk...',
    '..kssssSSk..',
    '..kSssSSSk..',
    '...kSSSSk...',
    '....kkkk....',
  ],
  sprout: [
    '............',
    '.kkk....kkk.',
    'kGggk..kggGk',
    'kgggdkkdgggk',
    '.kggdkkdggk.',
    '..kkkddkkk..',
    '.....kdk....',
    '.....kdk....',
    '.....kdk....',
    '....kkdkk...',
    '............',
    '............',
  ],
  growing: [
    '.....kkk......',
    '....kGggk.....',
    '.kk.kgggk..kk.',
    'kGgkkggdk.kgGk',
    'kgggkgdkkkggGk',
    '.kggdkdkdgggk.',
    '..kkgdkdkdkk..',
    '.kGgkkddkkgGk.',
    'kgggggkdkggggk',
    '.kkdddkdkdddk.',
    '...kkkkdkkk...',
    '......kdk.....',
    '......kdk.....',
    '.....kkdkk....',
  ],
};
const STAGE_PAL = { k: '#2a1a0c', d: '#2f7a28', g: '#5aa840', G: '#a6e070', s: '#d8a868', S: '#9a6430', h: '#fff0c8' };
const stageCache = {};
function stageCanvas(k) {
  if (stageCache[k]) return stageCache[k];
  const rows = STAGE_ART[k], c = document.createElement('canvas');
  c.width = rows[0].length; c.height = rows.length;
  const g = c.getContext('2d');
  rows.forEach((r, y) => [...r].forEach((ch, x) => { if (STAGE_PAL[ch]) { g.fillStyle = STAGE_PAL[ch]; g.fillRect(x, y, 1, 1); } }));
  return (stageCache[k] = c);
}
function stageImg(k, icon, sketch) {
  if (k === 'ripe' || !STAGE_ART[k]) return sketch ? sketchImg(icon, 2) : ico(icon, 2);
  const c = stageCanvas(k);
  if (sketch) return `<img class="fk-sketch" src="${sketchURL(c, 3)}" width="${c.width * 3}" height="${c.height * 3}" alt="">`;
  const big = document.createElement('canvas'); big.width = c.width * 3; big.height = c.height * 3;
  const g = big.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(c, 0, 0, big.width, big.height);
  return `<img class="px" src="${big.toDataURL()}" width="${big.width}" height="${big.height}" alt="" style="image-rendering:pixelated">`;
}
export function cropCard(ui, s) {
  const game = ui.game;
  const C2 = CROPS[s.type];
  const F = FOOD_ITEMS[C2.item];
  const c = s.crop || { stage: 0 };
  const stage = CROP_STAGES[c.stage];
  const left = Math.ceil(game.harvest.secondsLeft(s));
  const prog = game.harvest.progress(s);
  const boost = game.harvest.boosts.get(s.id) || 1;
  const sp = C2.special && FOOD_ITEMS[C2.special];
  const ripe = stage === 'ripe';
  const icon = hasSprite(s.def.icon) ? s.def.icon : F.icon;
  const track = C2.noSeed ? '' : `<div class="fk-track">${CROP_STAGES.map((k, i) => {
    const done = i < c.stage, cur = i === c.stage;
    const art = stageImg(k, icon, i > c.stage);
    return `<div class="fk-stg${done ? ' done' : ''}${cur ? ' cur' : ''}" style="--d:${i * 70}ms"><div class="fk-pot"><span class="fk-sprout">${art}</span></div><span>${esc(STAGE_NAMES[k])}</span>${done ? `<i class="fk-tick">${ico('check', 1)}</i>` : ''}</div>`;
  }).join('<b class="fk-path"></b>')}</div>`;
  const tags = [
    ripe ? { icon: ico('check', 2), value: 'Ready', label: 'Harvest', tone: 'good', sub: boost > 1.01 ? `+${Math.round((boost - 1) * 100)}% growth` : '' } : { icon: ico('clock', 2), value: `${left}s`, label: C2.noSeed ? 'Filling up' : 'Ready in', gauge: prog, gtone: 'green', sub: boost > 1.01 ? `<b class="fk-good">+${Math.round((boost - 1) * 100)}% growth</b>` : 'normal speed' },
    { icon: ico(F.icon, 2), value: `${C2.yield[0]}-${C2.yield[1]}`, label: F.name },
    sp ? { icon: ico(sp.icon, 2), value: 'Lucky', label: sp.name, tone: 'gold' } : null,
  ];
  const html = `
    ${fkHead({ icon: ico(icon, 3), title: s.def.name, sub: ripe ? '<b class="fk-good">Ready to harvest!</b>' : esc(s.def.desc || `${STAGE_NAMES[stage]}: ready in ${left}s.`) })}
    ${track}
    ${fkTags(tags)}
    <p class="fk-pencil">${ico('pen', 1)} Sprinklers, bunnies and compost nearby grow plants faster. Rare batches give more.</p>
    ${ripe ? `<div class="fk-stampw">${stamp('Ripe!', '#2f8a3a', -10)}</div>` : ''}
    ${fkActs(okBtn())}`;
  field(ui, html, null, { width: 600 });
}

// ------------------------------------------------------------------ snack bowl / beaver food
export function storageCard(ui, s) {
  const game = ui.game;
  const S = STORAGE[s.type];
  const store = game.foodStore;
  const n = store.stored(s);
  const forBeaver = S.for === 'beaver';
  const stored = Object.entries(s.store || {}).filter(([, v]) => v >= 1);
  const options = Object.entries(store.inv).filter(([id, v]) => v >= 1 && (forBeaver ? FOOD_ITEMS[id]?.beaver : FOOD_ITEMS[id]?.bear));
  const tags = [
    { icon: ico('food', 2), value: `${n}<small>/${S.cap}</small>`, label: 'Servings', gauge: n / S.cap },
    forBeaver ? { icon: ico('coin', 2), value: `${game.beavers.credit}`, label: `Job${game.beavers.credit === 1 ? '' : 's'} paid`, tone: game.beavers.credit ? 'good' : 'bad' } : null,
  ];
  const inside = stored.length
    ? fkSlots(stored.map(([id, v]) => ({ html: ico(FOOD_ITEMS[id]?.icon, 2) || esc(id), name: `x${v}` })), Math.min(4, Math.max(stored.length, 3)), { sketch: 'food' })
    : fkNote({ sketch: forBeaver ? 'food' : 'berry', title: 'Empty', text: options.length ? 'Fill it from your food store below.' : forBeaver ? 'No beaver food! Harvest the garden or buy a veggie crate.' : 'No produce! Harvest your garden first.' });
  const fill = options.map(([id, v]) => fkBtn('brass', `${FOOD_ITEMS[id].name} x${Math.floor(v)}`, { icon: FOOD_ITEMS[id].icon, size: 's', attrs: `data-fill="${esc(id)}"` })).join('');
  const html = `
    ${fkHead({ icon: ico(s.def.icon, 3), title: s.def.name, sub: forBeaver ? 'Beavers only work when <b>paid</b>. Each serving pays a few jobs (carrots 2, corn 3, golden carrot 12).' : 'Bears grab a side dish here. Wanted snacks make them tip!' })}
    ${fkTags(tags)}
    ${fkRule('Inside')}
    ${inside}
    ${fill ? `${fkRule('Fill with')}<div class="fk-fill">${fill}</div>` : ''}
    ${fkActs(okBtn())}`;
  field(ui, html, (c) => {
    c.querySelectorAll('[data-fill]').forEach((b) => b.addEventListener('click', () => {
      game.audio.play('bowl_fill', { volume: 0.4 });
      store.fillStorage(s, b.dataset.fill); ui.closeModal(); ui.showStorageCard(s);
    }));
  });
}

// ------------------------------------------------------------------ bunny hutch
export function hutchCard(ui, s) {
  const game = ui.game;
  const bun = game.landAnimals.bunniesOf(s);
  const items = bun.map((b) => ({ html: ui.natImg(`${b.art}_idle`, 2) || ico('rabbit', 2), name: esc(b.name) + (b.age < 60 ? ' <small>baby</small>' : '') }));
  const html = `
    ${fkHead({ icon: ico(hasSprite('rabbit') ? 'rabbit' : s.def.icon, 3), title: s.def.name, sub: 'Bunnies fertilize crops nearby and have babies while there\'s room.' })}
    ${fkTags([
      { icon: ico('heart', 2), value: `${bun.length}<small>/4</small>`, label: 'Bunnies', gauge: bun.length / 4, gtone: 'blue' },
      { icon: ico('sparkle', 2), value: '+40%', label: 'Crop growth', tone: 'good' },
      { icon: ico('clover', 2), value: '3', label: 'Tiles around', sub: 'luckier batches' },
    ])}
    ${fkRule('Who lives here')}
    ${fkSlots(items, 4, { sketch: hasSprite('rabbit') ? 'rabbit' : 'heart', label: 'free bed' })}
    ${fkActs(okBtn())}`;
  field(ui, html);
}

// ------------------------------------------------------------------ duck / goose nest
export function nestCard(ui, s) {
  const game = ui.game;
  const L = game.livestock;
  const eggs = s.eggs || [];
  const res = L.residents(s);
  const value = eggs.reduce((a, e) => a + L.eggValue(e), 0);
  const cap = s.def.nest.cap;
  const eggSlots = eggs.map((e) => ({
    html: ico('egg', 2), cls: e.golden ? 'fk-shine' : '',
    name: e.fertile ? `${Math.max(0, Math.ceil(e.t))}s` : 'sell',
  }));
  const html = `
    ${fkHead({ icon: ico(hasSprite(s.def.icon) ? s.def.icon : 'egg', 3), title: s.def.name, sub: res.length ? `Home to ${res.map((b) => `<b>${esc(b.name)}</b>`).join(', ')}.` : 'Nobody has moved in yet.' })}
    ${fkTags([
      { icon: ico('home', 2), value: `${res.length}<small>/${cap}</small>`, label: 'Living here', gauge: res.length / cap, gtone: 'blue' },
      { icon: ico('egg', 2), value: `${eggs.length}`, label: eggs.length === 1 ? 'Egg' : 'Eggs' },
      { icon: ico('coin', 2), value: `${value}`, label: 'Eggs worth', tone: 'gold' },
    ])}
    ${eggs.length
      ? `${fkRule('In the straw')}${fkSlots(eggSlots, Math.max(3, eggs.length), { sketch: 'egg' })}<p class="fk-pencil">${ico('pen', 1)} Fertile eggs hatch babies. The rest are for selling.</p>`
      : fkNote({ sketch: 'egg', title: 'No eggs yet', text: 'Happy, well-fed hens lay here. Leave eggs to hatch babies, or sell them.' })}
    ${fkActs(`${fkBtn('brass', `Collect & sell ${value}`, { id: 'm-sell', icon: 'coin', attrs: eggs.length ? '' : 'disabled' })}${okBtn()}`)}`;
  field(ui, html, (c) => {
    $('#m-sell', c).onclick = () => { if (L.collect(s)) { game.audio.play('coins', { volume: 0.35 }); ui.closeModal(); } };
  });
}

// ------------------------------------------------------------------ bug hotel / bug farms
export function farmCard(ui, s) {
  const game = ui.game;
  const info = game.bugs.farmInfo(s);
  if (!info) return;
  const d = info.def;
  const kinds = info.kinds.map((b) => ({ html: ui.bugImg(b.id, 2), name: esc(b.name) + (b.night ? ` ${ico('moon', 1)}` : '') }));
  const aura = Object.entries(d.aura || {}).filter(([, v]) => v > 0.005).map(([k, v]) => {
    const E = EFFECTS[k];
    return { icon: hasSprite(E.icon) ? ico(E.icon, 2) : '', value: `+${Math.round(v * 100)}%`, label: E.name, tone: 'good' };
  });
  const html = `
    ${fkHead({ icon: ico(hasSprite(s.def.icon) ? s.def.icon : 'bug', 3), title: s.def.name, sub: `While it has bugs, everything in the circle gets a boost${d.night ? '. They come out at night' : ''}.` })}
    ${fkTags([{ icon: ico('bug', 2), value: `${info.alive}<small>/${d.max}</small>`, label: 'Bugs home', gauge: info.alive / d.max, gtone: 'gold' }, ...(aura.length ? aura : [{ icon: ico('egg', 2), value: 'Food', label: 'Ducks & geese' }])])}
    ${fkRule('Checks in here')}
    ${fkSlots(kinds, kinds.length, {})}
    ${info.alive ? '' : `<p class="fk-pencil">${ico('pen', 1)} Nobody checked in yet. Bugs drift in on their own, give it time.</p>`}
    ${fkActs(okBtn())}`;
  field(ui, html);
}

// ------------------------------------------------------------------ new species
export function discovery(ui, sp, f = null) {
  const url = fishIconURL(sp.id, { morph: f?.g?.morph || 'normal', scale: 5, fry: false });
  const html = `
    <div class="fk-disc">
      <div class="fk-kicker fk-center">New species discovered!</div>
      <div class="fk-tank"><i class="fk-bub b1"></i><i class="fk-bub b2"></i><i class="fk-bub b3"></i><img class="px fishimg shine" src="${url}" alt="" draggable="false"><span class="fk-weed w1"></span><span class="fk-weed w2"></span><span class="fk-sand"></span></div>
      <h2 class="fk-title fk-center">${esc(sp.name)}</h2>
      <div class="fk-latin">${esc(sp.latin)}</div>
      <p class="fk-sub fk-center">${esc(sp.desc)}</p>
      ${fkTags([
        { icon: ico('food', 2), value: `${sp.meal}`, label: 'Meal size' },
        { icon: ico('coin', 2), value: `x${sp.value}`, label: 'Value', tone: 'gold' },
        sp.unlock === 'hybrid' ? { icon: ico('egg', 2), value: `${ui.game.speciesPrice(sp.id)}`, label: 'Eggs on e-Buy', tone: 'good' } : null,
      ])}
      <div class="fk-stampw fk-disc-stamp">${stamp('Logged', '#2c60b2', 8, { delay: 500 })}</div>
    </div>
    ${fkActs(okBtn('Heh, lovely!'))}`;
  field(ui, html, (c) => { setTimeout(() => { if (c.isConnected) ui.game.audio.play('stamp', { volume: 0.35 }); }, 520); }, { cls: 'fk-discm', width: 520 });
}

export { fkGauge };
