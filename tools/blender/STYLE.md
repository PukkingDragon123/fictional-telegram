# Painted buildings: the style guide and how-to

This is the single reference for anyone converting a voxel structure into a painted Blender model.
Read the whole page once, then copy `models/_template.py` and work from it.

Reference models that already pass review:

- `hut.py`, Reynard's cottage. This is the big-building bar.
- `bar.py`, the Daisy Beer bar. A facility with animated parts and decals.
- `hottub.py`, the resort hot tub. Shows the octagon trick and named sub-nodes.
- `kit.py`, the free-build kit. Shows walls, roofs, furniture and aliases.

## 1. The look

User feedback, verbatim: *"small 2d art and signs font high res too and looks human made, this is
good ... but make proportions more like cartoony and kinda voxel, have voxel, no circles that much,
kinda blocky."*

| Keep | Change to |
| --- | --- |
| The painted brush textures (`tex/*.png`, shared by every model) | Cartoony proportions: squat walls, big chunky roofs, oversized doors, windows and chimneys |
| Small 2D cards for clutter: flowers, ferns, books, bottles, rooms behind windows | Blocky, voxel-flavoured shapes: square sections, chunky bevelled blocks, stepped (terraced) roofs, stepped caps |
| Crisp high-res signs: the 3x5 sign font, 8 px per font pixel | Hardly any circles: octagons instead of cylinders, square stools and pots, boxy lanterns |
| The hand-made feel: every part leans, sags or wobbles a little | No CAD-perfect boxes: hand-place the lean, vary the lengths, break the symmetry |

The rules:

- **Proportions.** Compared with a real building, walls are short and everything else is too big.
  - Hut: walls 1.8 tall on a 3 x 1.8 footprint, roof pitch 55°, rise about 1.3, overhang 0.3 to 0.4.
  - Kit: walls 1.6 tall; a door is 0.6 x 1.2, a window 0.5 x 0.6 sitting at y 0.6.
  - A 1 x 1 shed: walls about 0.8 and a roof about as tall again.
  - Doors are at least two thirds of the wall height. Window frames are fat (0.1 or more), sills
    deep, lintels chunky.
- **Blocky.** Build from `blk` (a bevelled block), `beam` (a square timber), `box` (sharp detail),
  `steps` (a stacked, shrinking block), `prism` (any profile swept along a line) and `card` (2D).
  - Use `lathe` only with `sides=8` and `phase=22.5`, which gives an octagon (`hottub.py`).
  - `cyl`, `blob`, `ring` and round `log`s are the old v1 look. Don't use them for anything you
    can see.
- **Hand-made.** Every repeated part gets its own variation:
  - `lean=(dx, dz)`, a cartoon lean of the block's top
  - `sag=` on long beams and roof courses
  - `wonk=`, per-vertex wobble (keep it small: 0.004 to 0.006)
  - `tint=G.tint(0.05)`, a colour jitter per part
  - `rnd.uniform` on lengths and offsets
  - `mark()` / `warp()` to bend, lean or turn a whole group afterwards
- **Pixel-crisp.** Textures and cards are nearest-filtered pixel art. Don't add:
  - smooth gradients or soft glows (glow comes from the `glow_*` kinds, not from bloom)
  - emoji, or text in anything but a pixel font
  - photo textures
- **Grounded and alive.** Give every model something at its base: a stone plinth, a step, a pot of
  fern, a flower box or tufts. On larger buildings, add a lantern or a lit window that shines at
  night.
- **All four sides.** The camera yaw turns in 45° steps, players rotate structures, and decor gets
  a random quarter-turn per seed. Every side must read, including the back. Only drop a face that
  is truly hidden: one against the ground, inside a wall, or under another block.
- **Silhouette first.** The camera sits about 44° above the ground, so roofs and tops are most of
  what you see. Make the roof the hero, keep the front readable under the eave (raise the walls a
  little, or turn the gable to the front as the template does), and check the 45° yaw preview.

## 2. Space, nodes and kinds

- Work in game coordinates:
  - 1 tile = 1 unit, y up, +z is the front (towards the default camera)
  - the origin is the centre of the footprint on the ground (a `def.size` of [2, 2] means x and z
    run from -1 to 1)
  - this is the voxel model's space too, so decals, seats and animated parts line up only if you
    keep it
- The model may overhang its footprint (eaves, signs), but nothing should stick into the
  neighbouring tile by more than about 0.3.
- Each `M.obj(name, pivot=..., cast=...)` call makes one GLB node:

| node | what for |
| --- | --- |
| `body` | Everything static. |
| `glow` (`cast=False`) | Unlit `glow_lamp` / `glow_room` / `cards_lamp` / `cards_room` faces: dim by day, bright at night, driven by the game clock. |
| `glass` (`cast=False`) | Window panes (material `glass`). |
| `part0`, `part1`... with `pivot=` | **Rides the voxel model's animated part i** (decor and restaurant `parts`: spin, sway, bob, flicker, blink). Put the pivot on the voxel part's pivot: voxel `[px, py, pz]` maps to world `((px-0.5)*0.1, py*0.1, (pz-0.5)*0.1)`. Find the parts in `src/entities/decorModels.js` / `restaurantModels.js`. |
| Any other name, e.g. `board`, `arm`, `full`, `empty`, `water` | **Rides the old model's object with the same name**. Use it for anything the game animates or toggles by name: gate `board`, feeder `arm`, berries `full` / `empty`, beehive `drip`, resort `rs.parts.*`. Grep the old model's code for `.name =` / `getObjectByName`. |
| `M.anchor('name', pos)` | An empty `@name`. It ends up in `root.userData.anchors.name` (used for smoke and hook positions). |

Materials (`pt.MATS`) map a name to (texture, kind, colour). Use these names in your scripts.

| kind | look |
| --- | --- |
| `lit` | Lambert, takes the sun, shadows and night. |
| `cutout` | Lit, alpha-tested cards, double-sided. |
| `glow_room` / `glow_lamp` | Unlit: dim by day (a room at about 50 %, a lamp at about 85 %) and over-bright at night, driven by the game clock. |
| `glass` | Pixel glass: transparent, no shadow. |
| `water` | Scrolling water texture. |

The palette, in `pt.MATS` (texture, then colour):

- **Wood:**
  - `wood`, `wood_honey`, `cedar`, `wood_dark`, `wood_deep`, `walnut`, `gable`: plank wood
  - `logs` and `birch`: square-log faces
- **Painted boards:** `red`, `green`, `cream`, `navy`, `chalk`, `mailbox`, `paint_white` (tinted
  at runtime)
- **Stone:** `stone`, `stone_warm`, `stone_dark` (texture `rock`), `brick`, `plaster` (cream), `flags`
- **Roof:** `shingles` (red), `ridge`
- **Floors and fabric:** `checker`, `straw`, `moss`, `plaid`, `velvet`, `fabric_red`, `fabric_white`,
  `fabric_pink`, `fabric_blue`
- **Trim and paint:**
  - `trim`, `trim_shade`, `enamel`, `paper`, `soot`, `clay`
  - `leaf`, `leaf_dark`, `soil`
  - characters: `cat`, `duck`, `fish`
  - drinks: `beer`, `foam`, `glassware`
- **Metal:** `iron`, `brass`, `copper`, `chrome`
- **Light:** `lamp` (warm glow), `flask` (green glow)
- **Cards:** `cards`, `cards_room`, `cards_lamp`, `logend` (a card on a block's end)

Add a colour with a new `MATS` entry on an existing texture. That costs nothing at runtime, because
materials merge by (texture, kind) and the colour rides in the vertex colours. Ask the paint helper
(the owner of `lib/`) before adding a new **texture**.

## 3. Textures and texel density

Every texture is mapped at a fixed density (`pt.TEX`: width, height, texels per unit), so one brush
stroke is the same size on every building. This is what makes 150 models look like one game.

| texture | tpu | notes |
| --- | --- | --- |
| `logs`, `birch` | 64 | One square log face unrolled: U runs along the log. |
| `shingles` (`_slate`, `_green`, `_cedar`, `_thatch`, `_teal`) | 80 | Roof slabs. The colour variants can be swapped at runtime. |
| `brick`, `plaster_*` | 80 | |
| `wood`, `boards` | 72 | Vertical boards. Use `uv_rot90=True` for horizontal boards. |
| `rock`, `flags` | 72 | |
| `trim`, `checker`, `straw`, `moss`, `plaid`, `metal` | 64 | Quiet fills: trim is flat paint, metal is brushed. |
| `water` | 56 | |
| card sheets (`cards`, `cards_<tag>`) | **96** | 2D cut-outs. Signs use 8 px per font pixel. |

Don't scale textures per model. If a surface reads wrong, change its material or turn it with
`uv_rot90`, or `uv='cylY90'` on a lathe.

## 4. Cards and signs

Cards are small hand-painted 2D cut-outs (alpha-tested, double-sided with `double=True`). Use them
for anything too fine for geometry: flowers, ferns, books, bottles, tools, rugs, quilts, curtains,
the room behind a window, end grain, logos and signs.

- **Size them at 96 texels per unit:** `w, h = pt.card_size(name, 96)`. Cards that ought to look a
  little chunkier (flower boxes) use 64.
- **The stock sheet `cards`** (textures.py `build_atlas`, paint helper only) holds:
  - signs: sign_reynard (+ `_glow`), daisy_logo
  - windows and rooms: room_living, room_kitchen, room_hall, room_lab, curtain_red, curtain_green,
    round_window, heart_window
  - interiors: quilt, rug, books_a/b, bottles_a/b, tools, rosemal, clock_face
  - end grain: logend_sq_a/b, logend_birch
  - plants: flowers_a/b, fern_a
  - smoke and fire: puff_s/m/l, steam_m, fire
  - flag
- **Your own sheet:** copy `sheets/_example.py` to `sheets/<tag>.py`, then run
  `textures.py --sheet <tag>`. That writes `tex/cards_<tag>.png` + `.json` and touches nothing else.
  - Card names are global, so prefix them with your tag.
  - Only ever **append** cards: the sheet packs in order, and models bake their UVs from it.
  - Use one sheet per helper, not one per model: each sheet is one more texture in the bundle.
  - A card on your sheet automatically gets your sheet's material (`pt.sheet_mat`). Just name the
    card. When you build UVs yourself with `card_sub`, pass `mat=pt.sheet_mat('cards', name)`.
- **Sign text has two routes:**
  1. **Game decals** (`src/entities/structureDecals.js`, `BUILD[type]`). Many structures already
     get crisp pixel-font menus, plaques, posters and labels at runtime. Keep the surface each decal
     sits on where it is (the decal plane is at a fixed position: put your board 0.004 to 0.01
     behind it, never in front). The decal survives the swap. This is the preferred route for text
     that already exists.
  2. **A painted sign card:** `T.sign('BAKERY')` in your sheet. It gives planks, nails, letters with
     a lit top edge, a foot shade, an outline and a drop shadow, with 8 px per font pixel, so the
     letters stay crisp at every zoom. Add `T.sign('BAKERY', glow=True)` as a second card on the
     `glow` node with `mat='cards_lamp'` just in front, and the letters shine at night.
     `board=None` gives letters only, to lay on a board you modelled.
- Never put text in geometry or in a texture other than a card.

## 5. Size

Every model ships inside the single-file HTML, which must stay **under 16 MB** (11.1 MB with the
current painted set).

**Per-model budget, measured as the shipped `.glb.gz`:**

| model | budget |
| --- | --- |
| Small prop: mailbox, bench, lamp, sign, kit piece | ≤ 15 KB |
| Facility or small building | ≤ 40 KB |
| Big landmark building, like the hut | ≤ 120 KB |

`M.export(path, budget_kb=...)` warns, and `PT_STRICT=1` makes the warning an error.

**Average across a set:** about 150 models share roughly 2.7 MB of gz, so aim for an **average of
18 KB or less across your set**. Typical sizes: a mailbox 6 to 10 KB, a 1 x 1 shed 15 to 20 KB,
facilities 25 to 40 KB. Only a handful of models should get near 120 KB.

Where the bytes go:

- About **9 bytes of `.glb.gz` per exported vertex**. Exported vertices are roughly the sum of face
  corners, because faces are flat-shaded and every corner is its own vertex.
- `profile.py <script>` prints the corners per `# ------` section. Trim the fattest section first.
- Texture and card space is shared, so it costs nothing per model.

Tricks, roughly in order of payoff:

1. **`drop=`** the faces nobody sees:
   - `'ny'` on anything standing on something
   - the inner faces of walls
   - faces pressed against another block

   On `blk` and `box` the names are world sides (`px nx py ny pz nz`). On `beam` they are
   `front back top bottom` plus the bevel names. A bevel next to a dropped face is squared off
   automatically; `keep_bev` keeps it.
2. **`box` for small detail** (rivets, knobs, hinges, bulbs, lights): 24 corners, or fewer with
   `drop`. A bevelled `blk` costs about twice that. Small things also don't need `bev`.
3. **Cards instead of geometry** for clutter: a whole shelf of books, a hedge of flowers.
4. **Fewer, chunkier parts.** That is the style anyway: 2 to 4 roof courses a side, not 8.
5. **Segments only where it bends:** `segs=1` unless something sags visibly.
6. **Variants for free (kit only):** manifest aliases share one GLB and swap a texture (`retex`) or
   multiply a colour (`tint`). See `alias()` in `kit.py`. For structures, ask before making two
   GLBs that differ only in colour.

## 6. Workflow

1. **Find the voxel original.** Look up the type's entry in `src/data/structures.js` (`size`,
   `model`), and its model in one of these:
   - `src/entities/decorModels.js`
   - `restaurantModels.js`
   - `farmModels.js`
   - `structureModels.js`
   - `extra/*.js`

   Note its parts (pivots and anims), the names the game animates, its seats and its decals
   (`structureDecals.js BUILD[type]`).
2. **Copy the template:** `cp tools/blender/models/_template.py tools/blender/models/<type>.py`, then
   set `ID = '<type>'`, `SIZE` and `BUDGET_KB`. The file name is the step name for `build_all.py`.
3. **Build and preview:**

       PY=<python with bpy>     # this dev box: /tmp/claude-0/s/039381592903/scratchpad/bvenv/bin/python
       PT_PREVIEW=/tmp/x.png $PY tools/blender/models/<type>.py           # front, 44° down
       PT_PREVIEW=/tmp/y.png PT_YAW=135 $PY tools/blender/models/<type>.py  # the back corner

   The preview is a quick Cycles render under a neutral light (glow cards show a black backing
   there; the game cuts it out). Judge the shapes and proportions there, and the light in the game.
4. **Profile** if you are over budget: `$PY tools/blender/profile.py tools/blender/models/<type>.py`.
5. **Check it in the game.** Run your own Vite server, as HELPERS.md describes. A server started
   without file watching must be restarted to pick up a new `.glb.gz`. Load
   `/?autostart=new&notut=1`, then in the console or a Playwright step:

       g = __game; g.structures.place('<type>', x, z, { instant: true, free: true })

   - Compare with `?painted=0`, which brings the voxel models back.
   - Look at noon, golden hour (about 18.5) and night (about 22), at yaw 0 and 45, and once with the
     structure damaged: `s.hp = s.maxHp * 0.3; g.structures.tint(s)` shows dark cracks on painted
     meshes. Note that `tint` only damages structures with `maxHp < 90`.
   - Check that the animated parts move, the decals sit on your surfaces, and the seats (bears
     sitting) are at the right height.
6. **Hand in:**
   - the script
   - the `.glb.gz`
   - your sheet, if you made one
   - before / after shots
   - the size from the export line (`[pt] ...: X KB`)

## 7. How the game picks a model up

No code to write for structures. `StructureSystem.makeObject` calls `paintStructure(s, obj)` in
`src/world/painted.js`. If `src/assets/models/<id>.glb.gz` exists, with id = `def.painted ||
def.model || type`, the voxel meshes stop drawing and the painted model is added in their place:

- nodes ride the old parts and objects (section 2)
- decals stay
- the damage look and the night glow work by themselves

The full set is preloaded before the world is built, so there is no voxel flash at boot.

- Skipped: free-build furniture (`def.cx`), connecting pieces (`def.connect`: fences, dams,
  platforms, which need masks) and 2D sprite plants (`def.sprite` / `def.crop`). Setting
  `def.painted = '<id>'` opts one in or renames its model; `def.painted = false` opts it out.
- `hut`, `bar` and `hottub` have their own hooks. A model id that is also a kit piece name (`chair`,
  `table`) is loaded as `model/<id>` and never mixed up with the kit piece.
- **Not a structure?** (A landmark, an NPC house, a prop built by the world.) Add one marked line in
  its builder, `paintObject('<id>', group)`, the same swap for any voxel group. The file's owner
  must agree, and the line is marked `// [v34 <tag>]`.

## 8. Files and ownership

| path | owner | notes |
| --- | --- | --- |
| `tools/blender/lib/pt.py`, `lib/blocky.py`, `textures.py`, `build_all.py`, `profile.py`, this file | paint | Ask for new primitives or helpers, or keep a local helper function at the top of your own script. |
| `tools/blender/models/<type>.py` | whoever converts that type | One script per model (a script may write a few variants). |
| `tools/blender/sheets/<tag>.py` -> `tex/cards_<tag>.*` | that helper | Append-only. |
| `src/assets/models/<id>.glb.gz` | the script's owner | Generated. Never edit by hand. |
| `src/world/painted.js` | paint | API: paintedModel(Sync), preloadPainted, paintStructure, paintObject, paintedDamage, paintedClock. |

Rebuilding everything is `$PY tools/blender/build_all.py`, which runs textures and sheets, the four
core scripts and every `models/*.py` (files starting with `_` are skipped). `--list` shows the
steps. Each script runs in its own process, and the textures are deterministic: rerunning them
rewrites the same bytes.
