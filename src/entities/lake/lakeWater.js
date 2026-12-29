// [v37 lake] LAKE_WATER: how light behaves under Loon Lake in the iso lake view (game/dive/LakeView.js).
// One chunk shared by every lake material (bed, voxel props, stones, ribbons, fish, critters, motes):
//   - depth bands: the water column is cut into flat bathymetric bands 2.2 units deep. Each band
//     multiplies by its own tint and leans toward its own scatter colour, so the shallows stay warm
//     gold sand, the middle reads jade and the Deep Hole sinks to sapphire-navy. The seams between
//     bands are 1-2 px of ordered dither, never a smooth ramp.
//   - the caustic net: two layers of moving Voronoi edges, looked up on the texel grid (0.05 units)
//     where the sun's rays land (offset by LW.uSun per unit of depth). Two hard tones only (a gold
//     core and a pale halo), strong in the shallows, gone in the Deep Hole.
// Everything here is compiled in only under `#ifdef LAKE` (the lab tank never sees it).
//
//   LW.uCur   the one current everything leans with (world xz, unit-ish)
//   LW.uSun   horizontal shift of a sun ray per unit of water depth (shadows use it too)
import * as THREE from 'three';

export const LW = {
  uCur: { value: new THREE.Vector2(0.94, 0.34) },
  uSun: { value: new THREE.Vector2(0.32, -0.37) },
};
/** the current as a unit vector (world xz) */
export const curDir = () => { const c = LW.uCur.value; const l = Math.hypot(c.x, c.y) || 1; return { x: c.x / l, z: c.y / l }; };

/** hex (sRGB) -> a linear `vec3(...)` literal (the scene renders linear; the post converts) */
export function glc(hex) {
  const c = new THREE.Color(hex);
  return `vec3(${c.r.toFixed(4)}, ${c.g.toFixed(4)}, ${c.b.toFixed(4)})`;
}

// Per band: a multiply tint, then a palette swap toward the band's own hue (luminance kept, so the
// sand's ripples and the caustics still read) and a scatter colour. Multiplying warm sand by cool tints
// alone gives a grey-sage wash (it did); the hue swap makes the middle jade and the deep sapphire.
// [v37 lake] (fix2) the sunlit shallows are warm gold (a greenish tint turned the sand khaki), and the deep bands
// lean sapphire, not cyan (lit wall sand in band 4 came out as bright cyan streaks)
const TINT = ['#fff4dc', '#fbf0d6', '#e2f2dc', '#c4e6da', '#9ccad2', '#7aa6c8', '#5a7eb0'];
const HUE = ['#ffffff', '#ffffff', '#a8d890', '#46b88e', '#2a7aa4', '#2f62b0', '#22489a'];
const HUW = [0, 0, 0.22, 0.48, 0.7, 0.82, 0.88];
const SCAT = ['#2b8f8f', '#2b8f8f', '#2b8f8f', '#1d8a86', '#1d6e83', '#154f6e', '#0e3552'];
const SCK = [0, 0, 0.04, 0.08, 0.16, 0.26, 0.36];
// a GLSL ternary chain over the band index: bi < 0.5 ? a : bi < 1.5 ? b : ... : last
const pick = (arr, f) => arr.map((v, i) => (i < arr.length - 1 ? `bi < ${i}.5 ? ${f(v)} : ` : f(v))).join('');

/** uniforms the chunk reads besides uTime / uSurf */
export const LAKE_UNIFORM_DECL = /* glsl */ `
uniform vec2 uCur;
uniform vec2 uSun;
`;

/** helpers + lakeWater(); needs uTime, uSurf, uCur, uSun declared */
export const LAKE_FUNCS = /* glsl */ `
#ifdef LW_BED
float gLwY = 0.0; // [v38 lake] the bed: the height its depth band is cut at (a wall: its shelf's top)
float gLwWall = 0.0; // [v38 lake] the bed: 1 on a wall (painted shelves; no band wander there)
#endif
float lwB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
float lwBay(vec2 a) { return lwB(0.5 * a) * 0.25 + lwB(a); }
float lwHash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float lwVN(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(lwHash(i), lwHash(i + vec2(1.0, 0.0)), f.x), mix(lwHash(i + vec2(0.0, 1.0)), lwHash(i + vec2(1.0, 1.0)), f.x), f.y);
}
vec2 lwH2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
// distance to the nearest Voronoi edge (d2 - d1), points wandering in their cells
float lwVor(vec2 p, float t) {
  vec2 i = floor(p), f = fract(p);
  float d1 = 8.0, d2 = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y));
    vec2 h = lwH2(i + g);
    vec2 o = 0.5 + 0.45 * sin(t * 0.9 + 6.2831 * h);
    vec2 r = g + o - f;
    float d = dot(r, r);
    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }
  }
  return sqrt(d2) - sqrt(d1);
}
// the caustic net at a (texel-snapped) bed point: two layers of wavy cells (the domain is warped so
// the Voronoi edges curve like real caustics); where both nets cross, a knot (returned < 0)
// [v37 lake] (fix2) ONE net of wobbly loops (two crossing nets read as cracked mud / broken glass); the second
// net only marks the knots where light piles up
float lwCaus(vec2 P, float t) {
  vec2 w = P + 0.3 * vec2(sin(P.y * 1.7 + t * 0.7), sin(P.x * 1.5 - t * 0.6)) + 0.1 * vec2(sin(P.y * 4.3 - t * 1.1), sin(P.x * 3.9 + t * 0.9));
  float a = lwVor(w / 1.1, t);
  if (a < 0.05 && lwVor(w / 1.6 + vec2(7.3, 2.1), t * 0.83 + 1.7) < 0.06) return -1.0;
  return a;
}
// [v38 lake] (r2) the net as LIGHT: x = edge distance (d2 - d1), y = node closeness (d3 - d1; small where three
// cells meet, which is where real caustics pile up into bright knots)
vec2 lwCaus2(vec2 P, float t) {
  vec2 w = P + 0.3 * vec2(sin(P.y * 1.7 + t * 0.7), sin(P.x * 1.5 - t * 0.6)) + 0.1 * vec2(sin(P.y * 4.3 - t * 1.1), sin(P.x * 3.9 + t * 0.9));
  vec2 p = w / 1.1;
  vec2 i = floor(p), f = fract(p);
  float d1 = 8.0, d2 = 8.0, d3 = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y));
    vec2 h = lwH2(i + g);
    vec2 o = 0.5 + 0.45 * sin(t * 0.9 + 6.2831 * h);
    vec2 r = g + o - f;
    float d = dot(r, r);
    if (d < d1) { d3 = d2; d2 = d1; d1 = d; } else if (d < d2) { d3 = d2; d2 = d; } else if (d < d3) { d3 = d; }
  }
  d1 = sqrt(d1); d2 = sqrt(d2); d3 = sqrt(d3);
  return vec2(d2 - d1, d3 - d1);
}
// [v37 lake] dither amplitude .18 (spec .3): on the gently sloping middle bed .3 spread the Bayer seam into a
// wide screen-door; .18 keeps a hard, dithered seam a few texels wide
float lwBand(float wd, float bay) { return clamp(floor(wd / 2.2 + 0.5 + (bay - 0.5) * 0.1), 0.0, 6.0); }
// [v37 lake] (fixer) the depth the bands are cut from wanders with the bed (0.2-0.4 units), so the seams
// meander like real contour lines instead of ringing the Deep Hole like a quarry
float lwWander(vec2 p) { return (lwVN(p * 0.35) - 0.5) * 0.75 + (lwVN(p * 1.3 + 5.0) - 0.5) * 0.22; }
vec3 lwTint(float bi) { return ${pick(TINT, glc)}; }
vec3 lwHue(float bi) { return ${pick(HUE, glc)}; }
float lwHueW(float bi) { return ${pick(HUW, (v) => v.toFixed(3))}; }
vec3 lwScat(float bi) { return ${pick(SCAT, glc)}; }
float lwScK(float bi) { return ${pick(SCK, (v) => v.toFixed(3))}; }
// caustics (on faces looking up) + the depth band; col is lit, linear
vec3 lakeWater(vec3 col, vec3 wp, vec3 N) {
  float bay = lwBay(gl_FragCoord.xy);
  float wd = max(uSurf - wp.y, 0.0);
  float wn = lwWander(wp.xz);
#ifdef LW_BED
  // [v37 lake] (fixer) on the Deep Hole's walls the bands crowd together: there the seams wander up to half a
  // band, so the wall reads as slumped silt and shelves, not quarry terraces
  wn *= 1.0 + 1.1 * (1.0 - clamp(N.y * 1.25 - 0.2, 0.0, 1.0)); // [v37 lake] (fix2) 2.2 drew wide wavy contour bands
  wn *= 1.0 - gLwWall; // [v38 lake] on a wall the band changes exactly at a shelf's lip
#endif
  wn += (lwVN(wp.xz * 0.22 + 17.0) - 0.5) * 1.6 * clamp(1.0 - abs(wd - 3.3) / 1.6, 0.0, 1.0); // [v38 lake] (r3) the gold/jade seam wanders in big lobes (it ran as one long straight diagonal)
  // [v37 lake] (fixer) the seam is ragged in world-space clumps (a screen Bayer made checkerboard strips where
  // the bed is nearly flat and the seam is wide)
  vec2 sT = floor(wp.xz / 0.025);
  float sd = (lwVN(sT * 0.22) - 0.5) * 0.34 + (lwHash(sT) - 0.5) * 0.1;
#ifdef LW_BED
  sd *= 1.0 - gLwWall;
#endif
  float bi = lwBand(max(wd + wn + sd, 0.0), 0.5);
  vec3 add = vec3(0.0);
  float cmul = 1.0;
  float gCm = 0.0; // [v38 lake] the caustic is in the jade middle
  float gMx = 0.0; // [v38 lake] (r1b) how much of the jade under a caustic line turns gold (added light alone went lime)
#ifndef LW_NOCAUS
  if (N.y > 0.66) { // [v37 lake] (spec .2) steep faces get no net: on a slope the xz net stretches into streaks
    // [v37 lake] (fix2) strong in the shallows, softer through the jade middle, and NONE from band 4 down or below the
    // Deep Hole's rim (by the raw depth, so no band-seam wander can carry the net onto the deep floor or the barge)
    float k = bi < 1.5 ? 1.0 : bi < 2.5 ? 0.95 : bi < 3.5 ? 0.85 : 0.0; // [v38 lake] the net holds through the jade middle
    if (wd > 7.1) k = 0.0;
#ifdef LW_BED
    if (gLwWall > 0.5) k = 0.0;
#endif
    // [v39 lake] no net on the hole's walls: they fall away into the dark (the net painted a lit hillside)
    if (k > 0.0) {
      vec2 P = floor((wp.xz + uSun * wd) / 0.025) * 0.025 + 0.0125; // [v37 lake] (fixer) one texel = one pixel
      // [v38 lake] (r2) light, not cracks: bright 2-3 texel knots where cells meet, the line between them thins to one
      // texel and breaks, and each cell's rim is one (dithered) step of lighter sand, so a cell reads as a dapple of
      // light with a darker middle (thin gold hairlines over ripples read as cracked dry earth)
      vec2 E = lwCaus2(P, uTime);
      float e = E.x;
      float up = clamp((N.y - 0.66) * 5.0, 0.0, 1.0);
      float wv = lwVN(P * 0.9 + vec2(uTime * 0.16, -uTime * 0.11));
      float mid = bi > 1.5 ? 1.0 : 0.0;
      gCm = mid;
      float node = E.y < 0.085 + 0.03 * mid && e < 0.05 ? 1.0 : 0.0;
      float line = e < (0.012 + 0.014 * wv + 0.01 * mid) && wv > 0.32 ? 1.0 : 0.0;
      float par = mod(floor(P.x / 0.025) + floor(P.y / 0.025), 2.0);
      float rim = e < 0.1 + 0.05 * wv ? 1.0 : (e < 0.13 + 0.05 * wv && par > 0.5) ? 1.0 : 0.0;
      if (node > 0.5) { cmul = 1.0 + (0.32 - 0.14 * mid) * k * up; add = ${glc('#ffe07a')} * (0.34 + 0.2 * mid) * k * up; gMx = 0.7 * mid * k * up; }
      else if (line > 0.5) { cmul = 1.0 + (0.2 - 0.1 * mid) * k * up; add = ${glc('#f0c058')} * (0.2 + 0.14 * mid) * k * up; gMx = 0.5 * mid * k * up; }
      else if (rim > 0.5) { cmul = 1.0 + (0.09 + 0.02 * mid) * k * up; add = ${glc('#e0b04a')} * 0.04 * k * up; gMx = 0.12 * mid * k * up; }
      else cmul = mix(1.0, 0.92, k);
#ifdef LW_BED
      // [v38 lake] (r2) underwater cues over open bed: (1) the surface swell's slow shadow bands, one hard step darker
      // with a dithered edge, drifting across; (2) sediment wisps: short pale silt streaks (1 texel, 8-16 long, wavy)
      // blown along the bottom by the current, each with a 1-texel shadow two texels below it
      {
        vec2 cd = normalize(uCur), cp = vec2(-cd.y, cd.x);
        // [v39 lake] narrower bands with less warp (the warp made soft static blotches), 2 hard steps: a core and a
        // checker-dithered edge, a lit dithered crest on the far side so they read as moving light; half as strong on the
        // gold sand (they read as dirt there)
        float sw2 = sin(dot(P, cp) * 0.7 + dot(P, cd) * 0.16 + uTime * 0.45 + lwVN(P * 0.2) * 0.9);
        float par2 = mod(floor(P.x / 0.025) + floor(P.y / 0.025), 2.0);
        float swK = k * (bi < 1.5 ? 0.5 : 1.0);
        if (sw2 < -0.9) cmul *= mix(1.0, 0.9, swK);
        else if (sw2 < -0.8 && par2 > 0.5) cmul *= mix(1.0, 0.94, swK);
        else if (sw2 > 0.93 && par2 > 0.5) cmul *= mix(1.0, 1.06, swK);
        vec2 tq = floor(P / 0.025);
        float uu = dot(tq, cd) - uTime * 9.0, vv = dot(tq, cp);
        vec2 wc = vec2(floor(uu / 46.0), floor(vv / 16.0));
        float wh = lwHash(wc + 300.0);
        if (wh > 0.55) {
          float ul = uu - wc.x * 46.0 - 6.0 - lwHash(wc + 301.0) * 18.0;
          float wl = 8.0 + floor(lwHash(wc + 302.0) * 9.0);
          float vc = wc.y * 16.0 + 4.0 + floor(lwHash(wc + 303.0) * 8.0) + floor(sin(ul * 0.45 + wh * 20.0) * 1.2 + 0.5);
          if (ul > 0.0 && ul < wl) {
            float dv = floor(vv) - vc;
            bool thin = ul < 2.0 || ul > wl - 3.0;
            if (abs(dv) < 0.5 && !(thin && par2 > 0.5)) { cmul = max(cmul, 1.0) * mix(1.0, 1.22, k); add += ${glc('#f0dcae')} * 0.08 * k; }
            else if (abs(dv + 2.0) < 0.5 && !thin) cmul *= mix(1.0, 0.86, k);
          }
        }
      }
#endif
    }
  }
#endif
#ifdef LW_LIFT
  // [v37 lake] (fix2) the barge: lit one band shallower, so its planks read warm brown in the Deep Hole (the
  // caustics still go by the real depth above)
  bi = max(bi - 1.0, 0.0);
#endif
  vec3 tn = lwTint(bi);
  float sk = lwScK(bi);
  float hwK = 1.0;
  float dfl = 0.0; // [v38 lake] (r1b) split-tone weight: the darks of the deep floor and lower walls go navy-teal
#ifdef LW_BED
  // [v38 lake] the Deep Hole's floor: warm umber silt and its litter seen through deep water (a half-grey tint, a
  // little of the band's hue, less scatter, lifted) instead of an empty navy night sky; the walls keep the full bands
  // [v38 lake] (r1b) lifted a step more and split-toned (below): lights stay warm umber, shadows sink to navy-teal,
  // so it reads as a lakebed deep under water, not dry forest dirt
  float fk = gLwWall < 0.5 && N.y > 0.6 && wp.x + (lwVN(wp.xz * 0.9) - 0.5) * 3.0 > 9.5 ? clamp((wd + (lwVN(wp.xz * 0.8) - 0.5) * 0.4 - 6.45) / 1.0, 0.0, 1.0) : 0.0;
  fk = floor(fk * 3.0 + 0.35) / 3.0; // [v38 lake] (r1b) in three steps with depth, like the lower walls (a ledge high on the wall no longer jumps to the floor's umber)
  if (fk > 0.0 && bi > 4.5) { tn = lwTint(4.0); sk = lwScK(4.0); } // [v38 lake] (r2) the deepest floor is no darker than by the wreck (it went a dead slate)
  if (fk > 0.0) { tn = mix(tn, mix(tn, vec3(dot(tn, vec3(0.3333))), 0.8) * vec3(2.05, 1.62, 1.66), fk); sk *= 1.0 - 0.85 * fk; hwK = 1.0 - 0.9 * fk; dfl = fk; } // [v38 lake] (r3) the west gate wanders (a straight x cut drew a seam)
  // [v38 lake] the lower walls step down toward it (teal-slate, not a navy moat ringing a warm floor)
  else if (gLwWall > 0.5 && wd > 5.0) { float dk = clamp((wd - 5.75) / 1.2, 0.0, 1.0); dk = floor(dk * 3.0 + 0.35) / 3.0; tn = mix(tn, vec3(dot(tn, vec3(0.3333))), 0.6 * dk) * (1.15 + 0.55 * dk); sk *= 1.0 - 0.45 * dk; hwK = 1.0 - 0.6 * dk; dfl = min(dk * 1.2, 1.0); } // [v38 lake] (r3) the lower bank sinks navy toward the floor (it went a grey moat) // [v38 lake] (r1b) three steps toward the floor's umber (a hard navy-to-umber seam read as a pasted slab)
  // [v38 lake] (r1b) the upper walls: less of the band's hue (it painted them one flat saturated teal), so the bank's
  // ledges and mottles keep their value steps
  else if (gLwWall > 0.5) { hwK = 0.62; sk *= 0.7; tn = mix(tn, vec3(dot(tn, vec3(0.3333))), 0.4) * 1.08; } // [v39 lake] less lift (a mint hillside) // [v38 lake] (r3) lifted: the upper bank is the lightest teal of the hole
#endif
#ifdef LW_WARM
  // [v37 lake] (fixer) stone and old wood keep their warm under-ramp: the band dims them (a half-grey tint), a
  // little hue, less scatter, so in the Deep Hole they sink to umber-navy, never cyan plastic
  tn = mix(tn, vec3(dot(tn, vec3(0.3333))), 0.55);
  sk *= 0.7;
#endif
#ifdef LW_FISH
  // [v37 lake] (fix2) fish keep their species colours (the full hue swap turned every back muddy olive in the jade)
  tn = mix(tn, vec3(1.0), 0.45);
  sk *= 0.45;
#endif
  col *= cmul;
  // [v37 lake] (fix2) the sunlit shallows: brighter, and the blue the green-sky light crushed put back, so the sand
  // reads warm gold under clear water (it read as dry khaki mud)
  if (bi < 1.5) col = col * (bi < 0.5 ? vec3(1.36, 1.3, 1.55) : vec3(1.28, 1.22, 1.45)) + vec3(0.0, 0.006, 0.05) * (1.0 - clamp(dot(col, vec3(0.33)) * 2.0, 0.0, 1.0));
  else if (bi < 2.5) col = col * vec3(1.12, 1.08, 1.16) + vec3(0.0, 0.0, 0.02);
  vec3 c1 = col * tn;
  float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
  // [v37 lake] (fix2) in the deep bands a lit face never swaps up to a bright hue (lit wall sand went neon cyan)
  float lk = lum / 0.3;
  if (bi > 3.5) lk = min(lk, 0.7);
  vec3 c2 = lwHue(bi) * lk * tn;
  float hw = lwHueW(bi) * hwK;
#ifdef LW_WARM
  hw *= 0.3;
#endif
#ifdef LW_FISH
  hw *= 0.22;
#endif
  col = mix(c1, c2, hw);
  col += add * mix(sqrt(tn), vec3(1.0), 0.6 * gCm); // the caustic light keeps its gold, only lightly tinted by the band
  col = mix(col, gMx > 0.5 ? ${glc('#f6cc58')} : ${glc('#d8a83e')}, gMx); // [v38 lake] (r1b) a true gold line through the jade
  col = mix(col, lwScat(bi), sk);
  // [v38 lake] (r1b) the split tone: a dark keeps its value but takes the deep water's navy-teal hue (two steps, so it
  // stays a hard pixel ramp, never a smooth wash)
  if (dfl > 0.0) {
    float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
    float w = l < 0.03 ? 0.85 : l < 0.055 ? 0.45 : l < 0.085 ? 0.22 : 0.0;
    col = mix(col, ${glc('#2a4660')} * (l / 0.0572), w * dfl);
  }
  return col;
}
`;

// the lake scene's lights for custom shaders, matching three's Lambert (diffuse / PI * irradiance):
// hemisphere #d2f0e6 over #1c3a44 (1.0) + the sun #fff1cc (1.7) from (-6, 14, 7)
const SUN_DIR = new THREE.Vector3(-6, 14, 7).normalize();
export const LAKE_LIGHT_FUNCS = /* glsl */ `
const vec3 LW_SUN = vec3(${SUN_DIR.x.toFixed(4)}, ${SUN_DIR.y.toFixed(4)}, ${SUN_DIR.z.toFixed(4)});
vec3 lwIrr(vec3 N, float nl) {
  vec3 hemi = mix(${glc('#1c3a44')}, ${glc('#d2f0e6')}, 0.5 * N.y + 0.5);
  return (hemi + ${glc('#fff1cc')} * 1.7 * nl) * 0.31831;
}
`;

/** the full chunk for a custom ShaderMaterial fragment (declares uTime / uSurf too) */
export const LAKE_FRAG_HEAD = /* glsl */ `
uniform float uTime;
uniform float uSurf;
${LAKE_UNIFORM_DECL}
${LAKE_FUNCS}
${LAKE_LIGHT_FUNCS}
`;

/** attach the lake uniforms to a shader's uniform map (uTime / uSurf from the dive scene's UW) */
export function lakeUniforms(uniforms, UW) {
  uniforms.uTime = UW.uTime;
  uniforms.uSurf = UW.uSurf;
  uniforms.uCur = LW.uCur;
  uniforms.uSun = LW.uSun;
  return uniforms;
}

/** the painted lake (LakeView) post grade: water is light, not fog */
export const LAKE_POST = {
  bloomStrength: 0,
  haze: 0,
  vignette: 0.34,
  vignetteColor: [0.10, 0.22, 0.36],
  saturation: 1.12,
  contrast: 1.06,
  grade: [0.98, 1.0, 1.02],
  lift: [0, 0.012, 0.03],
  outlineTint: [0.30, 0.42, 0.50],
  outlineAmt: 0.45,
  highlightAmt: 0.08,
};
