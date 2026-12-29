// [v37 desk] Closing the Books: the nightly report at Reynard's desk, v37.
//
// A two-shot at midnight: Reynard in his chair at the left end of the desk, turned to you, and the desk
// under one green banker's lamp. The ritual: tip the takings sack into the jar, rip the bills off the
// spike, slam the grade stamp into the ledger, pull the lamp chain to go to bed. He reacts to what you
// touch (homePC.sayBeat), one bubble at a time, anchored to his head.
//
// Builds on the v36 desk (deskReport.js: ledger pages, paper painters, picking, the outro iris).
//   const d = openDesk37(sys, { mode, history, index, sfx, onBed, onClose, onBeat, onLightsOut })
import * as THREE from 'three';
import { OFFICE, makeMug } from '../../entities/foxOffice.js';
import { LIGHT_STEP } from '../../entities/bedroomScene.js'; // [v37 desk fixer] hard stepped light while the desk is up
import { pxTextCanvas, pxWrap } from '../../ui/kinetic/pxfont.js'; // [v37 desk fixer] pxWrap
import {
  DeskReport, TX, VS, PITCH, PW, PH, CW, CH, NW, NH, clamp, ease, easeIO, hsh, cv, tex, txt, plane, vmesh, coinGeo,
  paintLedgerPage, paintNotepad, PENCIL,
} from './deskReport.js';
import * as A from './desk37art.js';

const REST_S = 0.65;
const FRAME_W = (640 * VS * REST_S) / 3; // [v38 v38desk] the desk frame's width in metres (1280 x 720 at 3 low px a prop voxel) // every desk prop rests at this scale ...
const PV = VS * REST_S; // ... so a prop voxel is PV: the desk view is PV / 2 (1280 x 720) or PV / 3 (960 x 540) per low pixel
const TXT = VS / 4; // a tray texel: q low px when the tray is held up (4 low px per voxel)
const FVo = 0.025; // the office's fine voxel
const snap = (v) => Math.round(v / PV) * PV;
const _X = new THREE.Vector3(1, 0, 0); // [v37desk fix2]
const V3 = (x, y, z) => new THREE.Vector3(snap(x), y, snap(z));
const backOut = (k) => { const c = 1.7; return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2; };
const GRADE_BOX = { u: 70, v: 147 }; // centre of the pencilled grade box on the day page (texels) [v37 desk fixer] GRADE_RECT's centre
// [v37 desk fixer] Reynard at the desk's left end: at full size his seat-to-hat height is taller than the whole
// desk shot (a giant cropped hat), so inside this scene he and his chair shrink to FOX_S as he rolls in.
// [v37desk fix2] he sits at the desk's left end, in front of the wardrobe, his chair pumped up so his chest is level with the
// desk top (the floor and the chair's feet are under the frame), body turned toward his desk and his face up at you: the camera
// looks down at 45 degrees, so the head tips back (headUp) until the face plane meets it. One fox voxel = one room fine voxel.
// [v38 v38desk] small, at the desk's left end where the wardrobe stood, his chair's star base at the frame's foot: the whole fox
// (hat to seat) inside the left quarter at every window size (the frame is the same width in metres everywhere)
const FOX_S = 0.27; // [v38 v38desk] smaller: hat to castors inside the left quarter
const FOX_AT = { x: 2.43, z: -1.33, yaw: 0.6, lift: 0.5 }; // [v38 v38desk]
// [v37desk fix2] live-tunable framing (window.__desk37T while the desk is up): edge = low px of desk front edge above the frame's bottom
export const T37 = { ppv: 0, cx: 0, glow: 0.9, edge: 8, headUp: 0.48, eMin: 0.55, eMax: 0.85, yMin: 0.3, yMax: 0.7, foxMargin: 0.21, // [v38 v38desk] face clamp, fox margin
  fur: 0x4a2810, face: 0.6, moon: [0.38, 0.4, 0.58], moonFur: 0x1e1a34, moonFace: 0.32, eDown: 0.42, jarTip: -(Math.PI / 4 + 0.14), jarRest: -0.32, jarHeld: 1.3, foxS: FOX_S, foxX: FOX_AT.x, foxZ: FOX_AT.z, foxYaw: FOX_AT.yaw, lift: FOX_AT.lift, wallTint: 0x8c86b0 }; // [v38 v38desk] r2 jarTip, jarRest
// [v37desk fix2] where pinned letters go on the cork board (world x, y centres): tonight's take the front ones, older ones the back
// [v38 v38desk] tonight's pins go up front in the clear cork (never over the FISH sticky, the receipt or WANTED); older nights' sit behind the 386
const PIN_SLOTS = [[2.665, 1.3], [2.54, 1.27], [2.8, 1.3], [2.53, 1.12], [2.93, 1.22], [2.66, 1.17]];

// [v38 v38desk] r2: Reynard's own cel light at the night desk. The moonlit room turned his fur a muddy brown cube; while
// the desk is up his materials are swapped for these: his own colours in three flat tones (a warm key from the lamp's
// side, a mid, a cool plum shadow), so he reads close to his daytime self. At lights out the tones ease to a cool moon key.
const TOON = {
  keyDir: { value: new THREE.Vector3(0.6, 0.6, 0.5) }, // view space, set per frame
  key: { value: new THREE.Color(1.08, 0.9, 0.7) }, mid: { value: new THREE.Color(0.9, 0.72, 0.62) }, shade: { value: new THREE.Color(0.56, 0.44, 0.6) },
  face: { value: new THREE.Color(1.0, 0.92, 0.82) }, room: { value: 0.12 }, sat: { value: 1 }, // [v38 v38desk] r3 sat: his colour drains with the lamp
};
const TOON_LAMP = { key: [1.08, 0.9, 0.7], mid: [0.9, 0.72, 0.62], shade: [0.56, 0.44, 0.6], face: [1.0, 0.92, 0.82] };
const TOON_MOON = { key: [0.26, 0.27, 0.5], mid: [0.17, 0.17, 0.35], shade: [0.1, 0.09, 0.22], face: [0.2, 0.21, 0.38] }; // [v38 v38desk] r3: sinks with the room (he stayed full orange)
const TOON_KEY_W = new THREE.Vector3(0.62, 0.62, 0.48).normalize(); // to the lamp: right, above, toward you
// [v38 v38desk] r2: the outline hull is drawn pushed 2 cm away from the camera (view space: the ortho view does not move it
// on screen), so it shows only past the silhouette, never through the steps of a stepped shape (the 386's hood)
function hullMaterial(color) {
  const m = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nmvPosition.z -= 0.02; gl_Position = projectionMatrix * mvPosition;');
  };
  m.customProgramCacheKey = () => 'd37hull';
  return m;
}
// [v38 v38desk] r2: lights out for the painted, unlit things (wall, boards, papers, tags): a two-tone moon ramp by their own
// lightness (deep plum darks, cool blue-white lights, a little of their hue kept), not one flat violet multiply
const MOONU = { value: 0 };
function moonHook(M) {
  if (!M?.isMeshBasicMaterial || M.userData.d37moon) return;
  M.userData.d37moon = true;
  const prev = M.onBeforeCompile;
  M.onBeforeCompile = (sh, r) => {
    prev?.call(M, sh, r);
    sh.uniforms.uMoon = MOONU;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uMoon;')
      .replace('#include <color_fragment>', `#include <color_fragment>
if (uMoon > 0.0) { vec3 c0 = diffuseColor.rgb; float l = dot(c0, vec3(0.2126, 0.7152, 0.0722));
  vec3 duo = mix(vec3(0.016, 0.007, 0.036), vec3(0.2, 0.24, 0.5), clamp(l * 1.1, 0.0, 1.0)); // [v38 v38desk] r3: moonlit paper about 20% lower (it was the palest thing in the room)
  diffuseColor.rgb = mix(c0, mix(duo, c0 * vec3(0.3, 0.34, 0.58), 0.3), uMoon); }`);
  };
  M.customProgramCacheKey = () => 'd37moon';
  M.needsUpdate = true;
}
function toonMaterial(src) {
  const face = !!src.map && !src.vertexColors;
  const m = new THREE.MeshLambertMaterial({ vertexColors: !!src.vertexColors, color: src.color?.clone?.() || 0xffffff, map: src.map || null, transparent: !!src.transparent, alphaTest: src.alphaTest || 0, side: src.side });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uKeyDir: TOON.keyDir, uKey: TOON.key, uMid: TOON.mid, uShade: TOON.shade, uFace: TOON.face, uRoom: TOON.room, uSat: TOON.sat }); // [v38 v38desk] r3 uSat
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uKeyDir; uniform vec3 uKey; uniform vec3 uMid; uniform vec3 uShade; uniform vec3 uFace; uniform float uRoom; uniform float uSat;')
      .replace('#include <opaque_fragment>', face
        ? 'outgoingLight = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))), diffuseColor.rgb, uSat) * uFace;\n#include <opaque_fragment>'
        : `{ float kd = dot(normalize(normal), uKeyDir); vec3 lt = kd > 0.5 ? uKey : kd > -0.12 ? uMid : uShade;
  outgoingLight = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))), diffuseColor.rgb, uSat) * lt + outgoingLight * uRoom; }
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => (face ? 'd37toonF' : 'd37toon') + (src.vertexColors ? 'v' : 'c');
  return m;
}

export class DeskReport37 extends DeskReport {
  // ---------------------------------------------------------------- build (the base constructor calls build, enter, bindInput)
  build() {
    this.v37 = true;
    this.texs = [];
    this.timers = [];
    this.R = this.g.renderer;
    this.view = this.deskView();
    this.lowWH = `${this.R.lowW}x${this.R.lowH}`;
    this.stamped = this.mode !== 'evening' || !this.e;
    this.revealed = this.mode !== 'evening';
    this.tallied = this.mode !== 'evening';
    this.beats = {};
    this.nudged = {};
    this.idleT = 0;
    this.crtN = 0; this.crtAcc = 0; this.glowStep = 1;
    const top = OFFICE.top, G = this.group, mat = this.mat;
    this.O.junk.visible = false;
    // the keyboard (its caps press when you poke the computer)
    const kb = A.keyboardModel();
    const kbG = new THREE.Group(); kbG.position.copy(V3(2.8, top, -1.075)); kbG.scale.setScalar(REST_S);
    kbG.add(vmesh(kb.body, mat, [0.5, 0, 0.5]));
    this.keys = vmesh(kb.keys, mat, [0.5, 0, 0.5]); kbG.add(this.keys);
    G.add(kbG); this.kbG = kbG; // [v38 v38desk] r2
    // the #1 BOSS mug
    // [v37desk fix2] the logo reads "#1" (was an H and an I): a slanted 4-wide hash and a 1 with a flag and a foot
    const mug = makeMug({ body: 0xc8302a, dark: 0x8a1e1a, light: 0xe85a4a, band: 0xe8b84a, logo: 0xffe08a, half: 4, h: 8, bandY: 2, bandY1: 2, scale: VS, material: mat,
      logoPx: [[-2, 7], [0, 7], [-3, 6], [-2, 6], [-1, 6], [0, 6], [-2, 5], [0, 5], [-3, 4], [-2, 4], [-1, 4], [0, 4], [-3, 3], [-1, 3],
        [3, 7], [2, 6], [3, 6], [3, 5], [3, 4], [2, 3], [3, 3]] });
    mug.position.copy(V3(3.13, top, -1.22)); mug.scale.setScalar(REST_S);
    G.add(mug); this.mugG = mug; // [v38 v38desk] r2
    this.mugTop = mug.position.clone().add(new THREE.Vector3(0, 9 * PV, 0));
    // the ink pad (tin + open lid)
    const ip = A.inkPadModels();
    const padG = new THREE.Group(); padG.position.copy(V3(3.5, top, -1.1)); padG.scale.setScalar(REST_S);
    padG.add(vmesh(ip.tin, mat, [0.5, 0, 0.5]));
    const lid = vmesh(ip.lid, mat, [0.5, 0, 0.5]); lid.position.set(0, VS, -4.5 * VS); lid.rotation.x = -0.4; padG.add(lid);
    {
      // [v37desk fix2] painted at the desk's density (one texel = one rest texel) and repainted with it: INK, not LNK
      const lab = new THREE.Mesh(new THREE.PlaneGeometry(9 * VS, 4 * VS), new THREE.MeshBasicMaterial({ color: 0xffffff }));
      lab.position.set(0, 4 * VS, 0.52 * VS); lid.add(lab);
      this.inkLab = lab;
    }
    G.add(padG);
    this.padTop = padG.position.clone().add(new THREE.Vector3(0, 2 * PV, 0));
    this.buildWall(); // [v37desk fix2]
    // [v37desk fix2] the 386 at the desk's density: the room's 0.025-voxel case hides while the desk is up
    this.pcBody = this.O.pc.children.find((m) => m.name === 'pcBody');
    if (this.pcBody) { this.pcBody.visible = false; this.pcHi = new THREE.Group(); this.pcHi.scale.setScalar(REST_S); this.crtMat = mat.clone(); this.crtMat.onBeforeCompile = mat.onBeforeCompile; this.crtMat.customProgramCacheKey = mat.customProgramCacheKey; this.pcHi.add(vmesh(A.crtModel(), this.crtMat)); this.O.pc.add(this.pcHi); if (this.mode !== 'evening') this.crtMat.color.setHex(0xa49c98); } // [v38 v38desk] r3: daylight blew the pale case out to a flat cream slab: its albedo comes down so the hood keeps its bands // [v38 v38desk] r2: the case has its own material copy, so lights out can sink it
    // [v37desk fix2] the banker's lamp too (its shade keeps the office's glass material, which dims with the lamp)
    this.lampOld = this.O.lamp.children.filter((m) => m.name === 'lamp' || m.name === 'lampGlass');
    const lg = this.lampOld.find((m) => m.name === 'lampGlass');
    if (this.lampOld.length === 2) {
      const lm = A.lampModel37();
      this.lampHi = new THREE.Group(); this.lampHi.scale.setScalar(REST_S);
      this.lampMat = mat.clone(); this.lampMat.onBeforeCompile = mat.onBeforeCompile; this.lampMat.customProgramCacheKey = mat.customProgramCacheKey; // [v38 v38desk] r3
      if (this.mode !== 'evening') this.lampMat.color.setHex(0xa8a098); // [v38 v38desk] r3: the brass foot kept its form in daylight (it was flat yellow)
      this.lampHi.add(vmesh(lm.v, this.lampMat, [0.5, 0, 0.5]));
      this.shadeMat = lg.material.clone(); this.shadeK = 1; this.lampGlassMat = lg.material; // [v38 v38desk] its own glass: lamp off = dark emerald, lights out = moonlit
      const sh = new THREE.Mesh(lm.glass.build({ scale: VS, pivot: [0.5, 0, 0.5] }), this.shadeMat); this.lampHi.add(sh);
      for (const m of this.lampOld) m.visible = false;
      this.O.lamp.add(this.lampHi);
    }
    this.buildBlotter();
    this.buildLedger();
    this.buildTray();
    this.buildStamp();
    this.buildNotepad();
    this.buildClipboard();
    this.buildCRT();
    this.buildChain();
    this.buildSteam();
    this.buildToys(); // [v38 v38desk] r2
    // [v38 v38desk] r2: the moon shaft (shown at lights out) and the moon ramp on every painted surface
    this.shaft = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.62).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false }));
    this.shaft.position.set(snap(3.3), OFFICE.top + 0.0052, snap(-1.25)); this.shaft.userData.noHull = true; this.shaft.userData.noPick = true; this.shaft.visible = false;
    this.group.add(this.shaft);
    this.swapMap(this.shaft, A.paintMoonShaft(Math.round(1.1 / this.view.rw), Math.round((0.62 * 0.7071) / this.view.rw)));
    MOONU.value = 0;
    this.hookMoon();
  }
  hookMoon() { // [v38 v38desk] r2
    const skip = new Set([this.pool, this.shaft, this.steam]);
    const hook = (m) => { if (m.isMesh && !skip.has(m) && !m.userData.hull && m.material !== this.inkMat && m.material !== this.hullMat) moonHook(m.material); };
    this.group.traverse(hook);
    for (const m of [this.sticky, this.plate]) if (m) hook(m);
  }

  // ---------------------------------------------------------------- [v37desk fix2] the back wall at the desk's density
  // The room's cork board (x 2.45..3.0, y 1.0..1.55) and profit chart (x 3.05..3.75, y 1.1..1.7) are 0.05 voxels: 25 screen
  // px blocks behind 6 px props. Two boards painted one texel per rest texel hang over them, lit by a fixed night tint.
  buildWall() {
    const mk = (z) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: T37.wallTint })); m.userData.noHull = true; m.position.z = z; this.group.add(m); return m; };
    // [v38 v38desk] the whole back wall, painted at the desk's density, over the room's 0.05 stripes; the wardrobe steps aside
    this.wallP = mk(-1.597); this.wallP.position.set(3.25, 0.925, -1.597); this.wallP.scale.set(2.2, 1.65, 1);
    if (this.O.wardrobe) { this.wardrobeVis = this.O.wardrobe.visible; this.O.wardrobe.visible = false; }
    this.cork = mk(-1.522); this.cork.position.x = 2.725; this.cork.position.y = 1.275; this.cork.scale.set(0.556, 0.556, 1);
    this.chart = mk(-1.546); this.chart.position.x = 3.4; this.chart.position.y = 1.4; this.chart.scale.set(0.706, 0.606, 1);
    // the letters he pinned up on earlier nights: the good reviews of the last two weeks, in the back slots
    this.corkPins = [];
    for (let i = (this.index ?? this.H.length) - 1; i >= 0 && i >= this.index - 14 && this.corkPins.length < 3; i--) {
      for (const r of this.H[i]?.reviews || []) if ((r.s || 0) >= 4 && this.corkPins.length < 3) this.corkPins.push({ s: r.s, r, k: i + this.corkPins.length, slot: PIN_SLOTS.length - 1 - this.corkPins.length }); // [v38 v38desk] r2 r
    }
  }
  /** a slot's top-left on the cork canvas, in texels */
  corkTexel(slot) {
    const w = this.view.rw, [x, y] = PIN_SLOTS[slot % PIN_SLOTS.length];
    return { x: Math.round((x - 2.447) / w - A.LP_W / 2), y: Math.round((1.553 - y) / (w / 0.7071) - A.LP_H / 2) };
  }
  paintWall() {
    if (!this.cork) return;
    const w = this.view.rw, h = w / 0.7071, R = this.R;
    this.swapMap(this.cork, A.paintCork37(Math.round(0.556 / w), Math.round(0.556 / h), [], { noWanted: true })); // [v38 v38desk] r2: WANTED and the old pins are props
    this.placeWallToys?.();
    const topY = this.view.target.y + (-1.546 - this.view.target.z) + (R.lowH * this.view.wupp) / 2 / 0.7071; // the wall's highest visible point
    { const v = this.view, half = (R.lowW * v.wupp) / 2; // [v38 v38desk]
      this.swapMap(this.wallP, A.paintWall37(Math.round(2.2 / w), Math.round(1.65 / h), { x0: 2.15, yTop: 1.75, rw: w, rh: h, fx0: v.target.x - half, fx1: v.target.x + half, day: this.mode !== 'evening' })); } // [v38 v38desk] r2 day window
    this.swapMap(this.chart, A.paintChart37(Math.round(0.706 / w), Math.round(0.606 / h), Math.round((1.703 - topY) / h) + 3, (this.H || []).slice(0, (this.index ?? this.H.length - 1) + 1).map((x) => x?.coins))); // [v38 v38desk] r2 real coins
    for (const F of this.mail?.pinned || []) F.m.scale.set((F.pw * w) / F.gw, (F.ph * h) / F.gh, 1);
    for (const m of [this.cork, this.chart, this.wallP]) m.material.color.setHex(this.mode === 'evening' ? T37.wallTint : 0xd8ccc0); // [v38 v38desk] wallP // a daytime visit: daylight on the boards
  }

  // the blotter and the lamp's pool, painted at the view's density (repainted when the window changes)
  buildBlotter() {
    const top = OFFICE.top;
    this.blotter = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.38).rotateX(-Math.PI / 2), new THREE.MeshLambertMaterial({ color: 0xffffff }));
    this.blotter.position.set(snap(3.45), top + 0.003, snap(-1.15)); this.blotter.userData.noHull = true;
    this.pool = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.5).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false }));
    this.pool.position.set(snap(3.42), top + 0.0046, snap(-1.25)); this.pool.userData.noHull = true;
    this.group.add(this.blotter, this.pool);
    this.paintDensity();
  }
  paintBandRest() {
    const w = this.view.rw;
    this.bandRest?.dispose();
    this.bandRest = tex(A.paintBandRest37(Math.round((56 * TXT * REST_S) / w), Math.max(9, Math.round((16 * TXT * REST_S * 0.7071) / 0.94 / w)))); // [v37desk fix2] its own painting, no shrunk text
  }
  swapMap(mesh, c) { const old = mesh.material.map; mesh.material.map = tex(c); mesh.material.needsUpdate = true; old?.dispose?.(); return mesh.material.map; }
  /** everything painted at 1 texel = 1 low pixel */
  paintDensity() {
    const w = this.view.rw, k = PV / w / 2;
    this.swapMap(this.blotter, A.paintBlotter(Math.round(0.7 / w), Math.round((0.38 * 0.7071) / w), k));
    this.swapMap(this.pool, A.paintPool(Math.round(0.8 / w), Math.round((0.5 * 0.7071) / w)));
    if (this.shaft) this.swapMap(this.shaft, A.paintMoonShaft(Math.round(1.1 / w), Math.round((0.62 * 0.7071) / w))); // [v38 v38desk] r2
    if (this.ledger?.cover) this.swapMap(this.ledger.cover, A.paintCover37(Math.round((0.36 * REST_S) / w), Math.round((0.456 * REST_S * 0.7071) / w)));
    // [v38 v38desk] the resting papers are hand-simplified paintings at the desk's density, never shrunk copies (no tiny text)
    if (this.noteFull) { this.noteRest?.dispose(); this.noteRest = tex(A.paintNoteRest37(Math.round((NW * TX * REST_S) / w), Math.round((NH * TX * REST_S * 0.7071) / w), this.e)); }
    if (this.sheets) { this.sheetRest?.dispose(); this.sheetRest = tex(A.paintMailRest37(Math.round((CW * TX * REST_S) / w), Math.round((CH * TX * REST_S * 0.7071) / w), this.e, this.mail?.list || [], (this.mail?.pins || 0) + (this.mail?.toss || 0) > 0 || this.mode !== 'evening')); } // [v38 v38desk] r3 filed
    if (this.crtTex) this.makeCRTCanvas();
    if (this.steam) this.placeSteam();
    if (this.tagC) this.setTag(this.tagState, true);
    if (this.bandC) this.paintBandRest();
    if (this.sticky) this.placePCLabels();
    this.paintWall(); // [v37desk fix2]
    if (this.inkLab) this.swapMap(this.inkLab, A.paintInkLabel(Math.max(17, Math.round((9 * PV) / w)), Math.max(8, Math.round((4 * PV) / w))));
  }

  // ---------------------------------------------------------------- [v38 v38desk] r2: toys to poke
  // The mug (a sip: steam puffs), the keyboard (a clack, the 386 prints a word), a brass service bell (ding: he jumps), the
  // WANTED poster (flips: the mugshot on the back), his cameo (swings on its nail) and the pinned letters (he reads one out).
  // Each wears the one-texel cream outline on hover, wobbles, makes a sound and gets a line from him.
  toy(o) { const it = { fixed: true, toy: true, wob: 0, lift: 0, ...o }; this.items.push(it); return it; }
  buildToys() {
    const top = OFFICE.top;
    this.toyN = {};
    this.toy({ id: 'mug', label: 'Coffee', obj: this.mugG, click: () => this.sipMug() });
    this.toy({ id: 'kb', label: 'Keyboard', obj: this.kbG, click: () => this.typeWord() });
    const bellG = new THREE.Group(); bellG.position.copy(V3(2.63, top, -1.0)); bellG.scale.setScalar(REST_S);
    bellG.add(vmesh(A.bellModel(), (this.bellMat = new THREE.MeshBasicMaterial({ vertexColors: true, color: 0xd0c4b0 })), [0.5, 0, 0.5])); this.group.add(bellG); this.bellG = bellG; // [v38 v38desk] r2: self-lit brass (its painted ramp is the form): the moonlit desk end turned it mint
    this.toy({ id: 'bell', label: 'Service bell', obj: bellG, click: () => this.ringBell() });
    if (this.pcHi) { // [v38 v38desk] r2: his trophy, stood on the 386's hood (it was a bare grey slab)
      this.pcHi.updateWorldMatrix(true, false);
      const p = this.pcHi.localToWorld(new THREE.Vector3(-13 * VS, 63 * VS, 9 * VS)); this.group.updateWorldMatrix(true, false); this.group.worldToLocal(p);
      const tg = new THREE.Group(); tg.position.copy(p); tg.scale.setScalar(this.pcHi.getWorldScale(new THREE.Vector3()).x / this.group.getWorldScale(new THREE.Vector3()).x); tg.rotation.y = 0.12;
      tg.add(vmesh(A.trophyModel(), (this.trophyMat = new THREE.MeshBasicMaterial({ vertexColors: true, color: 0xd8ccb8 })), [0.5, 0, 0.5])); this.group.add(tg); this.trophyG = tg;
      this.toy({ id: 'trophy', label: 'Trophy', obj: tg, click: () => {
        const it = this.items.find((i) => i.id === 'trophy'); this.wobble(it, 1); it.hopT = 0.2; it.hopN = 2;
        this.sfx('ding', 0.22, { pitch: 1.5 }); this.sfx('coin', 0.2, { pitch: 0.8 });
        this.toyLine('trophy', ['Fox of the Year. I voted.', 'Solid gold. Mostly.', 'I polish it every night. Twice.', 'Best Fish, 1987. Uncontested.'], 'normal', 'proud');
      } });
    }
    // wall props: unit planes, sized per texel in placeWallToys (repainted with the density)
    const flat = (c, name) => {
      const t = tex(c); this.texs.push(t);
      const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: t, alphaTest: 0.5 }));
      m.userData.noHull = true; m.userData.w = c.width; m.userData.h = c.height; m.name = name;
      const rc = A.ringCanvas(c), rt = tex(rc); this.texs.push(rt);
      const ring = new THREE.Mesh(new THREE.PlaneGeometry((c.width + 2) / c.width, (c.height + 2) / c.height), new THREE.MeshBasicMaterial({ map: rt, alphaTest: 0.5 }));
      ring.position.z = 0.0004; ring.visible = false; ring.userData.hull = true; ring.userData.ring = true; ring.userData.noPick = true; m.add(ring);
      return { m, ring };
    };
    { // WANTED: a card on the cork that flips over
      const f = flat(A.paintWanted37(false), 'wanted'), back = tex(A.paintWanted37(true)); this.texs.push(back);
      this.wantedF = { ...f, front: f.m.material.map, back, flip: null };
      const piv = new THREE.Group(); piv.add(f.m); this.group.add(piv); this.wantedG = piv;
      this.toy({ id: 'wanted', label: 'Wanted', obj: piv, hull: [f.ring], click: () => this.flipWanted() });
    }
    { // the cameo: hangs from its hook, swings
      const cm = A.paintCameo37(), f = flat(cm.c, 'cameo');
      const piv = new THREE.Group(), sw = new THREE.Group(); sw.add(f.m); piv.add(sw); this.group.add(piv);
      this.cameoF = { ...f, piv, sw, hook: cm.hook, a: 0, w: 0 };
      this.toy({ id: 'cameo', label: 'Portrait', obj: piv, hull: [f.ring], click: () => this.swingCameo() });
    }
    // the good letters from earlier nights, pinned up (he reads one out)
    this.oldPins = this.corkPins.map((p) => {
      const [pc, pg] = cv(A.LP_W + 2, A.LP_H + 3); A.paintLetterPin(pg, 0, 1, p.s, p.k);
      const f = flat(pc, 'pin'); this.group.add(f.m);
      const it = this.toy({ id: `pin${p.slot}`, label: 'Letter', obj: f.m, hull: [f.ring], click: () => this.rereadLetter(p.r, it) });
      return { ...f, p };
    });
    this.placeWallToys();
  }
  /** wall props: one texel = one rest texel (w across, w / 0.7071 up the wall) */
  placeWallToys() {
    if (!this.wantedF) return;
    const w = this.view.rw, h = w / 0.7071, Wc = Math.round(0.556 / w);
    const size = (m) => m.scale.set(m.userData.w * w, m.userData.h * h, 1);
    { const W0 = A.WANTED_AT, m = this.wantedF.m; size(m);
      const tx = Wc - W0.dx + W0.w / 2, ty = W0.y + W0.h / 2;
      this.wantedG.position.set(2.447 + tx * w, 1.553 - ty * h, -1.519); }
    { const C = this.cameoF, m = C.m; size(m);
      const half = (this.R.lowW * this.view.wupp) / 2, fx0 = this.view.target.x - half;
      C.piv.position.set(fx0 + 0.115, 1.29 + (16 + 13) * h, -1.594); // the hook
      m.position.set(0, -(m.userData.h / 2) * h, 0); }
    for (const P of this.oldPins || []) { const [x, y] = PIN_SLOTS[P.p.slot % PIN_SLOTS.length]; size(P.m); P.m.position.set(x, y, -1.5195); }
    // [v38 v38desk] r3: each card's top-left corner lands on a low-pixel corner, so its one-texel-a-pixel art (WANTED's
    // title, the letters' stars) samples whole: off the grid at 1280 the title lost columns and rows ('WIINIEU')
    this.snapWall(this.wantedG, this.wantedF.m); this.snapWall(this.cameoF.piv, this.cameoF.m);
    for (const P of this.oldPins || []) this.snapWall(P.m, P.m);
    for (const it of this.items) if (it.toy && ['wanted', 'cameo'].includes(it.id) || String(it.id).startsWith('pin')) it.base = null; // re-read their rest height
  }
  /** [v38 v38desk] r3: nudge obj so the top-left corner of the unit plane m sits on the low-pixel grid (camera yaw 0) */
  snapWall(obj, m) {
    if (!obj || !m) return;
    obj.updateWorldMatrix(true, true);
    const w = this.view.wupp, p = PITCH, cnr = new THREE.Vector3(-0.5, 0.5, 0).applyMatrix4(m.matrixWorld);
    const a = cnr.x / w, b = (cnr.y * Math.cos(p) - cnr.z * Math.sin(p)) / w;
    const wp = obj.getWorldPosition(new THREE.Vector3()), to = wp.clone();
    to.x += (Math.round(a) - a) * w; to.y += ((Math.round(b) - b) * w) / Math.cos(p);
    obj.parent.worldToLocal(wp); obj.parent.worldToLocal(to);
    obj.position.add(to.sub(wp));
  }
  /** [v38 v38desk] r2: every touch gets an answer on the click: a grunt, a face and a line about the thing itself */
  touchSay(it) {
    if (this.mode !== 'evening' || this.lightsGone || it.toy || it.id === 'chain' || it === this.tray) return;
    const L = {
      ledger: [['My books. My BEAUTIFUL books.', 'greedy'], ['Careful. That is the good ledger.', 'smug'], ['Every coin. Written down. By me.', 'proud']],
      stamp: [['Ink it. Then SLAM it.', 'determined'], ['The stamp. My favourite part.', 'greedy']],
      crt: [['Behold. Technology.', 'proud'], ['The 386. She never lies.', 'smug'], ['Numbers. Delicious numbers.', 'greedy']],
      note: [['The fish count. Do not ask.', 'tsk'], ['Eaten. Born. Mostly eaten.', 'tsk']],
      clip: [['The reviews. Brace yourself.', 'worried'], ['Mail! Let us see who loves me.', 'smug']],
    }[it.id];
    if (!L) return;
    const n = (this.toyN[`t_${it.id}`] = (this.toyN[`t_${it.id}`] || 0) + 1), [line, ex] = L[(n - 1) % L.length];
    this.grunt(ex, null, 1);
    this.beat('line', line, 'normal');
  }
  toyLine(key, lines, mood = 'normal', expr = 'smug') {
    const n = (this.toyN[key] = (this.toyN[key] || 0) + 1);
    this.grunt(expr, null, 1);
    this.beat('line', lines[(n - 1) % lines.length], mood);
  }
  sipMug() {
    const it = this.items.find((i) => i.id === 'mug');
    this.wobble(it, 1); it.hopT = 0.24; it.hopN = 2;
    this.steamBurst = 1.3; this.sfx('slurp', 0.4); this.later(0.35, () => this.sfx('pfft', 0.15, { pitch: 1.4 }));
    this.toyLine('mug', ['Cold. Like my heart.', 'Mm. Lukewarm. Like the reviews.', 'Coffee number nine. Or ten.', 'Hands off. That is BOSS coffee.'], 'normal', 'smug');
  }
  typeWord() {
    const W = ['PROFIT', 'MONEY!', 'FISH?', 'BUY LOW', 'NO REFUNDS', 'MINE MINE', 'RAISE PRICES'];
    const n = (this.toyN.kb = (this.toyN.kb || 0) + 1);
    this.keyT = 0.14; this.keys.position.y = -VS;
    this.wobble(this.items.find((i) => i.id === 'kb'), 0.6);
    this.sfx('typing', 0.35); this.sfx('ev_key', 0.25, { pitch: 1.2 });
    this.crtS.word = { s: W[(n - 1) % W.length], age: 0, t: 2.2 }; this.crtDirty = true;
    if (n % 2 === 1) { this.grunt('smug', null, 1.1); this.beat('line', ['I type with FLAIR.', 'Careful. That is a 386.', 'Very funny.'][((n - 1) >> 1) % 3]); }
  }
  ringBell() {
    const it = this.items.find((i) => i.id === 'bell'), f = this.fox;
    this.wobble(it, 1); it.hopT = 0.16; it.hopN = 1;
    this.sfx('ding', 0.5); this.later(0.05, () => this.sfx('bell', 0.18, { pitch: 1.6 }));
    if (!f || this.lightsGone) return;
    this.wake(false);
    f.play('wake_startle', { fade: 0.05, restart: true }); f.setExpression('shocked', { hold: 1.2 });
    this.sfx('fox_startle', 0.35);
    this.later(1.25, () => { if (!this.lightsGone && this.fox?.current === 'wake_startle') this.fox.play('sit_steeple', { fade: 0.3 }); });
    const n = (this.toyN.bell = (this.toyN.bell || 0) + 1);
    this.beat('line', ['GAH! We are CLOSED.', 'Ring that again. I dare you.', 'Service is OVER. Go to bed.', '...Fine. One more ding. ONE.'][(n - 1) % 4], 'shout');
  }
  flipWanted() {
    const W = this.wantedF;
    if (W.flip) return;
    W.flip = { t: 0, to: W.m.material.map === W.front ? W.back : W.front };
    this.sfx('page_flip', 0.35, { pitch: 1.2 });
    if (W.flip.to === W.back) this.toyLine('wanted', ['Grizelda. Ate a chair. BANNED.', 'Wanted: for crimes against furniture.', 'If you see her, hide the chairs.'], 'normal', 'tsk');
  }
  swingCameo() {
    const C = this.cameoF;
    C.w += C.a > 0 ? -5 : 5; this.sfx('bed_creak', 0.3, { pitch: 1.7 }); this.later(0.2, () => this.sfx('tick', 0.12, { pitch: 0.7 }));
    this.toyLine('cameo', ['Handsome devil.', 'My good side. They are all good.', 'Mother says it does not do me justice.'], 'happy', 'proud');
  }
  rereadLetter(r, it) {
    if (!r) return;
    this.wobble(it, 1); this.sfx('paper', 0.3, { pitch: 1.3 });
    const t = String(r.t || '').replace(/\.$/, '');
    this.grunt('proud', null, 1);
    this.beat('line', `"${t}." ${(r.s || 0) >= 5 ? 'A critic with TASTE.' : 'Correct.'}`, 'happy');
  }
  tickToys(dt) {
    if (!this.wantedF) return;
    const W = this.wantedF, C = this.cameoF;
    if (W.flip) { // squash to a sliver, swap faces, open out (a card flip, crisp: x scale only)
      W.flip.t += dt;
      const k = Math.min(1, W.flip.t / 0.32), sx = Math.abs(Math.cos(k * Math.PI));
      if (k >= 0.5 && W.m.material.map !== W.flip.to) { W.m.material.map = W.flip.to; W.m.material.needsUpdate = true; }
      W.m.scale.x = Math.max(0.05, Math.round(sx * 8) / 8) * W.m.userData.w * this.view.rw;
      if (k >= 1) { W.flip = null; W.m.scale.x = W.m.userData.w * this.view.rw; if (W.m.material.map === W.back) this.later(2.6, () => { if (!W.flip && W.m.material.map === W.back) this.flipWanted(); }); }
    }
    // the cameo: a damped pendulum about its hook, stepped to whole 1/40 rad so it ticks like pixel art
    C.w += (-26 * C.a - 1.6 * C.w) * dt; C.a += C.w * dt;
    C.sw.rotation.z = Math.round(C.a * 40) / 40;
    if (this.steamBurst > 0) this.steamBurst = Math.max(0, this.steamBurst - dt);
    if (this.crtS?.word) { const Wd = this.crtS.word; Wd.age += dt; Wd.t -= dt; if (Wd.age < 0.5) this.crtDirty = true; if (Wd.t <= 0) { this.crtS.word = null; this.crtDirty = true; } }
  }

  // ---------------------------------------------------------------- the ledger (v36's book, resting closed at the desk's density)
  buildLedger() {
    super.buildLedger();
    const L = this.ledger;
    L.rest = { p: V3(3.2, OFFICE.top, -1.17), yaw: 0, s: REST_S };
    L.present = { ax: 0.69, ay: 0.5 };
    L.root.position.copy(L.rest.p); L.root.rotation.set(0, 0, 0); L.root.scale.setScalar(REST_S);
    L.cover = L.leafG.children.find((m) => m.isMesh && m.geometry.type === 'PlaneGeometry' && m !== L.leftP);
    this.dogTex = [tex(A.paintDogEar(false)), tex(A.paintDogEar(true))];
    this.texs.push(...this.dogTex);
    const de = plane(20 * TX, 20 * TX, this.dogTex[0], 'up'); de.visible = false; de.material.alphaTest = 0.5; // [v37 desk fixer] bigger, see-through where nothing is folded
    const sh = plane(84 * TX, 64 * TX, (this.shadowTex = tex(A.shadowCanvas(42, 32))), 'up'); sh.visible = false; // [v37 desk fixer] the stamp's foot-sized, hard two-step shadow
    sh.material.alphaTest = 0.5;
    this.texs.push(this.shadowTex);
    L.root.add(de, sh);
    L.dog = de; L.dogSide = 0; L.shadow = sh;
    this.paintDensity();
  }
  pageTex(i, side) {
    const key = `${i}${side}`;
    let t = this.pageCache.get(key);
    if (!t) {
      const sp = this.spreads[i] || null;
      const today = sp && sp.i === this.index;
      const c = paintLedgerPage(sp, side, this.H, { noGrade: today && sp.kind === 'day' && !this.stamped }); // [v37 desk fixer] the reason on the left page waits for the stamp too
      this.decoratePage(c, sp, side);
      t = tex(c);
      this.pageCache.set(key, t);
    }
    return t;
  }
  // a quiet day gets a pencil doodle and a note in the margin
  decoratePage(c, sp, side) {
    if (sp?.kind === 'money' && side === 'R') { // [v37 desk fixer] a short bill list leaves a gap above the NET: a doodle and a note
      const e = sp.e, outs = (e.exp || []).filter((x) => x.v > 0);
      if (outs.length > 3) return;
      const g = c.getContext('2d'), y = 25 + 14 * Math.max(3, outs.length + 2) + 8, kind = (e.net || 0) >= 0 ? 'coin' : 'fish';
      const note = (e.net || 0) >= 0 ? (outs.length ? 'still green. genius.' : 'no bills. bliss.') : 'spent it all. again.'; // [v37 desk fixer] short enough for two script lines above the NET
      const room = Math.floor((PH - 50 - y) / 12); // the NET sits at PH - 44: the note stops above it, never cut
      if (room < 1 || pxWrap(note, PW - 66, 'script').length > room) return;
      A.paintDoodle(g, kind, PW - 46, y);
      txt(g, note, 14, y + 2, { color: PENCIL, maxW: PW - 66, maxLines: room, lineH: 12 });
      return;
    }
    if (!sp || sp.kind !== 'money' || side !== 'L') return;
    const e = sp.e, ins = (e.inc || []).filter((x) => x.v > 0);
    if (ins.length > 2 && !e.off) return;
    const g = c.getContext('2d');
    const kind = e.off || !e.served ? 'fox' : (e.eaten || 0) > (e.born || 0) ? 'fish' : 'coin';
    const note = { fox: 'zzz. closed. do not disturb.', fish: 'ate it all. AGAIN.', coin: 'slow day. considering raising prices. again.' }[kind];
    // [v38 v38desk] r3: the foot is laid out in fixed slots, each clear of the one above (the doodle and its note were
    // printed over the best-earner star line, and the coin stacks over the tally): total -> star line -> doodle + note -> tally
    const tyT = 25 + 14 * Math.max(ins.length + 1, 2) + 3, star = ins.length && e.inTotal > 0;
    const y = star ? tyT + 38 : tyT + 18, ty = PH - 34, bottom = ty - 5;
    const D = 11, fits = (w) => { const n = pxWrap(note, w, 'script').length; return n * 13 <= bottom - y ? n : 0; };
    let yEnd = y;
    if (y + D <= bottom && fits(PW - 8 - 54)) { // the doodle on the left, the note beside it
      A.paintDoodle(g, kind, 22, y);
      const n = fits(PW - 8 - 54); txt(g, note, 54, y + 1, { color: PENCIL, maxW: PW - 8 - 54, maxLines: n, lineH: 13 }); yEnd = y + Math.max(D, n * 13);
    } else if (fits(PW - 34)) { const n = fits(PW - 34); txt(g, note, 22, y, { color: PENCIL, maxW: PW - 34, maxLines: n, lineH: 13 }); yEnd = y + n * 13; }
    else if (y + D <= bottom) { A.paintDoodle(g, kind, 22, y); yEnd = y + D; }
    if (!e.off && ty - yEnd >= 4) {
      txt(g, 'served', 22, ty, { color: PENCIL });
      const n = Math.min(15, e.served || 0), x0 = 22 + 46;
      g.fillStyle = PENCIL;
      for (let k = 0; k < n; k++) {
        const gate = Math.floor(k / 5), j = k % 5, gx = x0 + gate * 17;
        if (j < 4) g.fillRect(gx + j * 3, ty + 1 + (k & 1), 1, 9 - (k & 1));
        else for (let q = 0; q < 13; q++) g.fillRect(gx - 1 + q, ty + 9 - Math.round(q * 0.62), 1, 1); // the gate's bar
      }
      if (!n) txt(g, 'nobody', x0, ty, { color: PENCIL });
    }
  }

  // ---------------------------------------------------------------- the counting tray: jar (back), takings sack, bill spike
  buildTray() {
    const root = new THREE.Group(), mat = this.mat, u = VS, e = this.e;
    root.add(vmesh(A.trayModel(), mat, [0.5, 0, 0.5]));
    // the jar
    const jm = A.jarModels();
    const jarG = new THREE.Group(); jarG.position.set(0, u, -5 * u);
    const glass = vmesh(jm.glass, mat, [0.5, 0, 0.5]); glass.castShadow = false; glass.userData.noInk = true; // [v37desk fix2] glass has no ink line
    const lid = vmesh(jm.lid, mat, [0.5, 0, 0.5]); lid.position.y = A.JAR_R.length * u;
    jarG.add(glass, lid);
    const N = 72;
    const coins = new THREE.InstancedMesh(coinGeo(), mat, N);
    coins.userData.noHull = true; coins.frustumCulled = false; coins.castShadow = true;
    jarG.add(coins);
    const slots = [];
    for (let i = 0; i < N; i++) {
      const Lr = Math.floor(i / 7), j = i % 7;
      const a = j * (Math.PI * 2 / 6) + Lr * 0.6 + hsh(i, 1) * 0.4, r = j === 0 ? hsh(i, 2) * 0.012 : 0.044 + hsh(i, 3) * 0.016;
      slots.push({ x: Math.cos(a) * r, y: VS + 0.007 + Lr * 0.0115 + hsh(i, 4) * 0.003, z: Math.sin(a) * r * 0.9, rx: (hsh(i, 5) - 0.5) * 0.5, rz: (hsh(i, 6) - 0.5) * 0.5, ry: hsh(i, 7) * 6 });
    }
    // the paper band on the front, the luggage tag at the side
    this.bandC = A.paintBand(56, 16);
    this.bandTex = tex(this.bandC); this.texs.push(this.bandTex);
    this.paintBandRest();
    const band = new THREE.Mesh(new THREE.PlaneGeometry(56 * TXT, (16 * TXT) / 0.94), new THREE.MeshBasicMaterial({ map: this.bandTex }));
    band.position.set(0, 8 * u, 8.55 * u); jarG.add(band); // [v38 v38desk] r2: up on the shoulder, so the coin pile shows under it
    // [v37 desk fixer] the tag hangs off the jar's right shoulder on its string, sized to what it says (unit plane, scaled per state)
    const tag = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ alphaTest: 0.5 }));
    tag.position.set(12 * u, 15 * u, 0); jarG.add(tag);
    tag.material.depthTest = false; tag.renderOrder = 4; // [v38 v38desk] r2: it hangs in front of the lamp shade's end (at 960 the shade ate 'Takings')
    root.add(jarG);
    // the sack, hinged at its base edge toward the jar
    const sackC = new THREE.Vector3(-13 * u, u, 7 * u), jarC = new THREE.Vector3(0, u, -5 * u);
    const d = new THREE.Vector3().subVectors(jarC, sackC).setY(0).normalize();
    const sackPivot = new THREE.Group(); sackPivot.position.copy(sackC).addScaledVector(d, 5 * u);
    const sackMesh = new THREE.Mesh(undefined, (this.sackMat = new THREE.MeshBasicMaterial({ vertexColors: true, color: 0xd0c4b4 }))); sackMesh.castShadow = true; // [v38 v38desk] r3: self-lit burlap (its painted 3-tone ramp is the form; the stepped lamp light dithered it into a brown heap) sackMesh.position.copy(d).multiplyScalar(-5 * u);
    sackPivot.add(sackMesh); root.add(sackPivot);
    // the spike and its bills
    const spikeG = new THREE.Group(); spikeG.position.set(13 * u, u, 8 * u);
    spikeG.add(vmesh(A.spikeModel(), mat, [0.5, 0, 0.5]));
    root.add(spikeG);
    const it = this.addItem({
      id: 'tray', label: 'Takings', root,
      rest: { p: V3(3.33, OFFICE.top, -1.47), yaw: 0, s: REST_S },
      present: { vox: 4, wv: 44, ax: 0.5, ay: 0.6, tilt: 0.14 }, // [v38 v38desk] r2: tipped toward you, the floor and what is on it read // [v37 desk fixer] held centre-low, between the CRT and the lamp [v38 v38desk] tipped back: the jar side-on, glass and coins
      click: () => this.lift(this.tray),
    });
    this.tray = it;
    Object.assign(this, { jarG, lidM: lid, coins, slots, band, tagM: tag, sackPivot, sackMesh, spikeG, sackAxis: new THREE.Vector3(d.z, 0, -d.x).normalize(), sackGeo: new Map() });
    // the money: coins per row, the float already in the jar
    const inc = (e?.inc || []).filter((x) => x.v > 0).sort((a, b) => b.v - a.v);
    const exp = (e?.exp || []).filter((x) => x.v > 0).sort((a, b) => b.v - a.v).slice(0, 6);
    const inT = inc.reduce((s, x) => s + x.v, 0), outT = exp.reduce((s, x) => s + x.v, 0);
    const nice = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000];
    const unit = nice.find((uu) => Math.max(inT, outT) / uu <= 30) || 10000;
    const base = 20; // [v38 v38desk] a fuller float: the jar reads as a jar of coins when held up [r2] fuller still
    const visit = this.mode !== 'evening';
    this.trayS = {
      rows: inc, poured: visit ? inc.length : 0, unit, base, inT, outT,
      bills: [], ripped: 0, pour: null, rip: null, fly: [], loose: [], shown: base, hopT: 0, netShown: visit || (!inc.length && !exp.length),
    };
    const S = this.trayS;
    if (visit) S.shown = clamp(base + inc.reduce((s, x) => s + this.coinsFor(x), 0) - exp.reduce((s, x) => s + this.coinsFor(x), 0), 2, 40);
    // bills: biggest at the bottom, the smallest on top (ripped first)
    if (!visit) exp.forEach((row, k) => {
      const len = A.billLen(row.v, unit), bw = A.billW(row); // [v37desk fix2] as wide as its name
      const c = A.paintBill(row, len, k, bw);
      const t = tex(c); this.texs.push(t);
      const tStack = tex(A.paintBillStack(row, len, k, bw)); this.texs.push(tStack); // [v38 v38desk] r2: plain slip in the stack
      const pv = new THREE.Group();
      const y = (6 + k * 1.3) * u;
      pv.position.set((hsh(k, 3) - 0.5) * 0.6 * u, y, (hsh(k, 4) - 0.5) * 0.6 * u);
      pv.rotation.y = (hsh(k, 5) - 0.5) * 0.7;
      pv.scale.setScalar(0.72); // [v37desk fix2] the spiked stack sits small; a bill grows to read size when it comes off
      const m = plane(bw * TXT, len * TXT, tStack, 'up'); m.position.z = (len / 2 - 7) * TXT; // [v37 desk fixer] BILL_W
      pv.add(m); spikeG.add(pv);
      S.bills.unshift({ row, c, t, tStack, pv, m, len, bw, rest: { p: pv.position.clone(), q: pv.quaternion.clone() }, big: k === 0 && exp.length > 1 });
    });
    this.setSackLevel(inc.length && !visit ? 0 : 1);
    this.tagState = visit || (!inc.length && !exp.length) ? { net: e?.net || 0 } : {};
    this.setTag(this.tagState, true);
    this.layoutCoins();
  }
  coinsFor(row) { return Math.max(1, Math.round(row.v / this.trayS.unit)); }
  setSackLevel(k) {
    const key = Math.round(k * 100);
    let g = this.sackGeo.get(key);
    if (!g) { const m = A.sackModel(k); g = { geo: m.v.build({ scale: VS, pivot: [0.5, 0, 0.5] }), h: m.h }; this.sackGeo.set(key, g); }
    this.sackMesh.geometry = g.geo; this.sackH = g.h;
    this.sackK = k;
    // the hull follows the new shape
    for (const h of this.sackMesh.children) if (h.userData.hull) { h.geometry.dispose(); h.removeFromParent(); }
    if (this.tray) { this.tray.hull = this.tray.hull.filter((h) => h.parent); this.tray.hull.push(...this.makeHull(this.sackMesh)); }
  }
  /** the tag: { row, out, val } | { net } | {} (blank); rest = a thumbnail at the desk's density */
  setTag(st, force = false) {
    const key = JSON.stringify([st.row?.label, st.out, st.val, st.net]);
    if (!force && key === this.tagKey) return;
    this.tagKey = key; this.tagState = st;
    this.tagC = A.paintTag37({ row: st.row, out: st.out, val: st.val, net: st.net, coins: this.e?.coins });
    this.tagFull?.dispose(); this.tagFull = tex(this.tagC);
    // [v37 desk fixer] at rest: its own small painting at the desk's density (a coin, then the NET), never a shrunk copy
    const rc = A.paintTagRest37(st.net ?? null);
    this.tagRest?.dispose(); this.tagRest = tex(rc);
    this.tagSz = { full: [this.tagC.width, this.tagC.height], rest: [rc.width, rc.height] };
    this.tagM.material.map = (this.tray?.k || 0) > 0.5 ? this.tagFull : this.tagRest; this.tagM.material.needsUpdate = true;
  }
  layoutCoins() {
    const S = this.trayS, m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3();
    let n = 0;
    const hop = S.hopT > 0 ? Math.sin((1 - S.hopT / 0.3) * Math.PI) * 0.014 : 0;
    for (let i = 0; i < S.shown && n < 72; i++) {
      const sl = this.slots[i];
      e.set(sl.rx, sl.ry, sl.rz); q.setFromEuler(e); p.set(sl.x, sl.y + hop * (0.4 + hsh(i, 9)), sl.z);
      this.coins.setMatrixAt(n++, m.compose(p, q, s));
    }
    for (const f of [...S.fly, ...S.loose]) {
      if (n >= 72) break;
      e.set(f.rx, f.ry, f.rz); q.setFromEuler(e); p.set(f.x, f.y, f.z);
      this.coins.setMatrixAt(n++, m.compose(p, q, s.setScalar(f.sc ?? 1)));
      s.setScalar(1);
    }
    this.coins.count = n;
    this.coins.instanceMatrix.needsUpdate = true;
  }
  trayLabel(q) { const p = this.trayPart(q); return p === 'sack' ? 'Takings' : p === 'spike' ? 'Bills' : p === 'jar' ? 'Coin jar' : 'Takings'; }
  trayPart(q) {
    // [v37desk fix2] a precise pick: the ray against the parts' own meshes, not their boxes (the bills' box spans the jar and
    // the sack, so a click on the sack used to rip a bill)
    const rc = (this.rc ||= new THREE.Raycaster());
    rc.ray.copy(this.ray(q));
    const objs = [];
    for (const [name, obj] of [['sack', this.sackPivot], ['spike', this.spikeG], ['jar', this.jarG]]) obj.traverse((m) => { if (m.isMesh && !m.userData.hull && m.visible && m.geometry) { m.userData.tp = name; objs.push(m); } });
    for (const o of objs) o.updateWorldMatrix(true, false);
    const h = rc.intersectObjects(objs, false)[0];
    return h ? h.object.userData.tp : null;
  }
  trayAct(part) {
    if (part === 'sack') this.pourNext();
    else if (part === 'spike') this.ripNext();
    else if (part === 'jar') {
      const S = this.trayS;
      if (S.poured < S.rows.length) { S.all = true; this.pourNext(); }
      else { this.wobble(this.tray, 1); this.sfx('coins', 0.4); this.jarHop(); this.beatOnce('coins'); }
    }
  }
  billsLeft() { return this.trayS.ripped < this.trayS.bills.length; }
  trayBusy() { const S = this.trayS; return !!(S.pour || S.rip || S.next); }
  pouring() { return !!(this.trayS?.pour || this.trayS?.rip || this.stampSt?.phase === 'slam' || this.stampSt?.phase === 'hold'); }

  // the sack: tip it, coins arc into the jar's slot, the tag counts, the sack deflates a step
  pourNext() {
    const S = this.trayS;
    if (S.pour || this.outro) return;
    const row = S.rows[S.poured];
    if (!row) { this.wobble(this.tray, 0.6); this.sfx('bag_empty', 0.3); return; }
    S.pour = { row, t: 0, n: this.coinsFor(row), spawned: 0, landed: 0, back: null };
    this.sfx('bag_rustle', 0.45);
    // [v38 v38desk] he reacts on the click (a greedy grunt), and names this row while it pours
    this.grunt('greedy', 'sit_scheme', 1.05);
    if (this.mode === 'evening') this.beat('in', null, null, { row });
    this.setTag({ row, val: 0 });
  }
  tickPour(dt) {
    const S = this.trayS, P = S.pour;
    if (!P) return;
    P.t += dt;
    const TIP = 1.22; // ~70 degrees
    let a;
    if (P.back == null) a = TIP * backOut(Math.min(1, P.t / 0.25));
    else a = TIP * (1 - easeIO(Math.min(1, (P.t - P.back) / 0.25)));
    this.sackPivot.quaternion.setFromAxisAngle(this.sackAxis, a);
    const rate = clamp(0.5 / P.n, 0.03, 0.07);
    while (P.spawned < P.n && P.t > 0.2 + P.spawned * rate) {
      if (S.shown + S.fly.length >= 70) { P.n = Math.max(1, P.spawned); if (!P.spawned) { S.shown--; } break; }
      this.sackMesh.updateWorldMatrix(true, false);
      const mouth = this.sackMesh.localToWorld(new THREE.Vector3(0, (this.sackH + 0.5) * VS, 0));
      const p0 = this.jarG.worldToLocal(mouth);
      S.fly.push({ kind: 'in', p0, x: p0.x, y: p0.y, z: p0.z, t: 0, dur: 0.3 + hsh(P.spawned, 8) * 0.06, rx: 0, ry: 0, rz: 0, spin: 9 + hsh(P.spawned, 9) * 8 });
      P.spawned++;
      if (P.spawned % 3 === 1) this.sfx('coin', 0.18, { pitch: 1 + Math.random() * 0.4 });
    }
    if (P.back == null && P.spawned >= P.n && P.landed >= P.n) P.back = P.t;
    if (P.back != null && P.t - P.back >= 0.25) {
      S.pour = null; S.poured++;
      this.setSackLevel(S.poured / S.rows.length);
      if (S.poured >= S.rows.length) this.sfx('bag_empty', 0.35);
      else this.sfx('bag_rustle', 0.18, { pitch: 1.3 });
      if (S.all && S.poured < S.rows.length) { S.next = true; this.later(0.15, () => { S.next = false; this.pourNext(); }); }
      this.checkCounted();
    }
  }
  // the spike: the top bill rides up and rips, flips up to be read, PAID, coins hop out, it flutters away
  ripNext() {
    const S = this.trayS;
    if (S.rip || this.outro) return;
    const b = S.bills[S.ripped];
    if (!b) { this.wobble(this.tray, 0.6); this.sfx('tick', 0.2, { pitch: 0.8 }); return; }
    b.from = { p: b.pv.position.clone(), q: b.pv.quaternion.clone(), s: b.pv.scale.x };
    S.rip = { b, t: 0, phase: 'up' };
    this.setTag({ row: b.row, out: true, val: b.row.v }); // [v37desk fix2] the tag names the bill coming off, not the last one
    // [v38 v38desk] a pained grunt on the click; his line is about THIS bill (the biggest gets the day's own jab)
    this.angerOK = true; // [v38 v38desk] r2: a bill is a real grievance
    this.grunt(b.big ? 'angry' : b.row.v < 0.2 * Math.max(1, S.outT) ? 'tsk' : 'worried', b.big ? 'sit_fume' : null, 0.8);
    if (this.mode === 'evening') this.beat('out', null, null, { row: b.row, big: b.big });
    this.angerOK = false;
    this.sfx('paper', 0.3, { pitch: 1.2 });
  }
  tickRip(dt) {
    const S = this.trayS, Rp = S.rip;
    if (!Rp) return;
    const b = Rp.b, pv = b.pv;
    Rp.t += dt;
    if (Rp.phase === 'up') {
      const k = Math.min(1, Rp.t / 0.22);
      pv.position.y = b.from.p.y + ((A.SPIKE_H + 0.5) * VS - b.from.p.y) * ease(k);
      if (k >= 1) { Rp.phase = 'read'; Rp.t = 0; this.sfx('rip', 0.45); Rp.p0 = pv.position.clone(); Rp.q0 = pv.quaternion.clone(); this.setMap(b.m, b.t); this.addStub(); } // [v38 v38desk] r2: its face, and a stub stays on the spike
    } else if (Rp.phase === 'read') {
      const k = Math.min(1, Rp.t / 0.22);
      // face the camera: the bill's +y to the viewer, its top to screen up
      this.spikeG.updateWorldMatrix(true, false);
      const pq = this.spikeG.getWorldQuaternion(new THREE.Quaternion()).invert();
      const want = pq.multiply(this.sys.rig.camera.quaternion.clone()).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2));
      pv.quaternion.slerpQuaternions(Rp.q0, want, ease(k));
      pv.position.lerpVectors(Rp.p0, new THREE.Vector3(-6 * VS, (A.SPIKE_H + 6) * VS, 4 * VS), ease(k));
      // [v37desk fix2] held up to read at one bill texel = one rest texel (q low px): its name 16 px tall at 1280
      if (Rp.readS == null) { this.spikeG.updateWorldMatrix(true, false); const ws = this.spikeG.getWorldScale(new THREE.Vector3()).x; Rp.readS = Math.max(1, this.view.rw / (TXT * ws)); }
      pv.scale.setScalar(b.from.s + (Rp.readS - b.from.s) * ease(k));
      if (Rp.t >= 0.3 && !Rp.paid) {
        Rp.paid = true;
        const pa = A.paidAt(b.bw, b.len); // [v37desk fix2] tilted, above and left of the amount
        A.paintPaid(b.c.getContext('2d'), pa.x, pa.y, 7 + S.ripped);
        b.t.needsUpdate = true;
        this.sfx('stamp', 0.4, { pitch: 1.1 });
        this.coinsOut(this.coinsFor(b.row));
        if (b.big) this.bigBill(); // [v37desk fix2] the biggest bill lands like a punch
        const f = this.fox;
        if (f && !this.dozing && b.big) f.play('sit_slam', { fade: 0.08, restart: true }); // [v38 v38desk] the face already changed on the click
      }
      if (Rp.t >= (b.big ? 1.4 : 0.85)) { Rp.phase = 'away'; Rp.t = 0; Rp.p0 = pv.position.clone(); this.sfx('whoosh', 0.25, { pitch: 1.3 }); this.sfx('paper', 0.25); }
    } else if (Rp.phase === 'away') {
      const k = Math.min(1, Rp.t / 0.55);
      const rig = this.sys.rig, w = rig.wupp, r = this.R;
      const U = new THREE.Vector3(0, Math.cos(rig.pitch), -Math.sin(rig.pitch));
      const out = rig.target.clone().addScaledVector(new THREE.Vector3(1, 0, 0), r.lowW * w * 0.3).addScaledVector(U, -r.lowH * w * 0.65);
      const to = this.spikeG.worldToLocal(out);
      pv.position.lerpVectors(Rp.p0, to, k * k);
      pv.scale.setScalar(Rp.readS + (b.from.s - Rp.readS) * k); // [v37desk fix2]
      pv.position.x += Math.sin(k * 14) * 0.03 * (1 - k);
      pv.rotateZ(Math.sin(Rp.t * 22) * 0.08);
      if (k >= 1) {
        pv.visible = false; S.rip = null; S.ripped++;
        this.later(0.18, () => this.sfx('plop', 0.3));
        this.checkCounted();
      }
    }
  }
  /** [v38 v38desk] r2: a torn stub stays skewered on the spike for every bill ripped off it */
  addStub() {
    const S = this.trayS, n = (S.stubs ||= []).length;
    const t = tex(A.paintBillStub(n)); this.texs.push(t);
    const m = plane(22 * TXT, 12 * TXT, t, 'up'); m.material.alphaTest = 0.5;
    const g = new THREE.Group(); g.position.set(0, (6 + n * 1.6) * VS, 0); g.rotation.y = (hsh(n, 41) - 0.5) * 0.5; // [v38 v38desk] r2: a neat skewered stack
    m.position.z = 1 * TXT; m.position.x = Math.round((hsh(n, 42) - 0.5) * 3) * TXT; g.add(m); this.spikeG.add(g);
    S.stubs.push(g);
  }
  coinsOut(n) {
    const S = this.trayS;
    for (let i = 0; i < n && S.shown > 1; i++) {
      S.shown--;
      const sl = this.slots[S.shown], side = hsh(S.shown, 12) < 0.5 ? -1 : 1;
      S.fly.push({ kind: 'out', x: sl.x, y: sl.y + 0.1, z: sl.z, vx: side * (0.2 + hsh(i, 13) * 0.3), vy: 1.1 + hsh(i, 14) * 0.4, vz: 0.2, rx: sl.rx, ry: sl.ry, rz: sl.rz, spin: 14, life: 0.8 });
    }
    this.sfx('coin', 0.25, { pitch: 1.3 });
  }
  /** [v37desk fix2] the biggest bill: he slams the desk, the camera bumps a whole pixel, every prop hops, coins jump out of the jar */
  bigBill() {
    this.O.joltDesk?.(1);
    this.bumpCam(); this.wobbleAll(0.7); this.jarHop();
    this.sfx('ev_slam', 0.45); this.sfx('coins', 0.35, { pitch: 0.8 });
    this.later(0.08, () => this.spitCoins(4));
    this.hopAll(2);
  }
  spitCoins(n) {
    const S = this.trayS;
    for (let i = 0; i < n && S.shown > 2; i++) {
      S.shown--;
      const p0 = new THREE.Vector3(0, (A.JAR_R.length + 2) * VS, 0);
      const p1 = new THREE.Vector3((hsh(i, 21) * 12 - 5) * VS, 0.004, (12 + hsh(i, 22) * 6) * VS);
      S.fly.push({ kind: 'spit', p0, p1, x: p0.x, y: p0.y, z: p0.z, t: -i * 0.06, dur: 0.42, rx: 0, ry: 0, rz: 0, spin: 12 });
    }
    this.sfx('coins', 0.4);
  }
  jarHop() { this.trayS.hopT = 0.3; }
  tickCoins(dt) {
    const S = this.trayS;
    let dirty = S.fly.length > 0 || S.hopT > 0;
    S.hopT = Math.max(0, S.hopT - dt);
    const slotTop = new THREE.Vector3(0, (A.JAR_R.length + 2.5) * VS, 0);
    for (let i = S.fly.length - 1; i >= 0; i--) {
      const f = S.fly[i];
      f.rx += f.spin * dt; f.rz += f.spin * 0.7 * dt;
      if (f.kind === 'in' || f.kind === 'spit') {
        f.t += dt;
        if (f.t < 0) continue;
        const k = Math.min(1, f.t / f.dur), p1 = f.kind === 'in' ? slotTop : f.p1;
        f.x = f.p0.x + (p1.x - f.p0.x) * k; f.z = f.p0.z + (p1.z - f.p0.z) * k;
        f.y = f.p0.y + (p1.y - f.p0.y) * k + Math.sin(k * Math.PI) * (f.kind === 'in' ? 0.07 : 0.09);
        if (k >= 1) {
          S.fly.splice(i, 1);
          if (f.kind === 'in') {
            S.shown = Math.min(70, S.shown + 1);
            const P = S.pour;
            if (P) { P.landed++; this.setTag({ row: P.row, val: Math.round((P.row.v * P.landed) / P.n) }); if (P.landed % 2 === 1) this.sfx('coin', 0.22, { pitch: 0.9 + Math.random() * 0.5 }); }
          } else { S.loose.push({ x: f.x, y: 0.004, z: f.z, rx: Math.PI / 2 * (hsh(i, 5) < 0.5 ? 0 : 0), ry: hsh(i, 6) * 6, rz: 0 }); if (S.loose.length > 14) S.loose.shift(); this.sfx('coin', 0.2, { pitch: 1.4 }); }
        }
      } else {
        f.life -= dt; f.vy -= 3.4 * dt;
        f.x += f.vx * dt; f.y += f.vy * dt; f.z += f.vz * dt;
        f.sc = clamp(f.life / 0.3, 0, 1);
        if (f.life <= 0) S.fly.splice(i, 1);
      }
    }
    if (dirty) this.layoutCoins();
  }
  checkCounted() {
    const S = this.trayS;
    if (S.netShown || S.poured < S.rows.length || this.billsLeft()) return;
    S.netShown = true;
    const net = this.e?.net || 0;
    this.setTag({ net });
    this.sfx('ding', 0.4);
    this.wobble(this.tray, 1); this.jarHop();
    this.crtS.flash = 1.4;
    if (net < 0 && this.fox && !this.dozing) this.fox.setExpression('horror', { hold: 1 });
    this.later(0.45, () => this.beat('net'));
  }

  // ---------------------------------------------------------------- the grade stamp and its ink pad
  buildStamp() {
    const root = new THREE.Group();
    root.add(vmesh(A.stampModel(), this.mat, [0.5, 0, 0.5]));
    this.stampIt = this.addItem({ id: 'stamp', label: 'Grade stamp', root, rest: { p: V3(3.545, OFFICE.top, -1.37), yaw: 0, s: REST_S }, click: () => this.startStamping() }); // [v37desk fix2] back by the lamp's foot, out of its hot spot
  }
  startStamping(auto = false) {
    const S = this.stampIt;
    if (this.stampSt || this.outro || S.manual) return;
    if (this.stamped) { this.wobble(S, 1); this.sfx('stamp', 0.16, { pitch: 0.75 }); return; } // dry thump
    const day = this.index * 2 + 1;
    if (this.focus && this.focus !== this.ledger) this.putBack();
    if (this.reveal) this.finishReveal();
    this.revealed = true;
    if (this.spread !== day && !this.ledger.flipping) { this.spread = day; this.showSpread(day); }
    if (this.focus !== this.ledger) this.lift(this.ledger);
    S.manual = true; this.setHull(S, false); this.hover = null;
    this.stampSt = { phase: 'lift', t: 0, auto, from: { p: S.root.position.clone(), q: S.root.quaternion.clone() }, h: 0.1, u: GRADE_BOX.u * TX, v: -0.006 - (PH * TX) / 2 + GRADE_BOX.v * TX };
    this.sfx('click', 0.25, { pitch: 0.9 });
  }
  stampLocal(st, h) { return new THREE.Vector3(st.u, 3 * VS + 0.0008 + h, st.v); }
  stampPose(st, h, sy = 1) {
    const L = this.ledger, S = this.stampIt.root;
    L.root.updateWorldMatrix(true, false);
    S.position.copy(L.root.localToWorld(this.stampLocal(st, h)));
    S.quaternion.copy(L.root.quaternion).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -0.6));
    const s = L.root.scale.x;
    S.scale.set(s, s * sy, s);
    const sh = L.shadow, k = clamp(h / 0.1, 0, 1);
    // [v37 desk fixer] the lamp is behind and to the right: the shadow falls forward-left and shrinks as it rises
    // [v37 desk fixer] the lamp is behind and to the right: the shadow falls forward-left of the foot, further the higher it is
    const sk = Math.round((1 - k * 0.25) * 8) / 8;
    sh.visible = true; sh.position.set(Math.max(Math.round(43 * sk) * TX, st.u - Math.round((h * 0.8) / TX) * TX), 3 * VS + 0.0012, st.v + Math.round((h * 0.15) / TX) * TX); sh.scale.setScalar(sk); // mostly left: the box sits at the foot of the page
  }
  aimStamp(st) {
    if (!this.lastQ) return;
    const L = this.ledger, ray = this.ray(this.lastQ);
    L.root.updateWorldMatrix(true, false);
    const lr = ray.clone().applyMatrix4(L.root.matrixWorld.clone().invert());
    const YM = 3 * VS;
    if (Math.abs(lr.direction.y) < 1e-5) return;
    const t = (YM - lr.origin.y) / lr.direction.y;
    const p = lr.origin.clone().addScaledVector(lr.direction, t);
    let ut = Math.round(p.x / TX), vt = Math.round((p.z + 0.006 + (PH * TX) / 2) / TX);
    if (Math.abs(ut - GRADE_BOX.u) < 22 && Math.abs(vt - GRADE_BOX.v) < 22) { ut = GRADE_BOX.u; vt = GRADE_BOX.v; } // it wants the box
    ut = clamp(ut, 32, PW - 32); vt = clamp(vt, 29, PH - 29);
    st.u = ut * TX; st.v = -0.006 - (PH * TX) / 2 + vt * TX;
  }
  tickStamp(dt) {
    const st = this.stampSt;
    if (!st) return;
    const S = this.stampIt, root = S.root, L = this.ledger;
    st.t += dt;
    if (st.phase === 'lift') {
      const k = Math.min(1, st.t / 0.25);
      root.position.copy(st.from.p); root.position.y += 0.08 * ease(k);
      if (k >= 1) { st.phase = 'dip'; st.t = 0; st.p0 = root.position.clone(); }
    } else if (st.phase === 'dip') {
      const k = Math.min(1, st.t / 0.34);
      root.position.x = st.p0.x + (this.padTop.x - st.p0.x) * ease(Math.min(1, k / 0.5));
      root.position.z = st.p0.z + (this.padTop.z - st.p0.z) * ease(Math.min(1, k / 0.5));
      root.position.y = k < 0.6 ? st.p0.y + (this.padTop.y - st.p0.y) * ease(k / 0.6) : this.padTop.y + ((k - 0.6) / 0.4) * 0.07;
      if (k >= 0.55 && !st.inked) { st.inked = true; this.sfx('honey_squish', 0.2); this.sfx('ink_blot', 0.3); }
      if (k >= 1 && L.k >= 1 && L.open > 0.95) { st.phase = 'fly'; st.t = 0; st.p0 = root.position.clone(); st.q0 = root.quaternion.clone(); }
    } else if (st.phase === 'fly') {
      const k = Math.min(1, st.t / 0.35), e = easeIO(k);
      if (!st.auto) this.aimStamp(st);
      this.stampPose(st, st.h);
      const tp = root.position.clone(), tq = root.quaternion.clone(), ts = root.scale.x;
      root.position.lerpVectors(st.p0, tp, e); root.position.y += Math.sin(k * Math.PI) * 0.08;
      root.quaternion.slerpQuaternions(st.q0, tq, e);
      root.scale.setScalar(REST_S + (ts - REST_S) * e);
      if (k >= 1) { st.phase = 'hover'; st.t = 0; this.sfx('feast_drumroll', 0.12); }
    } else if (st.phase === 'hover') {
      if (st.auto) { if (st.t > 0.45) { this.slam(); return; } } else this.aimStamp(st);
      const bob = Math.round(Math.sin(this.t * 5) * 1.5) * TX;
      this.stampPose(st, st.h + bob);
    } else if (st.phase === 'slam') {
      // three frames down, two frames squashed, then the impact
      const f = Math.floor(st.t / 0.035);
      const H = [st.h * 0.55, st.h * 0.2, 0, 0, 0][Math.min(4, f)];
      this.stampPose(st, H, f >= 3 && f <= 4 ? 0.8 : 1);
      if (f >= 3 && !st.hit) { st.hit = true; this.impact(st); }
      if (f >= 5) { st.phase = 'hold'; st.t = 0; }
    } else if (st.phase === 'hold') {
      this.stampPose(st, Math.min(st.t, 0.15) * 0.3);
      L.shadow.visible = false;
      if (st.t >= 0.4) { st.phase = 'back'; st.t = 0; st.p0 = root.position.clone(); st.q0 = root.quaternion.clone(); st.s0 = root.scale.x; }
    } else if (st.phase === 'back') {
      const k = Math.min(1, st.t / 0.45), e = easeIO(k);
      root.position.lerpVectors(st.p0, S.rest.p, e); root.position.y += Math.sin(k * Math.PI) * 0.1;
      root.quaternion.slerpQuaternions(st.q0, new THREE.Quaternion(), e);
      root.scale.setScalar(st.s0 + (REST_S - st.s0) * e);
      if (k >= 1) {
        this.stampSt = null; S.manual = false; S.k = 0; S.goal = 0; this.sfx('drop', 0.2, { pitch: 1.3 });
        if (st.auto) this.later(0.5, () => { this.putBack(); this.later(0.7, () => this.lightsOutGo()); }); // [v37 desk fixer] then the lights
      }
    }
  }
  slam() {
    const st = this.stampSt;
    if (!st || st.phase !== 'hover') return;
    st.phase = 'slam'; st.t = 0;
  }
  impact(st) {
    const e = this.e;
    const t = this.pageTex(this.spread, 'R');
    const ut = Math.round(st.u / TX), vt = Math.round((st.v + 0.006 + (PH * TX) / 2) / TX);
    this.wipeGradeBox(this.spread, t.image.getContext('2d'), ut, vt);
    A.paintGrade(t.image.getContext('2d'), ut, vt, e?.grade || 'C', e?.d || 1);
    t.needsUpdate = true;
    this.stamped = true;
    { // [v37 desk fixer] the left page gets its reason line now
      const k = `${this.spread}L`, old = this.pageCache.get(k);
      if (old) { this.pageCache.delete(k); const nt = this.pageTex(this.spread, 'L'); if (this.ledger.leftP.material.map === old) this.setMap(this.ledger.leftP, nt); old.dispose(); }
    }
    this.sfx('stamp', 0.5); this.sfx('ev_slam', 0.25);
    this.bumpCam(); this.O.joltDesk(0.6); this.wobbleAll(0.8); this.jarHop();
    this.crtS.tear = 0.4; this.crtS.graded = true;
    this.later(0.4, () => { this.crtS.gflash = 0.3; });
    this.chainKick(1.2);
    this.gradeReaction(e?.grade || 'C');
    if (e?.comment && !st.auto) this.later(1.6, () => { if (!this.lightsGone) this.beat('line', e.comment, ['D', 'F'].includes(e.grade) ? 'angry' : 'normal'); }); // [v37 desk fixer] the verdict, out loud
  }
  // [v37 desk] a stamp that lands on the pencilled box replaces it: copy clean ruled paper over the box first
  wipeGradeBox(i, g, u, v) {
    if (Math.abs(u - GRADE_BOX.u) > 30 || Math.abs(v - GRADE_BOX.v) > 30) return;
    const p = paintLedgerPage(this.spreads[i] || null, 'R', this.H, { paperOnly: true });
    const x = GRADE_BOX.u - 34, y = GRADE_BOX.v - 30, w = 68, h = 62; // [v37 desk fixer] the bigger box
    g.drawImage(p, x, y, w, h, x, y, w, h);
  }
  gradeReaction(gr) {
    const f = this.fox;
    this.angerOK = gr === 'D' || gr === 'F'; // [v38 v38desk] r2
    if (f) {
      this.wake(false);
      if (gr === 'A+' || gr === 'A') { f.play('sit_laugh', { fade: 0.1, restart: true }); f.setExpression('mwaha', { hold: 2 }); this.sfx('fanfare_small', 0.35); this.later(0.35, () => this.spitCoins(8 + Math.floor(Math.random() * 5))); }
      else if (gr === 'B') { f.play('sit_steeple', { fade: 0.2 }); f.setExpression('smug', { hold: 2 }); }
      else if (gr === 'C') { f.play('sit_talk', { fade: 0.2 }); f.setExpression('tsk', { hold: 2 }); this.beat('line', 'Hmm. Hmmmmm.'); }
      else if (gr === 'D') { f.play('sit_fume', { fade: 0.15 }); f.setExpression('angry', { hold: 2 }); }
      else { f.play('wake_startle', { fade: 0.05, restart: true }); f.setExpression('angry', { hold: 3 }); this.sfx('grade_bad', 0.4); this.later(0.55, () => f.play('sit_slam', { fade: 0.1, restart: true })); }
    }
    this.angerOK = false;
    this.later(gr === 'F' ? 2.3 : 1.6, () => this.beat('signoff'));
  }

  // ---------------------------------------------------------------- notepad + reviews (v36's, resting square at the desk's density)
  buildNotepad() {
    super.buildNotepad();
    const N = this.note;
    N.rest = { p: V3(3.02, OFFICE.top, -1.1), yaw: 0, s: REST_S };
    N.present = { ax: 0.69, ay: 0.5, k: 2, h: 0.3 };
    N.root.position.copy(N.rest.p); N.root.rotation.set(0, 0, 0); N.root.scale.setScalar(REST_S);
    this.noteFull = paintNotepad(this.e);
    if (!this.tallied) { this.noteTex.image.getContext('2d').drawImage(paintNotepad(this.e, 0), 0, 0); this.noteTex.needsUpdate = true; }
    this.noteRest?.dispose();
    this.paintDensity();
    this.setMap(this.notePlane, this.noteRest);
  }
  buildClipboard() {
    super.buildClipboard();
    const C = this.clip;
    C.rest = { p: V3(3.69, OFFICE.top, -1.19), yaw: 0, s: REST_S };
    C.present = { ax: 0.69, ay: 0.5 };
    C.root.position.copy(C.rest.p); C.root.rotation.set(0, 0, 0); C.root.scale.setScalar(REST_S);
    // [v37 desk fixer] the day's reviews as letters: pin the good ones, bin the bad ones
    this.mail = { list: (this.e?.reviews || []).slice(0, 6).map((r, i) => ({ r, i })), hover: -1, fly: [], pins: 0, toss: 0, rects: [], pinned: [] };
    this.repaintMail(true);
  }
  repaintMail(first = false) {
    const C = this.clip, M = this.mail;
    const { sheets, rects } = A.paintMailSheets(this.e, M.list, M.hover);
    const same = !first && this.sheets?.length === sheets.length;
    if (same) sheets.forEach((c, i) => { const t = this.sheetTex[i]; t.image.getContext('2d').drawImage(c, 0, 0); t.needsUpdate = true; });
    else { for (const t of this.sheetTex || []) t.dispose(); this.sheetTex = sheets.map((c) => tex(c)); }
    this.sheets = sheets; M.rects = rects;
    C.sheet = Math.min(C.sheet || 0, sheets.length - 1);
    C.under.visible = sheets.length > C.sheet + 1;
    if (C.under.visible) this.setMap(C.under, this.sheetTex[C.sheet + 1]);
    if (M.hover < 0) { // the resting copy only changes when the letters do
      const w = this.view.rw;
      this.sheetRest?.dispose(); this.sheetRest = tex(A.paintMailRest37(Math.round((CW * TX * REST_S) / w), Math.round((CH * TX * REST_S * 0.7071) / w), this.e, M.list, M.pins + M.toss > 0 || this.mode !== 'evening')); // [v38 v38desk] r3 filed
    }
    this.setMap(C.top, C.k > 0.5 || C.goal > 0 ? this.sheetTex[C.sheet] : this.sheetRest);
  }
  /** the letter under the pointer on the held sheet: { item, rect } */
  mailHit(q) {
    const C = this.clip, M = this.mail;
    if (!C || this.focus !== C || C.k < 0.95 || C.sheetFlip) return null;
    const rc = (this.rc ||= new THREE.Raycaster());
    rc.ray.copy(this.ray(q));
    const h = rc.intersectObject(C.top, false)[0];
    if (!h?.uv) return null;
    const x = h.uv.x * CW, y = (1 - h.uv.y) * CH;
    const r = (M.rects[C.sheet] || []).find((R) => x >= R.x && x < R.x + R.w && y >= R.y && y < R.y + R.h);
    return r ? { item: M.list[r.idx], rect: r } : null;
  }
  setMailHover(i) {
    const M = this.mail;
    if (!M || M.hover === i) return;
    M.hover = i;
    if (i >= 0) this.sfx('tick', 0.1, { pitch: 1.5 });
    this.repaintMail();
  }
  mailClick(q) {
    const hit = this.mailHit(q), M = this.mail;
    if (!hit) { this.nextSheet(); return; }
    const { item, rect } = hit, s = item.r.s || 0;
    M.hover = -1;
    const f = this.fox;
    this.wake(false);
    if (s === 3) { // so-so: to the back of the pile
      M.list.splice(M.list.indexOf(item), 1); M.list.push(item);
      this.repaintMail(); this.wobble(this.clip, 0.6); this.sfx('paper', 0.35, { pitch: 1.2 });
      f?.setExpression('tsk', { hold: 1.2 });
      this.beat('line', ['Meh. Next.', 'Three stars. Pass.', 'Neither here nor there.'][M.toss++ % 3]);
      return;
    }
    // it comes off the clipboard as itself
    const C = this.clip, LW = rect.w;
    C.top.updateWorldMatrix(true, false);
    const c = A.paintMiniLetter(item.r, item.i, LW), t = tex(c);
    this.texs.push(t);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(LW * TX, c.height * TX), new THREE.MeshBasicMaterial({ map: t, alphaTest: 0.5 }));
    m.userData.noHull = true;
    const lp = new THREE.Vector3((rect.x + LW / 2) * TX - (CW * TX) / 2, 0.0012, (rect.y + c.height / 2) * TX - (CH * TX) / 2);
    this.group.updateWorldMatrix(true, false);
    const gq = this.group.getWorldQuaternion(new THREE.Quaternion()).invert();
    const wp = this.group.worldToLocal(C.top.localToWorld(lp)); // everything below is in the desk group's (the room's) frame
    const q0 = gq.clone().multiply(C.top.getWorldQuaternion(new THREE.Quaternion())).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2));
    const s0 = C.top.getWorldScale(new THREE.Vector3()).x;
    m.position.copy(wp); m.quaternion.copy(q0); m.scale.setScalar(s0);
    this.group.add(m);
    M.list.splice(M.list.indexOf(item), 1);
    this.repaintMail();
    this.sfx('rip', 0.25, { pitch: 1.4 });
    const fl = { m, item, t: 0, p0: wp.clone(), q0, s0, gw: LW * TX, gh: c.height * TX };
    if (s >= 4) {
      const [px0, py0] = PIN_SLOTS[M.pins % PIN_SLOTS.length]; // [v37desk fix2] the cork board's front slots
      fl.kind = 'pin'; fl.to = new THREE.Vector3(px0, py0, -1.518 + 0.0012 * M.pins); M.pins++;
      const [pc, pg] = cv(A.LP_W + 2, A.LP_H + 3); A.paintLetterPin(pg, 0, 1, s, item.i); fl.pinTex = tex(pc); this.texs.push(fl.pinTex); fl.pw = pc.width; fl.ph = pc.height;
      this.sfx('whoosh', 0.2, { pitch: 1.3 });
      f?.setExpression('smug', { hold: 1.8 });
      this.beat('line', ['Pin that one up.', 'Finally, a critic with taste.', 'Frame it. No. Pin it.', 'See? They love me.'][(M.pins - 1) % 4], 'happy');
    } else {
      fl.kind = 'bin'; fl.miss = (++M.toss % 3) === 0;
      fl.balls = [0, 1].map((k) => { const bt = tex(A.paintPaperBall(item.i, k)); this.texs.push(bt); return bt; });
      this.sfx('paper', 0.45, { pitch: 0.8 });
      f?.setExpression('angry', { hold: 1.6 });
      this.beat('line', ['Lies. Bin.', 'Slander! Into the bin.', 'Nobody asked you.', 'Bin. Next.'][M.toss % 4], 'angry');
    }
    M.fly.push(fl);
  }
  tickMail(dt) {
    const M = this.mail;
    if (!M?.fly.length) return;
    const cam = this.sys.rig.camera, w = this.view.rw;
    for (let i = M.fly.length - 1; i >= 0; i--) {
      const F = M.fly[i], m = F.m;
      F.t += dt;
      if (F.kind === 'pin') {
        const k = Math.min(1, F.t / 0.7), e = easeIO(k);
        m.position.lerpVectors(F.p0, F.to, e); m.position.y += Math.sin(k * Math.PI) * 0.1;
        m.quaternion.slerpQuaternions(F.q0, new THREE.Quaternion(), e);
        const ex = (F.pw * w) / F.gw, ey = (F.ph * w) / 0.7071 / F.gh;
        m.scale.set(F.s0 + (ex - F.s0) * e, F.s0 + (ey - F.s0) * e, 1);
        if (k >= 0.65 && !F.swapped) { F.swapped = true; m.material.map = F.pinTex; m.material.needsUpdate = true; }
        if (k >= 1) {
          // [v37desk fix2] the pin goes in: it hops twice (2 then 1 texel) and settles
          if (!F.landed) { F.landed = F.t; this.sfx('tag', 0.35); this.sfx('pop_in', 0.2, { pitch: 1.3 }); }
          const ht = F.t - F.landed, hw = w / 0.7071;
          m.position.copy(F.to); m.position.y += ht < 0.12 ? hw * 2 : ht < 0.2 ? 0 : ht < 0.28 ? hw : 0;
          if (ht >= 0.3) {
            M.fly.splice(i, 1); M.pinned.push(F);
            // [v38 v38desk] r2: once pinned it is a toy: point at it for the outline, click and he reads it out again
            const rc = A.ringCanvas(F.pinTex.image), rt = tex(rc); this.texs.push(rt);
            const ring = new THREE.Mesh(new THREE.PlaneGeometry((F.gw * (F.pw + 2)) / F.pw, (F.gh * (F.ph + 2)) / F.ph), new THREE.MeshBasicMaterial({ map: rt, alphaTest: 0.5 }));
            ring.position.z = 0.0004; ring.visible = false; ring.userData.hull = true; ring.userData.ring = true; ring.userData.noPick = true; m.add(ring);
            moonHook(m.material);
            const it = this.toy({ id: `pinT${M.pinned.length}`, label: 'Letter', obj: m, hull: [ring], click: () => this.rereadLetter(F.item.r, it) });
          }
        }
      } else {
        // crumple (0.25 s), then the throw (0.55 s), tumbling a frame every 0.08 s
        if (F.t < 0.25) { const k = F.t / 0.25; m.scale.set(F.s0 * (1 - 0.6 * k), F.s0 * (1 - 0.75 * k), 1); continue; }
        if (!F.ball) {
          F.ball = true; m.geometry.dispose(); m.geometry = new THREE.PlaneGeometry(1, 1);
          m.material.map = F.balls[0]; m.material.needsUpdate = true;
          m.scale.set(20 * w, 18 * w, 1); F.p1 = m.position.clone();
          // [v38 v38desk] r2: lobbed up over the lamp and off the right edge into the bin behind it (on screen ~0.5 s); a miss drops on the desk
          F.to = F.miss ? new THREE.Vector3(3.88, OFFICE.top + 9 * w * 0.5, -1.06) : new THREE.Vector3(4.18, OFFICE.top - 0.12, -1.42);
          this.sfx('whoosh', 0.3, { pitch: 0.9 });
        }
        m.quaternion.copy(this.group.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(cam.quaternion));
        const k = Math.min(1, (F.t - 0.25) / 0.72), e = k; // [v38 v38desk] r2: a higher, slower lob
        m.position.lerpVectors(F.p1, F.to, e); m.position.y += Math.sin(k * Math.PI) * 0.36;
        const fr = Math.floor(F.t / 0.08) % 2; if (fr !== F.fr) { F.fr = fr; m.material.map = F.balls[fr]; m.material.needsUpdate = true; }
        if (F.miss) { const sc = 2 - k; m.scale.set(10 * w * sc, 9 * w * sc, 1); }
        if (k >= 1) {
          M.fly.splice(i, 1);
          if (F.miss) { this.sfx('bonk', 0.3); this.O.joltDesk?.(0.15); this.later(0.5, () => { this.beat('line', '...Missed. I meant that.', 'normal'); this.fox?.setExpression('tsk', { hold: 1.5 }); }); }
          else { this.sfx('plop', 0.3, { pitch: 0.8 }); m.removeFromParent(); m.geometry.dispose(); m.material.dispose(); }
        }
      }
    }
  }

  // ---------------------------------------------------------------- the CRT (big NET + the grade box), the sticky, the plate
  buildCRT() {
    this.crtS = { page: 0, k: this.mode === 'evening' ? 0 : 1, flash: 0, tear: 0, off: null, gflash: 0, graded: this.stamped };
    this.makeCRTCanvas();
    this.items.push({ id: 'crt', label: 'Computer', obj: this.O.pc, fixed: true, click: () => {
      const S = this.crtS; S.page = (S.page + 1) % 2; S.k = 0; S.tear = 0.5; S.beeped = 0; this.crtDirty = true; // [v37 desk fixer] each page draws itself again
      this.sfx('ev_key', 0.3, { pitch: 0.7 }); this.sfx('beep', 0.15, { pitch: 1.4 });
      this.keyT = 0.12; this.keys.position.y = -VS;
    } });
    // the sticky on the case front and the maker's plate under the screen
    this.texs.push(this.stickyTex = tex(A.paintSticky()), this.plateTex = tex(A.paintPlate()));
    this.sticky = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: this.stickyTex }));
    this.plate = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: this.plateTex }));
    this.sticky.userData.noHull = true; this.plate.userData.noHull = true;
    this.O.pc.add(this.sticky, this.plate);
    this.placePCLabels();
  }
  placePCLabels() {
    const w = this.view.rw, f = 1 / 0.7071;
    this.sticky.scale.set(42 * w, 19 * w * f, 1);
    this.sticky.position.set(4.9 * FVo, 2.6 * FVo, 7.5 * FVo + 0.002);
    this.plate.scale.set(83 * w, 11 * w * f, 1);
    this.plate.position.set(-0.5 * FVo, 6.4 * FVo, 7.5 * FVo + 0.002);
  }
  makeCRTCanvas() {
    const w = this.view.wupp; // [v37desk fix2] the tube at its real size; paintCRT37 scales its layout and type up to fill it
    const W = Math.max(77, Math.round(0.3 / w)), Hh = Math.max(45, Math.round((0.25 * 0.7071) / w));
    const [c, g] = cv(W, Hh);
    this.crtC = c; this.crtG = g;
    const old = this.crtTex;
    this.crtTex = tex(c);
    this.O.screenMesh.material.map = this.crtTex; this.O.screenMesh.material.needsUpdate = true;
    old?.dispose();
    this.crtDirty = true;
  }
  drawCRT() {
    // [v37 desk fixer] a morning visit shows the last day that was booked, not an empty one
    const e = this.mode === 'evening' ? this.e : [...(this.H || [])].reverse().find((x) => x && (x.net || x.inTotal || x.outTotal)) || this.e;
    A.paintCRT37(this.crtG, this.crtC.width, this.crtC.height, { ...this.crtS, e, H: this.H, t: this.t });
    this.crtTex.needsUpdate = true;
  }
  tickCRT(dt) {
    const S = this.crtS;
    S.k = Math.min(1, S.k + dt / (S.page === 1 ? 1.6 : 1.1));
    if (S.page === 1 && S.off == null) { // [v37 desk fixer] the trend plots a day at a time, one beep a point
      const n = Math.min(14, (this.H || []).length), i = n > 1 ? Math.floor(S.k * (n - 1) + 1e-6) + 1 : 0;
      if (i > (S.beeped || 0)) { S.beeped = i; this.sfx('beep', 0.07, { pitch: 0.9 + (i / Math.max(1, n)) * 0.6 }); }
    }
    S.tear = Math.max(0, S.tear - dt * 2.5);
    S.gflash = Math.max(0, S.gflash - dt);
    S.flash = Math.max(0, S.flash - dt);
    if (S.off != null) S.off = Math.min(1.2, S.off + dt / 0.35);
    const anim = S.k < 1 || S.tear > 0 || S.gflash > 0 || S.flash > 0 || (S.off != null && S.off < 1.2);
    const blink = Math.floor(this.t * 2);
    this.crtAcc += dt;
    if ((anim && this.crtAcc >= 1 / 12) || (blink !== this.crtBlink && S.off == null) || this.crtDirty) {
      this.drawCRT();
      this.crtAcc = 0; this.crtBlink = blink; this.crtDirty = false;
      this.glowStep = 1 + (hsh(this.crtN++, 3) - 0.5) * 0.12; // the tube's light steps a little with each redraw
    }
    if (this.keyT > 0 && (this.keyT -= dt) <= 0) this.keys.position.y = 0;
  }

  // [v37 desk fixer] he has something to say about every page you turn to
  flipTo(dir) {
    const from = this.spread;
    super.flipTo(dir);
    if (this.spread !== from) this.pageReact(this.spread);
  }
  pageReact(i) {
    const sp = this.spreads?.[i], f = this.fox;
    if (!sp || this.mode !== 'evening' || this.t - (this.pageT ?? -9) < 1.1) return;
    this.pageT = this.t;
    const e = sp.e || {}, today = sp.i === this.index, gr = e.grade || 'C', n = (this.pageN = (this.pageN || 0) + 1);
    let line, mood = 'normal', ex = 'smug';
    if (sp.kind === 'money') {
      if (!today) { line = [`Day ${e.d}. I remember it. Vaguely.`, `Ah, day ${e.d}.`, `Day ${e.d}. Good times. Or not.`][n % 3]; ex = 'neutral'; }
      else if ((e.net || 0) >= 0) { line = ['Money in. My favourite column.', 'Read it slowly. Savour it.'][n % 2]; ex = 'greedy'; mood = 'happy'; }
      else { line = ['Money out. Do not look.', 'Who spent all that? You. You did.'][n % 2]; ex = 'angry'; mood = 'angry'; }
    } else if (sp.kind === 'day') {
      if (gr === 'A+' || gr === 'A') { line = 'Now THAT is a day.'; ex = 'mwaha'; mood = 'happy'; }
      else if (gr === 'B') { line = 'Respectable. Barely.'; ex = 'smug'; }
      else if (gr === 'C') { line = 'Average. Like the fish.'; ex = 'tsk'; }
      else { line = 'We do not speak of this page.'; ex = 'angry'; mood = 'angry'; }
    } else { line = ['History. Mostly mine.', 'Up and to the right. Squint.'][n % 2]; ex = 'smug'; }
    this.wake(false);
    f?.setExpression(ex, { hold: 1.6 });
    this.beat('line', line, mood);
  }

  // ---------------------------------------------------------------- the lamp's pull chain
  buildChain() {
    const { v, pull, len } = A.chainModel();
    const m = new THREE.Mesh(v.build({ scale: PV / 2, pivot: [0.5, 1, 0.5] }), this.mat);
    m.castShadow = true;
    const pivot = new THREE.Group(); pivot.position.set(3 * FVo, 10 * FVo, 2.2 * FVo); pivot.rotation.y = -0.35;
    pivot.add(m);
    // [v37desk fix2] the pear hangs on its own hinge at the chain's foot and lags the swing
    this.pullG = new THREE.Group(); this.pullG.position.y = -len * PV / 2;
    this.pullM = new THREE.Mesh(pull.build({ scale: PV / 2, pivot: [0.5, 1, 0.5] }), this.mat); this.pullM.castShadow = true;
    this.pullG.add(this.pullM); m.add(this.pullG);
    this.O.lamp.add(pivot);
    this.chainG = pivot; this.chainM = m;
    this.chainS = { a: 0, w: 0, pull: 0, selfT: 4, b: 0, bw: 0 };
    this.items.push({ id: 'chain', label: this.mode === 'evening' ? 'Lights out' : 'Get up', obj: this.O.lamp, fixed: true, click: () => this.pullChain() });
  }
  chainKick(k) { if (this.chainS) this.chainS.w += k * (hsh(Math.floor(this.t * 10), 4) < 0.5 ? -1 : 1); }
  tickChain(dt) {
    const C = this.chainS;
    const acc = -38 * C.a - 3 * C.w;
    C.w += acc * dt; C.a += C.w * dt;
    C.bw += (-60 * C.b - 2.2 * C.bw - 0.9 * acc) * dt; C.b += C.bw * dt; // [v37desk fix2] the pear lags the chain
    if (this.pullG) this.pullG.rotation.z = clamp(C.b, -0.9, 0.9);
    if (this.mode === 'evening' && this.stamped && this.trayS.netShown && !this.outro) { C.selfT -= dt; if (C.selfT <= 0) { C.selfT = 4; C.w += 1.6; } }
    this.chainG.rotation.z = C.a;
    C.pull = Math.max(0, C.pull - dt * 4);
    this.chainM.scale.y = 1 + 0.12 * Math.sin(Math.min(1, C.pull) * Math.PI);
  }
  pullChain() {
    if (this.outro || this.selfStamp) return;
    this.chainS.pull = 1; this.chainS.w += 1.2;
    this.sfx('tick', 0.25, { pitch: 0.7 });
    if (this.stampSt) { this.cancelStamp(); }
    if (this.mode !== 'evening') { this.outro = { phase: 'wait' }; this.sfx('bed_click', 0.4, { pitch: 1.3 }); this.later(0.25, () => this.finish('close')); return; }
    if (this.focus) this.putBack();
    this.setLabel(null);
    this.o.onLightsOut?.();
    if (!this.stamped && this.e) {
      // he does it himself, on his own desk slam
      this.selfStamp = 'wait';
      this.wake(false);
      this.beat('line', 'Not stamping it? Fine. I will do it myself.', 'angry');
      this.angerOK = true; this.fox?.setExpression('angry', { hold: 2 }); this.angerOK = false; // [v38 v38desk] r2
      this.later(0.9, () => this.fox?.play('sit_slam', { fade: 0.1, restart: true }));
      this.later(2.6, () => { if (this.selfStamp === 'wait') this.doSelfStamp(); });
      return;
    }
    this.lightsOutGo();
  }
  doSelfStamp() {
    // [v37 desk fixer] on camera: the ledger comes up open at today, the stamp inks itself, hovers, slams the box
    this.selfStamp = 'go';
    this.startStamping(true);
    if (!this.stampSt) this.lightsOutGo();
  }
  tickHop(dt) {
    const Hh = this.hop;
    if (!Hh) return;
    const S = this.stampIt;
    Hh.t += dt;
    if (!Hh.hit) {
      const k = Math.min(1, Hh.t / 0.38);
      S.root.position.lerpVectors(Hh.from, Hh.to, k); S.root.position.y += Math.sin(k * Math.PI) * 0.14;
      if (k >= 1) {
        Hh.hit = true; Hh.t = 0;
        const t = this.pageTex(this.index * 2 + 1, 'R');
        this.wipeGradeBox(this.index * 2 + 1, t.image.getContext('2d'), GRADE_BOX.u, GRADE_BOX.v);
        A.paintGrade(t.image.getContext('2d'), GRADE_BOX.u, GRADE_BOX.v, this.e?.grade || 'C', this.e?.d || 1);
        t.needsUpdate = true;
        this.stamped = true; this.crtS.graded = true; this.crtS.gflash = 0.3; this.crtDirty = true;
        this.sfx('stamp', 0.45); this.wobble(this.ledger, 1);
      }
    } else {
      const k = Math.min(1, Hh.t / 0.32);
      S.root.position.lerpVectors(Hh.to, S.rest.p, k); S.root.position.y += Math.sin(k * Math.PI) * 0.08;
      if (k >= 1) { this.hop = null; S.manual = false; this.later(0.5, () => this.lightsOutGo()); }
    }
  }
  lightsOutGo() {
    if (this.lightsGone) return;
    this.lightsGone = true;
    this.selfStamp = null;
    this.outro = { phase: 'wait' };
    if (this.focus) this.putBack();
    const f = this.fox;
    this.sfx('bed_click', 0.5, { pitch: 1.3 });
    this.O.setDeskLamp(false);
    this.pool.visible = false; this.steamOn = false; if (this.steam) this.steam.visible = false;
    // [v38 v38desk] lights out: every outline goes (they were basic materials and got lit up pale with the rest), and the
    // painted, unlit things (wall, boards, papers, the sticky and the plate on the 386) fall to moonlight with the room
    if (this.hover) this.setHull(this.hover, false);
    this.hover = null; this.hoverPart = null; this.setLabel(null);
    for (const it of this.items) for (const h of it.hull || []) h.visible = false;
    const seen = new Set(), ink = new Set([this.inkMat, this.hullMat]), moon = T37.moon, c = { r: 0, g: 0, b: 0 };
    // (in display terms: three keeps colours linear, so 0.4 of linear white still showed as a bright 0.67 grey)
    const dim = (m) => { const M = m.material; if (!m.isMesh || !M?.isMeshBasicMaterial || m === this.pool || m === this.shaft || ink.has(M) || seen.has(M) || m.userData.hull || M.userData.d37moon) return; seen.add(M); M.color.getRGB(c, THREE.SRGBColorSpace); M.color.setRGB(c.r * moon[0], c.g * moon[1], c.b * moon[2], THREE.SRGBColorSpace); };
    this.group.traverse(dim);
    for (const m of [this.sticky, this.plate]) if (m) dim(m);
    for (const M of [this.bellMat, this.trophyMat, this.lampMat]) // [v39 desk] + the lamp brass (it stayed the warmest thing in the dark room)
      if (M) M.color.setHex(0x5e5668); // [v38 v38desk] r2: the brass falls into the plum mid-tones, never a pale ghost
    if (this.crtMat) this.crtMat.color.setHex(0x8a7c9c); // [v38 v38desk] r2: the pale 386 case falls into the room's plum, not the brightest mass
    // [v38 v38desk] r2: the painted things take the two-tone moon ramp; the room is relit from the window on the right (cool
    // highlights on that side, deep plum in the shadows, the pale 386 falls with everything else); a moon shaft crosses the desk
    MOONU.value = 1;
    if (this.shaft) this.shaft.visible = true;
    this.moonRelight();
    this.wake(false);
    this.sfx('fox_yawn', 0.45);
    f?.setExpression('sleepy', { hold: 0.7 });
    f?.play('sit_doze', { fade: 0.4 });
    this.later(0.7, () => f?.setExpression('asleep', { hold: 60 })); // [v38 v38desk] r2: eyes shut (two closed arcs), z's rise
    this.zzzT = 0.45; this.zzz = [];
    this.later(0.6, () => { this.crtS.off = 0; this.sfx('crt_off', 0.4); });
    this.later(1.3, () => this.sfx('fox_snore', 0.35));
    this.later(1.85, () => this.finish('bed'));
  }

  /** [v38 v38desk] r2: the room's lights at lights out: the moon from the window side, plum below; put back in restore */
  moonRelight() {
    const L = this.room.lights;
    if (!L || this.moonSaved) return;
    this.moonSaved = { mp: L.moon.position.clone(), mt: L.moon.target.position.clone() };
    L.moon.position.set(4.9, 2.3, 0.2); L.moon.target.position.set(2.9, OFFICE.top, -1.3); L.moon.target.updateMatrixWorld();
    L.moon.color.setHex(0xa8bcff); L.moon.intensity = 1.05;
    L.hemi.color.setHex(0x2a3270); L.hemi.groundColor.setHex(0x14081e); L.hemi.intensity = 0.42;
    L.fill.intensity = 0;
    this.O.glow.intensity = 0;
  }
  /** [v38 v38desk] r2: z's float up off his head once the lamp is out: a small z, then a big Z, stepping up a texel at a time */
  tickZzz(dt) {
    if (!this.zzz || !this.fox) return;
    const w = this.view.rw, cam = this.sys.rig.camera;
    if ((this.zzzT -= dt) <= 0 && this.zzz.length < 4) {
      this.zzzT = 0.55;
      const big = this.zzz.length % 2 === 1, c = A.paintZzz(big), t = tex(c);
      const m = new THREE.Mesh(new THREE.PlaneGeometry(c.width * w * 2, c.height * w * 2), new THREE.MeshBasicMaterial({ map: t, alphaTest: 0.5, depthTest: false })); // two texels an art pixel: they read
      m.renderOrder = 20; m.userData.noHull = true; m.userData.noPick = true;
      this.group.add(m);
      this.zzz.push({ m, t: 0, n: this.zzz.length });
    }
    this.group.updateWorldMatrix(true, false);
    const gq = this.group.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(cam.quaternion);
    const head = this.fox.headTop(new THREE.Vector3());
    const R = new THREE.Vector3(1, 0, 0).applyQuaternion(cam.quaternion), U = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
    for (const z of this.zzz) {
      z.t += dt;
      const step = Math.floor(z.t / 0.12); // a texel up every 0.12 s, a sway of one texel
      const p = this.group.worldToLocal(head.clone().addScaledVector(R, (14 + z.n * 6 + 2 * ((step >> 1) & 1)) * w).addScaledVector(U, (step * 2 - 2) * w));
      z.m.position.copy(p); z.m.quaternion.copy(gq);
      z.m.visible = z.t < 1.5;
    }
  }

  // ---------------------------------------------------------------- the mug's steam (3 frames at 5 fps, camera-facing)
  buildSteam() {
    this.steamFr = A.steamFrames().map((c) => tex(c));
    this.texs.push(...this.steamFr);
    this.steam = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: this.steamFr[0], transparent: true, alphaTest: 0.5, depthWrite: false }));
    this.steam.rotation.x = -PITCH; this.steam.userData.noHull = true;
    this.group.add(this.steam);
    this.steamOn = true; this.steamF = 0;
    this.placeSteam();
  }
  placeSteam() {
    this.steamS = 1; // [v38 v38desk] r2
    const w = this.view.rw;
    this.steam.scale.set(7 * w, 14 * w, 1);
    this.steam.position.copy(this.mugTop).add(new THREE.Vector3(0, Math.cos(PITCH), -Math.sin(PITCH)).multiplyScalar(7 * w));
  }
  tickSteam(dt) {
    if (!this.steamOn) return;
    this.steamT = (this.steamT || 0) + dt;
    const burst = (this.steamBurst || 0) > 0, s2 = burst ? 2 : 1; // [v38 v38desk] r2: a sip puffs a double plume, fast
    if (this.steamS !== s2) { this.steamS = s2; const w = this.view.rw; this.steam.scale.set(7 * w * s2, 14 * w * s2, 1); this.steam.position.copy(this.mugTop).add(new THREE.Vector3(0, Math.cos(PITCH), -Math.sin(PITCH)).multiplyScalar(7 * w * s2)); }
    if (this.steamT >= (burst ? 0.09 : 0.2)) { this.steamT = 0; this.steamF = (this.steamF + 1) % 3; this.steam.material.map = this.steamFr[this.steamF]; }
  }

  // ---------------------------------------------------------------- camera + Reynard
  deskView() {
    const r = this.g.renderer, lw = Math.max(1, r.lowW), lh = Math.max(1, r.lowH);
    // [v38 v38desk] one composition at every window size: the frame is always FRAME_W metres wide (1280 x 720 and
    // 1920 x 1080 land on exactly 3 low px a prop voxel; 960 x 540 on 4.5, so it frames exactly like 1280 instead of
    // a tighter 5 or a looser 4). Painted things keep 2 screen px a texel (rw) at every size.
    const w = T37.ppv ? PV / T37.ppv : FRAME_W / lw, halfW = (lw * w) / 2, halfU = (lh * w) / 2;
    const ppv = PV / w;
    const x = T37.cx || 3.9 - halfW;
    const tz = -1.2, y = OFFICE.top - (-0.95 - tz) + (halfU - T37.edge * w) / 0.7071;
    const dens = Math.max(1, Math.round(2 / Math.max(1, r.pixelScale || 2))); // low px per rest texel: 2 screen px everywhere
    const foxX = Math.max(T37.foxX, x - halfW + T37.foxMargin); // [v38 v38desk] his whole silhouette inside the left quarter
    return { target: new THREE.Vector3(x, y, tz), wupp: w, pitch: PITCH, yaw: 0, ppv, dens, rw: w * dens, foxX };
  }
  enter() {
    const f = this.fox, O = this.O, R = this.R, U = R.postMat?.uniforms;
    this.savedLook = { bloomOn: R.bloomOn, haze: U?.haze?.value, mood: this.room.mood, lampDist: O.lampLight.distance, chairYaw: O.chair.rotation.y, foxYaw: f ? f.root.rotation.y : Math.PI };
    if (this.mode === 'evening') this.room.setMood('desk');
    O.lampLight.position.set(3.42, OFFICE.top + 0.16, -1.08); O.lampLight.distance = 0.55; // [v37 desk fixer] the pool on the desk, not the wall chart
    LIGHT_STEP.value = 4; // [v37 desk fixer] light in four hard bands, dithered only at the seams (no smooth falloff anywhere)
    // [v37 desk fixer] the hidden HUD (the pocket watch over the lamp chain, the toolbar along the bottom) ate clicks: let the pointer through while the desk is up
    if (!document.getElementById('desk37-css')) { const st = document.createElement('style'); st.id = 'desk37-css'; st.textContent = ['.hud', '.toolbar', '.eggtray', '.campad', '.cp-zoom', '.cp-rot'].map((k) => `html.desk37-on ${k},html.desk37-on ${k} *`).join(',') + '{pointer-events:none!important}'; document.head.appendChild(st); }
    document.documentElement.classList.add('desk37-on');
    // [v38 v38desk] r3: the ease starts from a slightly tighter framing of the desk itself (it used to fly in from the room
    // view and showed the bare room's striped slabs at the left while it settled): never anything outside the frame
    // [v39 desk] a hard cut straight to the rest framing: any zoom ease (and the old roll-in from room size) put him in the
    // frame's corner as a giant cropped block for the first frames. He is already at his seat at desk size; the arrival is
    // the chair's gas lift rising a few voxels and a swivel round to you, all inside the left quarter.
    this.sys.setView(this.view, 0);
    this.chairTo = new THREE.Vector3(this.view.foxX, T37.lift, T37.foxZ); // [v37desk fix2] the desk's left end, the chair pumped up
    this.chairFrom = this.chairTo.clone(); this.chairFrom.y -= 0.06; // [v39 desk]
    this.yawFrom = T37.foxYaw + 0.55; // [v39 desk] swivels the last bit round to face you
    this.deskYaw = T37.foxYaw; // three-quarters to you, still turned toward his desk
    this.roll = { k: 0, dur: 0.85 }; this.tickRoll(0); // [v39 desk] placed before the first desk frame
    this.sfx('bed_creak', 0.3, { pitch: 1.5 });
    this.later(0.45, () => this.sfx('mist_hiss', 0.14, { pitch: 1.6 })); // [v37desk fix2] the gas lift
    f?.play('sit', { fade: 0.2 });
    this.g.state.paused = true;
    this.camLook = new THREE.Vector3();
    f?.lookAt(this.camLook); // [v37desk fix2] camLook = the camera: he looks at you
    // [v37desk fix2] after the rig poses him, tip his head back so the face meets the 45-degree camera
    this.headUp = 0;
    if (f && !f._d37) {
      const own = Object.prototype.hasOwnProperty.call(f, 'update'), orig = f.update, self = this;
      f._d37 = { own, orig };
      f.update = function (dt) { orig.call(this, dt); self.foxPost(dt); };
    }
    // [v37desk fix2] the lamp's warm spill on his fur and face (an emissive lift, eased off when the lamp goes out); restored after
    this.furMats = [];
    if (f) { const seen = new Set(); f.root.traverse((o) => { const m = o.material; if (!m || seen.has(m) || !m.emissive) return; seen.add(m); if (m.emissiveMap || m.vertexColors) this.furMats.push({ m, e: m.emissive.getHex(), i: m.emissiveIntensity, face: !!m.emissiveMap }); }); }
    this.furK = 0;
    if (f && this.mode === 'evening') this.toonOn(); // [v38 v38desk] r2
    if (f && !f._d37set) { // [v38 v38desk] r2: the gritted teeth and veins only for a bill, a big bill or a bad grade, 1.5 s at most
      const self = this, own = Object.prototype.hasOwnProperty.call(f, 'setExpression'), orig = f.setExpression;
      f._d37set = { own, orig };
      f.setExpression = function (name, o = {}) {
        self.idleFace = false;
        if (name === 'angry') {
          if (!self.angerOK) name = 'determined';
          else { o = { ...o, hold: Math.min(o.hold || 1.5, 1.5) }; self.angerUntil = self.t + 1.5; }
        }
        return orig.call(this, name, o);
      };
      // [v38 v38desk] r2: at the desk his startled hat only hops (it flew 400 px off the top of the frame)
      const ownH = Object.prototype.hasOwnProperty.call(f, 'popHat'), origH = f.popHat;
      f._d37set.hat = { own: ownH, orig: origH };
      f.popHat = function (h = 1.35, sp = 2) { return origH.call(this, Math.min(h, 0.32), Math.min(sp, 1)); };
    }
    this.angerUntil = 0;
    try { window.__desk37T = T37; } catch { /* no window */ }
    this.clockT = 0; this.loonT = 12 + Math.random() * 10; this.frogT = 9 + Math.random() * 12; this.typeT = 0;
  }
  tickRoll(dt) {
    const Rl = this.roll, f = this.fox, O = this.O;
    if (!Rl) return;
    Rl.k = Math.min(1, Rl.k + dt / Rl.dur);
    const e = easeIO(Rl.k);
    // [v38 v38desk] round the desk's corner, not through it: sideways first, then back to his spot at the left end
    const ex = easeIO(clamp(Rl.k / 0.65, 0, 1)), ez = easeIO(clamp((Rl.k - 0.4) / 0.6, 0, 1));
    const p = O.chair.position.set(this.chairFrom.x + (this.chairTo.x - this.chairFrom.x) * ex, this.chairFrom.y + (this.chairTo.y - this.chairFrom.y) * e, this.chairFrom.z + (this.chairTo.z - this.chairFrom.z) * ez);
    let d = this.deskYaw - this.yawFrom; d = Math.atan2(Math.sin(d), Math.cos(d));
    const yaw = this.yawFrom + d * e;
    O.chair.rotation.y = yaw;
    const sc = T37.foxS; // [v39 desk] desk size from the first frame (it eased down from room size: a giant cropped block)
    O.chair.scale.setScalar(sc);
    if (f) { f.root.position.copy(p); f.root.rotation.y = yaw; f.root.scale.setScalar(sc); } // [v37desk fix2] y too: the pumped chair
    O.seat.position.copy(p);
    if (Rl.k >= 1) { this.roll = null; f?.play(this.mode === 'evening' ? 'sit_steeple' : 'sit_type', { fade: 0.3 }); }
  }
  /** [v37desk fix2] runs right after the rig's own update: the head tips back toward the camera (not while dozing) */
  foxPost(dt) {
    const f = this.fox;
    if (!f || this.restored) return;
    const down = this.lightsGone || this.dozing || this.roll || f.current === 'sit_doze' || f.current === 'wake_startle';
    this.headUp += ((down ? 0 : T37.headUp) - this.headUp) * Math.min(1, dt * 7);
    // [v37desk fix2] at rest he looks at you with both eyes open (the steeple's own face is a squint); dozing gets his own face back
    // [v38 v38desk] r2: the same for every pose whose own face is a scowl or a squint (fume, rant, slam, scheme), once the
    // 1.5 s of a real grievance are up: his face at the desk is a pleased little smirk, eyes open
    { const dx = f._cur?.def?.expr, sour = dx === 'angry' || dx === 'evil_grin' || f.current === 'sit_steeple' || f.current === 'sit';
      const want = !down && sour && (dx !== 'angry' || this.t >= (this.angerUntil || 0)) ? 'neutral' : null;
      if (want && (!f._userExpr || (this.idleFace && f._userExpr === want))) { if (f._userExpr !== want) f._userExpr = want; f._userHold = 0; this.idleFace = true; }
      else if (!want && this.idleFace && f._userExpr === 'neutral' && f._userHold === 0) { f._userExpr = null; this.idleFace = false; } }
    if (this.toon) this.tickToon(dt); // [v38 v38desk] r2
    // the warm spill
    this.furK += ((this.lightsGone ? 0 : 1) - this.furK) * Math.min(1, dt * 4);
    if (!this.toon) for (const F of this.furMats || []) { // [v38 v38desk] r2: the cel light replaces the spill at night
      // [v38 v38desk] lights out leaves him a cool moonlit shape (face still there), not a black blob
      const i0 = this.lightsGone ? Math.max(F.i, T37.moonFace) : F.i;
      if (F.face) F.m.emissiveIntensity = i0 + (T37.face - i0) * this.furK;
      else { (this._fc ||= new THREE.Color()).setHex(this.lightsGone ? T37.moonFur : F.e).lerp((this._fc2 ||= new THREE.Color()).setHex(T37.fur), this.furK); F.m.emissive.copy(this._fc); }
    }
    // [v38 v38desk] a hard clamp on where the face points, whatever the animation does to the neck: the face looks up
    // at least eMin (the 45-degree camera always sees eyes and muzzle, never the hat's crown) and stays three-quarters
    // to you (its yaw inside [yMin, yMax], turned a little toward the desk). Dozing lets the head droop to level, no lower.
    const hd = f.head, pq = (this._pq ||= new THREE.Quaternion()), wq = (this._wq ||= new THREE.Quaternion());
    hd.parent.updateWorldMatrix(true, false);
    hd.parent.getWorldQuaternion(pq);
    wq.copy(pq).multiply(hd.quaternion);
    const fw = (this._fw ||= new THREE.Vector3()).set(0, 0, 1).applyQuaternion(wq);
    const k = clamp(this.headUp / Math.max(1e-3, T37.headUp), 0, 1);
    const el = Math.asin(clamp(fw.y, -1, 1)), yw = Math.atan2(fw.x, fw.z);
    const eMin = down ? T37.eDown : T37.eMin * k, eMax = T37.eMax; // [v38 v38desk] dozing: chin down, face still shown [v38 v38desk] r3: eDown 0.42, the hat crown never faces you asleep
    const wantY = down ? yw : clamp(yw, T37.yMin, T37.yMax);
    const wantE = clamp(el, eMin, eMax);
    if (Math.abs(wantE - el) < 1e-4 && Math.abs(wantY - yw) < 1e-4) return;
    const dq = (this._dq ||= new THREE.Quaternion()), dq2 = (this._dq2 ||= new THREE.Quaternion());
    const ax = (this._ax ||= new THREE.Vector3()).set(fw.z, 0, -fw.x);
    if (ax.lengthSq() < 1e-6) ax.set(1, 0, 0); else ax.normalize();
    dq.setFromAxisAngle(ax.negate(), wantE - el); // about cross(fw, up): a positive turn lifts the face
    dq2.setFromAxisAngle((this._up ||= new THREE.Vector3(0, 1, 0)), wantY - yw);
    dq.premultiply(dq2);
    // local' = parent^-1 * dq * parent * local
    hd.quaternion.premultiply((this._pq2 ||= new THREE.Quaternion()).copy(pq).invert().multiply(dq).multiply(pq));
  }
  /** [v38 v38desk] r2: swap his materials for the cel-lit ones (restored in toonOff) */
  toonOn() {
    const f = this.fox, cache = new Map();
    this.toon = { k: 1, swapped: [] };
    for (const [k, v] of Object.entries(TOON_LAMP)) TOON[k].value.setRGB(...v);
    f.root.traverse((o) => {
      if (!o.isMesh || !o.material || o.material.isMeshBasicMaterial || o.material.isSpriteMaterial) return;
      const m0 = o.material;
      let t = cache.get(m0);
      if (!t) { t = toonMaterial(m0); cache.set(m0, t); }
      this.toon.swapped.push([o, m0]); o.material = t;
    });
    this.toon.mats = [...cache.values()];
  }
  tickToon(dt) {
    const T = this.toon, cam = this.sys.rig.camera;
    T.k = this.lightsGone ? 0 : T.k + (1 - T.k) * Math.min(1, dt * 4.5); // [v38 v38desk] r3: the lamp goes out at once, so does his warm light
    const k = T.k;
    TOON.sat.value = 0.4 + 0.6 * k; // [v38 v38desk] r3
    for (const key of ['key', 'mid', 'shade', 'face']) { const a = TOON_MOON[key], b = TOON_LAMP[key]; TOON[key].value.setRGB(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k); }
    // the key: the lamp (right, above, toward you); after lights out the moon through the window on the right
    const kw = (this._kw ||= new THREE.Vector3()).copy(TOON_KEY_W);
    if (k < 1) kw.lerp((this._mw ||= new THREE.Vector3(0.75, 0.5, -0.2).normalize()), 1 - k).normalize();
    cam.updateMatrixWorld();
    TOON.keyDir.value.copy(kw).transformDirection(cam.matrixWorldInverse);
  }
  toonOff() {
    const T = this.toon;
    if (!T) return;
    for (const [o, m0] of T.swapped) o.material = m0;
    for (const m of T.mats) m.dispose();
    this.toon = null;
  }
  /** [v37 desk fixer] his lines float from the top of his hat (the bubble's tail points at his head) */
  speakAt(v) {
    const f = this.fox;
    if (!f) return v.set(2.3, OFFICE.top + 0.6, -1.1);
    f.headTop(v); v.y -= 0.02;
    v.x += 0.15; // [v37desk fix2] he sits at the frame's left edge: his bubbles float up and to his right, over the CRT's shoulder, never off-screen
    return v;
  }
  freeRect() { return { x: 0, y: 0, w: innerWidth, h: innerHeight }; }
  bumpCam() { this.bump = { t: 0, off: 0 }; }
  tickBump(dt) {
    const B = this.bump;
    if (!B) return;
    B.t += dt;
    const rig = this.sys.rig, want = B.t < 0.075 ? 2 : B.t < 0.15 ? 1 : 0;
    if (want !== B.off) {
      const U = new THREE.Vector3(0, Math.cos(rig.pitch), -Math.sin(rig.pitch)), d = (want - B.off) * rig.wupp;
      rig.target.addScaledVector(U, d); rig.goal.addScaledVector(U, d);
      B.off = want;
    }
    if (B.t >= 0.15 && !B.off) this.bump = null;
  }
  /** homePC.onFoxEvent asks first: true = handled here */
  onFoxEvent(name) {
    if (this.closed) return false;
    if (name === 'slam') {
      this.O.joltDesk(1); this.sfx('ev_slam', 0.5); this.bumpCam(); this.wobbleAll(0.6); this.jarHop(); this.chainKick(1.5);
      this.crtS.tear = Math.max(this.crtS.tear, 0.5);
      if (this.selfStamp === 'wait') this.doSelfStamp();
      return true;
    }
    if (name === 'snore') { if (this.dozing) this.sfx('fox_snore', 0.25); return true; }
    return false;
  }
  hopAll(n = 2) { for (const it of this.items) if (!it.fixed && !it.manual) { it.hopT = 0.24; it.hopN = n; } } // [v37desk fix2]
  wobbleAll(k) { for (const it of this.items) if (!it.fixed && it !== this.focus && !it.manual) this.wobble(it, k); }
  beat(key, text, mood, ctx) { try { this.o.onBeat?.(key, text, mood, ctx); } catch (err) { console.warn('[desk37] beat', err); } } // [v38 v38desk] ctx: { row, big }
  /** [v38 v38desk] his instant reaction to a touch: the face changes and he grunts on the very frame you click */
  grunt(expr, anim = null, pitch = 0.9) {
    const f = this.fox;
    if (!f || this.lightsGone) return;
    this.wake(false);
    f.setExpression(expr, { hold: 1.4 });
    if (anim) f.play(anim, { fade: 0.12 });
    if (this.t - (this.gruntT ?? -9) < 0.5) return; // one grunt per touch
    this.gruntT = this.t;
    this.sfx('fox_talk', 0.5, { pitch });
    this.later(0.1, () => this.sfx('fox_talk', 0.38, { pitch: pitch * 0.82 }));
  }
  beatOnce(key) { if (this.beats[key] || this.mode !== 'evening') return; this.beats[key] = true; this.beat(key); }

  // the sound of the room at midnight
  tickBed(dt) {
    if (this.lightsGone) return;
    this.clockT += dt;
    if (this.clockT >= 1) { this.clockT -= 1; this.tockOn = !this.tockOn; this.sfx(this.tockOn ? 'tock' : 'tick', 0.04); }
    if ((this.loonT -= dt) <= 0) { this.loonT = 25 + Math.random() * 15; this.sfx('loon', 0.07); }
    if ((this.frogT -= dt) <= 0) { this.frogT = 14 + Math.random() * 18; if (Math.random() < 0.6) this.sfx('frog_croak', 0.05); }
    if (this.fox?.current === 'sit_type') { if ((this.typeT -= dt) <= 0) { this.typeT = 2.2; this.sfx('typing', 0.15); } } else this.typeT = 0;
  }
  // idle: he nudges you to the next chore, then nods off
  nextChore() {
    const S = this.trayS;
    if (S.poured < S.rows.length) return 'sack';
    if (this.billsLeft()) return 'spike';
    if (!this.stamped) return 'stamp';
    return 'chain';
  }
  doChore() {
    const c = this.nextChore();
    if (c === 'sack' || c === 'spike') {
      const go = () => (c === 'sack' ? this.pourNext() : this.ripNext());
      if (this.focus !== this.tray) { if (this.focus) this.putBack(); this.lift(this.tray); this.later(0.5, go); } else go();
    } else if (c === 'stamp') this.startStamping();
    else this.pullChain();
  }
  poke() { this.idleT = 0; if (this.dozing) this.wake(false); }
  tickIdle(dt) {
    if (this.busy() || this.stampSt || this.focus || this.trayBusy() || this.reveal || this.hop) { this.idleT = 0; return; }
    this.idleT += dt;
    if (this.mode === 'evening' && this.idleT > 8) { const c = this.nextChore(); if (!this.nudged[c]) { this.nudged[c] = true; this.beat(`nudge:${c}`); } }
    if (this.idleT > 14 && !this.dozing) {
      this.dozing = true; this.snoreT = 1.2;
      this.fox?.play('sit_doze', { fade: 0.4 }); this.fox?.setExpression('asleep', { hold: 60 });
      this.beat('line', 'Zzz...', 'whisper');
    }
    if (this.dozing && (this.snoreT -= dt) <= 0) { this.snoreT = 2.5; this.sfx('fox_snore', 0.22); }
  }
  wake(startle) {
    if (!this.dozing) return;
    this.dozing = false; this.idleT = 0;
    const f = this.fox;
    f?.setExpression(null);
    if (startle) {
      f?.play('wake_startle', { fade: 0.05, restart: true }); this.sfx('fox_startle', 0.45);
      this.beat('line', 'I was NOT asleep. I was auditing. With my eyes closed.', 'shout');
      this.later(1.3, () => f?.play('sit_steeple', { fade: 0.3 }));
    } else f?.play('sit', { fade: 0.3 });
  }
  foxHit(q) {
    const f = this.fox;
    if (!f) return false;
    const b = new THREE.Box3().setFromObject(f.root);
    return this.ray(q).intersectsBox(b);
  }

  // ---------------------------------------------------------------- the money spread writes itself in, the tally draws itself
  startReveal(i) {
    const sp = this.spreads[i];
    if (!sp || this.reveal) return;
    const parts = [];
    for (const side of ['L', 'R']) {
      const t = this.pageTex(i, side), disp = t.image, g = disp.getContext('2d');
      const [full, fg] = cv(PW, PH); fg.drawImage(disp, 0, 0);
      const paper = paintLedgerPage(sp, side, this.H, { paperOnly: true });
      g.drawImage(paper, 0, 0); t.needsUpdate = true;
      const fd = fg.getImageData(0, 0, PW, PH).data, pd = paper.getContext('2d').getImageData(0, 0, PW, PH).data;
      const bands = [];
      const edges = [4, 23]; for (let k = 0; 23 + 14 * (k + 1) <= PH; k++) edges.push(23 + 14 * (k + 1));
      for (let b = 0; b + 1 < edges.length; b++) {
        let x0 = PW, x1 = -1;
        for (let y = edges[b]; y < edges[b + 1]; y++) for (let x = 0; x < PW; x++) { const o = (y * PW + x) * 4; if (fd[o] !== pd[o] || fd[o + 1] !== pd[o + 1] || fd[o + 2] !== pd[o + 2]) { if (x < x0) x0 = x; if (x > x1) x1 = x; } }
        if (x1 >= x0) bands.push({ y0: edges[b], y1: edges[b + 1], x0, x1 });
      }
      parts.push({ t, g, full, bands });
    }
    const total = parts.reduce((s, p) => s + p.bands.reduce((a, b) => a + b.x1 - b.x0 + 1, 0), 0);
    this.reveal = { parts, pi: 0, bi: 0, x: null, acc: 0, speed: Math.max(220, total / 2.2), penT: 0 };
  }
  tickReveal(dt) {
    const Rv = this.reveal;
    if (!Rv) return;
    Rv.acc += Rv.speed * dt;
    Rv.penT -= dt;
    if (Rv.penT <= 0) { Rv.penT = 0.13; this.sfx('pen', 0.12, { pitch: 0.9 + Math.random() * 0.4 }); }
    while (Rv.acc >= 2) {
      Rv.acc -= 2;
      const P = Rv.parts[Rv.pi];
      if (!P) { this.reveal = null; return; }
      const B = P.bands[Rv.bi];
      if (!B) { Rv.pi++; Rv.bi = 0; Rv.x = null; continue; }
      if (Rv.x == null) Rv.x = B.x0;
      P.g.drawImage(P.full, Rv.x, B.y0, 2, B.y1 - B.y0, Rv.x, B.y0, 2, B.y1 - B.y0);
      P.t.needsUpdate = true;
      Rv.x += 2;
      if (Rv.x > B.x1) { Rv.bi++; Rv.x = null; }
    }
  }
  finishReveal() {
    const Rv = this.reveal;
    if (!Rv) return;
    for (const P of Rv.parts) { P.g.drawImage(P.full, 0, 0); P.t.needsUpdate = true; }
    this.reveal = null;
  }
  tickTally(dt) {
    const T = this.tally;
    if (!T) return;
    T.acc += dt;
    while (T.acc >= 0.08) {
      T.acc -= 0.08; T.n++;
      this.noteTex.image.getContext('2d').drawImage(paintNotepad(this.e, T.n, T.n < T.total), 0, 0); this.noteTex.needsUpdate = true; // [v37 desk fixer] the pencil rides the tally
      this.sfx('pen', 0.12, { pitch: 1 + Math.random() * 0.4 });
      if (T.n >= T.total) { this.tally = null; return; }
    }
  }

  // ---------------------------------------------------------------- picking, hover, labels
  makeHull(root, sc = REST_S) {
    const hulls = [];
    const hm = (this.hullMat ||= hullMaterial(0xfff2c8));
    const pad0 = (this.view?.rw || 0.004) / sc; // exactly one rest texel (one low pixel; two at 960) [v37desk fix2]
    root.updateWorldMatrix(true, true);
    const rs = root.getWorldScale(new THREE.Vector3()).x || 1, ws = new THREE.Vector3();
    root.traverse((m) => {
      if (!m.isMesh || m.isInstancedMesh || m.userData.noHull || m.userData.hull || m.geometry?.type === 'PlaneGeometry' || !m.geometry) return;
      const geo = m.geometry.clone();
      // [v38 v38desk] r2: one clean hull, one texel out everywhere. Every vertex moves out along the distinct face normals
      // that meet at its position (a corner moves out on all three axes), so stacked boxes (the 386's stepped hood) share
      // one outline instead of each box being scaled about its own centre (the stair-stepped ghost lines).
      const pad = pad0 / Math.max(1e-6, m.getWorldScale(ws).x / rs);
      const P = geo.attributes.position, N = geo.attributes.normal;
      if (P && N) {
        const acc = new Map(), key = (i) => `${Math.round(P.getX(i) * 2e4)},${Math.round(P.getY(i) * 2e4)},${Math.round(P.getZ(i) * 2e4)}`;
        for (let i = 0; i < P.count; i++) {
          const k = key(i), nk = `${Math.round(N.getX(i) * 9)},${Math.round(N.getY(i) * 9)},${Math.round(N.getZ(i) * 9)}`;
          let a = acc.get(k); if (!a) acc.set(k, (a = { x: 0, y: 0, z: 0, s: new Set() }));
          if (!a.s.has(nk)) { a.s.add(nk); a.x += N.getX(i); a.y += N.getY(i); a.z += N.getZ(i); }
        }
        const cl = (v) => (v > 1 ? 1 : v < -1 ? -1 : v);
        const keys = []; for (let i = 0; i < P.count; i++) keys.push(key(i));
        for (let i = 0; i < P.count; i++) { const a = acc.get(keys[i]); P.setXYZ(i, P.getX(i) + pad * cl(a.x), P.getY(i) + pad * cl(a.y), P.getZ(i) + pad * cl(a.z)); }
        P.needsUpdate = true; geo.computeBoundingSphere();
      } else {
        geo.computeBoundingBox();
        const b = geo.boundingBox, c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3());
        geo.translate(-c.x, -c.y, -c.z);
        geo.scale((s.x + pad * 2) / Math.max(1e-4, s.x), (s.y + pad * 2) / Math.max(1e-4, s.y), (s.z + pad * 2) / Math.max(1e-4, s.z));
        geo.translate(c.x, c.y, c.z);
      }
      const h = new THREE.Mesh(geo, hm);
      h.visible = false; h.userData.noHull = true; h.userData.hull = true; h.userData.noInk = !!m.userData.noInk; // [v37desk fix2]
      m.add(h);
      hulls.push(h);
    });
    return hulls;
  }
  setHull(it, on, part = null) {
    if (it.fixed) it.hull ||= this.makeHull(it.obj, it.obj.getWorldScale(new THREE.Vector3()).x); // [v38 v38desk] r2: its own scale
    // [v37 desk fixer] the tray outlines only the part under the pointer: the sack, the spike or the jar
    // [v37desk fix2] every movable prop wears a one-texel ink outline at rest; the hovered one (or part) turns it cream
    const ink = (this.inkMat ||= hullMaterial(0x160e1c));
    for (const h of it.hull || []) {
      const hot = on && (!part || it !== this.tray || this.hullPart(h) === part);
      h.userData.hot = hot;
      if (h.userData.ring) { h.visible = hot && !this.lightsGone; continue; } // [v38 v38desk] r2: a flat prop's outline ring
      h.material = hot ? this.hullMat : ink;
      h.visible = hot || (!it.fixed && !h.userData.noInk && (it.k || 0) <= 0.02 && !this.lightsGone); // [v38 v38desk] none in the dark
    }
  }
  hullPart(h) {
    if (h.userData.part !== undefined) return h.userData.part;
    let o = h, p = null;
    while (o && o !== this.tray?.root) { if (o === this.jarG) p = 'jar'; else if (o === this.sackPivot) p = 'sack'; else if (o === this.spikeG) p = 'spike'; o = o.parent; }
    if (o === this.sackPivot || h.parent === this.sackMesh) p = 'sack';
    if (p !== 'sack') h.userData.part = p; // the sack's hulls are rebuilt as it empties
    return p;
  }
  partObj(part) { return part === 'jar' ? this.jarG : part === 'sack' ? this.sackPivot : part === 'spike' ? this.spikeG : null; }
  /** [v38 v38desk] the thing under the pointer: the nearest hit on any item's own meshes (not their boxes: the tray's box
   *  swallowed the stamp, the bills' box the jar); only the chain, a few voxels thin, keeps a padded box as well */
  pick(q) {
    const rc = (this.rc ||= new THREE.Raycaster()), ray = this.ray(q);
    rc.ray.copy(ray); rc.camera = this.sys.rig.camera;
    let best = null, bd = Infinity;
    const shown = (m, root) => { for (let o = m; o; o = o.parent) { if (!o.visible) return false; if (o === root) return true; } return true; };
    for (const it of this.items) {
      if (it.manual) continue;
      if (this.focus && it !== this.focus && it.id !== 'chain') continue;
      const root = it.obj || it.root, ms = [];
      root.updateWorldMatrix(true, true);
      root.traverse((m) => { if (m.isMesh && !m.userData.hull && !m.userData.noPick && m.geometry && shown(m, root)) ms.push(m); });
      const h = rc.intersectObjects(ms, false)[0];
      if (h && h.distance < bd) { bd = h.distance; best = it; }
      if (it.id === 'chain' && this.chainG) {
        const b = new THREE.Box3().setFromObject(this.chainG).expandByScalar(0.012), p = new THREE.Vector3();
        if (ray.intersectBox(b, p)) { const d = p.distanceTo(ray.origin) - 0.02; if (d < bd) { bd = d; best = it; } }
      }
    }
    return best;
  }
  /** [v38 v38desk] an object's rectangle on screen (CSS px) from its box's eight corners */
  screenRect(obj) {
    const b = obj.isBox3 ? obj : this.visBox(obj), rig = this.sys.rig, v = new THREE.Vector3();
    if (b.isEmpty()) return null;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
      const p = rig.worldToScreen(v.set(x, y, z), this.R);
      x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y);
    }
    return { x0, y0, x1, y1 };
  }
  /** [v38 v38desk] r2: the box of what is really drawn under obj (hidden parents hide their children; hulls, glows and
   *  helper planes left out), so a label sits on the thing you see */
  visBox(obj) {
    const b = new THREE.Box3(), bb = new THREE.Box3();
    obj.updateWorldMatrix(true, true);
    const walk = (o) => {
      if (!o.visible || o.userData.hull || o.userData.noBox) return;
      if (o.isMesh && o.geometry && !o.isInstancedMesh) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); b.union(bb.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld)); }
      for (const ch of o.children) walk(ch);
    };
    walk(obj);
    return b;
  }
  busy() { return super.busy() || !!this.selfStamp || !!this.hop; }
  setDog(s) {
    const L = this.ledger;
    if (s && (L.flipping || this.reveal || this.stampSt || (s > 0 ? this.spread >= this.spreads.length - 1 : this.spread <= 0))) s = 0;
    if (s === L.dogSide) return;
    L.dogSide = s;
    L.dog.visible = !!s;
    if (!s) return;
    const pw = PW * TX, ph = PH * TX;
    L.dog.position.set(s * (pw - 10 * TX), 3 * VS + 0.0008 + 2 * TX, -0.006 + ph / 2 - 10 * TX);
    this.setMap(L.dog, this.dogTex[s > 0 ? 0 : 1]);
    this.sfx('book_tab', 0.15);
  }
  onMove(e) {
    if (this.closed || e.pointerType === 'touch') return;
    const q = this.local(e);
    this.lastQ = q;
    if (Math.hypot(q.x - (this._mx ?? q.x), q.y - (this._my ?? q.y)) > 6) this.poke();
    this._mx = q.x; this._my = q.y;
    if (this.stampSt) { this.canvas.style.cursor = 'pointer'; return; }
    let it = this.busy() ? null : this.pick(q), label = null;
    const part = it === this.tray && !this.focus ? this.trayPart(q) : null; // [v37 desk fixer]
    if (it && !this.focus) label = it === this.tray ? this.trayLabel(q) : it.label;
    if (it && this.focus === it) {
      if (it === this.ledger && it.open > 0.95) { const s = this.pageSide(q); this.setDog(s); if (!s) it = null; }
      else this.setDog(0);
      if (it === this.clip) this.setMailHover(this.mailHit(q)?.rect.idx ?? -1); // [v37 desk fixer]
      label = null;
    } else if (this.ledger) this.setDog(0);
    if (this.mail && !(it === this.clip && this.focus === it)) this.setMailHover(-1); // [v37 desk fixer]
    if (it?.id === 'chain' && this.focus) label = null;
    if (it !== this.hover || part !== this.hoverPart) {
      const fresh = it !== this.hover;
      if (this.hover) this.setHull(this.hover, false);
      this.hover = it; this.hoverPart = part; this.clicked = null;
      if (it) {
        this.setHull(it, !this.focus, part);
        if (!this.focus && (fresh || part)) { it.wob = Math.max(it.wob || 0, 0.4); this.sfx('tick', it.id === 'chain' ? 0.08 : 0.12, { pitch: 1.3 }); }
        if (it.id === 'chain' && fresh) this.chainKick(1.4);
      }
    }
    if (this.clicked && this.clicked === it) label = null; // [v37 desk fixer] a click clears the outline and the name until you move off it
    this.canvas.style.cursor = it || this.focus ? 'pointer' : '';
    this.setLabel(label, it, part);
  }
  /** the floating name, just above the thing's top edge (resting things only)
   *  [v38 v38desk] r2: a little paper tag on a string, tied to its own prop's top-centre (the chain: its pull bead). It never
   *  jumps to another object: if the spot is crowded it slides sideways along the prop's top edge only. */
  setLabel(text, it, part = null) {
    const el = this.labEl;
    if (!el) return;
    if (!text || !it || it.k > 0.01) { el.classList.add('hidden'); this.labText = null; this.labObst = null; return; }
    if (text !== this.labText) {
      this.labText = text;
      const r = this.R, k = Math.max(2, Math.round((r.pixelScale || 2) / (r.dpr || 1)));
      const c = A.paintHoverTag(text);
      c.style.width = `${c.width * k}px`; c.style.height = `${c.height * k}px`;
      el.replaceChildren(c);
      el.classList.remove('hidden');
      el.classList.remove('pop'); void el.offsetWidth; el.classList.add('pop');
    }
    const anchor = it.id === 'chain' ? this.pullM : this.partObj(part) || it.anchor || it.obj || it.root;
    const me = this.screenRect(anchor);
    if (!me) return;
    if (it.id === 'chain') { const lr = this.screenRect(this.O.lamp); if (lr) { me.y0 = Math.min(me.y0, lr.y0 - 4); } } // [v39 desk] above the whole lamp (it sat across the neck and shade)
    const cv0 = el.firstChild, lw = parseFloat(cv0?.style.width) || 60, lh = parseFloat(cv0?.style.height) || 40;
    if (this.labFor !== `${it.id}/${part}` || !this.labObst) {
      this.labFor = `${it.id}/${part}`;
      const obst = [];
      for (const o of this.items) {
        if (o === it || o.k > 0.5 || o.manual) continue;
        const r = this.screenRect(o.id === 'chain' ? this.pullM : o.anchor || o.obj || o.root); if (r) obst.push(r);
      }
      // the painted words on things: the LEDGER plate, the 386's maker's plate and sticky, the INK label
      for (const m of [this.ledger?.cover, this.plate, this.sticky, this.inkLab]) if (m && m.visible) { const r = this.screenRect(m); if (r) obst.push(r); }
      if (it === this.tray && part) for (const p2 of ['jar', 'sack', 'spike']) if (p2 !== part) { const r = this.screenRect(this.partObj(p2)); if (r) obst.push(r); }
      this.labObst = obst;
    }
    const cx = (me.x0 + me.x1) / 2, by = Math.max(lh + 4, me.y0 - 2), half = Math.max(0, (me.x1 - me.x0) / 2);
    let bx = cx, bs = Infinity;
    for (let dx = 0; dx <= half + 1; dx += 6) for (const sg of dx ? [-1, 1] : [1]) {
      const x = clamp(cx + sg * dx, lw / 2 + 4, innerWidth - lw / 2 - 4);
      const L = { x0: x - lw / 2, y0: by - lh, x1: x + lw / 2, y1: by - 4 };
      let sc = dx * 0.5;
      for (const r of this.labObst) { const ox = Math.min(L.x1, r.x1) - Math.max(L.x0, r.x0), oy = Math.min(L.y1, r.y1) - Math.max(L.y0, r.y0); if (ox > 0 && oy > 0) sc += ox * oy; }
      if (sc < bs) { bs = sc; bx = x; }
    }
    el.style.left = `${Math.round(bx)}px`; el.style.top = `${Math.round(by)}px`;
  }
  onKey(e) {
    if (this.closed) return;
    this.poke();
    if (e.key === 'Escape') {
      e.preventDefault(); e.stopPropagation();
      if (this.stampSt) this.cancelStamp();
      else if (this.focus) this.putBack();
      else if (this.mode === 'visit' && !this.outro) this.finish('close');
    } else if (this.focus === this.ledger && !this.stampSt && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { e.preventDefault(); this.flipTo(e.key === 'ArrowRight' ? 1 : -1); }
    else if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) {
      e.preventDefault();
      if (this.stampSt?.phase === 'hover') this.slam();
      else if (!this.busy() && !this.stampSt && !this.trayBusy()) this.doChore();
    }
  }
  cancelStamp() {
    const st = this.stampSt;
    if (!st || st.phase === 'slam' || st.phase === 'back') return;
    const root = this.stampIt.root;
    st.phase = 'back'; st.t = 0; st.p0 = root.position.clone(); st.q0 = root.quaternion.clone(); st.s0 = root.scale.x;
    this.ledger.shadow.visible = false;
  }
  onDown(e) {
    if (this.closed) return false;
    this.poke();
    if (this.outro || this.roll || this.sys.camK != null || this.selfStamp || this.hop) return true;
    const q = this.local(e);
    this.lastQ = q;
    if (this.stampSt) { if (this.stampSt.phase === 'hover') this.slam(); return true; }
    if (this.reveal) { this.finishReveal(); return true; }
    const it = this.pick(q);
    if (it?.id === 'chain') { this.sfx('click', 0.3); this.setHull(it, false); this.setLabel(null); this.clicked = it; it.click(); return true; } // [v37 desk fixer] no outline left on the chain
    if (this.focus) {
      if (it !== this.focus) { this.putBack(); return true; }
      if (it === this.ledger) { const s = this.pageSide(q); if (s) this.flipTo(s); else this.putBack(); return true; }
      if (it === this.tray) { const p = this.trayPart(q); if (p) this.trayAct(p); else this.putBack(); return true; }
      if (it === this.clip) { this.mailClick(q); return true; } // [v37 desk fixer] a letter: pin or bin it; the sheet: the next one
      this.putBack();
      return true;
    }
    if (!it) {
      if (this.dozing && this.foxHit(q)) { this.wake(true); return true; }
      this.g.ui?.advanceBubble?.();
      return true;
    }
    this.sfx('click', 0.3);
    this.setLabel(null);
    this.setHull(it, false); this.clicked = it; // [v37 desk fixer]
    // [v38 v38desk] the grunt and the face on the click itself; the tray comes up and the verb follows at 0.3 s
    const said0 = this.sys.desk37?.freeAt; // [v38 v38desk] r2
    if (it === this.tray) { const p = this.trayPart(q); this.lift(it); if (p) this.trayAct(p); } // [v38 v38desk] acts (and he reacts) on the click; the tray rises as it pours
    else it.click?.();
    if (this.sys.desk37?.freeAt === said0) this.touchSay(it); // [v38 v38desk] r2: nothing said yet: his line for this very thing, now
    return true;
  }

  // ---------------------------------------------------------------- lift to the camera / put back
  lift(it) {
    if (this.focus || it.manual) return;
    this.focus = it;
    this.setHull(it, false);
    it.goal = 1;
    this.setLabel(null);
    this.sfx(it === this.ledger ? 'book_drop' : it === this.tray ? 'clink' : 'paper', 0.3, { pitch: 1.2 });
    this.sfx('whoosh', 0.16, { pitch: 1.4 });
    if (it === this.ledger) {
      it.openGoal = 1;
      this.later(0.32, () => this.sfx('book_open', 0.4));
      if (!this.revealed && this.spread === this.index * 2) { this.revealed = true; this.later(0.6, () => { if (this.focus === this.ledger && !this.stampSt) this.startReveal(this.spread); }); }
    }
    if (it === this.clip) { this.setMap(it.top, this.sheetTex[it.sheet]); this.beatOnce('mail'); }
    if (it === this.note) {
      this.setMap(this.notePlane, this.noteTex);
      if (!this.tallied) { this.tallied = true; const e = this.e; const total = Math.min(25, e?.eaten || 0) + Math.min(25, e?.born || 0); if (total) this.later(0.5, () => { this.tally = { n: 0, acc: 0, total }; }); }
      this.beatOnce('fish');
    }
  }
  putBack() {
    const it = this.focus;
    if (!it) return;
    if (it === this.ledger && this.stampSt && this.stampSt.phase !== 'back') return; // the stamp is over the page
    if (this.reveal) this.finishReveal();
    if (this.tally) { const T = this.tally; this.tally = null; this.noteTex.image.getContext('2d').drawImage(paintNotepad(this.e), 0, 0); this.noteTex.needsUpdate = true; void T; }
    it.goal = 0;
    if (it === this.ledger) { it.openGoal = 0; this.sfx('book_close', 0.35); this.setDog(0); }
    else this.sfx('drop', 0.22, { pitch: 1.4 });
    this.focus = null;
    this.setLabel(null);
  }
  presentPose(it) {
    const rig = this.sys.rig, r = this.R, w = rig.wupp, yaw = rig.yaw, p = rig.pitch, pr = it.present || {};
    const q = clamp(Math.round((2 * (r.dpr || 1)) / Math.max(1, r.pixelScale)), 1, 3);
    const dir = new THREE.Vector3(Math.sin(yaw) * Math.cos(p), Math.sin(p), Math.cos(yaw) * Math.cos(p));
    const R = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    const U = new THREE.Vector3().crossVectors(dir, R).normalize();
    let s;
    if (pr.vox) { let n = pr.vox; while (n > 2 && pr.wv * n * q > r.lowW * 0.3) n--; /* [v39 desk] 0.45 -> 0.3: the same share of the frame at 1280 (4) and 960 (3), so the held jar stays clear of WANTED */ s = (n * q * w) / VS; it.presN = n; } // [v37 desk fixer] remembered for the tag
    else { let kk = pr.k || 1; const hh = pr.h || 0.45; while (kk > 1 && (hh * q * kk) / TX > r.lowH * 0.8) kk--; s = (q * w * kk) / TX; }
    const ox = ((pr.ax ?? 0.5) - 0.5) * r.lowW, oy = (0.5 - (pr.ay ?? 0.5)) * r.lowH;
    const P = rig.target.clone().addScaledVector(dir, 2.4).addScaledVector(R, ox * w).addScaledVector(U, oy * w);
    const a = P.dot(R) / w, b = P.dot(U) / w;
    P.addScaledVector(R, (Math.round(a) - a) * w).addScaledVector(U, (Math.round(b) - b) * w);
    const quat = new THREE.Quaternion().setFromEuler(pr.vox ? new THREE.Euler(pr.tilt ?? 0.3, yaw, 0, 'YXZ') : new THREE.Euler(Math.PI / 2 - p, yaw, 0, 'YXZ'));
    return { P, quat, s };
  }
  /** the material for a thing held up to you: its own colours at a steady level plus the room's light */
  heldMaterial() {
    if (this.heldMat) return this.heldMat;
    const m = new THREE.MeshLambertMaterial({ vertexColors: true, emissive: 0xa49c94 });
    m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n\ttotalEmissiveRadiance *= diffuseColor.rgb;'); };
    m.customProgramCacheKey = () => 'desk37held';
    return (this.heldMat = m);
  }
  setHeld(it, on) {
    if (!!it.held === on) return;
    it.held = on;
    const hm = this.heldMaterial();
    it.root.traverse((m) => { if (m.isMesh && !m.userData.hull && (m.material === this.mat || m.material === hm)) m.material = on ? hm : this.mat; });
  }
  tickItems(dt) {
    const T = this.t;
    for (const it of this.items) {
      if (it.fixed) {
        if (!it.obj) continue;
        it.lift = (it.lift || 0) + ((this.hover === it && !this.focus ? 1 : 0) - (it.lift || 0)) * Math.min(1, dt * 14);
        it.wob = Math.max(0, (it.wob || 0) - dt * 2.5);
        it.base ||= { y: it.obj.position.y, rz: it.obj.rotation.z };
        let hop = 0; // [v38 v38desk] r2: toys hop whole low pixels too
        if (it.hopT > 0) { it.hopT = Math.max(0, it.hopT - dt); hop = ((it.hopT > 0.16 ? it.hopN : it.hopT > 0.08 ? Math.ceil(it.hopN / 2) : 0) * this.sys.rig.wupp) / 0.7071; }
        if (!(it.id === 'crt' && this.O.pc.position.y !== it.base.y && (it.lift || 0) < 0.01)) {
          it.obj.position.y = it.base.y + Math.round(it.lift) * PV + hop;
          if (it.id === 'crt') { // [v39 desk] no tilt on the 386: a rotated plate stair-stepped into two torn halves. A whole-low-px side shake instead
            it.base.x ??= it.obj.position.x;
            it.obj.rotation.z = it.base.rz;
            it.obj.position.x = it.base.x + (it.wob > 0.12 ? Math.sign(Math.sin(T * 26)) * this.sys.rig.wupp : 0);
          } else it.obj.rotation.z = it.base.rz + Math.sin(T * 26) * 0.04 * it.wob;
        }
        continue;
      }
      this.setHeld(it, it.k > 0.02 || (it === this.stampIt && !!this.stampSt && this.stampSt.phase !== 'lift' && this.stampSt.phase !== 'dip'));
      if (it.manual) continue;
      it.goal ??= 0;
      it.k = clamp(it.k + (it.goal ? dt : -dt) * (it.goal ? 2.3 : 2.7), 0, 1);
      const k = easeIO(it.k);
      it.lift += ((this.hover === it && !this.focus ? 1 : 0) - it.lift) * Math.min(1, dt * 14);
      it.wob = Math.max(0, it.wob - dt * 2.2);
      const rest = it.rest, root = it.root;
      const rq = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, rest.yaw, 0));
      const wob = Math.sin(T * 24) * 0.05 * it.wob;
      if (it.k <= 0) {
        root.position.set(rest.p.x, rest.p.y + (it.lift > 0.5 ? PV : 0) + Math.abs(wob) * 0.1, rest.p.z);
        root.quaternion.copy(rq).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(wob * 0.5, 0, wob)));
        root.scale.setScalar(rest.s);
      } else {
        const P = this.presentPose(it);
        const pos = new THREE.Vector3().lerpVectors(rest.p, P.P, k);
        pos.y += Math.sin(k * Math.PI) * 0.16;
        root.position.copy(pos);
        root.quaternion.slerpQuaternions(rq, P.quat, k);
        if (root.quaternion.angleTo(P.quat) < 0.04) root.quaternion.copy(P.quat); // [v38 v38desk] r2: nearly square is square: no broken glyphs
        if (wob) root.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, wob * 0.4)));
        root.scale.setScalar(rest.s + (P.s - rest.s) * k);
      }
      if (it.hull) { // [v37desk fix2] the ink outline: at rest only (held props are big enough on their own)
        const inkOn = it.k <= 0.02 && !this.lightsGone; // [v38 v38desk] and never in the dark
        const ink = (this.inkMat ||= hullMaterial(0x160e1c));
        for (const h of it.hull) if (!h.userData.hot) { h.visible = inkOn && !h.userData.noInk; if (h.material !== ink) h.material = ink; }
      }
      if (it.hopT > 0) { // [v37desk fix2] a hop of whole low pixels (2, then 1) when the desk is slammed
        it.hopT = Math.max(0, it.hopT - dt);
        const n = it.hopT > 0.16 ? it.hopN : it.hopT > 0.08 ? Math.ceil(it.hopN / 2) : 0;
        root.position.y += (n * this.sys.rig.wupp) / 0.7071;
      }
      // the desk copies at rest, the readable ones in the hand
      if (it === this.clip && it.k <= 0 && !it.sheetFlip) { if (it.sheet) { it.sheet = 0; if (this.sheetTex[1]) this.setMap(it.under, this.sheetTex[1]); } this.setMap(it.top, this.sheetRest); }
      if (it === this.note && it.k <= 0) this.setMap(this.notePlane, this.noteRest);
      if (it === this.tray) {
        const up = it.k > 0.5;
        this.setMap(this.tagM, up ? this.tagFull : this.tagRest);
        // [v38 v38desk] r2: held up, the jar grows by exactly one low px a voxel (the hero, still crisp); its band is painted
        // at that density and the tag keeps one texel = one low px
        const n0 = it.presN || 4, jsT = (n0 + 1) / n0, js = 1 + (jsT - 1) * ease(clamp(it.k, 0, 1));
        { // [v37 desk fixer] one tag texel = one low px held (q at 960) and one low px at rest; it hangs right of the jar
          const [tw0, th0] = this.tagSz[up ? 'full' : 'rest'], tx = (up ? VS / (it.presN || 4) : this.view.rw / REST_S) / js;
          this.tagM.scale.set(tw0 * tx, th0 * tx, 1);
          this.tagM.position.set(8.5 * VS + (tw0 * tx) / 2, (up ? 10 : 12) * VS, 0); // [v38 v38desk] r3: held, it hangs lower, clear of the GOALS chart's 'you are here'
        }
        if (up && this.bandHeldN !== n0) { this.bandHeldN = n0; this.bandHeld?.dispose(); this.bandHeld = tex(A.paintBand(Math.round(56 * jsT), Math.round(16 * jsT))); }
        this.setMap(this.band, up ? this.bandHeld : this.bandRest);
        { // [v38 v38desk] r3: the tag draws over the lamp shade (depthTest off), so it hides while any other paper is held
          // up (it sat on the ledger, the notepad and the letters) and while its own hover label says the same thing
          const busy = !up && this.items.some((o) => o !== it && !o.fixed && o !== this.stampIt && ((o.k || 0) > 0.05 || o.goal > 0));
          this.tagM.visible = !(this.trayS.rip && this.trayS.rip.phase !== 'up') && !busy && !(this.hover && !up && !this.focus); // [v39 desk] any hover label: never two tags stacked ('Grade stamp' over 'Takings')
        }
        { // [v39 desk] while the sack pours, the bill spike sinks below the tray's rim in whole-voxel steps (its paper stack
          // cluttered the pour, over the tray's corner and the ledger); it rises back once the pour is done
          const G = this.spikeG, sk = (G.userData.sink ??= { k: 0, y: G.position.y });
          sk.k = clamp(sk.k + (this.trayS.pour ? dt : -dt) * 4, 0, 1);
          G.position.y = sk.y - Math.round(sk.k * 14) * VS;
          G.visible = sk.k < 0.999;
        }
        { // [v38 v38desk] held up, the jar tips back on its heel until it is side-on to you: the lid a band, the glass
          // upright with its glints, the coins stacked inside, the band facing you
          const a = T37.jarRest + (T37.jarTip - T37.jarRest) * ease(clamp(it.k, 0, 1)), pz = -8 * VS; // [v38 v38desk] r2: at rest it leans on the back rim
          this.jarG.rotation.x = a; this.jarG.scale.setScalar(js); // [v38 v38desk] r2
          this.jarG.position.set(0, VS + pz * js * Math.sin(a), -5 * VS + pz - pz * js * Math.cos(a));
        }
        // the tag always faces you
        this.jarG.updateWorldMatrix(true, false);
        this.tagM.quaternion.copy(this.jarG.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(this.sys.rig.camera.quaternion));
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

  // ---------------------------------------------------------------- per frame (homePC.update, after the room)
  update(dt) {
    if (this.closed) return;
    this.t += dt;
    for (let i = this.timers.length - 1; i >= 0; i--) { const tm = this.timers[i]; tm.t -= dt; if (tm.t <= 0) { this.timers.splice(i, 1); tm.fn(); } }
    // the window changed: new density, new framing
    const wh = `${this.R.lowW}x${this.R.lowH}`;
    if (wh !== this.lowWH) {
      this.lowWH = wh;
      this.view = this.deskView();
      if (!this.outro && this.sys.camK == null) this.sys.setView(this.view, 0.25);
      this.paintDensity();
      for (const it of this.items) { for (const h of it.hull || []) { h.geometry.dispose(); h.removeFromParent(); } it.hull = it.fixed ? null : this.makeHull(it.root); }
    }
    // the look: no bloom, no haze; the lamp a touch lower; the tube's light stepped
    const R = this.R, U = R.postMat?.uniforms;
    if (!this.restored) {
      R.bloomOn = false;
      if (U?.haze) U.haze.value = 0;
      this.O.lampLight.intensity *= 0.62;
      this.O.glow.intensity = this.crtS.off != null ? 0 : T37.glow * this.glowStep; // [v37desk fix2] T37.glow
      if (this.shadeMat) { // [v38 v38desk] the shade follows the lamp, then goes moonlit-dark with the room
        this.shadeK += ((this.lightsGone ? 0 : 1) - this.shadeK) * Math.min(1, dt * 2.6); // [v38 v38desk] r2: the warm lip lingers ~1 s
        this.shadeMat.color.copy(this.lampGlassMat.color).lerp((this._moonC ||= new THREE.Color().setRGB(0.3, 0.32, 0.5, THREE.SRGBColorSpace)), 1 - this.shadeK);
      }
    }
    if (this.camLook && this.fox) this.camLook.copy(this.sys.rig.camera.position); // [v37desk fix2] at you
    if (!this.roll && this.fox && !this.restored && !this.outro) { // [v37desk fix2] live tuning (window.__desk37T)
      const f = this.fox, O = this.O;
      const fx = Math.max(T37.foxX, this.view.target.x - (this.R.lowW * this.view.wupp) / 2 + T37.foxMargin); // [v38 v38desk] live
      if (f.root.scale.x !== T37.foxS || O.chair.position.x !== fx || O.chair.position.y !== T37.lift || O.chair.position.z !== T37.foxZ || this.deskYaw !== T37.foxYaw) {
        this.deskYaw = T37.foxYaw;
        O.chair.position.set(fx, T37.lift, T37.foxZ); O.seat.position.copy(O.chair.position); O.chair.scale.setScalar(T37.foxS); O.chair.rotation.y = T37.foxYaw;
        f.root.position.copy(O.chair.position); f.root.scale.setScalar(T37.foxS); f.root.rotation.y = T37.foxYaw;
      }
    }
    this.tickRoll(dt);
    this.tickItems(dt);
    this.tickPour(dt);
    this.tickRip(dt);
    this.tickCoins(dt);
    this.tickStamp(dt);
    this.tickHop(dt);
    this.tickReveal(dt);
    this.tickTally(dt);
    this.tickMail(dt); // [v37 desk fixer]
    this.tickChain(dt);
    this.tickSteam(dt);
    this.tickCRT(dt);
    this.tickBump(dt);
    this.tickBed(dt);
    this.tickIdle(dt);
    this.tickZzz(dt); // [v38 v38desk] r2
    this.tickToys(dt); // [v38 v38desk] r2
    if (this.outro) this.tickOutro(dt);
  }

  // ---------------------------------------------------------------- homePC hooks
  highlight(key, sec = 2.2) {
    const k = String(key || '');
    if (k === 'net' || k === 'money' || k.startsWith('in:') || k.startsWith('out:')) { this.crtS.flash = Math.min(sec, 1.6); this.crtDirty = true; }
    const it = k === 'coins' ? this.tray : k === 'rating' || k === 'bears' ? this.clip : k === 'fish' ? this.note : null;
    if (it && it !== this.focus && !it.manual) this.wobble(it, 0.8);
  }
  glitch(k = 1) { this.crtS.tear = Math.max(this.crtS.tear, k); this.wobbleAll(k); }
  lightsOut() { this.pullChain(); }

  // put the room back: the look, the lamp, his chair at the desk, our bits off the office's things
  restore() {
    if (this.restored) return;
    super.restore();
    document.documentElement.classList.remove('desk37-on'); // [v37 desk fixer]
    const S = this.savedLook, R = this.R, U = R.postMat?.uniforms, O = this.O, f = this.fox;
    if (S) {
      R.bloomOn = S.bloomOn;
      if (U?.haze && S.haze != null) U.haze.value = S.haze;
      O.lampLight.distance = S.lampDist;
      O.chair.rotation.y = S.chairYaw;
      O.chair.scale.setScalar(1); // [v37 desk fixer]
      if (f) { f.root.rotation.y = S.foxYaw; f.root.scale.setScalar(1); }
    }
    this.room.setMood(this.mode === 'evening' ? 'lamp' : (S?.mood || 'lamp'), true);
    LIGHT_STEP.value = 0; // [v37 desk fixer]
    f?.lookAt(null);
    f?.setExpression(null);
    if (f) f.root.position.y = 0; // [v37desk fix2] off the pumped chair
    if (f?._d37) { if (f._d37.own) f.update = f._d37.orig; else delete f.update; delete f._d37; } // [v37desk fix2] his own update again
    for (const F of this.furMats || []) { F.m.emissive.setHex(F.e); F.m.emissiveIntensity = F.i; } // [v37desk fix2]
    this.toonOff(); // [v38 v38desk] r2
    MOONU.value = 0; // [v38 v38desk] r2
    if (this.moonSaved) { const L = this.room.lights; L.moon.position.copy(this.moonSaved.mp); L.moon.target.position.copy(this.moonSaved.mt); L.moon.target.updateMatrixWorld(); this.moonSaved = null; }
    if (f?._d37set) { if (f._d37set.own) f.setExpression = f._d37set.orig; else delete f.setExpression; const hh = f._d37set.hat; if (hh) { if (hh.own) f.popHat = hh.orig; else delete f.popHat; } delete f._d37set; } // [v38 v38desk] r2
    this.zzz?.forEach((z) => { z.m.removeFromParent(); z.m.geometry.dispose(); z.m.material.map?.dispose(); z.m.material.dispose(); }); this.zzz = null; // [v38 v38desk] r2
    if (f && this.idleFace && f._userExpr === 'neutral') f._userExpr = null;
    this.chainG?.removeFromParent();
    if (this.pcBody) this.pcBody.visible = true; this.pcHi?.removeFromParent(); // [v37desk fix2]
    for (const m of this.lampOld || []) m.visible = true; this.lampHi?.removeFromParent(); // [v37desk fix2]
    this.sticky?.removeFromParent(); this.plate?.removeFromParent();
    if (this.O.wardrobe && this.wardrobeVis != null) this.O.wardrobe.visible = this.wardrobeVis; // [v38 v38desk]
    if (this.bump) { const rig = this.sys.rig, Uv = new THREE.Vector3(0, Math.cos(rig.pitch), -Math.sin(rig.pitch)); rig.target.addScaledVector(Uv, -this.bump.off * rig.wupp); this.bump = null; }
  }
  destroy() {
    if (this.closed) return;
    super.destroy();
    for (const t of this.texs) t.dispose();
    for (const g of this.sackGeo?.values() || []) g.geo.dispose();
    this.chainM?.geometry.dispose();
    for (const h of this.chainM?.children || []) h.geometry?.dispose();
    this.pullM?.geometry.dispose(); // [v37desk fix2]
    this.sticky?.geometry.dispose(); this.plate?.geometry.dispose(); this.sticky?.material.dispose(); this.plate?.material.dispose();
    this.bellMat?.dispose(); this.trophyMat?.dispose(); this.crtMat?.dispose(); this.lampMat?.dispose(); this.sackMat?.dispose(); // [v38 v38desk] r3 lampMat, sackMat // [v38 v38desk] r2
    this.tagFull?.dispose(); this.tagRest?.dispose(); this.bandRest?.dispose(); this.bandHeld?.dispose(); // [v38 v38desk] r2 bandHeld this.noteRest?.dispose(); this.sheetRest?.dispose();
    this.blotter?.material.map?.dispose(); this.pool?.material.map?.dispose();
    this.inkLab?.material.map?.dispose(); this.inkLab?.material.dispose();
    for (const m of [this.cork, this.chart, this.wallP]) { m?.material.map?.dispose(); m?.material.dispose(); m?.geometry.dispose(); } // [v37desk fix2] [v38 v38desk] wallP
    this.pcHi?.children[0]?.geometry.dispose();
    for (const m of this.lampHi?.children || []) m.geometry.dispose(); this.shadeMat?.dispose(); // [v37desk fix2] [v38 v38desk] shadeMat
    this.hullMat?.dispose(); this.heldMat?.dispose(); this.inkMat?.dispose(); // [v37desk fix2]
  }
}

export function openDesk37(sys, opts = {}) { return new DeskReport37(sys, opts); }
