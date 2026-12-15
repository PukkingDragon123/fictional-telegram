// Blueprint build mode. The world washes into cyanotype blues with a chalk
// tile grid, and a blueprint sheet slides up from the bottom. Its tabs hold
// your parcels (inventory), clear-land (axe), plants, restaurant, beaver
// works, pond, decor, dig and remove. Things you haven't unlocked yet simply
// aren't on the sheet. A pixel arrow (top-left) leaves the mode.
import { STRUCTURES, BUILD_CATEGORIES } from '../data/structures.js'; // [v26 power] + BUILD_CATEGORIES (ext build tabs)
import { stagesFor } from '../data/crops.js';
import { natureCanvas } from '../art/natureArt.js';
import { spriteImg, hasSprite } from './sprites.js';
import './blueprint.css';
import { mountBuildPicker } from './construct/SkinPicker.js'; // [v34 skins]

const TABS = [
  { id: 'inv', icon: 'mailbox', name: 'Parcels' },
  { id: 'clear', icon: 'tree', name: 'Clear Land', feature: 'clear' },
  { id: 'crops', icon: 'carrot', name: 'Crops' },
  { id: 'food', icon: 'berry', name: 'Plants & Snacks' },
  { id: 'restaurant', icon: 'picnic', name: 'Restaurant', beaver: true },
  { id: 'beaver', icon: 'dam', name: 'Beaver Works', beaver: true },
  { id: 'farm', icon: 'bug', name: 'Bugs & Birds' },
  { id: 'nature', icon: 'seaweed', name: 'Pond' },
  { id: 'decor', icon: 'gnome', name: 'Decor' },
  { id: 'woodwork', icon: 'hammer', name: 'Woodwork', zone: 'treehouse' },
  { id: 'contraption', icon: 'gear', name: 'Gadgets' },
  { id: 'defense', icon: 'shield', name: 'Defense' }, // [v18 bear events] barricades, traps, towers (src/data/structuresDefense.js)
  { id: 'industry', icon: 'ind_gear', name: 'Industry' }, // [F&S industry] machines, belts, automation (src/data/structuresIndustry.js; mining builds can share the tab)
  { id: 'dig', icon: 'shovel', name: 'Dig Pond' },
  { id: 'paths', icon: 'rs_path', name: 'Paths', sys: 'paths' }, // [v26 resort] tool tab run by game.paths (panelHTML / bindPanel / toolKind)
  { id: 'construct', icon: 'home', name: 'Rooms & Walls', sys: 'construct' }, // [v34 build] free building: game.construct (src/game/construct/, toolbox src/ui/construct/)
  { id: 'terraform', icon: 'shovel', name: 'Terraform', feature: 'terraform' },
  { id: 'remove', icon: 'trash', name: 'Remove' },
];
// [v26 power] build tabs added by src/data/ext/*.js CATEGORIES ({ id, name, icon? }) go in before 'Dig Pond'
for (const c of BUILD_CATEGORIES) if (!TABS.some((t) => t.id === c.id)) TABS.splice(TABS.findIndex((t) => t.id === 'dig'), 0, { id: c.id, icon: c.icon || 'gear', name: c.name });

const iconCache = new Map();

export class Blueprint {
  constructor(ui) {
    this.ui = ui;
    this.game = ui.game;
    this.open = false;
    this.tab = 'inv';
    this.el = null;
    this.k = 0;
  }

  // icon for a structure: 2D plant sprite > pixel icon > 3D render
  icon(type) {
    if (iconCache.has(type)) return iconCache.get(type);
    const d = STRUCTURES[type];
    let html = '';
    const st = stagesFor(type);
    const names = [...(st ? [st[3], st[2]] : []), ...(d.sprite || [])].filter(Boolean);
    if (names.length) {
      for (const n of names) {
        const cv = natureCanvas(n, 0, 2);
        if (cv && cv.width > 4) { html = `<img class="px" src="${cv.toDataURL()}" alt="">`; break; }
      }
    }
    if (!html) {
      try {
        const url = this.ui.icons?.structure(type, this.game.structures);
        if (url) html = `<img class="px" src="${url}" alt="">`;
      } catch { /* ignore */ }
    }
    if (!html && hasSprite(d.icon)) html = spriteImg(d.icon, 2);
    iconCache.set(type, html);
    return html;
  }

  tico(name, s = 2) { return hasSprite(name) ? spriteImg(name, s) : `<b>${name[0].toUpperCase()}</b>`; }

  hasBeavers() { return this.game.beavers.count() > 0; }

  enter(tab = null) {
    const game = this.game;
    if (this.open) return;
    this.open = true;
    if (tab) this.tab = tab;
    else if (!Object.keys(game.state.inventory || {}).length) this.tab = this.hasBeavers() && game.isOpen('clear') ? 'clear' : 'food';
    game.audio.play('paper', { volume: 0.5 });
    game.audio.play('whoosh', { volume: 0.25, pitch: 1.4 });
    document.body.classList.add('blueprint');
    this.ui.flashTransition?.('rain', { dur: 0.5, color: '#2a5f9e', peak: 0.55 });
    this.savedPitch = game.rig.pitch;
    game.rig.pitchGoal = (58 * Math.PI) / 180;
    const force = this.ui.bpForce;
    if (force?.tab) this.tab = force.tab;
    this.build();
    this.render();
    if (force?.select) { game.setTool(force.select); this.render(); }
    else this.selectTabTool();
  }

  exit() {
    const game = this.game;
    if (!this.open) return;
    this.open = false;
    game.audio.play('close', { volume: 0.4 });
    document.body.classList.remove('blueprint');
    this.ui.flashTransition?.('rain', { dur: 0.4, color: '#f3e7cf', peak: 0.4 });
    game.rig.pitchGoal = this.savedPitch ?? (44 * Math.PI) / 180;
    game.setTool({ kind: 'feed' });
    this.el?.classList.add('out');
    const el = this.el;
    setTimeout(() => el?.remove(), 350);
    this.el = null;
  }

  build() {
    const root = document.getElementById('ui');
    const el = document.createElement('div');
    el.className = 'bp';
    el.innerHTML = `
      <div class="bp-back"></div>
      <div class="bp-stamp">BLUEPRINT</div>
      <div class="bp-sheet">
        <div class="bp-tabs"></div>
        <div class="bp-items"></div>
      </div>
      <div class="bp-tip"></div>`;
    root.appendChild(el);
    this.el = el;
    const back = this.ui.arrowButton ? this.ui.arrowButton('left') : Object.assign(document.createElement('button'), { textContent: '◀' });
    back.addEventListener('click', () => this.exit());
    el.querySelector('.bp-back').appendChild(back);
    el.addEventListener('pointerdown', (e) => e.stopPropagation());
  }

  visibleTabs() {
    const game = this.game;
    const force = this.ui.bpForce;
    return TABS.filter((t) => {
      if (force?.tab && t.id !== force.tab) return false;
      if (t.feature && !game.isOpen(t.feature)) return false;
      if (t.zone && !(game.state.zones || []).includes(t.zone) && !game.skipGates) return false;
      if (t.id === 'inv') return true;
      if (t.id === 'clear') return this.hasBeavers();
      if (t.id === 'dig' || t.id === 'remove') return game.isOpen('clear');
      if (t.id === 'terraform') return !!game.terraform;
      if (t.sys) return !!game[t.sys]?.available?.(); // [v26 resort]
      return this.itemsFor(t.id).length > 0;
    });
  }

  itemsFor(tab) {
    const game = this.game;
    if (tab === 'inv') return Object.entries(game.state.inventory || {}).filter(([type, n]) => n > 0 && STRUCTURES[type]).map(([type, n]) => ({ type, n, free: true }));
    const inv = game.state.inventory || {};
    // woodwork: everything Chip can make; what you've crafted is placed for free
    if (tab === 'woodwork') return Object.entries(STRUCTURES).filter(([, d]) => d.category === 'woodwork').map(([type]) => ({ type, n: inv[type] || 0, free: true, craft: true }));
    return Object.entries(STRUCTURES)
      .filter(([type, d]) => (tab === 'crops' ? d.crop && !d.noSeed : d.category === tab && !(tab === 'food' && d.crop && !d.noSeed)) && !d.craft && game.isStructureUnlocked(type) && type !== 'lodge')
      .map(([type]) => ({ type }));
  }

  render() {
    if (!this.el) return;
    const game = this.game;
    requestAnimationFrame(() => mountBuildPicker(this)); // [v34 skins] skin tags over the selected skinned build
    const tabs = this.visibleTabs();
    if (!tabs.some((t) => t.id === this.tab)) this.tab = tabs[0]?.id || 'inv';
    const te = this.el.querySelector('.bp-tabs');
    te.innerHTML = tabs.map((t) => `<button class="bp-tab ${t.id === this.tab ? 'on' : ''}" data-tab="${t.id}" title="${t.name}">${this.tico(t.icon, 2)}${t.id === 'inv' && this.itemsFor('inv').length ? `<i class="bp-badge">${this.itemsFor('inv').reduce((a, b) => a + b.n, 0)}</i>` : ''}</button>`).join('');
    te.querySelectorAll('[data-tab]').forEach((b) => b.addEventListener('click', () => { game.audio.play('page', { volume: 0.35 }); this.tab = b.dataset.tab; this.render(); this.selectTabTool(); }));
    const box = this.el.querySelector('.bp-items');
    const tool = game.tool;
    const sysTab = TABS.find((t) => t.id === this.tab)?.sys; // [v26 resort] a system draws its own tool panel (the Path tool)
    if (sysTab && game[sysTab]?.panelHTML) { box.innerHTML = game[sysTab].panelHTML((n, s) => this.tico(n, s)); game[sysTab].bindPanel(box, () => this.render()); this.selectTabTool(); return; }
    if (this.tab === 'terraform') {
      // Terraform: mode picker, paint swatches, brush size and cost (Terraform.js draws it)
      box.innerHTML = game.terraform.panelHTML((n, s) => this.tico(n, s));
      game.terraform.bindPanel(box, () => this.render());
      this.selectTabTool();
      return;
    }
    if (this.tab === 'clear' || this.tab === 'dig' || this.tab === 'remove') {
      const info = { clear: ['tree', 'Tap trees one by one, or drag a box'], dig: ['shovel', `Drag to dig  ${this.tico('coin', 1)}${game.digCost()}`], remove: ['trash', 'Tap a build: move · store · sell. Hold to drag it'] }[this.tab]; // [v19 buildings]
      box.innerHTML = `<div class="bp-mode">${this.tico(info[0], 3)}<span>${info[1]}</span>${this.tab === 'clear' ? `<span class="bp-sub">${this.tico('beaver', 1)} ×${game.beavers.count()} &nbsp; ${this.tico('berry', 1)} = pay</span>` : ''}</div>`;
      this.selectTabTool();
      return;
    }
    const items = this.itemsFor(this.tab);
    if (!items.length) {
      box.innerHTML = `<div class="bp-mode">${this.tico('mailbox', 3)}<span>Empty! ${this.tico('shop', 2)}</span></div>`;
      return;
    }
    const beaverless = !this.hasBeavers();
    box.innerHTML = items.map(({ type, n, free, craft }) => {
      const d = STRUCTURES[type];
      if (craft && !n) return `<button class="bp-item need craftme" data-type="${type}" data-free="1" data-craft="1" data-name="${d.name}: craft it at Chip's workshop"><span class="bp-ico">${this.icon(type)}</span><i class="bp-n">0</i></button>`;
      const needB = d.builder === 'beaver' && beaverless && !free;
      const sel = tool.kind === 'build' && tool.type === type && !!tool.free === !!free;
      const parts = d.res && !free && game.res ? { ok: game.res.hasAll(d.res), txt: ' + ' + game.res.billText(d.res) } : null; // [F&S industry] crafted-part costs
      const cost = free ? `<i class="bp-n">×${n}</i>` : `<i class="bp-cost ${game.canAfford(d.cost) && (!parts || parts.ok) ? '' : 'no'}">${this.tico('coin', 1)}${d.cost}${parts ? '+' : ''}</i>`;
      return `<button class="bp-item ${sel ? 'sel' : ''} ${needB ? 'need' : ''}" data-type="${type}" data-free="${free ? 1 : 0}" data-name="${d.name}${parts ? parts.txt : ''}">
        <span class="bp-ico">${this.icon(type)}</span>${cost}${needB ? `<i class="bp-lock">${this.tico('beaver', 1)}</i>` : ''}${d.builder === 'beaver' && !free ? '<i class="bp-bv"></i>' : ''}
      </button>`;
    }).join('');
    box.querySelectorAll('.bp-item').forEach((b) => {
      b.addEventListener('click', () => {
        const type = b.dataset.type, free = b.dataset.free === '1';
        if (b.dataset.craft && b.classList.contains('craftme')) { game.notify(`Craft it at Chip's workshop! Tap Chip the woodpecker.`, 'no'); game.audio.play('error', { volume: 0.4 }); return; }
        if (b.classList.contains('need')) { game.notify('Need beavers first!', 'no'); game.audio.play('error', { volume: 0.4 }); b.classList.remove('shake'); void b.offsetWidth; b.classList.add('shake'); return; }
        game.audio.play('click', { volume: 0.35 });
        game.setTool({ kind: 'build', type, free });
        this.render();
      });
      b.addEventListener('pointerenter', () => this.showTip(b));
      b.addEventListener('pointerleave', () => this.showTip(null));
    });
  }

  selectTabTool() {
    const g = this.game;
    const sys = TABS.find((t) => t.id === this.tab)?.sys; // [v26 resort]
    if (sys && g[sys]?.toolKind) { if (g.tool.kind !== g[sys].toolKind) g.setTool({ kind: g[sys].toolKind }); return; }
    if (this.tab === 'clear') g.setTool({ kind: 'clear' });
    else if (this.tab === 'dig') g.setTool({ kind: 'dig' });
    else if (this.tab === 'remove') g.setTool({ kind: 'remove' });
    else if (this.tab === 'terraform') { if (g.tool.kind !== 'terraform') g.setTool({ kind: 'terraform' }); }
    else if (['clear', 'dig', 'remove', 'terraform', 'path', 'construct'].includes(g.tool.kind)) g.setTool({ kind: 'feed' }); // [v26 resort] + path [v34 build] + construct
  }

  showTip(b) {
    const tip = this.el?.querySelector('.bp-tip');
    if (!tip) return;
    if (!b) { tip.classList.remove('on'); return; }
    const r = b.getBoundingClientRect();
    tip.textContent = b.dataset.name;
    tip.style.left = `${r.left + r.width / 2}px`;
    tip.style.top = `${r.top - 6}px`;
    tip.classList.add('on');
  }

  update(dt) {
    const game = this.game;
    if (this.el && this._skpType !== (game.tool?.kind === 'build' ? game.tool.type : null)) mountBuildPicker(this); // [v34 skins] tool changed elsewhere
    else if (this._skpType && this.open) this._skpPlace?.(); // [v34 skins] follow the sheet (it slides in)
    // terraforming wants to see the real colours: only a light blueprint wash
    const target = this.open ? (this.tab === 'terraform' || this.tab === 'paths' ? 0.3 : this.tab === 'construct' ? 0 : 1) : 0; // [v26 resort] paths: real colours too [v34 build] building rooms: real colours
    this.k += (target - this.k) * Math.min(1, dt * 5);
    if (Math.abs(this.k - target) < 0.002) this.k = target;
    game.renderer.setBlueprint?.(this.k);
    if (game.world.uniforms.uBlueprint) game.world.uniforms.uBlueprint.value = this.k;
  }
}
