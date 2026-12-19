// [v37 lake] Little effects of the iso lake view (DiveLife with lake: true):
//   Shadows   hard dithered shadows on the bed for every fish, lily pad, the turtle, the loon, Old
//             Whiskers and the water striders' dimples. Hand-painted top-view masks (1 texel =
//             0.05 units), placed where the sun ray through the caster lands (LW.uSun x height),
//             turned to the caster's heading and tilted to the bed. Drawn as a multiply (no depth
//             write, no ink outline); the outer texel ring is a lighter penumbra tone; casters high
//             above the bed throw a smaller, paler shadow (two solid tones, never a checker).
//   Puffs     3-frame dithered silt puffs (a tap on the sand, a catfish brushing the bed, the crayfish)
//   Rings     texel-snapped 1-texel rings growing on the surface (a tapped pad, a strider's hop)
//   Striders  water striders skating on the surface, their six dimple shadows sliding over the caustics
import * as THREE from 'three';
import { pixTex } from '../../entities/critterKit.js';
import { LW, LAKE_FRAG_HEAD, glc } from '../../entities/lake/lakeWater.js';

const { sin, cos, floor, max, min, abs, hypot, PI, atan2, sqrt } = Math;
const TX = 0.025; // [v37 lake] (fixer) one mask texel = one screen pixel at the default zoom (was 0.05: two)

// [v37 lake] (fixer) Scale2x (EPX): every mask is drawn at twice its painted resolution with the stair steps
// rounded off, so the shadows keep their size and shape but sit on the same 1 px grid as the bed
function scale2x(rows) {
  const h = rows.length, w = rows[0].length, out = [];
  const at = (i, j) => (i >= 0 && j >= 0 && i < w && j < h ? rows[j][i] : '0');
  for (let j = 0; j < h; j++) {
    let r0 = '', r1 = '';
    for (let i = 0; i < w; i++) {
      const E = at(i, j), B = at(i, j - 1), D = at(i - 1, j), F = at(i + 1, j), H = at(i, j + 1);
      r0 += (D === B && B !== F && D !== H ? D : E) + (B === F && B !== D && F !== H ? F : E);
      r1 += (D === H && D !== B && H !== F ? D : E) + (H === F && D !== H && B !== F ? F : E);
    }
    out.push(r0, r1);
  }
  return out;
}

// ------------------------------------------------------------------ the masks
// each mask: a grid of 0 (clear) / 1 (shadow); the outline ring is found automatically.
// 'b' marks a bright rim (the striders' dimples focus light round their edge)
function ellipseFish(L, W, tail = 'fork') {
  const rows = [];
  const H = W + 2;
  for (let y = 0; y < H; y++) {
    let r = '';
    for (let x = 0; x < L; x++) {
      const u = x / (L - 1); // 0 tail .. 1 head
      const cy = (H - 1) / 2, dy = abs(y - cy);
      let on = false;
      if (u > 0.2) {
        const t = (u - 0.2) / 0.8;
        const hw = (W / 2) * Math.pow(sin(PI * (0.08 + 0.86 * t)), 0.7) + 0.2;
        on = dy <= hw;
      } else {
        // the tail: a fork (two lobes) or a fan
        const t = u / 0.2; // 0 tip .. 1 root
        const spread = (1 - t) * (H / 2) + 0.4;
        on = dy <= spread && (tail !== 'fork' || dy >= (1 - t) * (H / 2) * 0.45 || t > 0.7);
        if (t > 0.75 && dy > 0.8) on = false;
      }
      r += on ? '1' : '0';
    }
    rows.push(r);
  }
  return rows;
}
function disc(R, notch = false) {
  const rows = [];
  const n = R * 2 + 1;
  for (let y = 0; y < n; y++) {
    let r = '';
    for (let x = 0; x < n; x++) {
      const dx = x - R, dy = y - R, d = hypot(dx, dy);
      let on = d <= R + 0.3;
      if (notch && d > 1.2 && abs(atan2(dy, dx)) < 0.24) on = false; // the lily pad's notch
      r += on ? '1' : '0';
    }
    rows.push(r);
  }
  return rows;
}
const TURTLE = [
  '.......11.......',
  '......1111......',
  '..1...1111...1..',
  '..11.1111111.11.',
  '...1111111111...',
  '..111111111111..',
  '..111111111111..',
  '.11111111111111.',
  '.11111111111111.',
  '.11111111111111.',
  '..111111111111..',
  '..111111111111..',
  '...1111111111...',
  '..11.1111111.11.',
  '..1...11111..1..',
  '.......11.......',
];
const LOON = [
  '.........1111.............',
  '........111111............',
  '...1....1111111...........',
  '..111.11111111111.........',
  '.1111111111111111111111...',
  '111111111111111111111111111',
  '.1111111111111111111111...',
  '..111.11111111111.........',
  '...1....1111111...........',
  '........111111............',
];
function catfishMask() {
  // Old Whiskers from above: a broad flat head, whisker barbels, a long body and a forked tail
  const L = 58, H = 16, rows = [];
  for (let y = 0; y < H; y++) {
    let r = '';
    for (let x = 0; x < L; x++) {
      const u = x / (L - 1), cy = (H - 1) / 2, dy = abs(y - cy);
      let on = false;
      if (u > 0.16) { const t = (u - 0.16) / 0.84; on = dy <= 2.2 + t * 3.6 * (t > 0.85 ? (1 - (t - 0.85) * 3.5) : 1); }
      else { const t = u / 0.16; on = dy <= (1 - t) * 7 + 0.6 && (dy >= (1 - t) * 3.5 || t > 0.7); }
      // barbels: long thin lines off the snout
      if (u > 0.9 && (abs(y - 1 - (x - L * 0.9) * 0.2) < 0.6 || abs(y - (H - 2) + (x - L * 0.9) * 0.2) < 0.6)) on = true;
      r += on ? '1' : '0';
    }
    rows.push(r);
  }
  return rows;
}
const DIMPLES = (() => {
  // six round dimples in a flower round the strider's body, each a dark core with a bright rim
  const n = 17, c = 8, rows = Array.from({ length: n }, () => Array(n).fill('0'));
  for (let k = 0; k < 6; k++) {
    const a = k / 6 * PI * 2 + 0.5, px = c + cos(a) * 5.5, py = c + sin(a) * 5.5;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const d = hypot(x - px, y - py);
      if (d <= 1.2) rows[y][x] = '1';
      else if (d <= 2.1 && rows[y][x] === '0') rows[y][x] = 'b';
    }
  }
  return rows.map((r) => r.join(''));
})();

const MASKS0 = {
  fishS: ellipseFish(10, 3), fishM: ellipseFish(13, 4), fishL: ellipseFish(30, 6), fishR: ellipseFish(13, 6, 'fan'),
  pad: disc(10, true), cork: disc(4), turtle: TURTLE.map((r) => r.replace(/\./g, '0')), loon: LOON.map((r) => r.replace(/\./g, '0').padEnd(27, '0')), // [v37 lake] (fix2) cork: the float's shadow
  whisk: catfishMask(), dimple: DIMPLES,
};
const MASKS = Object.fromEntries(Object.entries(MASKS0).map(([k, r]) => [k, scale2x(r)])); // [v37 lake] (fixer)
let ATLAS = null;
function maskAtlas() {
  if (ATLAS) return ATLAS;
  const pad = 2, rects = {};
  let x = 0, y = 0, rowH = 0;
  const W = 256; // [v37 lake] (fixer) the 2x masks
  for (const [k, rows] of Object.entries(MASKS)) {
    const w = rows[0].length, h = rows.length;
    if (x + w + pad > W) { x = 0; y += rowH + pad; rowH = 0; }
    rects[k] = { x, y, w, h };
    x += w + pad; rowH = max(rowH, h);
  }
  const H = y + rowH + pad;
  const cv = document.createElement('canvas');
  cv.width = W; cv.height = H;
  const ctx = cv.getContext('2d');
  const img = ctx.createImageData(W, H);
  for (const [k, rows] of Object.entries(MASKS)) {
    const R = rects[k], w = R.w, h = R.h;
    const at = (i, j) => (i >= 0 && j >= 0 && i < w && j < h ? rows[j][i] : '0');
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const ch = at(i, j);
      if (ch === '0') continue;
      const p = ((R.y + j) * W + R.x + i) * 4;
      if (ch === 'b') { img.data[p + 2] = 255; img.data[p + 3] = 255; continue; }
      const edge = at(i - 1, j) !== '1' || at(i + 1, j) !== '1' || at(i, j - 1) !== '1' || at(i, j + 1) !== '1';
      img.data[p] = edge ? 0 : 255; img.data[p + 1] = edge ? 255 : 0; img.data[p + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = pixTex(cv);
  tex.colorSpace = THREE.NoColorSpace; // a data mask, not colour
  tex.flipY = false;
  tex.needsUpdate = true;
  ATLAS = { tex, rects, W, H };
  return ATLAS;
}

const SH_VERT = /* glsl */ `
attribute vec4 aRect;
attribute float aHigh;
varying vec2 vT;
varying float vHigh;
varying vec3 vWp;
varying vec2 vUv0;
void main() {
  vT = aRect.xy + vec2(uv.x, 1.0 - uv.y) * aRect.zw;
  vHigh = aHigh;
  vUv0 = uv;
  vWp = (modelMatrix * instanceMatrix * vec4(position, 1.0)).xyz; // [v37 lake] (fix2)
  gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0);
}`;
const SH_FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
uniform sampler2D uMask;
uniform vec2 uMaskSize;
varying vec2 vT;
varying float vHigh;
varying vec3 vWp;
varying vec2 vUv0;
float shB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
float shBay(vec2 a) { return shB(0.5 * a) * 0.25 + shB(a); }
void main() {
  vec2 t = floor(vT) + 0.5;
  vec4 m = texture2D(uMask, t / uMaskSize);
  if (m.a < 0.5) discard;
  vec3 c;
  if (vHigh > 1.5) {
    // [v37 lake] (fix2) a lily pad's shade: lighter than a fish's, a dithered penumbra round it, and the caustic net
    // still dappling through it at half strength (a flat olive disc read as a dirt stain on the bed)
    float r = length(vUv0 - 0.5) * 2.0;
    if (r > 0.8 && mod(floor(gl_FragCoord.x) + floor(gl_FragCoord.y), 2.0) < 0.5) discard;
    vec2 P = floor((vWp.xz + uSun * max(uSurf - vWp.y, 0.0)) / 0.025) * 0.025 + 0.0125;
    float e = lwCaus(P, uTime);
    float wv = lwVN(P * 0.9 + vec2(uTime * 0.16, -uTime * 0.11));
    bool dap = e < max(0.0, wv - 0.28) * 0.06 * 0.7;
    c = r > 0.8 ? ${glc('#b4c4cc')} : dap ? ${glc('#d0dcd8')} : ${glc('#8a9cae')};
    gl_FragColor = vec4(c, 1.0);
    return;
  }
  // [v37 lake] (fixer) two solid tones, no checker: a core and a lighter penumbra ring (the 50% checker and the
  // half-covered high shadows read as screen-door camo on the bed)
  if (m.b > 0.5) c = vec3(1.22, 1.2, 1.14); // a bright rim
  else if (vHigh > 0.5) c = m.g > 0.5 ? ${glc('#c4d0d4')} : ${glc('#9cb0bc')}; // high above the bed: a pale shadow
  else c = m.g > 0.5 ? ${glc('#98acb8')} : ${glc('#6a7e96')};
  gl_FragColor = vec4(c, 1.0);
}`;

export class Shadows {
  constructor(parent, bedH, { max: N = 128, UW = null } = {}) { // [v37 lake] (fix2) UW: the pads' dappled caustics
    const A = maskAtlas();
    this.A = A;
    this.bedH = bedH;
    this.N = N;
    const g = new THREE.PlaneGeometry(1, 1);
    g.rotateX(-PI / 2);
    this.rect = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4);
    this.high = new THREE.InstancedBufferAttribute(new Float32Array(N), 1);
    g.setAttribute('aRect', this.rect);
    g.setAttribute('aHigh', this.high);
    this.geo = g;
    this.mat = new THREE.ShaderMaterial({
      vertexShader: SH_VERT, fragmentShader: SH_FRAG,
      uniforms: { uMask: { value: A.tex }, uMaskSize: { value: new THREE.Vector2(A.W, A.H) }, uTime: UW?.uTime || { value: 0 }, uSurf: UW?.uSurf || { value: 6 }, uCur: LW.uCur, uSun: LW.uSun },
      transparent: true, depthWrite: false, depthTest: true,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor,
      polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    });
    this.mesh = new THREE.InstancedMesh(g, this.mat, N);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 4;
    this.mesh.count = 0;
    parent.add(this.mesh);
    this.n = 0;
    this._m = new THREE.Matrix4();
    this._x = new THREE.Vector3(); this._y = new THREE.Vector3(); this._z = new THREE.Vector3();
  }
  begin() { this.n = 0; }
  /** a caster: mask name, world point, heading (rad, +x forward), length in world units (0 = the mask's own size) */
  add(mask, x, y, z, heading, len = 0) {
    if (this.n >= this.N) return;
    const R = this.A.rects[mask];
    if (!R) return;
    const sun = LW.uSun.value, bedH = this.bedH;
    let by = bedH(x, z);
    const h = y - by;
    if (h < -0.2) return;
    const sx = x + sun.x * max(0, h), sz = z + sun.y * max(0, h);
    by = bedH(sx, sz);
    const hi = h > 2.5;
    // the bed's normal under the shadow (two taps each way)
    const dx = bedH(sx + 0.2, sz) - bedH(sx - 0.2, sz), dz = bedH(sx, sz + 0.2) - bedH(sx, sz - 0.2);
    const ny = this._y.set(-dx / 0.4, 1, -dz / 0.4).normalize();
    if (ny.y < 0.6) return;
    const fx = this._x.set(cos(heading), 0, sin(heading));
    fx.addScaledVector(ny, -fx.dot(ny)).normalize();
    const fz = this._z.crossVectors(fx, ny);
    let w = R.w * TX, d = R.h * TX;
    if (len > 0) { const k = len / w; w *= k; d *= k; }
    if (hi) { w *= 0.75; d *= 0.75; }
    const e = this._m.elements;
    e[0] = fx.x * w; e[1] = fx.y * w; e[2] = fx.z * w; e[3] = 0;
    e[4] = ny.x; e[5] = ny.y; e[6] = ny.z; e[7] = 0;
    e[8] = fz.x * d; e[9] = fz.y * d; e[10] = fz.z * d; e[11] = 0;
    e[12] = sx; e[13] = by + 0.03; e[14] = sz; e[15] = 1;
    const i = this.n++;
    this.mesh.setMatrixAt(i, this._m);
    this.rect.array.set([R.x, R.y, R.w, R.h], i * 4);
    this.high.array[i] = mask === 'pad' ? 2 : hi ? 1 : 0; // [v37 lake] (fix2) 2: a lily pad (dappled shade)
  }
  end() {
    this.mesh.count = this.n;
    this.mesh.instanceMatrix.needsUpdate = true;
    this.rect.needsUpdate = true;
    this.high.needsUpdate = true;
  }
  dispose() { this.mesh.removeFromParent(); this.geo.dispose(); this.mat.dispose(); this.mesh.dispose?.(); }
}

// ------------------------------------------------------------------ silt puffs (3 frames)
const PUFF_FR = [[5, 4], [9, 6], [13, 8]];
const PUFF_VERT = /* glsl */ `
attribute float aFrame;
varying vec2 vUv;
varying float vFrame;
varying vec3 vWp;
void main() {
  vec4 c = modelViewMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
  float w = aFrame < 0.5 ? 10.0 : aFrame < 1.5 ? 18.0 : 26.0; // [v37 lake] (fixer) twice the texels at half the size
  float h = aFrame < 0.5 ? 8.0 : aFrame < 1.5 ? 12.0 : 16.0;
  c.xy += position.xy * vec2(w, h) * 0.025;
  vUv = uv * vec2(w, h);
  vFrame = aFrame;
  vWp = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  gl_Position = projectionMatrix * c;
}`;
const PUFF_FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
varying vec2 vUv;
varying float vFrame;
varying vec3 vWp;
void main() {
  if (vFrame < -0.5) discard;
  float w = vFrame < 0.5 ? 10.0 : vFrame < 1.5 ? 18.0 : 26.0;
  float h = vFrame < 0.5 ? 8.0 : vFrame < 1.5 ? 12.0 : 16.0;
  vec2 t = floor(vUv);
  vec2 q = (t + 0.5 - vec2(w, h) * 0.5) / (vec2(w, h) * 0.5);
  float r = length(q) + (lwHash(t + vFrame * 13.0) - 0.5) * 0.35;
  if (r > 1.0) discard;
  // [v37 lake] a cartoon silt cloud: a dark 1-texel rim, a pale lit crown, a shaded underside; the last frame
  // breaks up into a 50% checker as it settles (the earlier frames are solid, so the puff reads on dithered sand)
  if (vFrame > 1.5 && lwHash(floor(t / 2.0) + 7.0) < 0.5) discard; // [v37 lake] (fixer) breaks into crumbs, not a checker
  vec3 c = r > 0.78 ? ${glc('#7a6a4a')} : (q.y > 0.05 ? ${glc('#f4ead0')} : ${glc('#cdbd92')});
  c *= lwIrr(vec3(0.0, 1.0, 0.0), 1.0) * 1.15;
  c = lakeWater(c, vWp, vec3(0.0, 0.0, 1.0));
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;
export class Puffs {
  constructor(parent, UW, N = 12) {
    const g = new THREE.PlaneGeometry(1, 1);
    this.frame = new THREE.InstancedBufferAttribute(new Float32Array(N).fill(-1), 1);
    g.setAttribute('aFrame', this.frame);
    this.geo = g;
    this.mat = new THREE.ShaderMaterial({ vertexShader: PUFF_VERT, fragmentShader: PUFF_FRAG, uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCur: LW.uCur, uSun: LW.uSun } });
    this.mesh = new THREE.InstancedMesh(g, this.mat, N);
    this.mesh.frustumCulled = false;
    parent.add(this.mesh);
    this.list = Array.from({ length: N }, () => ({ t: -1, x: 0, y: 0, z: 0 }));
    this.N = N;
    this._m = new THREE.Matrix4();
    this.k = 0;
  }
  add(x, y, z) {
    const p = this.list[this.k++ % this.N];
    p.t = 0; p.x = x; p.y = y + 0.12; p.z = z;
  }
  update(dt) {
    let dirty = false;
    this.list.forEach((p, i) => {
      if (p.t < 0) { if (this.frame.array[i] !== -1) { this.frame.array[i] = -1; dirty = true; } return; }
      p.t += dt;
      const f = p.t < 0.16 ? 0 : p.t < 0.38 ? 1 : p.t < 0.7 ? 2 : -1;
      if (f < 0) p.t = -1;
      this.frame.array[i] = f;
      p.y += dt * 0.15;
      this._m.makeTranslation(p.x, p.y, p.z);
      this.mesh.setMatrixAt(i, this._m);
      dirty = true;
    });
    if (dirty) { this.frame.needsUpdate = true; this.mesh.instanceMatrix.needsUpdate = true; }
  }
  dispose() { this.mesh.removeFromParent(); this.geo.dispose(); this.mat.dispose(); this.mesh.dispose?.(); }
}

// ------------------------------------------------------------------ surface rings
const RING_VERT = /* glsl */ `
varying vec3 vWp;
void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWp = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const RING_FRAG = /* glsl */ `
uniform vec3 uC;
uniform float uT;
varying vec3 vWp;
float rgB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
float rgBay(vec2 a) { return rgB(0.5 * a) * 0.25 + rgB(a); }
void main() {
  vec2 p = floor(vWp.xz / 0.025) * 0.025 + 0.0125; // [v37 lake] (fixer) the 1 px grid
  float d = length(p - uC.xz);
  float k = clamp(uT / 0.8, 0.0, 1.0);
  float r1 = k * 0.9, r2 = max(0.0, (uT - 0.22) / 0.8) * 0.9;
  bool on = abs(d - r1) < 0.019 || (r2 > 0.05 && abs(d - r2) < 0.019); // [v37 lake] a closed 1-texel ring
  if (!on) discard;
  float cover = k < 0.55 ? 1.0 : k < 0.8 ? 0.66 : 0.4; // three dithered fade steps
  if (rgBay(gl_FragCoord.xy) >= cover) discard;
  gl_FragColor = vec4(${glc('#d8f4f0')}, 1.0);
  #include <colorspace_fragment>
}`;
export class Rings {
  constructor(parent, SURF, N = 6) {
    this.list = [];
    const g = new THREE.PlaneGeometry(2.2, 2.2);
    g.rotateX(-PI / 2);
    this.geo = g;
    for (let i = 0; i < N; i++) {
      const mat = new THREE.ShaderMaterial({ vertexShader: RING_VERT, fragmentShader: RING_FRAG, uniforms: { uC: { value: new THREE.Vector3() }, uT: { value: 9 } }, depthWrite: false });
      const m = new THREE.Mesh(g, mat);
      m.visible = false;
      m.renderOrder = 10;
      m.position.y = SURF + 0.06;
      parent.add(m);
      this.list.push({ m, t: 9 });
    }
    this.k = 0;
  }
  add(x, z) {
    const r = this.list[this.k++ % this.list.length];
    r.t = 0; r.m.visible = true;
    r.m.position.x = x; r.m.position.z = z;
    r.m.material.uniforms.uC.value.set(x, 0, z);
  }
  update(dt) {
    for (const r of this.list) {
      if (!r.m.visible) continue;
      r.t += dt;
      r.m.material.uniforms.uT.value = r.t;
      if (r.t > 1.05) r.m.visible = false;
    }
  }
  dispose() { for (const r of this.list) { r.m.removeFromParent(); r.m.material.dispose(); } this.geo.dispose(); }
}

// ------------------------------------------------------------------ water striders
const STRIDER = [
  '.k.........k.',
  '..k.......k..',
  '...k.....k...',
  '....k...k....',
  '.....kHk.....',
  'kkkkkkBkkkkkk',
  '.....kBk.....',
  '....k.B.k....',
  '...k..B..k...',
  '..k...k...k..',
  '.k.........k.',
];
let STR_MAT = null;
function striderMat() {
  if (STR_MAT) return STR_MAT;
  const cv = document.createElement('canvas');
  cv.width = STRIDER[0].length * 2; cv.height = STRIDER.length * 2;
  const x = cv.getContext('2d');
  const P = { k: '#2a241c', B: '#4a3a26', H: '#6a5236' };
  // [v37 lake] (fixer) drawn at twice the texels (TX 0.025): a 2-px body, 1-px hair legs with a kink at the knee
  const line = (x0, y0, x1, y1, col) => { const n = Math.max(abs(x1 - x0), abs(y1 - y0)); x.fillStyle = col; for (let k = 0; k <= n; k++) x.fillRect(Math.round(x0 + (x1 - x0) * k / n), Math.round(y0 + (y1 - y0) * k / n), 1, 1); };
  const legs = [[11, 8, 6, 4, 2, 1], [11, 11, 5, 10, 0, 11], [11, 14, 6, 17, 2, 21]];
  for (const [ax, ay, kx, ky, tx, ty] of legs) for (const s of [1, -1]) {
    const m = (v) => (s > 0 ? v : 25 - v);
    line(m(ax), ay, m(kx), ky, P.k); line(m(kx), ky, m(tx), ty, P.k);
  }
  x.fillStyle = P.B; x.fillRect(12, 9, 2, 9);
  x.fillStyle = P.H; x.fillRect(12, 7, 2, 2);
  x.fillStyle = P.k; x.fillRect(12, 18, 2, 1); x.fillRect(11, 9, 1, 2); x.fillRect(14, 9, 1, 2);
  const tex = pixTex(cv);
  STR_MAT = new THREE.MeshBasicMaterial({ map: tex, alphaTest: 0.5, side: THREE.DoubleSide });
  return STR_MAT;
}
export class Striders {
  constructor(parent, SURF, bounds, n = 4) {
    const mat = striderMat();
    const g = new THREE.PlaneGeometry(STRIDER[0].length * 2 * TX, STRIDER.length * 2 * TX); // [v37 lake] (fixer) the 2x sprite
    g.rotateX(-PI / 2);
    this.geo = g;
    this.SURF = SURF;
    this.b = bounds;
    this.list = [];
    for (let i = 0; i < n; i++) {
      const m = new THREE.Mesh(g, mat);
      m.renderOrder = 11;
      parent.add(m);
      const x = bounds.x0 + Math.random() * (bounds.x1 - bounds.x0), z = bounds.z0 + Math.random() * (bounds.z1 - bounds.z0);
      this.list.push({ m, x, z, h: Math.random() * PI * 2, v: 0, t: Math.random() * 2, hop: 0, y: 0 });
    }
  }
  update(dt, hidden) {
    for (const s of this.list) {
      s.m.visible = !hidden;
      s.t -= dt;
      // skate: a quick glide, a pause, a turn
      if (s.t <= 0) { s.t = 0.6 + Math.random() * 1.6; s.v = 0.9 + Math.random() * 1.2; s.h += (Math.random() - 0.5) * 1.8; }
      s.v *= Math.exp(-dt * 3.2);
      s.x += cos(s.h) * s.v * dt; s.z += sin(s.h) * s.v * dt;
      if (s.x < this.b.x0 || s.x > this.b.x1) { s.h = PI - s.h; s.x = min(this.b.x1, max(this.b.x0, s.x)); }
      if (s.z < this.b.z0 || s.z > this.b.z1) { s.h = -s.h; s.z = min(this.b.z1, max(this.b.z0, s.z)); }
      if (s.hop > 0) { s.hop -= dt; }
      s.y = s.hop > 0 ? sin((1 - s.hop / 0.45) * PI) * 0.35 : 0;
      s.m.position.set(s.x, this.SURF + 0.07 + s.y, s.z);
      s.m.rotation.y = -s.h - PI / 2;
    }
  }
  /** the strider under a world xz point (taps) */
  near(x, z, r = 0.45) { let best = null, bd = r; for (const s of this.list) { const d = hypot(s.x - x, s.z - z); if (d < bd) { bd = d; best = s; } } return best; }
  hop(s) { s.hop = 0.45; s.v = 2.2; s.h += (Math.random() - 0.5) * 2; }
  dispose() { for (const s of this.list) s.m.removeFromParent(); this.geo.dispose(); }
}
void sqrt;
