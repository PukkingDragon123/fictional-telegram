// [v35 artpx] Painted buildings: a pixel size between sharp and the plants', and a pixel outline.
//
// The plants, trees, flowers and rocks are sprites at 24 texels per world unit, so when the camera
// zooms in their pixels grow with them, and they carry dark outlines. The painted Blender buildings
// are real geometry with fine textures, so up close they would stay sharp at screen resolution.
// This pass draws every painted mesh into its own target whose pixel is `ART.px` world units on
// screen (half a sprite texel; never finer than the low-res pixel), on a grid locked to the world
// (no crawl while panning), then copies it into the main target with its depth, adding a one-pixel
// outline around each silhouette (the object's own colour, richer and darker) and a softer inner
// line where a nearer part overlaps (an awning over a counter, a roof over a wall).
//
// Order each frame (PixelRenderer.render):
//   1. art pass: painted meshes only (camera layer ART.layer), into `rt` at 1/k resolution. It
//      reuses the shadow map from the previous frame's main pass (one frame of lag, unseen).
//   2. clear the main target, copy the art pass in (colour + depth + outline, k x k pixels).
//   3. main pass without clearing: the painted meshes swap to a twin that draws nothing but still
//      casts the same shadows, so the shadow map stays whole.
// It runs at every zoom (k = 1 at the default zoom: same pixels, plus the outline).
import * as THREE from 'three';

export const ART = {
  px: 1 / 48, // world units per art pixel on screen: half a sprite texel (between sharp and the plants' chunky pixels)
  layer: 7, // painted meshes are on layer 0 (everything else, raycasts, shadows) and this one
  on: true, // ?artpx=0 turns it off
  roots: new Set(),
};
try { if (new URLSearchParams(location.search).get('artpx') === '0') ART.on = false; } catch (e) { /* no location */ }

/** a painted model instance: its painted meshes join the art pass (called for every clone) */
export function artRegister(root) {
  let n = 0;
  root.traverse((o) => { if (o.isMesh && o.userData.painted) { o.layers.enable(ART.layer); n++; } });
  if (n) { root.userData.artMeshes = null; root.userData.artOut = 0; ART.roots.add(root); }
}

const hideTwins = new WeakMap();
const HIDE_VERT = 'void main() { gl_Position = vec4(0.0, 0.0, 2.0, 1.0); }'; // outside the clip volume: no fragments
const HIDE_FRAG = 'void main() { gl_FragColor = vec4(0.0); }';
// draws nothing in the main pass, but the shadow pass builds its depth material from these fields
function hideTwin(m) {
  let t = hideTwins.get(m);
  if (t) return t;
  t = new THREE.ShaderMaterial({ vertexShader: HIDE_VERT, fragmentShader: HIDE_FRAG, depthWrite: false, colorWrite: false });
  t.map = m.map || null;
  t.alphaTest = m.alphaTest || 0;
  t.side = m.side;
  t.shadowSide = m.shadowSide;
  t.name = (m.name || 'painted') + '|artHide';
  hideTwins.set(m, t);
  return t;
}

const COPY_FRAG = /* glsl */ `
uniform sampler2D tArt;
uniform sampler2D tArtDepth;
uniform vec2 off; // main-target px -> art-target px: floor((fragCoord + off) / k)
uniform float k;
uniform float crease; // depth step (0..1 units) that draws an inner line
uniform vec3 lineTint; // the outline: the object's own colour, richer and darker (never flat black)
uniform vec3 creaseTint;
vec3 shade(vec3 c, float sat, vec3 k) { float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); return max(mix(vec3(l), c, sat), 0.0) * k; }
uniform float bias;
ivec2 lim;
float D(ivec2 q) { return texelFetch(tArtDepth, clamp(q, ivec2(0), lim), 0).r; }
vec3 C(ivec2 q) { return texelFetch(tArt, clamp(q, ivec2(0), lim), 0).rgb; }
void main() {
  lim = textureSize(tArtDepth, 0) - 1;
  ivec2 p = ivec2(floor((gl_FragCoord.xy + off) / k));
  float d = D(p);
  ivec2 q0 = p + ivec2(1, 0), q1 = p - ivec2(1, 0), q2 = p + ivec2(0, 1), q3 = p - ivec2(0, 1);
  float d0 = D(q0), d1 = D(q1), d2 = D(q2), d3 = D(q3);
  if (d < 1.0) {
    vec3 c = C(p);
    // an inner line just behind the edge of a nearer part (an awning over the counter, a roof over a wall)
    float dn = min(min(d0, d1), min(d2, d3));
    if (d - dn > crease) c = shade(c, 1.15, creaseTint);
    gl_FragColor = vec4(c, 1.0);
    gl_FragDepth = d;
    return;
  }
  // the outline: one art pixel around the silhouette (4 neighbours: clean pixel-art corners)
  float dn = d0; ivec2 qn = q0;
  if (d1 < dn) { dn = d1; qn = q1; }
  if (d2 < dn) { dn = d2; qn = q2; }
  if (d3 < dn) { dn = d3; qn = q3; }
  if (dn >= 1.0) discard;
  gl_FragColor = vec4(shade(C(qn), 1.4, lineTint), 1.0);
  gl_FragDepth = max(0.0, dn - bias);
}`;
const COPY_VERT = 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }';

const _R = new THREE.Vector3(), _U = new THREE.Vector3(), _cc = new THREE.Color();

export class ArtPass {
  constructor() {
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 260);
    this.cam.layers.set(ART.layer);
    this.rt = null;
    this.k = 1;
    this.frame = 0;
    this.lights = [];
    this.swapped = [];
    this.active = [];
    this.mat = new THREE.ShaderMaterial({
      vertexShader: COPY_VERT, fragmentShader: COPY_FRAG,
      uniforms: {
        tArt: { value: null }, tArtDepth: { value: null }, off: { value: new THREE.Vector2() }, k: { value: 1 },
        crease: { value: 0.001 }, bias: { value: 0.0002 },
        lineTint: { value: new THREE.Vector3(0.34, 0.33, 0.35) }, creaseTint: { value: new THREE.Vector3(0.6, 0.58, 0.62) },
      },
      depthTest: true, depthFunc: THREE.AlwaysDepth, depthWrite: true, blending: THREE.NoBlending, // (depth only writes with the test on)
    });
    this.fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat);
    this.quad.frustumCulled = false;
    this.scene = new THREE.Scene();
    this.scene.add(this.quad);
  }

  /** art pixel size in low-res pixels at this zoom (0 = off; 1 = the low-res pixel itself, still outlined) */
  factor(wupp) {
    if (!ART.on || !ART.roots.size || !(wupp > 0)) return 0;
    return Math.max(1, Math.min(16, Math.round(ART.px / wupp)));
  }

  // the painted roots that are in this scene right now (others are skipped; detached ones dropped after a while)
  *live(scene) {
    for (const root of ART.roots) {
      let p = root;
      while (p.parent) p = p.parent;
      if (p !== scene) {
        // another scene (a dive, a menu stage) keeps it; only a root cut loose for a long while is dropped
        if (!p.isScene && ++root.userData.artOut > 900) ART.roots.delete(root);
        else if (p.isScene) root.userData.artOut = 0;
        continue;
      }
      root.userData.artOut = 0;
      if (!root.userData.artMeshes || (this.frame + root.id) % 240 === 0) {
        const list = [];
        root.traverse((o) => { if (o.isMesh && o.userData.painted) { o.layers.enable(ART.layer); list.push(o); } });
        root.userData.artMeshes = list;
      }
      yield root;
    }
  }

  /**
   * 1 + 2: the art pass and the copy into `mainRT`. Returns false (nothing done) when k is 1.
   * `cam` is the snapped main camera (cameraRig.update), `w` its world units per low-res pixel.
   */
  before(r, scene, cam, w, mainRT) {
    this.frame++;
    const k = this.factor(w);
    this.k = k;
    if (!k) return false;
    // lights must be on the art layer to light it (refreshed now and then: lamps come and go)
    if (this.frame % 60 === 1 || !this.lights.length) {
      this.lights.length = 0;
      scene.traverse((o) => { if (o.isLight) { o.layers.enable(ART.layer); this.lights.push(o); } });
    }
    // the art camera: same eye, frustum snapped outward to whole art pixels on a world-locked grid
    const A = k * w;
    const e = cam.matrixWorld.elements;
    _R.set(e[0], e[1], e[2]);
    _U.set(e[4], e[5], e[6]);
    const cr = cam.position.dot(_R), cu = cam.position.dot(_U);
    const l0 = cr + cam.left, b0 = cu + cam.bottom;
    const lA = Math.floor(l0 / A + 1e-6) * A, bA = Math.floor(b0 / A + 1e-6) * A;
    const nW = Math.ceil((cr + cam.right - lA) / A - 1e-6) + 1;
    const nH = Math.ceil((cu + cam.top - bA) / A - 1e-6) + 1;
    if (!this.rt || this.rt.width !== nW || this.rt.height !== nH) {
      this.rt?.depthTexture?.dispose();
      this.rt?.dispose();
      const dt = new THREE.DepthTexture(nW, nH);
      dt.type = THREE.UnsignedIntType;
      dt.minFilter = dt.magFilter = THREE.NearestFilter;
      this.rt = new THREE.WebGLRenderTarget(nW, nH, {
        type: mainRT.texture.type, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter,
        generateMipmaps: false, depthBuffer: true, depthTexture: dt,
      });
    }
    const c = this.cam;
    c.position.copy(cam.position);
    c.quaternion.copy(cam.quaternion);
    c.near = cam.near; c.far = cam.far;
    c.left = lA - cr; c.right = c.left + nW * A;
    c.bottom = bA - cu; c.top = c.bottom + nH * A;
    c.updateProjectionMatrix();
    c.updateMatrixWorld(true);

    const bg = scene.background;
    r.getClearColor(_cc);
    const ca = r.getClearAlpha();
    const au = r.shadowMap.autoUpdate;
    // the meshes that still wear a painted material (a build ghost or other override stays in the main pass)
    const act = this.active;
    act.length = 0;
    for (const root of this.live(scene)) {
      for (const o of root.userData.artMeshes) {
        const m = o.material;
        if (m && !Array.isArray(m) && typeof m.userData?.painted === 'string') { o.layers.enable(ART.layer); act.push(o); } else o.layers.disable(ART.layer);
      }
    }
    if (!act.length) { r.setRenderTarget(mainRT); return false; }
    try {
      scene.background = null;
      r.shadowMap.autoUpdate = false; // the main pass draws the shadow map; reuse last frame's
      r.setClearColor(0x000000, 0);
      r.setRenderTarget(this.rt);
      r.clear(true, true, true);
      r.render(scene, c);
    } finally {
      scene.background = bg;
      r.shadowMap.autoUpdate = au;
      r.setClearColor(_cc, ca);
    }
    // clear the main target as its own pass would (background colour), then copy the art in
    r.setRenderTarget(mainRT);
    if (bg && bg.isColor) r.setClearColor(bg, 1);
    r.clear(true, true, true);
    if (bg && bg.isColor) r.setClearColor(_cc, ca);
    const u = this.mat.uniforms;
    u.tArt.value = this.rt.texture;
    u.tArtDepth.value = this.rt.depthTexture;
    u.k.value = k;
    u.crease.value = 0.12 / Math.max(1, c.far - c.near); // 0.12 world units in front
    u.bias.value = 0.02 / Math.max(1, c.far - c.near);
    // main px x covers [l0 + x w, ...); art px i covers [lA + i A, ...): i = floor((x + (l0 - lA) / w) / k)
    u.off.value.set(Math.round(((l0 - lA) / w) * 2) / 2, Math.round(((b0 - bA) / w) * 2) / 2);
    const ac = r.autoClear;
    r.autoClear = false;
    try { r.render(this.scene, this.fsCam); } finally { r.autoClear = ac; }
    return true;
  }

  /** 3: around the main pass: painted meshes draw nothing but still cast shadows; no clearing */
  hide(r) {
    const s = this.swapped;
    s.length = 0;
    for (const o of this.active) {
      const m = o.material;
      o.material = hideTwin(m);
      s.push(o, m);
    }
    this._ac = [r.autoClear, r.autoClearColor, r.autoClearDepth, r.autoClearStencil];
    r.autoClear = false; r.autoClearColor = false; r.autoClearDepth = false; r.autoClearStencil = false;
  }

  restore(r) {
    const s = this.swapped;
    for (let i = 0; i < s.length; i += 2) s[i].material = s[i + 1];
    s.length = 0;
    if (this._ac) { [r.autoClear, r.autoClearColor, r.autoClearDepth, r.autoClearStencil] = this._ac; this._ac = null; }
  }
}
