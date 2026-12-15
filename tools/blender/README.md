# Painted buildings (Blender pipeline)

Low-poly models with hand-painted textures, built by script in Blender and loaded by
`src/world/painted.js`. The look: chunky, slightly wonky shapes (bevelled edges, tapers, sags, round
log ends), a shared set of painted textures, soft AO and a painted top-light baked into the vertex
colours, and 2D cards for flowers, signs, window rooms, smoke and steam. The game's own sun,
shadows and day / night light them (Lambert materials; nothing directional is baked in).

## Rebuild

Needs Blender 5 as a Python module (`pip install bpy`, Python 3.11). In this repo's dev box:

    PY=/tmp/claude-0/s/039381592903/scratchpad/bvenv/bin/python   # any Python with `import bpy`
    $PY tools/blender/build_all.py            # textures + every model
    $PY tools/blender/build_all.py hut kit    # just these
    $PY tools/blender/hut.py                  # or one script directly

| script | writes |
| --- | --- |
| `textures.py` | `src/assets/models/tex/*.png` (tileable: logs, shingles, stone, wood, boards, trim, metal, water), `tex/cards.png` + `tex/cards.json` (the card atlas). numpy only. |
| `hut.py` | `src/assets/models/hut.glb`: Reynard's cottage (world.js `buildHut`) |
| `bar.py` | `src/assets/models/bar.glb`: the Daisy Beer bar (restaurant `bar`) |
| `hottub.py` | `src/assets/models/hottub.glb`: the Bear Resort hot tub (`rs_hottub`) |
| `kit.py` | `src/assets/models/kit/*.glb` + `kit/manifest.js`: the free-build construction kit |

Then reload the game: `?painted=0` shows the old voxel buildings for comparison.

## How a model script works (`lib/pt.py`)

```python
M = pt.Model('hut', seed=7)
B = M.obj('body')                          # one node of the GLB (mesh), optional pivot
B.rbox(center, size, 'stone', r=0.03, wonk=0.01)   # soft box (chamfered, wobbly, taper/sag)
B.log(p0, p1, 0.1, ends='logend_a')        # round log, painted end grain
B.lathe(center, [(r, y), ...], 'clay')     # pots, mugs, tubs
B.blob(center, 0.08, 'leaf')               # lumpy clumps: leaves, moss, the cat
B.card(center, (w, h), 'flowers_a')        # an atlas card (cut-out)
M.anchor('chimney', (0.8, 3.3, 0.8))       # an empty '@chimney' -> root.userData.anchors
M.export('src/assets/models/hut.glb')
```

- Coordinates are game units (1 tile = 1, y up, +z towards the camera); the GLB lands as written.
- Materials (`pt.MATS`): name -> (texture, kind, colour). On export they merge by (texture, kind);
  the colour, per-part tint jitter and baked AO ride in the vertex colours. Kinds: `lit`, `cutout`
  (alpha-tested cards), `glow_room` / `glow_lamp` (unlit, dim by day, bright at night), `glass`, `water`.
- Texel density is fixed per texture (`pt.TEX`), so every model shares one painted scale.
- `quantize_glb` packs the GLB: int16 positions and UVs, int8 normals, byte colours, merged vertices
  (about 45% of Blender's size). `painted.js` decodes it on load. The GLBs carry no images.

## Runtime (`src/world/painted.js`)

    paintedModel(id) -> Promise<Object3D>     paintedModelSync(id) -> Object3D | null
    paintedReady(id)   preloadPainted(ids?)   paintedTick(time, night)   PAINTED_ON   PAINTED_IDS

Ids: `hut`, `bar`, `hottub`, and the kit pieces (`wall`, `wall_door`, `wall_window`, `corner_post`,
`floor`, `roof_gable`, `roof_end`, `table`, `chair`; `kit/<id>` also works). Clones share geometry
and materials. Hooks (marked `[v34 paint]`): `hut.js` buildHut -> `paintHut`, `StructureSystem`
addRestaurant -> `paintRestaurant`, `resortModels` makeFacility -> `paintFacility`. Each keeps the
voxel model until the GLB has loaded, then swaps in place (same object, parts, seats and decals).

## Conventions that keep the old anchors working

- hut: origin at the footprint corner, 3 x 3, door centred at x 1.5 (front face z ~2.1), chimney
  top (0.8, 3.3, 0.8). The structureDecals hut decals, HUT_SPOTS, the home PC doorway still line up.
- bar: origin at the footprint centre; the decal surfaces are kept: sign / chalkboard fronts at
  z -0.35, counter front z 0.05, back panel back z -0.55. The cat is node `part0` with the voxel cat
  part's pivot, so StructureSystem's 'bob' animation drives it.
- hot tub: origin at the centre, water node `water` (pivot y 0.55) goes into the resort's water
  group (leaks drop it), `duck` rides on it; seats come from the voxel model.
- kit: see the docstring in `kit.py` (walls 1 long on X, 1.4 tall, origin bottom centre...).
