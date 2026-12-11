"""Writes teahouse-assets/pillbugs/viewer/index.html: one self-contained page
that shows the six pill bug toys in 3D, on a soft light grey studio sweep
like a product photo or on the wooden tea shop counter.

three.js r160 comes from jsDelivr (an import map); the toys' .glb files are
embedded as base64. Orbit with the mouse or a finger; pick a toy; roll it up
(the model's own 'roll_up' clip, from the same simulation as the sprites:
a tuck, a fast curl and a clack of plates); walk it (the metachronal gait,
feet planted); press Battle to set it against a rival on the counter.

Everything that moves in space is simulated, at a fixed step, with the
sprites' models (pillbug_physics.py) at the toys' real size and gravity:
speeds, forces and times scale by Froude similarity. The battle: the rival
charges and rams (a momentum exchange, a hit-stop, grit); the toy curls as
it is hit and is knocked away as a ball (slides, spins up to rolling, rocks
to rest), opens out, charges back, gets its head shield under the rival's
chin and heaves it over onto its back; it hops twice (ballistic, sparkles
thrown up that fall), and the rival kicks itself back onto its feet.

    write_viewer(glb_dir, out_html)"""
import base64
import json
import math
import os
import numpy as np
import pillbug_designs as D
import pillbug_model as PM
import pillbug_anims as PA
import pillbug_physics as PH
from pillbug_mesh import UNIT

SWATCH = {                       # head colour, tail colour, accent: the picker's little toy dots
    'ashbark': ('#8c8e96', '#524e5c', '#9b6ff0'),
    'mistberry': ('#6870b6', '#7c4688', '#5c9a4a'),
    'ember': ('#c4382a', '#ee7e2e', '#ffd27a'),
    'ironclad': ('#767c8a', '#3a3a44', '#c9963c'),
    'silence_root': ('#e4dcc8', '#96a2b8', '#d6ccb8'),
    'amanita': ('#d62c26', '#eea0a0', '#e8b646'),
}


def toy_meta(name):
    d = D.get(name)
    nb = PM.body_nodes(d, PM.Pose(curl=1.0))
    ball_c = nb['t4'][:3, 3] * UNIT
    nw = PM.body_nodes(d, PM.Pose(curl=0.0))
    top = max(nw[n][1, 3] + d.body.R[j] for j, n in enumerate(d.body.names)) * UNIT
    xs = [nw[n][0, 3] for n in d.body.names] + [nw['head'][0, 3]]
    c = PA.ctx(d)
    hull, feet = c.hull()
    return dict(id=name, title=d.title, blurb=d.blurb, swatch=SWATCH.get(name), ballC=[float(x) for x in ball_c],
                ballR=float(c.r * UNIT), height=float(top), cx=float((min(xs) + max(xs)) / 2 * UNIT),
                y0=float(c.y0 * UNIT), hull=[[round(float(a) * UNIT, 5), round(float(b) * UNIT, 5)] for a, b in hull],
                feet=[[round(float(a) * UNIT, 5), round(float(b) * UNIT, 5)] for a, b in feet],
                chin=round(0.72 * UNIT, 5), walkSpeed=float(PA.WALK_STRIDE / PA.WALK_T * UNIT),
                glow=name == 'ember')


PAGE = r'''<title>Pill Bug Battle Toys</title>
<style>
:root {
  --bg: #141011; --bg2: #1d1617; --panel: #231b1a; --panel2: #2d2321; --ink: #f4e9dc; --muted: #b7a597;
  --line: #3e302b; --accent: #f0a65a; --accent-ink: #2a1608; --focus: #ffd59a;
  color-scheme: dark;
}
@media (prefers-color-scheme: light) {
  :root:not([data-theme="dark"]) {
    --bg: #f3ebe1; --bg2: #ece1d3; --panel: #fbf6ef; --panel2: #f1e7da; --ink: #2b1f1a; --muted: #6f5d52;
    --line: #dccbb8; --accent: #b4581c; --accent-ink: #fff6ec; --focus: #b4581c; color-scheme: light;
  }
}
:root[data-theme="light"] {
  --bg: #f3ebe1; --bg2: #ece1d3; --panel: #fbf6ef; --panel2: #f1e7da; --ink: #2b1f1a; --muted: #6f5d52;
  --line: #dccbb8; --accent: #b4581c; --accent-ink: #fff6ec; --focus: #b4581c; color-scheme: light;
}
:root[data-theme="dark"] { color-scheme: dark; }
* { box-sizing: border-box; }
html, body { margin: 0; }
body { background: var(--bg); color: var(--ink); font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased; }
.wrap { max-width: 1120px; margin: 0 auto;
  padding: 22px max(16px, env(safe-area-inset-right)) 32px max(16px, env(safe-area-inset-left)); }
header { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin-bottom: 14px; }
h1 { font: 650 clamp(22px, 4vw, 30px)/1.1 "Fredoka", system-ui, sans-serif; letter-spacing: .2px; margin: 0; }
.sub { color: var(--muted); margin: 4px 0 0; max-width: 60ch; }
.stage { position: relative; border-radius: 18px; overflow: hidden; background: var(--bg2);
  border: 1px solid var(--line); aspect-ratio: 16 / 10; min-height: 300px; max-height: 72vh; width: 100%; }
.stage canvas { display: block; width: 100%; height: 100%; touch-action: none; }
.hud { position: absolute; left: 14px; bottom: 12px; right: 14px; display: flex; justify-content: space-between;
  align-items: flex-end; gap: 10px; pointer-events: none; }
.tag { background: rgba(20, 14, 12, .62); color: #f6eadc; backdrop-filter: blur(6px); border-radius: 12px;
  padding: 8px 12px; max-width: min(460px, 70%); }
.tag b { font: 600 17px/1.2 "Fredoka", system-ui, sans-serif; display: block; }
.tag span { font-size: 13px; color: #d9c7b6; }
.hint { font-size: 12px; color: #e6d6c6; background: rgba(20, 14, 12, .5); border-radius: 10px; padding: 5px 9px; }
.loading { position: absolute; inset: 0; display: grid; place-items: center; color: var(--muted); font-size: 14px; }
.picker { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 8px; margin: 14px 0 10px; }
.pick { appearance: none; border: 1px solid var(--line); background: var(--panel); color: var(--ink); border-radius: 14px;
  padding: 9px 8px 8px; display: flex; flex-direction: column; align-items: center; gap: 6px; cursor: pointer;
  font: 600 13px/1.15 system-ui, sans-serif; min-height: 64px; transition: background .15s, border-color .15s, transform .15s; }
.pick:hover { background: var(--panel2); }
.pick[aria-pressed="true"] { border-color: var(--accent); background: var(--panel2); transform: translateY(-1px); }
.pick:focus-visible, .btn:focus-visible, select:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
.dot { width: 26px; height: 18px; border-radius: 13px 13px 7px 7px; box-shadow: inset 0 -3px 0 rgba(0, 0, 0, .25); }
.controls { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
.btn { appearance: none; border: 1px solid var(--line); background: var(--panel); color: var(--ink); border-radius: 12px;
  padding: 10px 16px; font: 600 14px/1 system-ui, sans-serif; cursor: pointer; min-height: 42px; }
.btn:hover { background: var(--panel2); }
.btn.primary { background: var(--accent); border-color: var(--accent); color: var(--accent-ink); }
.btn[disabled] { opacity: .55; cursor: default; }
label.vs { display: inline-flex; gap: 8px; align-items: center; color: var(--muted); font-size: 14px; }
select { background: var(--panel); color: var(--ink); border: 1px solid var(--line); border-radius: 10px; padding: 9px 10px;
  font: 500 14px system-ui, sans-serif; min-height: 42px; }
.spacer { flex: 1; }
.foot { color: var(--muted); font-size: 13px; margin-top: 14px; }
.seg { display: inline-flex; border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
.seg .btn { border: 0; border-radius: 0; min-height: 40px; }
.seg .btn[aria-pressed="true"] { background: var(--panel2); box-shadow: inset 0 -2px 0 var(--accent); }
body.still .wrap { max-width: none; padding: 0; }
body.still .wrap > :not(.stage), body.still .hud { display: none; }
body.still .stage { position: fixed; inset: 0; border: 0; border-radius: 0; aspect-ratio: auto; max-height: none; min-height: 0; }
@media (max-width: 720px) {
  .picker { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .stage { aspect-ratio: 4 / 4.2; max-height: 64vh; }
  .hint { display: none; }
  .tag { max-width: 100%; }
}
</style>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600&display=swap">
<div class="wrap">
  <header>
    <div>
      <h1>Pill Bug Battle Toys</h1>
      <p class="sub">Six collectible pill bug miniatures from the tea shop counter, each a real colour morph in painted resin or metal. Turn them in your hands, roll one into a ball, or set two of them bumping.</p>
    </div>
  </header>
  <div class="stage" id="stage">
    <canvas id="c" aria-label="3D view of the selected pill bug toy"></canvas>
    <div class="loading" id="loading">Unpacking the toys&hellip;</div>
    <div class="hud"><div class="tag" id="tag"><b id="tname"></b><span id="tblurb"></span></div>
      <div class="hint">drag to turn &middot; pinch or scroll to zoom</div></div>
  </div>
  <div class="picker" id="picker" role="group" aria-label="Choose a toy"></div>
  <div class="controls">
    <button class="btn" id="roll" aria-pressed="false">Roll up</button>
    <button class="btn" id="walk" aria-pressed="false">Walk</button>
    <button class="btn" id="lineup" aria-pressed="false">Line them up</button>
    <span class="seg" role="group" aria-label="Backdrop"><button class="btn" id="bd-studio" aria-pressed="true">Studio</button><button class="btn" id="bd-counter" aria-pressed="false">Counter</button></span>
    <span class="spacer"></span>
    <label class="vs" for="rival">vs</label>
    <select id="rival" aria-label="Rival toy"></select>
    <button class="btn primary" id="battle">Battle on the counter</button>
  </div>
  <p class="foot">Each bug is an articulated model: ten overlapping tergites (seven pereon plates and three pleon segments, then the telson), a head with jointed antennae and fourteen jointed legs, conglobating on their own hinges. The motion is simulated: gravity, bounces, rolling friction and momentum.</p>
</div>
<script type="importmap">{"imports": {"three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script>window.PB_TOYS = __TOYS__;</script>
<script>window.PB_GLB = __GLB__;</script>
<script>window.PB_PHYS = __PHYS__;</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const TOYS = window.PB_TOYS;
const stage = document.getElementById('stage');
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.92;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;      // soft, blurred shadows like a lightbox

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(renderer), 0.03).texture;

// a dim, warm teahouse behind: a lacquered plank wall, soft vignette
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const bg = canvasTex(64, 256, (g, w, h) => {
  const gr = g.createLinearGradient(0, 0, 0, h);
  gr.addColorStop(0, '#2a1513'); gr.addColorStop(0.55, '#1a0f0e'); gr.addColorStop(1, '#0d0908');
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
});
const counterSet = new THREE.Group(); scene.add(counterSet);

const wallTex = canvasTex(1024, 512, (g, w, h) => {
  const r = rng(7);
  g.fillStyle = '#4a1418'; g.fillRect(0, 0, w, h);
  let x = 0;
  while (x < w) {
    const bw = 46 + r() * 40; const l = 30 + r() * 12;
    g.fillStyle = `hsl(${352 + r() * 8}, ${48 + r() * 12}%, ${l * 0.55}%)`; g.fillRect(x, 0, bw, h);
    for (let k = 0; k < 40; k++) {
      g.strokeStyle = `rgba(20,4,6,${0.08 + r() * 0.12})`; g.lineWidth = 1 + r() * 2;
      const xx = x + r() * bw; g.beginPath(); g.moveTo(xx, 0);
      g.bezierCurveTo(xx + r() * 6 - 3, h * 0.3, xx + r() * 8 - 4, h * 0.7, xx + r() * 6 - 3, h); g.stroke();
    }
    g.fillStyle = 'rgba(10,2,3,0.55)'; g.fillRect(x + bw - 2, 0, 2, h);
    x += bw;
  }
  const v = g.createLinearGradient(0, 0, 0, h); v.addColorStop(0, 'rgba(0,0,0,0.55)'); v.addColorStop(0.6, 'rgba(0,0,0,0.05)');
  v.addColorStop(1, 'rgba(0,0,0,0.35)'); g.fillStyle = v; g.fillRect(0, 0, w, h);
});
const wall = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 0.8), new THREE.MeshStandardMaterial({ map: wallTex, roughness: 0.75 }));
wall.position.set(0, 0.3, -0.34); counterSet.add(wall);

// the counter: dark old wood, fine straight grain, a tea ring or two
const woodTex = canvasTex(2048, 1024, (g, w, h) => {
  const r = rng(3);
  g.fillStyle = '#2c190f'; g.fillRect(0, 0, w, h);
  const boards = 6;
  for (let b = 0; b < boards; b++) {
    const y0 = b * h / boards, bh = h / boards;
    g.fillStyle = `hsl(${20 + r() * 6}, ${44 + r() * 10}%, ${9 + r() * 4}%)`; g.fillRect(0, y0, w, bh);
    for (let k = 0; k < 260; k++) {
      const yy = y0 + r() * bh; const a = 0.06 + r() * 0.18;
      g.strokeStyle = r() < 0.55 ? `rgba(16,7,3,${a})` : `rgba(140,84,46,${a * 0.55})`;
      g.lineWidth = 0.5 + r() * 1.4; g.beginPath(); g.moveTo(0, yy);
      for (let xx = 0; xx <= w; xx += 128) g.lineTo(xx, yy + Math.sin(xx * 0.004 + k) * (1 + r() * 3));
      g.stroke();
    }
    g.fillStyle = 'rgba(12,5,2,0.8)'; g.fillRect(0, y0, w, 3);
  }
  for (let k = 0; k < 3; k++) {                       // tea rings
    const cx = 300 + r() * (w - 600), cy = 150 + r() * (h - 300), rad = 40 + r() * 20;
    g.strokeStyle = 'rgba(30,14,6,0.35)'; g.lineWidth = 5; g.beginPath(); g.arc(cx, cy, rad, 0.3, Math.PI * 1.85); g.stroke();
  }
});
woodTex.wrapS = woodTex.wrapT = THREE.RepeatWrapping; woodTex.repeat.set(2.5, 1.5);
const counter = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.04, 0.6),
  new THREE.MeshStandardMaterial({ map: woodTex, roughness: 0.62, metalness: 0.0, bumpMap: woodTex, bumpScale: 0.0004 }));
counter.position.set(0, -0.02, 0); counter.receiveShadow = true; counterSet.add(counter);

// the studio: a seamless light grey sweep like a product photo, soft light from above
const studioBg = canvasTex(256, 256, (g, w, h) => {
  const gr = g.createLinearGradient(0, 0, 0, h);
  gr.addColorStop(0, '#c5c7cd'); gr.addColorStop(0.5, '#bec0c7'); gr.addColorStop(1, '#b4b6bd');
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
  const v = g.createRadialGradient(w * 0.5, h * 0.42, w * 0.2, w * 0.5, h * 0.5, w * 0.78);
  v.addColorStop(0, 'rgba(255,255,255,0.10)'); v.addColorStop(1, 'rgba(60,62,72,0.22)');
  g.fillStyle = v; g.fillRect(0, 0, w, h);
});
const studioSet = new THREE.Group(); scene.add(studioSet);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(3, 3), new THREE.ShadowMaterial({ opacity: 0.2, color: 0x2a2c36 }));
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; studioSet.add(floor);

// soft studio light with a warm key
const key = new THREE.DirectionalLight(0xffd3a1, 2.4);
key.position.set(0.22, 0.42, 0.3); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -0.24, right: 0.24, top: 0.24, bottom: -0.24, near: 0.05, far: 1.5 });
key.shadow.bias = -0.0004; key.shadow.normalBias = 0.0006; key.shadow.radius = 5; key.shadow.blurSamples = 16;
scene.add(key);
const hemi = new THREE.HemisphereLight(0xc4d2ff, 0x3c2616, 0.75); scene.add(hemi);
const rim = new THREE.DirectionalLight(0xffe2c4, 1.5); rim.position.set(-0.3, 0.22, -0.36); scene.add(rim);
const fill = new THREE.DirectionalLight(0xb9c8ff, 0.45); fill.position.set(-0.4, 0.15, 0.3); scene.add(fill);

let backdrop = 'studio';
function setBackdrop(mode) {
  backdrop = mode;
  const st = mode === 'studio';
  studioSet.visible = st; counterSet.visible = !st;
  scene.background = st ? studioBg : bg;
  key.color.set(st ? 0xfff4e8 : 0xffd3a1); key.intensity = st ? 2.25 : 2.4;
  key.position.set(st ? -0.1 : 0.22, st ? 0.6 : 0.42, st ? 0.2 : 0.3);
  key.shadow.radius = st ? 14 : 5;
  hemi.color.set(st ? 0xeef0ff : 0xc4d2ff); hemi.groundColor.set(st ? 0x8e8e98 : 0x3c2616); hemi.intensity = st ? 0.82 : 0.75;
  rim.intensity = st ? 0.8 : 1.5; fill.intensity = st ? 0.5 : 0.45; fill.color.set(st ? 0xe8ecff : 0xb9c8ff);
  renderer.toneMappingExposure = st ? 0.95 : 0.92;
  document.getElementById('bd-studio').setAttribute('aria-pressed', st ? 'true' : 'false');
  document.getElementById('bd-counter').setAttribute('aria-pressed', st ? 'false' : 'true');
  for (const t of [current, other, ...lined]) if (t) t.blob.material.opacity = st ? 0.42 : 0.5;
}

// contact shadow blob texture
const blobTex = canvasTex(128, 128, (g, w, h) => {
  const gr = g.createRadialGradient(64, 64, 4, 64, 64, 62);
  gr.addColorStop(0, 'rgba(0,0,0,0.85)'); gr.addColorStop(0.45, 'rgba(0,0,0,0.4)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
});
const dustTex = canvasTex(64, 64, (g) => {
  const gr = g.createRadialGradient(32, 32, 2, 32, 32, 30);
  gr.addColorStop(0, 'rgba(236,214,186,0.95)'); gr.addColorStop(1, 'rgba(236,214,186,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
});

const camera = new THREE.PerspectiveCamera(30, 1, 0.005, 6);
camera.position.set(0.07, 0.046, 0.095);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true; controls.dampingFactor = 0.08;
controls.minDistance = 0.06; controls.maxDistance = 0.5; controls.maxPolarAngle = Math.PI * 0.485;
controls.target.set(0, 0.014, 0);
controls.autoRotate = !/still/.test(location.hash); controls.autoRotateSpeed = 0.6;
controls.addEventListener('start', () => { controls.autoRotate = false; });

function resize() {
  const r = stage.getBoundingClientRect();
  renderer.setSize(r.width, r.height, false);
  camera.aspect = r.width / Math.max(1, r.height); camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage); resize();

// ---------------------------------------------------------------- the toys
function b64(s) { const bin = atob(s); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u.buffer; }
const loader = new GLTFLoader();
const gltfs = {};
async function load(id) {
  if (gltfs[id]) return gltfs[id];
  gltfs[id] = await new Promise((res, rej) => loader.parse(b64(window.PB_GLB[id]), '', res, rej));
  gltfs[id].scene.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true; o.receiveShadow = true;
      const m = o.material; m.envMapIntensity = m.name === 'eye' ? 0.35 : 0.8;
      if (m.name === 'eye') { m.roughness = 0.05; if ('clearcoat' in m) { m.clearcoat = 1; m.clearcoatRoughness = 0.02; } }
    }
  });
  return gltfs[id];
}

// an action still weighing on the pose: a finished clip clamped on its last frame is paused, not running
const held = (a) => a.isScheduled() && a.enabled && a.getEffectiveWeight() > 0;
class Toy {
  constructor(meta, gltf) {
    this.meta = meta;
    this.holder = new THREE.Group();                // where it stands and which way it faces; squashes about the ground
    this.pivot = new THREE.Group();                 // rolls and tumbles happen about this
    this.content = gltf.scene.clone(true);
    this.content.position.x = -meta.cx;
    this.holder.add(this.pivot); this.pivot.add(this.content);
    this.mixer = new THREE.AnimationMixer(this.content);
    this.clips = Object.fromEntries(gltf.animations.map((c) => [c.name, c]));
    this.act = {};
    for (const n of ['roll_up', 'unroll', 'idle', 'walk', 'ko_wiggle']) {
      const a = this.mixer.clipAction(this.clips[n]); this.act[n] = a;
      if (n === 'roll_up' || n === 'unroll') { a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; }
    }
    this.act.idle.play();
    this.blob = new THREE.Mesh(new THREE.PlaneGeometry(0.072, 0.04),
      new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, opacity: 0.5 }));
    this.blob.rotation.x = -Math.PI / 2; this.blob.position.y = 0.0004;
    this.rolled = false; this.walking = false;
    this.sq = new Spring(TAU * 3.0, 0.42);           // the squash mode a landing kicks
    this.lift = 0;                                  // height of its lowest point off the ground (for the shadow)
    this.drop = null;                               // falling onto the stage
    this.facing = 1;                                // +1 facing +x, -1 facing -x
    this.heading = 0; this.circle = 0;              // walking round the stage
    if (meta.glow) {
      this.glow = new THREE.PointLight(0xff8a3a, 0.02, 0.09, 1.6); this.glow.position.set(0, 0.006, 0);
      this.holder.add(this.glow);
    }
  }
  add(scene) { scene.add(this.holder); scene.add(this.blob); sims.add(this); }
  remove(scene) { scene.remove(this.holder); scene.remove(this.blob); sims.delete(this); }
  face(f) { this.facing = f; this.holder.rotation.y = f > 0 ? 0 : Math.PI; }
  only(name, fade = 0.25) {
    for (const [n, a] of Object.entries(this.act)) {
      if (n === name) { if (!a.isRunning() || a.getEffectiveWeight() < 1) { a.reset(); a.fadeIn(fade).play(); } }
      else if (held(a)) a.fadeOut(fade);
    }
  }
  // curl up (the simulated clip: tuck, curl, clack, rock) or open out (rock to a stop, plates in turn, legs, up)
  roll(up, speed = 1) {
    this.rolled = up;
    const a = up ? this.act.roll_up : this.act.unroll;
    for (const n of ['idle', 'walk', 'ko_wiggle', up ? 'unroll' : 'roll_up']) if (held(this.act[n])) this.act[n].fadeOut(0.12 / speed);
    a.reset(); a.timeScale = speed; a.setEffectiveWeight(1); a.play();
    if (!up) {
      const back = (e) => {
        if (e.action !== a) return;
        this.mixer.removeEventListener('finished', back);
        if (!this.rolled) { this.only(this.walking ? 'walk' : 'idle', 0.25); a.fadeOut(0.25); }
      };
      this.mixer.addEventListener('finished', back);
    }
    return new Promise((res) => {                    // done when the clip is (mixer time, not the wall clock)
      const done = (e) => { if (e.action === a) { this.mixer.removeEventListener('finished', done); res(); } };
      this.mixer.addEventListener('finished', done);
    });
  }
  kick(v) { this.sq.v += 0.6 * v / FR_V; }          // a landing at v m/s squashes it
  step(dt) {                                         // the fixed physics step
    this.sq.step(0, dt); this.sq.x = Math.min(0.22, Math.max(-0.08, this.sq.x));
    if (this.drop) {                                 // falling onto the stage: gravity, a bounce or two
      const d = this.drop;
      d.vy -= GRAV * dt; d.y += d.vy * dt;
      if (d.y <= 0) {
        if (d.vy < -0.08) this.kick(-d.vy);
        d.y = 0; d.vy = -d.vy * 0.35;
        if (d.vy < 0.06) { d.vy = 0; this.drop = null; }
      }
      this.holder.position.y = d ? d.y : 0; this.lift = d ? d.y : 0;
    }
    if (this.walking && !this.rolled && !busy) {     // walking round the stage: on at the clip's own speed
      const v = this.meta.walkSpeed, R = 0.075;
      this.circle += v / R * dt;
      this.holder.position.set(R * Math.sin(this.circle), this.holder.position.y, R * Math.cos(this.circle) - R);
      this.holder.rotation.y = this.circle;
    }
  }
  update(dt) {
    if (!frozen()) this.mixer.update(dt);
    const s = this.sq.x;
    const sx = 1 / Math.sqrt(1 - s);
    this.holder.scale.set(sx, 1 - s, sx);
    const p = new THREE.Vector3(); this.holder.getWorldPosition(p);
    this.blob.position.x = p.x; this.blob.position.z = p.z;
    const h = Math.max(0, this.lift);                // an overhead soft light: higher, wider and fainter
    const k = 1 + h * 9;
    this.blob.scale.set(k * (this.rolled ? 0.8 : 1.15), k * (this.rolled ? 0.95 : 1), 1);
    this.blob.material.opacity = (backdrop === 'studio' ? 0.42 : 0.5) / (1 + h * 70);
    this.blob.rotation.z = this.holder.rotation.y;
    if (this.glow) this.glow.intensity = 0.02;
  }
}

// ---------------------------------------------------------------- the page
const picker = document.getElementById('picker');
const rival = document.getElementById('rival');
let current = null, other = null, sel = TOYS.find((t) => t.id === 'amanita') ? 'amanita' : TOYS[0].id, busy = false;
for (const t of TOYS) {
  const b = document.createElement('button'); b.className = 'pick'; b.dataset.id = t.id; b.setAttribute('aria-pressed', 'false');
  b.innerHTML = `<span class="dot" style="background:linear-gradient(160deg, ${t.swatch[0]} 0 48%, ${t.swatch[1]} 52% 100%);
    box-shadow: inset 0 -3px 0 rgba(0,0,0,.25), 0 0 0 2px ${t.swatch[2]}"></span>${t.title}`;
  b.addEventListener('click', () => select(t.id));
  picker.appendChild(b);
  const o = document.createElement('option'); o.value = t.id; o.textContent = t.title; rival.appendChild(o);
}
function defaultRival(id) { return id === 'amanita' ? 'ironclad' : (id === 'ironclad' ? 'amanita' : TOYS[(TOYS.findIndex((t) => t.id === id) + 3) % TOYS.length].id); }

const rollBtn = document.getElementById('roll'), walkBtn = document.getElementById('walk'), battleBtn = document.getElementById('battle');
function setButtons() {
  rollBtn.textContent = current && current.rolled ? 'Unroll' : 'Roll up';
  rollBtn.setAttribute('aria-pressed', current && current.rolled ? 'true' : 'false');
  walkBtn.setAttribute('aria-pressed', current && current.walking ? 'true' : 'false');
  walkBtn.textContent = current && current.walking ? 'Stop' : 'Walk';
  for (const b of [rollBtn, walkBtn, battleBtn, document.getElementById('lineup')]) b.disabled = busy;
  for (const b of picker.children) b.disabled = busy;
  rival.disabled = busy;
}

async function select(id) {
  if (busy) return;
  if (lined.length) unline();
  sel = id;
  for (const b of picker.children) b.setAttribute('aria-pressed', b.dataset.id === id ? 'true' : 'false');
  const meta = TOYS.find((t) => t.id === id);
  document.getElementById('tname').textContent = meta.title;
  document.getElementById('tblurb').textContent = meta.blurb;
  if (rival.value === id || !rival.value) rival.value = defaultRival(id);
  const g = await load(id);
  if (current) current.remove(scene);
  if (other) { other.remove(scene); other = null; }
  current = new Toy(meta, g); current.add(scene);
  current.holder.position.set(0, 0, 0); current.holder.rotation.y = 0;
  popIn(current);
  controls.target.set(0, 0.014, 0);
  setButtons();
}
function popIn(t) { t.drop = { y: 0.03, vy: 0 }; t.holder.position.y = 0.03; }   // dropped onto the stage: it falls and bounces

rollBtn.addEventListener('click', () => { if (!current || busy) return; current.roll(!current.rolled, 1); setButtons(); });
walkBtn.addEventListener('click', () => {
  if (!current || busy) return;
  current.walking = !current.walking;
  if (current.walking) { current.circle = Math.atan2(current.holder.position.x, current.holder.position.z + 0.075); resetPivot(current); }
  if (current.rolled) current.roll(false, 1); else current.only(current.walking ? 'walk' : 'idle');
  setButtons();
});
rival.addEventListener('change', () => {});
battleBtn.addEventListener('click', battle);
document.getElementById('bd-studio').addEventListener('click', () => setBackdrop('studio'));
document.getElementById('bd-counter').addEventListener('click', () => setBackdrop('counter'));
const lineBtn = document.getElementById('lineup');
lineBtn.addEventListener('click', () => (lined.length ? unline() : lineup()));

// all six together, the way they sit for a group photo
const lined = [];
const LINEUP = [                                   // x, z (m), facing (rad): heads toward the camera's left
  ['ironclad', -0.058, -0.044, -2.6], ['mistberry', 0.006, -0.056, -2.5], ['silence_root', 0.068, -0.028, -2.7],
  ['ember', -0.062, 0.03, -2.45], ['amanita', 0.004, 0.038, -2.55], ['ashbark', 0.066, 0.046, -2.75]];
async function lineup() {
  if (busy) return;
  busy = true; setButtons();
  if (current) current.remove(scene);
  if (other) { other.remove(scene); other = null; }
  for (const [id, x, z, ry] of LINEUP) {
    const meta = TOYS.find((t) => t.id === id); if (!meta) continue;
    const t = new Toy(meta, await load(id)); t.add(scene);
    t.holder.position.set(x, 0, z); t.holder.rotation.y = ry; lined.push(t);
    t.blob.material.opacity = backdrop === 'studio' ? 0.42 : 0.5;
  }
  controls.autoRotate = false;
  controls.target.set(0.003, 0.008, -0.004);
  camera.position.set(-0.008, 0.17, 0.258);
  lineBtn.textContent = 'Back to one'; lineBtn.setAttribute('aria-pressed', 'true');
  busy = false; setButtons(); battleBtn.disabled = rollBtn.disabled = walkBtn.disabled = true;
}
function unline() {
  for (const t of lined) t.remove(scene);
  lined.length = 0;
  lineBtn.textContent = 'Line them up'; lineBtn.setAttribute('aria-pressed', 'false');
  if (current) current.add(scene);
  camera.position.set(0.07, 0.046, 0.095); controls.target.set(0, 0.014, 0);
  setButtons();
}

// ---------------------------------------------------------------- physics: a fixed step
// The same models as the sprites' simulations (pillbug_physics.py), at the toys' real size and real
// gravity: speeds, forces and times scale from the sprite sims by Froude similarity. A 3 cm toy moves
// about three times faster than the sprite sims' toy-gravity world, so the step is the sprites' 120 Hz
// in that scaled time (about 370 Hz here): the contacts then resolve exactly as they do in the sprites.
const HZ = 120, TAU = Math.PI * 2, GRAV = 9.81;
const PH = window.PB_PHYS;
const FR_V = Math.sqrt(GRAV * PH.UNIT / PH.G);   // a speed in the sprite sim (units/s) -> m/s, times UNIT
const FR_T = Math.sqrt(GRAV / (PH.G * PH.UNIT)); // sprite-sim rates (1/s) -> real ones
const DT = 1 / (HZ * FR_T);
const sims = new Set();
let simT = 0, simAcc = 0, hitStop = 0;
const frozen = () => hitStop > 0;
const waiters = [];
const until = (cond) => new Promise((res) => waiters.push({ cond, res }));
const later = (s) => { const t0 = simT; return until(() => simT >= t0 + s); };

class Spring {
  constructor(w, zeta, x = 0, v = 0) { this.w = w; this.z = zeta; this.x = x; this.v = v; }
  step(target, dt, f = 0) { const a = this.w * this.w * (target - this.x) - 2 * this.z * this.w * this.v + f; this.v += a * dt; this.x += this.v * dt; return this.x; }
}

// a rolled-up toy on the ground: gravity, bounces, sliding friction that spins it up to w = v / r,
// rolling resistance, and a rocking settle on its flat spot
class Ball {
  constructor(toy, x) {
    this.toy = toy; this.r = toy.meta.ballR; this.x = x; this.vx = 0; this.y = 0; this.vy = 0; this.phi = 0; this.w = 0;
    this.e = 0.48; this.mu = 0.22; this.rr = 0.07; this.k = 2 / 3; this.m = 1; this.rock = null;
    this.wr = TAU * 2.4; this.zr = 0.22; this.landed = [];
  }
  get air() { return this.y > 1e-7 || this.vy > 1e-7; }
  step(dt) {
    if (this.air) {
      this.vy -= GRAV * dt; this.y += this.vy * dt; this.x += this.vx * dt; this.phi += this.w * dt;
      if (this.y <= 0) {
        const vn = -this.vy; this.y = 0; this.toy.kick(vn); this.landed.push([this.x, vn]);
        this.vy = this.e * vn > 0.035 ? this.e * vn : 0;
        const slip = this.vx - this.r * this.w;
        const jt = Math.min(Math.abs(slip) / (1 + 1 / this.k), this.mu * (1 + this.e) * vn) * Math.sign(slip);
        this.vx -= jt; this.w += jt / (this.k * this.r);
      }
    } else if (this.rock !== null) {
      const a = -this.wr * this.wr * (this.phi - this.rock) - 2 * this.zr * this.wr * this.w;
      this.w += a * dt; this.phi += this.w * dt; this.vx = this.w * this.r; this.x += this.vx * dt;
    } else {
      const slip = this.vx - this.r * this.w;
      if (Math.abs(slip) > 1e-5) {
        const f = this.mu * GRAV * dt, dv = -Math.sign(slip) * f, dw = Math.sign(slip) * f / (this.k * this.r);
        if (Math.abs(slip) <= Math.abs(dv - this.r * dw)) { const v = (this.vx + this.k * this.r * this.w) / (1 + this.k); this.vx = v; this.w = v / this.r; }
        else { this.vx += dv; this.w += dw; }
      } else if (Math.abs(this.vx) < 0.5 * FR_V) { this.rock = this.phi + this.w / this.wr; }
      else { this.vx -= Math.sign(this.vx) * (this.rr * GRAV + 0.6 * FR_T * Math.abs(this.vx)) * dt; this.w = this.vx / this.r; }
      this.x += this.vx * dt; this.phi += this.w * dt;
    }
  }
  pose() {                                          // roll it about its own centre, in its own frame
    const t = this.toy, c = t.meta.ballC;
    t.pivot.position.set(c[0] - t.meta.cx, c[1], 0); t.content.position.set(-c[0], -c[1], 0);
    t.pivot.rotation.set(0, 0, -this.phi * t.facing);
    t.holder.position.x = this.x - (c[0] - t.meta.cx) * t.facing; t.holder.position.y = this.y; t.lift = this.y;
  }
}

// a toy as a rigid body in the vertical plane of its line: its outline's points touch the ground
class Body2D {
  constructor(toy, x) {
    const m = toy.meta;
    this.toy = toy; this.hull = m.hull; this.feet = m.feet; this.useFeet = true;
    this.m = 1.1; this.I = this.m * Math.pow(0.3 * PH.UNIT, 2); this.e = 0.22; this.mu = 0.8;
    this.x = x; this.y = m.y0; this.th = 0; this.vx = 0; this.vy = 0; this.w = 0; this.tq = 0; this.landed = [];
  }
  pts() {
    const c = Math.cos(this.th), s = Math.sin(this.th), P = this.useFeet ? this.hull.concat(this.feet) : this.hull;
    return P.map(([a, b]) => [this.x + c * a - s * b, this.y + s * a + c * b]);
  }
  impulse(p, jx, jy) {
    const rx = p[0] - this.x, ry = p[1] - this.y;
    this.vx += jx / this.m; this.vy += jy / this.m; this.w += (rx * jy - ry * jx) / this.I;
  }
  contact(p, e) {
    const rx = p[0] - this.x, ry = p[1] - this.y;
    const vx = this.vx - this.w * ry, vy = this.vy + this.w * rx;
    if (vy >= 0) return 0;
    const jn = -(1 + e) * vy / (1 / this.m + rx * rx / this.I);
    const kt = 1 / this.m + ry * ry / this.I;
    const jt = Math.max(-this.mu * jn, Math.min(this.mu * jn, -vx / kt));
    this.impulse(p, jt, jn);
    return jn;
  }
  step(dt) {
    this.vy -= GRAV * dt; this.w += this.tq / this.I * dt;
    this.x += this.vx * dt; this.y += this.vy * dt; this.th += this.w * dt;
    for (let it = 0; it < 4; it++) {
      const P = this.pts().sort((a, b) => a[1] - b[1]).slice(0, 3);
      let hit = false;
      for (const p of P) if (p[1] < 0) { const jn = this.contact(p, it ? 0 : this.e); if (!it && jn > 0.004) this.landed.push([p[0], jn]); hit = true; }
      if (!hit) break;
    }
    const lo = Math.min(...this.pts().map((p) => p[1]));
    if (lo < 0) this.y -= lo * 0.8;
  }
  pose() {                                          // turn about its roll axis, in its own frame
    const t = this.toy;
    t.pivot.position.set(-t.meta.cx, this.y, 0); t.content.position.set(0, -t.meta.y0, 0);
    t.pivot.rotation.set(0, 0, this.th);
    t.holder.position.x = this.x * t.facing; t.holder.position.y = 0;
    t.lift = Math.max(0, Math.min(...this.pts().map((p) => p[1])));
  }
}

// a standing toy pushed along by its legs; the walk clip runs at its speed, so the feet stay planted
class Walker {
  constructor(toy) { this.toy = toy; this.x = toy.holder.position.x * toy.facing; this.v = 0; this.F = 0; this.on = true; }
  step(dt) {
    this.v += (this.F - 2 * FR_T * this.v) * dt; this.x += this.v * dt;
    const t = this.toy, s = Math.abs(this.v) / t.meta.walkSpeed;
    if (s > 0.05) { if (!t.act.walk.isRunning()) t.only('walk', 0.1); t.act.walk.timeScale = Math.sign(this.v) * Math.min(6, s); }
    else if (t.act.walk.isRunning() && t.act.walk.getEffectiveWeight() > 0.5) t.only('idle', 0.2);
    t.holder.position.x = this.x * t.facing;
  }
}

// grit, dust and sparkles: ballistic, with drag where air matters
const parts = [];
const gritMat = new THREE.SpriteMaterial({ color: 0x6e5a48 });
const sparkMat = new THREE.SpriteMaterial({ map: dustTex, color: 0xffd36a, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
function emit(kind, x, y, z, vx, vy, n, spread) {
  for (let i = 0; i < n; i++) {
    const m = kind === 'grit' ? new THREE.Sprite(gritMat)
      : kind === 'spark' ? new THREE.Sprite(sparkMat)
      : new THREE.Sprite(new THREE.SpriteMaterial({ map: dustTex, transparent: true, depthWrite: false, opacity: 0.75 }));
    m.position.set(x, y, z + (Math.random() - 0.5) * 0.01);
    m.scale.setScalar(kind === 'grit' ? 0.0011 : kind === 'spark' ? 0.004 : 0.005 + Math.random() * 0.004);
    const a = (Math.random() - 0.5) * 2;
    const v = new THREE.Vector3(vx + a * spread, vy + Math.random() * spread * (kind === 'dust' ? 0.4 : 1.2), (Math.random() - 0.5) * spread);
    parts.push({ kind, m, v, life: 0, max: kind === 'dust' ? 0.55 : kind === 'spark' ? 1.0 : 0.8 });
    scene.add(m);
  }
}
function stepParts(dt) {
  for (let i = parts.length - 1; i >= 0; i--) {
    const p = parts[i]; p.life += dt;
    if (p.kind === 'dust') {                          // drag, a little rise from the warm puff, then it settles
      p.v.multiplyScalar(Math.exp(-7 * dt)); p.v.y -= 0.02 * dt;
      p.m.material.opacity = 0.75 * Math.pow(1 - p.life / p.max, 1.2); p.m.scale.multiplyScalar(1 + dt * 1.6);
    } else {
      p.v.y -= GRAV * (p.kind === 'spark' ? 0.35 : 1) * dt;
      if (p.kind === 'spark') p.v.multiplyScalar(Math.exp(-1.2 * dt));
    }
    p.m.position.addScaledVector(p.v, dt);
    if (p.m.position.y < 0.0005) { p.m.position.y = 0.0005; p.v.y = -0.3 * p.v.y; p.v.x *= 0.5; p.v.z *= 0.5; if (p.kind === 'spark') p.max = Math.min(p.max, p.life + 0.15); }
    if (p.life > p.max) { scene.remove(p.m); parts.splice(i, 1); }
  }
}

function resetPivot(t) { t.pivot.position.set(0, 0, 0); t.pivot.rotation.set(0, 0, 0); t.content.position.set(-t.meta.cx, 0, 0); }

// ---------------------------------------------------------------- the battle: simulated, beat by beat
// The rival charges and rams; the toy curls up as it is hit and is knocked away rolling (it slides,
// spins up until it rolls, rocks to rest); it opens out and charges back, gets its head shield under
// the rival's chin and heaves it over backwards onto its back; it hops for joy (sparkles thrown up
// that fall); then the rival kicks itself back onto its feet. Hits hold for a moment (hit-stop).
const U = (u) => u * FR_V;                           // sprite-sim speeds -> m/s
const ACC = (a) => a * FR_V * FR_T;                  // sprite-sim accelerations -> m/s^2
function dustAt(x, n = 3, vx = 0) { emit('dust', x, 0.002, 0, vx, U(0.4), n, U(0.5)); }

async function battle() {
  if (busy || !current) return;
  if (lined.length) unline();
  busy = true; setButtons(); controls.autoRotate = false;
  const rid = rival.value && rival.value !== sel ? rival.value : defaultRival(sel);
  const A = current;
  const B = new Toy(TOYS.find((t) => t.id === rid), await load(rid));
  if (other) other.remove(scene);
  other = B; B.add(scene);
  if (A.rolled) { await A.roll(false, 1.5); }
  A.walking = false; A.only('idle'); resetPivot(A); resetPivot(B);
  A.face(1); B.face(-1);
  A.holder.position.set(-0.05, 0, 0); B.holder.position.set(0.05, 0, 0);
  B.drop = { y: 0.03, vy: 0 };
  controls.target.set(0, 0.012, 0); camera.position.set(0.01, 0.1, 0.27);
  await later(0.9);
  const front = (t) => t.holder.position.x + t.facing * (0.022);
  // B charges: a step back, then it drives off its legs
  const wb = new Walker(B); sims.add(wb);
  wb.F = -ACC(3); await later(0.12); wb.F = ACC(9);
  await until(() => front(B) - front(A) <= 0);
  // the ram: momentum passes to A, which curls up and is knocked away
  hitStop = 0.09;
  const e = 0.5, mA = 1, mB = 1.1, vb = wb.v;
  const va = (1 + e) * mB / (mA + mB) * vb;
  wb.v = vb * (mB - e * mA) / (mA + mB);
  emit('grit', front(A), 0.004, 0, 0, U(0.6), 7, U(1.6)); dustAt(front(A), 3);
  A.roll(true, 3);
  const ball = new Ball(A, A.holder.position.x + (A.meta.ballC[0] - A.meta.cx) * A.facing);
  ball.vx = -va;
  const rolling = { step(dt) { ball.step(dt); ball.pose(); } }; sims.add(rolling);
  wb.F = 0;
  const brake = { step() { wb.F = Math.abs(wb.v) > 0.004 ? -ACC(16) * Math.sign(wb.v) : -8 * FR_T * wb.v; } }; sims.add(brake);
  await until(() => ball.rock !== null && Math.abs(ball.w) < 0.08 * FR_T);
  await later(0.35);
  // A rocks itself round onto its belly side (rolling as it rocks), then opens out where it stopped
  sims.delete(rolling);
  const k = Math.round(ball.phi / TAU) * TAU, ph0 = ball.phi, x0 = ball.x;
  const ph = new Spring(TAU * 2.0, 0.75, ball.phi);
  const upright = { step(dt) { ph.step(k, dt); ball.phi = ph.x; ball.x = x0 + ball.r * (ball.phi - ph0); ball.pose(); } };
  sims.add(upright);
  await until(() => Math.abs(ph.x - k) < 0.01 && Math.abs(ph.v) < 0.1);
  sims.delete(upright);
  resetPivot(A);
  A.holder.position.x = ball.x - (A.meta.ballC[0] - A.meta.cx) * A.facing; A.lift = 0;
  await A.roll(false, 1);
  sims.delete(brake); wb.F = 0; wb.v = 0; sims.delete(wb); B.only('idle', 0.3);
  await later(0.4);
  // A charges back and gets under B's chin
  const wa = new Walker(A); sims.add(wa);
  wa.F = -ACC(3); await later(0.1); wa.F = ACC(20);
  await until(() => front(A) - front(B) >= 0);
  hitStop = 0.09;
  const body = new Body2D(B, B.holder.position.x * B.facing);
  const HEAVE = 27;                                  // the drive its legs put through the shield (sprite units)
  const W = 50 * Math.PI / 180, nx = -Math.cos(W), ny = Math.sin(W);
  const chin = () => [body.x + Math.cos(body.th) * B.meta.chin, body.y + Math.sin(body.th) * B.meta.chin];
  {
    const p = chin(), rx = p[0] - body.x, ry = p[1] - body.y, rn = rx * ny - ry * nx;
    const vrel = wa.v * Math.cos(W);
    const jn = (1 + 0.3) * vrel / (1 / mA + 1 / body.m + rn * rn / body.I);
    body.impulse(p, jn * nx, jn * ny); wa.v -= jn * Math.cos(W) / mA;
  }
  B.only('ko_wiggle', 0.3);
  emit('grit', front(A), 0.004, 0, 0, U(0.8), 8, U(1.8)); dustAt(front(A), 3);
  const t0 = simT;
  let heaving = true;
  const heave = { step(dt) {                         // A keeps driving its shield under the chin as it rears
    if (!heaving) return;
    const p = chin();
    const reach = front(A) >= p[0] * B.facing - 0.0008;
    if (simT < t0 + 0.5 / FR_T && p[1] < 0.8 * PH.UNIT && reach) {
      body.impulse(p, ACC(HEAVE) * nx * dt, ACC(HEAVE) * ny * dt); wa.v -= ACC(HEAVE) * Math.cos(W) * dt;
      A.pivot.rotation.z = Math.min(0.5, 0.9 * (p[1] - B.meta.y0) / PH.UNIT);
    } else heaving = false;
  } };
  const tumble = { step(dt) { body.step(dt); body.pose(); if (body.th > 1.0) body.useFeet = false; } };
  sims.add(heave); sims.add(tumble);
  wa.F = 0; const brakeA = { step() { wa.F = Math.abs(wa.v) > 0.004 ? -ACC(10) * Math.sign(wa.v) : -8 * FR_T * wa.v; } }; sims.add(brakeA);
  const low = () => Math.min(...body.pts().map((p) => p[1]));
  const still = () => Math.abs(body.w) < 0.3 && Math.abs(body.vy) < 0.01 && low() < 0.001;
  await until(() => (body.th > 2.6 && low() < 0.0005) || (simT > t0 + 1.2 && still()));
  const over = body.th > 2.6;                         // over on its back (or, rarely, back down on its belly)
  const tl = simT;
  B.kick(0.3);
  dustAt(body.x * B.facing, 4);
  const kickLegs = { step() { body.tq = over ? 0.3 * ACC(1) * PH.UNIT * Math.sin(TAU * 2.0 * (simT - tl)) : 0; } };
  sims.add(kickLegs);
  const lean = { step(dt) { A.pivot.rotation.z *= Math.exp(-8 * dt); } }; sims.add(lean);
  await later(0.6);
  sims.delete(brakeA); sims.delete(heave); wa.F = 0; wa.v = 0; sims.delete(wa); A.only('idle', 0.2);
  // two hops for joy: a crouch, a jump (ballistic), sparkles thrown up that fall, a squashed landing
  for (let k = 0; k < 2; k++) {
    const vy = U(3.7);
    let y = 0, v = vy;
    emit('spark', A.holder.position.x, 0.02, 0, 0, U(1.4), 5, U(0.7));
    dustAt(A.holder.position.x, 2);
    await new Promise((res) => { sims.add({ step(dt) {
      v -= GRAV * dt; y += v * dt;
      if (y <= 0) { y = 0; A.kick(-v); sims.delete(this); res(); }
      A.holder.position.y = y; A.lift = y;
    } }); });
    A.holder.position.y = 0; A.lift = 0; dustAt(A.holder.position.x, 2);
    await later(0.45);
  }
  await later(0.9);
  // B kicks itself back over onto its feet, then pushes up off its legs
  sims.delete(kickLegs); body.tq = 0;
  if (over) { body.vy = U(4.0); body.w = -12 * FR_T; }
  B.only('idle', 0.2);
  const t1 = simT;
  await until(() => simT > t1 + 0.3 && ((Math.abs(body.th) < 0.05 && still()) || simT > t1 + 3));
  sims.delete(tumble);
  const y1 = body.y, th0 = body.th, lift = new Spring(TAU * 4.0, 0.8, y1);
  const stand = { step(dt) {                         // its legs straighten: up to standing height, level
    lift.step(B.meta.y0, dt); body.y = lift.x;
    body.th = th0 * Math.max(0, Math.min(1, (B.meta.y0 - lift.x) / ((B.meta.y0 - y1) || 1)));
    body.pose();
  } };
  sims.add(stand);
  await until(() => Math.abs(lift.x - B.meta.y0) < 2e-5 && Math.abs(lift.v) < 2e-4);
  sims.delete(stand);
  await later(0.4);
  resetPivot(B); B.holder.position.x = body.x * B.facing;
  B.lift = 0;
  busy = false; setButtons();
}

// ---------------------------------------------------------------- loop
const clock = new THREE.Clock();
function frame() {
  const dt = Math.min(clock.getDelta(), 0.05);
  if (hitStop > 0) hitStop -= dt;                   // a hit holds everything still for a moment
  else {
    simAcc += dt;
    while (simAcc >= DT) { simAcc -= DT; simT += DT; for (const o of [...sims]) o.step(DT); stepParts(DT); }
  }
  for (let i = waiters.length - 1; i >= 0; i--) if (waiters[i].cond()) waiters.splice(i, 1)[0].res();
  if (current) current.update(dt);
  if (other) other.update(dt);
  for (const t of lined) t.update(dt);
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
setBackdrop('studio');
rival.value = defaultRival(sel);
const still = /still/.test(location.hash);
if (still) { document.body.classList.add('still'); resize(); }
select(sel).then(async () => {
  document.getElementById('loading').remove();
  if (/lineup/.test(location.hash)) await lineup();
  if (/counter/.test(location.hash)) setBackdrop('counter');
  window.PB_READY = true;
});
window.PB_DEBUG = { get current() { return current; }, camera, controls };
frame();
</script>
'''


def write_viewer(glb_dir, out_html, names=D.ORDER):
    toys = [toy_meta(n) for n in names]
    glb = {}
    for n in names:
        p = os.path.join(glb_dir, n, 'model', f'{n}.glb')
        if not os.path.exists(p):
            p = os.path.join(glb_dir, n, f'{n}.glb')
        with open(p, 'rb') as fh:
            glb[n] = base64.b64encode(fh.read()).decode('ascii')
    html = PAGE.replace('__TOYS__', json.dumps(toys)).replace('__GLB__', json.dumps(glb)).replace(
        '__PHYS__', json.dumps(dict(G=PH.G, UNIT=UNIT)))
    os.makedirs(os.path.dirname(out_html), exist_ok=True)
    with open(out_html, 'w') as fh:
        fh.write(html)
    return len(html.encode())
