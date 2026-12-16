// [v34 skins] Building skins: three game-wide themes each skinned building interprets in its own way
// (shape and dressing, not only colour). tools/blender/STYLE.md "Skins" has the model convention.
//
//   SKINS                 [{ id, label, palette: [hex...], icon }]  (icon: pixel rows, see skinIcon)
//   SKINNED               { type: ['classic', 'forest', 'berry'] }   which structure types have skins (opt-in)
//   skinsFor(type)        the skin ids a type offers ([] = no skins)
//   skinOf(s)             a structure's skin id ('classic' unless set and offered)
//   skinIcon(id, px)      a painted pixel icon (canvas data URL), px device pixels per art pixel
//
// A structure keeps `s.skin` (saved as ex.sk, old saves load as 'classic'); the build menu remembers the
// last skin per type in game.state.skinPick. With ?painted=0 skins are ignored (voxel models have none).
export const SKINS = [
  { id: 'classic', label: 'Classic', palette: [0xd8453b, 0xf6f2ea, 0x5ab8b0, 0x8a5a34],
    // a red / white striped awning over a little counter
    icon: ['..........', '.RWRWRWRW.', 'RWRWRWRWRW', 'rrrrrrrrrr', '.k......k.', '.k.TTTT.k.', '.k.TttT.k.', '.bbbbbbbb.', '.b.b..b.b.', '..........'] },
  { id: 'forest', label: 'Forest', palette: [0x6a4428, 0x5a8a3a, 0x8ac04a, 0xc8403a],
    // a toadstool on a mossy stump
    icon: ['...RRRR...', '..RWRRWR..', '.RRRRRRRR.', '.rrrrrrrr.', '....cC....', '....cC....', '.gGgGgGgg.', '.bBbbbBbb.', '.bbBbbbBb.', '..........'] },
  { id: 'berry', label: 'Berry', palette: [0xe85a8a, 0x6a2a5a, 0xf8ecd8, 0xc02a4a],
    // a fat raspberry with a leaf hat
    icon: ['....gG....', '..gGGGg...', '...PpPp...', '..PpPpPp..', '.PpPpPpPp.', '.pPpPpPpP.', '..PpPpPp..', '...pPpP...', '....pP....', '..........'] },
];
export const SKIN_IDS = SKINS.map((k) => k.id);
const ICON_COLORS = {
  R: '#d8453b', r: '#a82a2a', W: '#f6f2ea', k: '#6a4428', T: '#5ab8b0', t: '#3a8a88', b: '#8a5a34',
  C: '#f6ead0', c: '#d8c8a0', g: '#5a8a3a', G: '#8ac04a', B: '#6a4428', P: '#e85a8a', p: '#a8205a',
};
const ALL = ['classic', 'forest', 'berry'];
// opt-in per type: add the type here once its model has the skin nodes (STYLE.md "Skins")
// [v36] user: "remove skin". Skins are off: every build shows its classic look, old saves included.
// The skin nodes stay in the models; put types back here to bring skins back.
export const SKINNED = {};
void ALL;
export function skinsFor(type) { return SKINNED[type] || []; }
export function skinOf(s) {
  const k = s?.skin;
  return k && skinsFor(s.type).includes(k) ? k : 'classic';
}
export function skinDef(id) { return SKINS.find((k) => k.id === id) || SKINS[0]; }

const iconCache = new Map();
export function skinIcon(id, px = 2) {
  const key = id + '|' + px;
  if (iconCache.has(key)) return iconCache.get(key);
  const rows = skinDef(id).icon;
  let url = '';
  try {
    const cv = document.createElement('canvas');
    cv.width = rows[0].length * px; cv.height = rows.length * px;
    const g = cv.getContext('2d');
    rows.forEach((row, y) => [...row].forEach((ch, x) => { const c = ICON_COLORS[ch]; if (c) { g.fillStyle = c; g.fillRect(x * px, y * px, px, px); } }));
    url = cv.toDataURL();
  } catch (e) { url = ''; }
  iconCache.set(key, url);
  return url;
}
