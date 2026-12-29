// [v37 lake] Water-worn glacial stones for the iso lake view, in place of the blue voxel boulders.
// stoneGeo(seed): an icosphere pushed out into 3-4 broad lobes plus a little fbm, the base flattened,
// squashed to 60-80% height, half of them split by a cleave plane. 8 variants, instanced at the dive
// scene's rock spots and sizes, sunk 15% into the bed.
// The shading is stepped, never smooth: a light index from N.L and N.y in 5 dithered steps looks up a
// warm olive-ochre ramp; on a world-space texel grid (0.05) sit quartz and mica specks, noise-isoline
// cracks (a dark texel line with a light one under it), ragged algae caps on the tops with a dark
// overhang line, and striped zebra-mussel clusters along the foot of the shaded side. LAKE_WATER on top.
//
//   const S = buildLakeStones(rockList, UW);  S.group, S.tops, S.dispose()
import * as THREE from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { LAKE_FRAG_HEAD, glc, LW } from './lakeWater.js';

const { sin, cos, floor, max, min, PI, hypot } = Math;
function rnd(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
function h3(x, y, z) { const s = sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - floor(s); }
function vn3(x, y, z) {
  const xi = floor(x), yi = floor(y), zi = floor(z), xf = x - xi, yf = y - yi, zf = z - zi;
  const s = (t) => t * t * (3 - 2 * t), u = s(xf), v = s(yf), w = s(zf);
  const l = (a, b, t) => a + (b - a) * t;
  return l(l(l(h3(xi, yi, zi), h3(xi + 1, yi, zi), u), l(h3(xi, yi + 1, zi), h3(xi + 1, yi + 1, zi), u), v),
    l(l(h3(xi, yi, zi + 1), h3(xi + 1, yi, zi + 1), u), l(h3(xi, yi + 1, zi + 1), h3(xi + 1, yi + 1, zi + 1), u), v), w);
}

/** one stone, radius ~1, base at y = minY (returned in userData) */
export function stoneGeo(seed) {
  const R = rnd(seed + 11);
  // [v37 lake] (fix2) a coarser sphere (detail 2) shaded with FLAT faces: hard stepped facets and a chipped,
  // polygonal outline (the smooth detail-4 sphere read as a grey potato under the stepped light)
  let g = new THREE.IcosahedronGeometry(1, 4); // [v38 lake] (r3) detail 4: no facet bigger than a few pixels at the closest zoom // [v38 lake] (r2) finer facets: irregular breaks, not a low-poly pyramid
  g.deleteAttribute('normal'); g.deleteAttribute('uv');
  g = mergeVertices(g);
  const lobes = [];
  const nL = 3 + floor(R() * 2);
  for (let i = 0; i < nL; i++) {
    const a = R() * PI * 2, e = (R() - 0.3) * 0.9;
    lobes.push({ d: new THREE.Vector3(cos(a) * cos(e), sin(e), sin(a) * cos(e)), w: 0.18 + R() * 0.22 });
  }
  const ys = 0.6 + R() * 0.2;
  const cleave = R() < 0.5 ? new THREE.Vector3(R() - 0.5, 0.25 + R() * 0.5, R() - 0.5).normalize() : null;
  // [v37 lake] (fixer) 2-3 chipped faces: flat planes knocked off the side, so the silhouette breaks and the
  // stepped light changes tone across a hard edge (it read as a smooth glass dome)
  const chips = [];
  for (let i = 0, n = 3 + floor(R() * 2); i < n; i++) { const a = R() * PI * 2; chips.push({ n: new THREE.Vector3(cos(a), -0.15 + R() * 0.75, sin(a)).normalize(), o: 0.7 + R() * 0.14 }); } // [v37 lake] (fixer) 3-4, deeper: a broken outline
  const cOff = 0.5 + R() * 0.15;
  const sx = 0.9 + R() * 0.35, sz = 0.8 + R() * 0.3;
  const p = g.attributes.position, v = new THREE.Vector3();
  let minY = 1e9;
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const n = v.clone().normalize();
    let r = 1;
    for (const L of lobes) { const k = max(0, n.dot(L.d)); r += L.w * k * k; }
    r += (vn3(n.x * 2.2 + seed, n.y * 2.2, n.z * 2.2) - 0.5) * 0.3 + (vn3(n.x * 5 + seed, n.y * 5, n.z * 5) - 0.5) * 0.16 + (vn3(n.x * 11 + seed, n.y * 11, n.z * 11) - 0.5) * 0.07; // [v37 lake] (fixer) lumpier [v38 lake] (r2) + fine knobs
    v.copy(n).multiplyScalar(r);
    v.x *= sx; v.z *= sz; v.y *= ys;
    if (v.y < -0.28) v.y = -0.28 + (v.y + 0.28) * 0.12; // a flat-ish base
    if (cleave) { const d = v.dot(cleave); if (d > cOff * r * 0.8) v.addScaledVector(cleave, -(d - cOff * r * 0.8)); }
    for (const c of chips) { const d = v.dot(c.n); if (d > c.o) v.addScaledVector(c.n, -(d - c.o)); }
    v.addScaledVector(n, (vn3(n.x * 13 + seed, n.y * 13, n.z * 13) - 0.5) * 0.06); // [v38 lake] (r2) the chipped faces are pitted, not glass-flat
    p.setXYZ(i, v.x, v.y, v.z);
    minY = min(minY, v.y);
  }
  g = g.toNonIndexed(); // [v37 lake] (fix2) one normal per face
  g.computeVertexNormals();
  g.computeBoundingBox();
  g.userData.minY = minY;
  g.userData.maxY = g.boundingBox.max.y;
  return g;
}

// [v37 lake] (fixer) a warmer, deeper glacial-stone ramp (ochre and umber; the old top tone was near white and read
// as glass under the jade water), and a second warm-grey ramp for variety
// [v37 lake] (fix2) warmer still (ochre and umber, hue-shifted: violet-brown shade, honey light) so they stay stone
// colour through the jade and the blue
const RAMP = ['#2e2018', '#4c3626', '#6e5034', '#93704a', '#b8945e', '#d4b47a'];
const RAMP2 = ['#2c2420', '#483c32', '#685846', '#8a785c', '#aa9674', '#c6b28c'];
const STONE_VERT = /* glsl */ `
attribute float aBot;
attribute float aSeed;
varying vec3 vWp;
varying vec3 vN;
varying float vBot;
varying float vSeed;
void main() {
  mat4 M = modelMatrix * instanceMatrix;
  vec4 w = M * vec4(position, 1.0);
  vWp = w.xyz;
  vN = normalize(mat3(M) * normal);
  vBot = aBot;
  vSeed = aSeed;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
const STONE_FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
varying vec3 vWp;
varying vec3 vN;
varying float vBot;
varying float vSeed;
float stN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(lwHash(i), lwHash(i + vec2(1, 0)), f.x), mix(lwHash(i + vec2(0, 1)), lwHash(i + vec2(1, 1)), f.x), f.y); }
float gRamp = 0.0;
vec3 rampA(float i) { return i < 0.5 ? ${glc(RAMP[0])} : i < 1.5 ? ${glc(RAMP[1])} : i < 2.5 ? ${glc(RAMP[2])} : i < 3.5 ? ${glc(RAMP[3])} : i < 4.5 ? ${glc(RAMP[4])} : ${glc(RAMP[5])}; }
vec3 rampB(float i) { return i < 0.5 ? ${glc(RAMP2[0])} : i < 1.5 ? ${glc(RAMP2[1])} : i < 2.5 ? ${glc(RAMP2[2])} : i < 3.5 ? ${glc(RAMP2[3])} : i < 4.5 ? ${glc(RAMP2[4])} : ${glc(RAMP2[5])}; }
vec3 ramp(float i) { return gRamp > 0.5 ? rampB(i) : rampA(i); }
void main() {
  vec3 N = normalize(vN);
  float bay = lwBay(gl_FragCoord.xy);
  gRamp = step(0.62, vSeed);
  float nl = dot(N, LW_SUN);
  float li = clamp(floor(4.0 * ((nl * 0.5 + 0.5) * 0.8 + N.y * 0.2) + 0.5), 0.0, 4.0); // [v37 lake] (fix2) whole facets, no dither
  if (N.y > 0.78) li = max(li, 3.0); // the lit top plane
  else if (N.y < -0.12) li = 0.0; // the dark undercut
  else if (N.y < 0.12) li = min(li, 2.0);
  if (uSurf - vWp.y > 7.0) li = min(li, 3.0); // [v37 lake] (fixer) down in the hole the top tone never reaches the pale step
  // the texel grid, projected along the face's main axis ([v37 lake] (fixer) 0.025: one texel = one pixel)
  vec3 an = abs(N);
  vec3 tp = floor(vWp / 0.025);
  vec2 T; float ax;
  if (an.y >= an.x && an.y >= an.z) { T = tp.xz; ax = 0.0; } else if (an.x >= an.z) { T = vec2(tp.z, tp.y); ax = 1.0; } else { T = tp.xy; ax = 2.0; }
  T += vec2(ax * 311.0 + vSeed * 57.0, ax * 173.0);
  float h = lwHash(T);
  vec3 c = ramp(li);
  // [v37 lake] (fix2) no per-texel grain (it read as salt): the faces are textured by the mottling and cracks only
  // mottling: darker and lighter weathered patches, so the faces are stone, not a smooth glaze
  float mo = stN(T * 0.045 + vSeed * 11.0) + (lwHash(T + 5.0) - 0.5) * 0.1;
  if (mo > 0.66 && li > 0.5) c = ramp(li - 1.0);
  else if (mo < 0.26 && li < 4.5) c = ramp(li + 1.0);
  // cracks: isolines of a slow noise, a dark texel line with a light one just under it (two families)
  float f0 = stN(T * 0.03 + vSeed * 3.0);
  float f1 = stN((T + vec2(0.0, 1.0)) * 0.03 + vSeed * 3.0);
  float g0 = stN(T * 0.05 + vSeed * 5.0 + 9.0);
  float lv = 0.52;
  bool crack = abs(f0 - lv) < 0.012 || (abs(g0 - 0.35) < 0.01 && lwHash(floor(T / 3.0)) > 0.3);
  bool under = !crack && abs(f1 - lv) < 0.012;
  if (crack) c = ${glc('#2a241c')};
  else if (under) c = ramp(min(5.0, li + 1.0));
  // quartz: a few small clustered glints on the lit faces (not white salt over every face)
  float gq = stN(T * 0.2 + vSeed * 17.0);
  if (gq > 0.88 && li > 2.5 && h > 0.45) c = h > 0.8 ? ${glc('#fbf6ea')} : ramp(5.0);
  else if (gq > 0.86 && li > 2.5 && h < 0.2) c = ramp(1.0);
  // algae caps on every top above the Deep Hole (patches only down there): ragged edge, a dark overhang line
  float al = stN(T * 0.045 + vSeed * 7.0) + (lwHash(T + 9.0) - 0.5) * 0.14;
  // [v37 lake] (fixer) patchy: an olive-brown film with green tufts in it, the bare stone showing between (a full
  // bright-green cap read as a lettuce, and with the caustic net over it, as a leaf)
  float cap = N.y - 0.6 + (al - 0.5) * 1.15 - (uSurf - vWp.y > 7.5 ? 0.25 : 0.0) - (vWp.x > 11.5 && uSurf - vWp.y > 6.0 ? 0.22 : 0.0); // [v39 lake] the hole's wall stones: small caps (a big green cap read as a lit hillside)
  float tuft = stN(T * 0.12 + vSeed * 13.0);
  if (cap > 0.1) {
    float g = stN(T * 0.3 + vSeed * 19.0) * 0.85 + lwHash(T + 3.0) * 0.15; // [v38 lake] (r3) clumps, not per-texel salt
    if (cap < 0.14 && li > 1.5) c = ${glc('#b4c870')}; // [v38 lake] (r3) a crisp lit rim where the cap starts
    else if (tuft > 0.58) c = li > 2.5 ? (g > 0.78 ? ${glc('#9cc454')} : ${glc('#5e8c34')}) : (g > 0.5 ? ${glc('#46742c')} : ${glc('#2e5222')});
    else c = li > 2.5 ? (g > 0.7 ? ${glc('#8a8a48')} : ${glc('#6e6c3a')}) : (g > 0.6 ? ${glc('#5a5630')} : ${glc('#46432a')});
  } else if (cap > 0.04) c = mix(c, ${glc('#3a3a24')}, 0.6);
  // the foot: a dark contact line where the stone meets the bed
  float foot = vWp.y - vBot;
  if (foot < 0.045) c = ramp(0.0);
  else if (foot < 0.1 && li > 0.5) c = ramp(li - 1.0);
  // zebra mussels along the foot of the shaded side: striped 3x2 clusters
  if (vWp.y - vBot < 0.22 && nl < 0.05) {
    vec2 m = floor(T / vec2(3.0, 2.0));
    vec2 mf = T - m * vec2(3.0, 2.0);
    if (lwHash(m + 21.0) > 0.45) c = mf.y > 0.5 ? (mod(mf.x, 2.0) < 0.5 ? ${glc('#efe6cc')} : ${glc('#b8a47c')}) : ${glc('#4a3a2a')};
  }
  c *= 0.9;
  c = lakeWater(c, vWp, N);
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

/** the dive scene's rock list ({ x, y, z, size, seed }) as instanced stones */
export function buildLakeStones(rocks, UW, bedH) {
  const group = new THREE.Group();
  const VAR = 8;
  const geos = Array.from({ length: VAR }, (_, i) => stoneGeo(i * 7 + 3));
  const mat = new THREE.ShaderMaterial({
    defines: { LW_WARM: 1 }, // [v37 lake] (fixer) the stones keep a warm under-ramp in the blue
    vertexShader: STONE_VERT, fragmentShader: STONE_FRAG,
    uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCur: LW.uCur, uSun: LW.uSun },
  });
  const by = Array.from({ length: VAR }, () => []);
  const tops = [];
  for (const r of rocks) {
    const k = r.seed % VAR;
    const g = geos[k];
    const sc = r.size * 0.05 * 0.5;
    const hgt = (g.userData.maxY - g.userData.minY) * sc;
    // rest on the lowest bed point under it, sunk 15%
    let bed = 1e9;
    if (bedH) for (let a = 0; a < 6; a++) bed = min(bed, bedH(r.x + cos(a) * sc * 0.6, r.z + sin(a) * sc * 0.6));
    if (!(bed < 1e8)) bed = r.y + r.size * 0.05 * 0.12;
    const y = bed - g.userData.minY * sc - 0.15 * hgt;
    const ry = (r.seed * 0.73) % (PI * 2);
    by[k].push({ x: r.x, y, z: r.z, s: sc, ry, bot: y + g.userData.minY * sc, seed: (r.seed % 97) / 97 });
    const topY = y + g.userData.maxY * sc;
    tops.push({ x: r.x, z: r.z, r: sc * 0.85, top: (x, z) => topY - (hypot(x - r.x, z - r.z) / max(0.01, sc)) ** 2 * hgt * 0.45 });
  }
  const o = new THREE.Object3D();
  by.forEach((list, k) => {
    if (!list.length) return;
    const geo = geos[k].clone();
    geo.setAttribute('aBot', new THREE.InstancedBufferAttribute(new Float32Array(list.map((p) => p.bot)), 1));
    geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(new Float32Array(list.map((p) => p.seed)), 1));
    const m = new THREE.InstancedMesh(geo, mat, list.length);
    list.forEach((p, i) => { o.position.set(p.x, p.y, p.z); o.rotation.set(0, p.ry, 0); o.scale.setScalar(p.s); o.updateMatrix(); m.setMatrixAt(i, o.matrix); });
    m.instanceMatrix.needsUpdate = true;
    m.frustumCulled = false;
    group.add(m);
  });
  return {
    group, tops,
    dispose() {
      group.traverse((m) => { if (m.isInstancedMesh) { m.geometry.dispose(); m.dispose?.(); } });
      for (const g of geos) g.dispose();
      mat.dispose();
      group.removeFromParent();
    },
  };
}
