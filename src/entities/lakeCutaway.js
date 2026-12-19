// [v36 lake] The iso underwater view of Loon Lake shows the dive diorama (diveScene.js) as a
// cut-out block of the lake, seen from the game's own isometric camera:
//   - the earth under the bed, cut open on all four sides: wet sand, silty clay, blue clay
//     with pebbles and shells, bedrock with cracks (drawn texel by texel, 0.05 units a texel)
//   - the water column on the sides: a pane of lake water in ordered-dither steps (you see
//     through it), a bright meniscus line at the top
//   - the surface on top: ripple crests and glints in dithered steps over clear water.
//     `cov` (0..1) fills it in solid, for the dip through the surface.
// No transparency blending and no depth writes for the water (the outline pass stays clean):
// every water pixel is either drawn or discarded by the 4x4 Bayer pattern on the low-res grid.
//
//   const C = buildLakeCutaway(sceneHandle);  C.group, C.setCov(k), C.dispose()
import * as THREE from 'three';
import { UW, SURF, X0, X1, Z0, Z1 } from './diveScene.js';
import { LW, LAKE_UNIFORM_DECL, LAKE_FUNCS, glc } from './lake/lakeWater.js'; // [v37 lake]

const FLOOR = -7.6; // the bottom of the cut block (world y)
const STEP = 0.25; // wall columns along the edge

const BAYER = /* glsl */ `
float lcB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
float lcBay(vec2 a) { return lcB(0.5 * a) * 0.25 + lcB(a); }
float lcHash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
`;

// ------------------------------------------------------------------ the earth walls
const EARTH_VERT = /* glsl */ `
attribute float aTop;
varying vec3 vP;
varying vec3 vN;
varying float vTop;
void main() {
  vP = (modelMatrix * vec4(position, 1.0)).xyz;
  vN = normal;
  vTop = aTop;
  gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0);
}`;
const EARTH_FRAG = /* glsl */ `
varying vec3 vP;
varying vec3 vN;
varying float vTop;
${BAYER}
void main() {
  // texel coords on the wall: along the edge and down
  float along = abs(vN.x) > 0.5 ? vP.z : vP.x;
  vec2 T = floor(vec2(along, vP.y) / 0.05);
  float n1 = lcHash(T);
  float d = vTop - vP.y; // depth under the lake bed here
  float wob = sin(along * 1.3) * 0.12 + sin(along * 3.7 + 1.0) * 0.05 + (n1 - 0.5) * 0.06;
  float dd = d + wob;
  vec3 c;
  if (dd < 0.28) {
    // wet sand right under the bed, a lighter crust on top
    c = dd < 0.07 ? vec3(0.80, 0.70, 0.49) : (n1 > 0.55 ? vec3(0.62, 0.52, 0.34) : vec3(0.56, 0.46, 0.30));
  } else if (dd < 1.5) {
    // dark silty clay with root threads
    c = n1 > 0.7 ? vec3(0.33, 0.25, 0.18) : vec3(0.27, 0.20, 0.15);
    float root = step(0.93, lcHash(floor(vec2(along * 2.0, 0.0)))) * step(0.5, fract(vP.y * 3.0 + along));
    if (root > 0.5 && dd < 1.0) c = vec3(0.45, 0.33, 0.20);
  } else if (dd < 3.6) {
    // blue-grey clay, a pebble layer and old shells
    c = n1 > 0.6 ? vec3(0.36, 0.38, 0.40) : vec3(0.30, 0.32, 0.35);
    vec2 pc = floor(vec2(along, vP.y) / 0.15);
    float pb = lcHash(pc + 11.0);
    if (pb > 0.86) { vec2 f = fract(vec2(along, vP.y) / 0.15); c = f.y > 0.5 ? (f.x < 0.5 ? vec3(0.66, 0.62, 0.55) : vec3(0.52, 0.49, 0.44)) : vec3(0.34, 0.31, 0.28); }
    if (pb < 0.02) c = vec3(0.90, 0.86, 0.74); // a shell fleck
  } else {
    // bedrock: slabs of uneven height, split by wandering dark cracks, lit on their top lips
    float row = floor((vP.y + sin(along * 0.7) * 0.25) / 0.62);
    float ru = (vP.y + sin(along * 0.7) * 0.25) / 0.62 - row;
    float cw = 0.7 + lcHash(vec2(row, 3.0)) * 0.9;
    float cs = (along + lcHash(vec2(row, 9.0)) * 3.0 + sin(vP.y * 5.0 + row) * 0.08) / cw;
    float col = floor(cs), cu = cs - col;
    float bn = lcHash(vec2(col, row));
    c = bn > 0.66 ? vec3(0.27, 0.26, 0.30) : bn > 0.33 ? vec3(0.23, 0.23, 0.27) : vec3(0.20, 0.20, 0.24);
    if (n1 > 0.9) c += vec3(0.04);
    if (ru < 0.08 || cu < 0.05 * 0.9 / cw * 0.9) c = vec3(0.10, 0.10, 0.13);
    else if (ru > 0.88) c += vec3(0.07, 0.07, 0.06);
    float crack = abs(fract(along * 0.37 + vP.y * 0.9 + lcHash(vec2(col, row)) ) - 0.5);
    if (crack < 0.012 && bn > 0.5) c = vec3(0.12, 0.12, 0.15);
  }
  // the band lines between layers: one darker texel row
  if (abs(dd - 0.28) < 0.03 || abs(dd - 1.5) < 0.03 || abs(dd - 3.6) < 0.04) c *= 0.62;
  // light: the walls facing the sun get a step brighter, the others a step darker; the
  // bottom of the block sinks into the dark in dithered steps
  float lit = vN.x < -0.5 || vN.z > 0.5 ? 1.0 : 0.78;
  float fade = clamp((vP.y - ${FLOOR.toFixed(2)}) / 3.2, 0.0, 1.0);
  float fq = floor(fade * 3.0 + lcBay(gl_FragCoord.xy) * 0.95) / 3.0;
  c *= lit * mix(0.45, 1.0, fq);
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

// ------------------------------------------------------------------ the water panes on the sides
const PANE_VERT = /* glsl */ `
varying vec3 vP;
varying vec3 vN;
void main() {
  vP = (modelMatrix * vec4(position, 1.0)).xyz;
  vN = normal;
  gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0);
}`;
const PANE_FRAG = /* glsl */ `
uniform float uTime;
uniform float uSurf;
uniform float uCov;
varying vec3 vP;
varying vec3 vN;
${BAYER}
void main() {
  float th = lcBay(gl_FragCoord.xy);
  float along = abs(vN.x) > 0.5 ? vP.z : vP.x;
  float wave = sin(along * 1.6 + uTime * 1.3) * 0.05 + sin(along * 4.1 - uTime * 2.0) * 0.025;
  float top = uSurf + wave;
  if (vP.y > top + 0.02) discard;
  float dt = top - vP.y;
  vec3 c;
  // [v37 lake] looking in (uCov 0): the glass tank. Near walls: just the meniscus (2 texels) and
  // 1-texel corner posts, nothing over the lower screen. Far walls: an opaque tank back in 5 hard bands.
  if (uCov < 0.001) {
    float tq = floor(dt / 0.05);
    if (gl_FrontFacing) {
      if (tq < 0.5) c = ${glc('#e8fff4')};
      else if (tq < 1.5) c = ${glc('#8ad8d0')};
      else {
        float cx = abs(vN.x) > 0.5 ? min(abs(vP.z - ${Z0.toFixed(2)}), abs(vP.z - ${Z1.toFixed(2)})) : min(abs(vP.x - ${X0.toFixed(2)}), abs(vP.x - ${X1.toFixed(2)}));
        if (cx < 0.05) c = ${glc('#b8ece6')};
        else discard;
      }
    } else {
      float b = floor(dt / 1.3 + (th - 0.5) * 0.22);
      c = b < 0.5 ? ${glc('#78c8cc')} : b < 1.5 ? ${glc('#4fa0b0')} : b < 2.5 ? ${glc('#357a96')} : b < 3.5 ? ${glc('#22567a')} : ${glc('#12324a')};
      if (tq < 0.5) c = ${glc('#8ad8d0')};
    }
    gl_FragColor = vec4(c, 1.0);
    #include <colorspace_fragment>
    return;
  }
  if (!gl_FrontFacing) discard; // [v37 lake] the dip: as before (near walls only)
  if (dt < 0.07) { c = vec3(0.90, 0.98, 0.94); }            // the meniscus: a bright line
  else if (dt < 0.16) { c = vec3(0.47, 0.80, 0.86); }        // and the lit water just under it
  else {
    float k = clamp(dt / 6.5, 0.0, 1.0);
    float q = floor(k * 4.0 + th * 0.9) / 4.0;
    c = mix(vec3(0.24, 0.58, 0.68), vec3(0.08, 0.25, 0.36), q);
    // a few drifting lighter streaks
    float st = sin(vP.y * 7.0 + along * 0.8 - uTime * 0.6);
    if (st > 0.97 && th < 0.6) c = vec3(0.47, 0.80, 0.86);
    // screen door: about a quarter of the pixels, so the diorama shows through
    float cov = mix(0.24, 1.0, uCov);
    if (th >= cov) discard;
  }
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

// ------------------------------------------------------------------ the surface on top
const SURF_VERT = /* glsl */ `
varying vec3 vP;
void main() {
  vP = (modelMatrix * vec4(position, 1.0)).xyz;
  gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0);
}`;
const SURF_FRAG = /* glsl */ `
uniform float uTime;
uniform float uCov;
uniform float uSurf;
uniform sampler2D uBedH; // [v37 lake] the bed height (r), X0..X1 x Z0..Z1
${LAKE_UNIFORM_DECL}
${LAKE_FUNCS}
varying vec3 vP;
${BAYER}
void main() {
  float th = lcBay(gl_FragCoord.xy);
  vec2 p = vP.xz;
  // [v37 lake] looking in (uCov 0): no crest or shoulder lines at all, only single-texel sun glints
  // where the water is shallow and the caustic net below is bright
  if (uCov < 0.001) {
    vec2 cell = floor(p / 0.025); // [v37 lake] (fixer) one texel = one pixel; ~20 glints a frame, most of them caustic gold
    float gh = lcHash(cell + floor(uTime * 1.5) * 7.31);
    vec2 buv = (p - vec2(${X0.toFixed(2)}, ${Z0.toFixed(2)})) / vec2(${(X1 - X0).toFixed(2)}, ${(Z1 - Z0).toFixed(2)});
    float bh = texture2D(uBedH, buv).r;
    float wd = uSurf - bh;
    // [v37 lake] (fix2) over the shallows only: faint 1-texel ripple glints, broken gold dashes on slow wavy
    // crests drifting across (the sand read as dry mud with nothing over it)
    if (wd < 3.0) {
      vec2 cq = cell * 0.025;
      float cr = fract(dot(cq, vec2(0.83, 0.56)) / 0.95 + 0.18 * sin(dot(cq, vec2(-0.56, 0.83)) * 1.7 + uTime * 0.4) - uTime * 0.07);
      float dash = lcHash(floor((cell + vec2(floor(uTime * 0.6) * 3.0, 0.0)) / vec2(5.0, 3.0)));
      float fade = clamp((3.0 - wd) / 1.2, 0.0, 1.0);
      if (abs(cr - 0.5) < 0.0135 && dash < 0.34 * fade) {
        gl_FragColor = vec4(dash < 0.06 ? ${glc('#fff4c0')} : ${glc('#f0d88a')}, 1.0);
        #include <colorspace_fragment>
        return;
      }
    }
    if (gh < 1.0 - 0.0005) discard;
    if (wd > 6.0) discard;
    vec2 P = floor((cell * 0.025 + uSun * wd) / 0.025) * 0.025 + 0.0125;
    if (lwCaus(P, uTime) > 0.055) discard;
    gl_FragColor = vec4(gh > 1.0 - 0.000125 ? ${glc('#fffbe8')} : ${glc('#fff4c0')}, 1.0);
    #include <colorspace_fragment>
    return;
  }
  // ripple lines: two families of thin wavy crest lines drifting across the lake, broken into
  // dashes where the light catches them (a calm lake seen from above, not blobs)
  float ph1 = p.x * 0.9 + sin(p.y * 0.7 + uTime * 0.5) * 1.4 + sin(p.y * 1.9 - uTime * 0.7) * 0.6 + uTime * 0.8;
  float ph2 = p.y * 1.25 + sin(p.x * 0.6 - uTime * 0.4) * 1.2 + sin(p.x * 1.7 + uTime * 0.5) * 0.35 - uTime * 0.6;
  float f1 = fract(ph1 / 6.2832), f2 = fract(ph2 / 6.2832);
  float lit = step(0.42, fract(sin(dot(floor(p * vec2(0.9, 2.2) + uTime * 0.15), vec2(12.9898, 78.233))) * 43758.5453));
  float crest = max(step(f1, 0.022), step(f2, 0.018)) * lit;
  float shoulder = max(step(f1, 0.05) * step(0.022, f1), step(f2, 0.04) * step(0.018, f2)) * lit;
  float w = sin(ph1) + sin(ph2);
  // glints: single texels that flash
  float gl = step(0.9965, lcHash(floor(p / 0.05) + floor(uTime * 1.5) * 7.31));
  vec3 base = mix(vec3(0.18, 0.50, 0.63), vec3(0.24, 0.58, 0.70), step(0.0, w));
  vec3 c;
  float k = uCov;
  if (gl > 0.5 && k < 0.95) c = vec3(1.0, 0.99, 0.92);
  else if (crest > 0.5 && th < 0.62 + k * 0.38) c = vec3(0.78, 0.94, 0.95);
  else if (shoulder > 0.5 && th < 0.18 + k * 0.82) c = vec3(0.47, 0.80, 0.86);
  else if (th < k) c = base;
  else discard;
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

function earthGeometry(bedH) {
  const pos = [], nor = [], top = [], idx = [];
  const side = (ax, az, bx, bz, nx, nz) => {
    const len = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.round(len / STEP));
    for (let i = 0; i < n; i++) {
      const u0 = i / n, u1 = (i + 1) / n;
      const x0 = ax + (bx - ax) * u0, z0 = az + (bz - az) * u0, x1 = ax + (bx - ax) * u1, z1 = az + (bz - az) * u1;
      const t0 = bedH(x0, z0), t1 = bedH(x1, z1);
      const b = pos.length / 3;
      pos.push(x0, t0, z0, x1, t1, z1, x0, FLOOR, z0, x1, FLOOR, z1);
      for (let k = 0; k < 4; k++) nor.push(nx, 0, nz);
      top.push(t0, t1, t0, t1);
      idx.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
    }
  };
  side(X0, Z1, X1, Z1, 0, 1); // front (+z)
  side(X1, Z0, X0, Z0, 0, -1); // back (-z)
  side(X0, Z0, X0, Z1, -1, 0); // left (-x)
  side(X1, Z1, X1, Z0, 1, 0); // right (+x)
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('aTop', new THREE.Float32BufferAttribute(top, 1));
  g.setIndex(idx);
  // make sure the winding faces outward (front faces only are drawn)
  return g;
}

function paneGeometry(bedH) {
  const pos = [], nor = [], idx = [];
  const side = (ax, az, bx, bz, nx, nz) => {
    const len = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.round(len / STEP));
    for (let i = 0; i < n; i++) {
      const u0 = i / n, u1 = (i + 1) / n;
      const x0 = ax + (bx - ax) * u0, z0 = az + (bz - az) * u0, x1 = ax + (bx - ax) * u1, z1 = az + (bz - az) * u1;
      const b = pos.length / 3;
      pos.push(x0, SURF + 0.12, z0, x1, SURF + 0.12, z1, x0, bedH(x0, z0) - 0.02, z0, x1, bedH(x1, z1) - 0.02, z1);
      for (let k = 0; k < 4; k++) nor.push(nx, 0, nz);
      idx.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
    }
  };
  side(X0, Z1, X1, Z1, 0, 1);
  side(X1, Z0, X0, Z0, 0, -1);
  side(X0, Z0, X0, Z1, -1, 0);
  side(X1, Z1, X1, Z0, 1, 0);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setIndex(idx);
  return g;
}

export function buildLakeCutaway(S) {
  const group = new THREE.Group();
  const cov = { value: 0 };
  const eg = earthGeometry(S.bedH);
  const earth = new THREE.Mesh(eg, new THREE.ShaderMaterial({ vertexShader: EARTH_VERT, fragmentShader: EARTH_FRAG, side: THREE.DoubleSide }));
  group.add(earth);
  const pg = paneGeometry(S.bedH);
  const pane = new THREE.Mesh(pg, new THREE.ShaderMaterial({
    vertexShader: PANE_VERT, fragmentShader: PANE_FRAG, side: THREE.DoubleSide, depthWrite: false, // [v37 lake] near: meniscus, far: the tank back
    uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCov: cov },
  }));
  pane.renderOrder = 8;
  group.add(pane);
  const sg = new THREE.PlaneGeometry(X1 - X0, Z1 - Z0, 1, 1);
  sg.rotateX(-Math.PI / 2);
  // [v37 lake] the bed's height for the glints (0.25 units a cell)
  const HW = Math.round((X1 - X0) / 0.25) + 1, HH = Math.round((Z1 - Z0) / 0.25) + 1;
  const hd = new Float32Array(HW * HH * 4);
  for (let j = 0; j < HH; j++) for (let i = 0; i < HW; i++) hd[(j * HW + i) * 4] = S.bedH(X0 + i * 0.25, Z0 + j * 0.25);
  const hTex = new THREE.DataTexture(hd, HW, HH, THREE.RGBAFormat, THREE.FloatType);
  hTex.magFilter = hTex.minFilter = THREE.NearestFilter;
  hTex.needsUpdate = true;
  const surf = new THREE.Mesh(sg, new THREE.ShaderMaterial({
    vertexShader: SURF_VERT, fragmentShader: SURF_FRAG, depthWrite: false,
    uniforms: { uTime: UW.uTime, uCov: cov, uSurf: UW.uSurf, uBedH: { value: hTex }, uCur: LW.uCur, uSun: LW.uSun },
  }));
  surf.position.set((X0 + X1) / 2, SURF + 0.04, (Z0 + Z1) / 2);
  surf.renderOrder = 9;
  group.add(surf);
  S.scene.add(group);
  return {
    group,
    setCov(k) { cov.value = Math.max(0, Math.min(1, k)); },
    dispose() {
      group.removeFromParent();
      for (const m of [earth, pane, surf]) { m.geometry.dispose(); m.material.dispose(); }
      hTex.dispose(); // [v37 lake]
    },
  };
}
