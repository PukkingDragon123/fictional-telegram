"""Writes teahouse-assets/pillbugs/viewer/index.html: one self-contained page
that shows the six pill bug toys in 3D, on a soft light grey studio sweep
like a product photo or on the wooden tea shop counter.

three.js r160 comes from jsDelivr (an import map); the toys' .glb files are
embedded as base64. Orbit with the mouse or a finger; pick a toy; roll it up
(the articulated plates curl into a ball, the model's own 'roll_up' clip);
press Battle to have it bump a rival on the counter: a charge, the rival
rolling into a ball and bouncing back, a rolling clash, a toy knocked onto its
back, a victory hop.

    write_viewer(glb_dir, out_html)"""
import base64
import json
import math
import os
import numpy as np
import pillbug_designs as D
import pillbug_model as PM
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
    return dict(id=name, title=d.title, blurb=d.blurb, swatch=SWATCH.get(name), ballC=[float(x) for x in ball_c],
                ballR=float(d.body.R0 * UNIT), height=float(top), cx=float((min(xs) + max(xs)) / 2 * UNIT),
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
  <p class="foot">Each bug is an articulated model: ten overlapping tergites (seven pereon plates and three pleon segments, then the telson), a head with jointed antennae and fourteen jointed legs, conglobating on their own hinges.</p>
</div>
<script type="importmap">{"imports": {"three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script>window.PB_TOYS = __TOYS__;</script>
<script>window.PB_GLB = __GLB__;</script>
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

class Toy {
  constructor(meta, gltf) {
    this.meta = meta;
    this.holder = new THREE.Group();                // where it stands and which way it faces
    this.pivot = new THREE.Group();                 // flips and rolls happen about this
    this.content = gltf.scene.clone(true);
    this.content.position.x = -meta.cx;
    this.holder.add(this.pivot); this.pivot.add(this.content);
    this.mixer = new THREE.AnimationMixer(this.content);
    this.clips = Object.fromEntries(gltf.animations.map((c) => [c.name, c]));
    this.act = {};
    for (const n of ['roll_up', 'idle', 'walk', 'ko_wiggle']) {
      const a = this.mixer.clipAction(this.clips[n]); this.act[n] = a;
      if (n === 'roll_up') { a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; }
    }
    this.act.idle.play();
    this.blob = new THREE.Mesh(new THREE.PlaneGeometry(0.072, 0.04),
      new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, opacity: 0.5 }));
    this.blob.rotation.x = -Math.PI / 2; this.blob.position.y = 0.0004;
    this.rolled = false; this.walking = false;
    if (meta.glow) {
      this.glow = new THREE.PointLight(0xff8a3a, 0.02, 0.09, 1.6); this.glow.position.set(0, 0.006, 0);
      this.holder.add(this.glow);
    }
  }
  add(scene) { scene.add(this.holder); scene.add(this.blob); }
  remove(scene) { scene.remove(this.holder); scene.remove(this.blob); }
  only(name, fade = 0.25) {
    for (const [n, a] of Object.entries(this.act)) {
      if (n === name) { if (!a.isRunning() || a.getEffectiveWeight() < 1) { a.reset(); a.fadeIn(fade).play(); } }
      else if (n !== 'roll_up' && a.isRunning()) a.fadeOut(fade);
    }
  }
  roll(up, speed = 1) {
    const a = this.act.roll_up;
    this.rolled = up;
    if (up) {
      for (const n of ['idle', 'walk', 'ko_wiggle']) if (this.act[n].isRunning()) this.act[n].fadeOut(0.18 / speed);
      a.reset(); a.timeScale = speed; a.setEffectiveWeight(1); a.play();
    } else {
      a.paused = false; a.enabled = true; a.timeScale = -speed;
      if (a.time <= 0 || !a.isRunning()) { a.time = a.getClip().duration; }
      a.play();
      const back = () => { this.mixer.removeEventListener('finished', back); if (!this.rolled) { a.stop(); this.only(this.walking ? 'walk' : 'idle', 0.2); } };
      this.mixer.addEventListener('finished', back);
    }
  }
  update(dt) {
    this.mixer.update(dt);
    const p = new THREE.Vector3(); this.holder.getWorldPosition(p);
    const lift = Math.max(0, p.y);
    this.blob.position.x = p.x; this.blob.position.z = p.z;
    const s = 1 / (1 + lift * 30);
    this.blob.scale.set(s * (this.rolled ? 0.8 : 1.15), s * (this.rolled ? 0.95 : 1), 1);
    this.blob.material.opacity = 0.5 * s;
    if (this.glow) this.glow.intensity = 0.018 + 0.006 * Math.sin(performance.now() * 0.004);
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
function popIn(t) { t.holder.scale.setScalar(0.001); tween(0.35, (u) => t.holder.scale.setScalar(easeBack(u))); }

rollBtn.addEventListener('click', () => { if (!current || busy) return; current.roll(!current.rolled, 1.1); setButtons(); });
walkBtn.addEventListener('click', () => {
  if (!current || busy) return;
  current.walking = !current.walking;
  if (current.rolled) current.roll(false, 1.2); else current.only(current.walking ? 'walk' : 'idle');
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

// ---------------------------------------------------------------- little tween engine
const tweens = [];
function tween(dur, fn) { return new Promise((res) => tweens.push({ t: 0, dur, fn, res })); }
const wait = (s) => tween(s, () => {});
const ease = (u) => u * u * (3 - 2 * u), easeIn = (u) => u * u, easeOut = (u) => 1 - (1 - u) * (1 - u);
function easeBack(u) { const c = 1.9; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); }
const lerp = (a, b, u) => a + (b - a) * u;

// dust puffs at the hits
const puffs = [];
function dust(x, z, n = 9) {
  for (let i = 0; i < n; i++) {
    const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: dustTex, transparent: true, depthWrite: false, opacity: 0.8 }));
    const a = Math.random() * Math.PI * 2, sp = 0.03 + Math.random() * 0.05;
    m.position.set(x, 0.004, z); m.scale.setScalar(0.006 + Math.random() * 0.006);
    puffs.push({ m, v: new THREE.Vector3(Math.cos(a) * sp, 0.02 + Math.random() * 0.03, Math.sin(a) * sp * 0.6), life: 0 });
    scene.add(m);
  }
}

// ---------------------------------------------------------------- the battle
function setRoll(t, ang) {                       // roll the ball about its own centre
  const c = t.meta.ballC;
  t.pivot.position.set(c[0] - t.meta.cx, c[1], 0);
  t.content.position.set(-c[0], -c[1], 0);
  t.pivot.rotation.set(0, 0, ang);
}
function setFlip(t, ang, hop) {                  // over onto its back, about its long axis
  const h = t.meta.height * 0.5;
  t.pivot.position.set(0, h + hop, 0); t.content.position.set(-t.meta.cx, -h, 0);
  t.pivot.rotation.set(ang, 0, 0);
}
function resetPivot(t) { t.pivot.position.set(0, 0, 0); t.pivot.rotation.set(0, 0, 0); t.content.position.set(-t.meta.cx, 0, 0); }

async function battle() {
  if (busy || !current) return;
  if (lined.length) unline();
  busy = true; setButtons(); controls.autoRotate = false;
  const rid = rival.value && rival.value !== sel ? rival.value : defaultRival(sel);
  const A = current;
  const B = new Toy(TOYS.find((t) => t.id === rid), await load(rid));
  if (other) other.remove(scene);
  other = B; B.add(scene);
  if (A.rolled) { A.roll(false, 2); await wait(0.6); }
  A.walking = false; A.only('idle'); resetPivot(A); resetPivot(B);
  const xa = -0.07, xb = 0.07;
  A.holder.position.set(xa, 0, 0); A.holder.rotation.y = 0;
  B.holder.position.set(xb, 0, 0); B.holder.rotation.y = Math.PI;
  popIn(B);
  const t0 = controls.target.clone(), c0 = camera.position.clone();
  await tween(0.8, (u) => {
    const e = ease(u);
    controls.target.lerpVectors(t0, new THREE.Vector3(0, 0.014, 0), e);
    camera.position.lerpVectors(c0, new THREE.Vector3(0.012, 0.105, 0.29), e);
  });
  // the face-off: a wiggle each
  await tween(0.9, (u) => {
    B.holder.rotation.y = Math.PI + 0.22 * Math.sin(u * Math.PI * 4) * (1 - u);
    A.holder.position.y = 0.004 * Math.abs(Math.sin(u * Math.PI * 3));
  });
  A.holder.position.y = 0;
  // A charges
  A.only('walk', 0.1); A.act.walk.timeScale = 2.4;
  await tween(0.6, (u) => { A.holder.position.x = lerp(xa, -0.012, easeIn(u)); A.pivot.rotation.z = -0.08 * u; });
  dust(0.008, 0.0, 12);
  // B curls up as it is hit, and is knocked back rolling
  B.roll(true, 5); A.act.walk.timeScale = 1; A.only('idle', 0.15);
  const r = B.meta.ballR;
  let bx = xb;
  await tween(0.7, (u) => {
    const e = easeOut(u);
    const nx = lerp(xb, 0.15, e);
    if (u > 0.25) setRoll(B, (nx - 0.09) / r * 0.8);
    bx = nx;
    B.holder.position.x = nx;
    A.holder.position.x = lerp(-0.012, -0.03, e); A.pivot.rotation.z = -0.08 * (1 - e);
  });
  await wait(0.15);
  // it comes rolling back: the clash
  const bx0 = bx;
  await tween(0.55, (u) => {
    const nx = lerp(bx0, 0.012, easeIn(u)); B.holder.position.x = nx;
    setRoll(B, (nx - 0.09) / r * 0.8 + (bx0 - nx) / r);
  });
  dust(-0.01, 0.0, 14);
  // A is knocked over onto its back
  A.only('ko_wiggle', 0.1);
  const ax0 = A.holder.position.x;
  await tween(0.55, (u) => {
    A.holder.position.x = lerp(ax0, ax0 - 0.035, easeOut(u));
    setFlip(A, Math.PI * ease(Math.min(1, u * 1.2)), 0.025 * Math.sin(Math.PI * u));
    const nx = lerp(0.012, 0.04, easeOut(u)); const prev = B.holder.position.x; B.holder.position.x = nx;
    B.pivot.rotation.z -= (nx - prev) / r;
  });
  dust(ax0 - 0.035, 0.0, 8);
  // B unrolls and hops for joy while A wiggles on its back
  await wait(0.35);
  resetPivot(B); B.roll(false, 2.2);
  await wait(0.7);
  for (let k = 0; k < 3; k++) {
    await tween(0.36, (u) => { B.holder.position.y = 0.022 * Math.sin(Math.PI * u); B.pivot.rotation.z = 0.12 * Math.sin(Math.PI * u); });
  }
  B.holder.position.y = 0; B.pivot.rotation.z = 0;
  await tween(0.6, (u) => { B.holder.rotation.y = Math.PI + 0.3 * Math.sin(u * Math.PI * 2); });
  await wait(1.2);
  // tidy up: A back on its feet
  await tween(0.5, (u) => setFlip(A, Math.PI * (1 - ease(u)), 0.02 * Math.sin(Math.PI * u)));
  resetPivot(A); A.only('idle');
  busy = false; setButtons();
}

// ---------------------------------------------------------------- loop
const clock = new THREE.Clock();
function frame() {
  const dt = Math.min(clock.getDelta(), 0.05);
  for (let i = tweens.length - 1; i >= 0; i--) {
    const tw = tweens[i]; tw.t += dt; const u = Math.min(1, tw.t / tw.dur); tw.fn(u);
    if (u >= 1) { tweens.splice(i, 1); tw.res(); }
  }
  for (let i = puffs.length - 1; i >= 0; i--) {
    const p = puffs[i]; p.life += dt; p.v.y -= 0.05 * dt; p.m.position.addScaledVector(p.v, dt);
    p.v.multiplyScalar(0.96); p.m.material.opacity = Math.max(0, 0.8 * (1 - p.life / 0.9)); p.m.scale.multiplyScalar(1 + dt * 1.2);
    if (p.life > 0.9) { scene.remove(p.m); puffs.splice(i, 1); }
  }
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
    html = PAGE.replace('__TOYS__', json.dumps(toys)).replace('__GLB__', json.dumps(glb))
    os.makedirs(os.path.dirname(out_html), exist_ok=True)
    with open(out_html, 'w') as fh:
        fh.write(html)
    return len(html.encode())
