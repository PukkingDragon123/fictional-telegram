# Painted buildings (Blender pipeline)

Low-poly models built by script in Blender and loaded by `src/world/painted.js`. They use
hand-painted textures and are lit by the game's own sun, shadows and day / night.

The look (v2) is cartoony and blocky. Walls are squat, roofs are big and terraced, and doors,
windows and chimneys are oversized. Shapes are square sections and chunky bevelled blocks, with
hardly any circles, and each part has a hand-placed lean or sag. Every building shares one set of
painted textures. Ambient occlusion and a painted top-light are baked into the vertex colours.
Small 2D cards carry flowers, ferns, books, rooms behind windows and crisp pixel-font signs.

**Converting a model? Start with [STYLE.md](STYLE.md)** (rules, palette, texel densities, cards and
signs, size budgets, workflow), then copy `models/_template.py`.

## Rebuild

This needs Blender 5 as a Python module (`pip install bpy`, Python 3.11).

    PY=<python with bpy>                          # this dev box: /tmp/claude-0/s/039381592903/scratchpad/bvenv/bin/python
    $PY tools/blender/build_all.py                # textures + sheets + every model
    $PY tools/blender/build_all.py hut kit        # just these   (--list: every step)
    $PY tools/blender/models/<type>.py            # one script directly
    PT_PREVIEW=/tmp/x.png PT_YAW=45 $PY ...       # + a quick Cycles preview
    $PY tools/blender/profile.py <script>         # where the bytes go

| script | writes |
| --- | --- |
| `textures.py` | `src/assets/models/tex/*.png` (the tileable painted set) and `tex/cards.png` + `.json` (the stock card atlas). It also builds every `sheets/<tag>.py` into `tex/cards_<tag>.*`; `--sheet <tag>` builds just one. Needs numpy only. |
| `hut.py` | `src/assets/models/hut.glb.gz`: Reynard's cottage (world.js `buildHut`) |
| `bar.py` | `bar.glb.gz`: the Daisy Beer bar (restaurant `bar`) |
| `hottub.py` | `hottub.glb.gz`: the Bear Resort hot tub (`rs_hottub`) |
| `kit.py` | `kit/*.glb.gz` + `kit/manifest.js`: the free-build construction kit. Walls are 1.6 tall in planks, logs, stone, brick, birch and plasters; roofs are gable, hip or flat; plus chimney, door leaves, floors and 15 furniture pieces. Variants are aliases. |
| `models/<type>.py` | `<type>.glb.gz`: any structure. It swaps in by itself (STYLE.md section 7). |

Then reload the game. `?painted=0` shows the old voxel models for comparison.

## Libraries

- `lib/pt.py` holds the model, the primitives, materials (`MATS`), textures and texel densities
  (`TEX`), card sheets, the AO / light bake and the export.
  - The primitives are `blk`, `beam`, `box`, `steps`, `prism`, `card`, `quad`, `poly`, `lathe`
    (octagons) and `lantern`, plus `mark` / `warp`.
  - Export quantizes and gzips to `<id>.glb.gz`, with a size budget check.
  - The format: int16 positions and UVs, byte colours, no normals (`painted.js` recomputes flat
    ones) and no images. Materials carry only `{tex, kind}`.
  - `PT_KEEP_GLB=1` keeps the plain `.glb` for inspection. Delete it before a build, because the
    game would load both.
- `lib/blocky.py` holds house parts:
  - wall faces (`Face`), square-log walls, stone plinths
  - terraced gable roofs and stepped gable infill
  - chunky windows with rooms, curtains and shutters, plank doors, flower boxes
  - stone chimneys, fern pots
- `lib/paint.py` is the stroke-by-stroke canvas that `textures.py` and the sheets paint with.

## Runtime (`src/world/painted.js`)

    paintedModel(id) -> Promise<Object3D>     paintedModelSync(id) -> Object3D | null
    paintedReady(id)   preloadPainted(ids?)   paintedClock(game)   paintedDamage(obj, level)
    paintStructure(s, obj)   paintObject(id, group, opts)   PAINTED_ON   PAINTED_IDS

Ids are a model (`hut`, `bar`, `hottub`, `<type>`; `model/<id>` forces the model) or a kit piece
(`wall_brick`, `roof_hip_slate`, `cx_sofa`...; `kit/<id>` forces the kit). Clones share geometry
and materials.

The hooks are all marked `[v34 paint]`:

- `hut.js` buildHut -> `paintHut`
- `StructureSystem` addRestaurant -> `paintRestaurant`
- `StructureSystem` makeObject -> `paintStructure` (any structure with a GLB)
- `resortModels` makeFacility -> `paintFacility`
- `StructureSystem.tint` -> `paintedDamage`
- `main.js` -> `preloadPainted` + `paintedClock`
- The kit adapter is `src/game/construct/kit/index.js`.

## Anchors the core models keep

- **hut:** origin at the footprint corner, 3 x 3. The door is centred at x 1.5 (front face z 2.1)
  and the chimney sits at about (0.8, 3.3, 0.8). The hut decals, HUT_SPOTS and the home PC doorway
  still line up.
- **bar:** origin at the footprint centre, and the decal surfaces stay where they were:
  - sign and chalkboard fronts at z -0.35
  - counter front at z 0.05
  - back panel at z -0.55

  The cat is node `part0`, with the voxel cat's pivot.
- **hot tub:** origin at the centre. The water node `water` (pivot y 0.55) goes into the resort's
  water group (a leak drops it), and `duck` rides on it. Seats come from the voxel model.
- **kit:** see the docstring in `kit.py`.
