# Painted buildings: the style guide and how-to

This is the single reference for anyone converting a voxel structure into a painted Blender model.
Read the whole page once, then copy `models/_template.py` and work from it.

Reference models that already pass review:

- `hut.py`, Reynard's cottage. This is the big-building bar.
- `bar.py`, the Daisy Beer bar. A facility with animated parts and decals.
- `hottub.py`, the resort hot tub. Shows the octagon trick and named sub-nodes.
- `kit.py`, the free-build kit. Shows walls, roofs, furniture and aliases.
- **Detail level 2 (the new bar for small buildings), with skins and ambient life:**
  - `rs_icecream.py`: a 1 x 1 stall with a staff worker, three skins, seed colour variants
  - `shovelshed.py`: a 1 x 1 shed with a vendor beaver, `M.skin()` wall swaps, smoke, a turning wheel
  - `mailbox.py`: a prop with ambient life only

  Sections 9 to 12 cover them.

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
| `<base>~v0`, `<base>~v1`... | **Seed colour variants:** of the siblings with one base, only `seed % count` stays, renamed `<base>` (so it still rides). Section 10. |
| `<base>~s<skin>` | **Skin nodes:** shown only for that skin; `~sforest+berry` lists several. Section 10. |
| `<base>@<verb>:k=v` | **Ambient life:** the node sways, flaps, bobs, spins, ticks, blinks, flickers, drips or smokes on its own. Section 11. |
| `M.anchor('worker:face=..:act=..')`, `M.anchor('vendor:..')` | **Staff:** where the staff beaver stands and what it does in a loop; a vendor beaver for types with no staff job. Section 12. |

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

### The art pixel and the outline

The world's plants, trees, flowers and rocks are sprites at 24 texels per unit. The game draws every
painted mesh in its own pass whose pixel is **1/48 unit on screen** (half a sprite texel, never finer
than the low-res pixel; `src/core/artPixel.js`), so zoomed in the buildings pixelate between sharp
and the plants' chunky pixels. The pass also draws a one-pixel outline around each silhouette (the
object's own colour, richer and darker) and a softer inner line where a nearer part overlaps another.

- Anything thinner than about **1/48 unit (0.021)** breaks up or vanishes when zoomed in: wires,
  string lights, 1-texel seams. Make a detail at least that wide, or leave it out.
- Leave gaps between separate parts of at least 0.05: the outline fills narrower gaps.
- Sign lettering reads when a font pixel is at least two art pixels: size sign cards at
  `card_size(name, 96)` or larger (8 px per font pixel = 1/12 unit).
- `?artpx=0` turns the pass off, to compare.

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

Every model ships inside the single-file HTML, which must stay **under 16 MB**. Since v34 the GLBs
are **meshopt-compressed** (`EXT_meshopt_compression`, encoded by `pt.py` through
`lib/meshopt_glb.mjs`, decoded by three's `MeshoptDecoder` in `painted.js`) before gzip:

| | before meshopt | after |
| --- | --- | --- |
| all painted GLBs (201 files, gz) | 2,760,511 B | 1,938,268 B |
| `npm run build:single` | 14,437,391 B (headroom 2.23 MiB) | 13,362,959 B (headroom 3.26 MiB) |

**Per-model budget, measured as the shipped `.glb.gz`, all skins and variants included:**

| model | detail level 1 | detail level 2 (section 9) |
| --- | --- | --- |
| Small prop: mailbox, bench, lamp, sign, kit piece | ≤ 15 KB | ≤ 24 KB |
| 1 x 1 stall, shed or facility | ≤ 40 KB | ≤ 48 KB |
| 2 x 2 facility | ≤ 40 KB | ≤ 80 KB |
| Big landmark building, like the hut | ≤ 120 KB | ≤ 120 KB |

`M.export(path, budget_kb=...)` warns, and `PT_STRICT=1` makes the warning an error.

**The set:** moving about 60 small buildings to detail level 2 adds roughly 1.5 MB at +25 KB each,
which fits the headroom with about 1.5 MB to spare. Keep most props near 15 KB and most stalls near 40 KB.

Where the bytes go:

- About **5.5 bytes of `.glb.gz` per exported vertex** with meshopt (it was about 9 before).
  Exported vertices are roughly the sum of face corners, because faces are flat-shaded and every
  corner is its own vertex. The showcase stall is 8,600 vertices for 47.8 KB.
- `profile.py <script>` prints the corners per `# ------` section. Trim the fattest section first.
- Texture and card space is shared, so it costs nothing per model.
- Random per-part tints (`G.tint(0.08)`) and the AO bake make vertex colours noisy, which costs a
  little: the same geometry can vary by ±0.3 KB between builds.

Tricks, roughly in order of payoff:

1. **`drop=`** the faces nobody sees:
   - `'ny'` on anything standing on something
   - the inner faces of walls
   - faces pressed against another block
   - the sides of thin flaps (valance tabs, shingles, bunting)

   On `blk` and `box` the names are world sides (`px nx py ny pz nz`). On `beam` they are
   `front back top bottom` plus the bevel names. A bevel next to a dropped face is squared off
   automatically; `keep_bev` keeps it.
2. **`quad` for flat things** (leaves, leaf fringes, a hole, a puddle): 4 corners against 20 for a
   box. Wind them to face out (see `face()` in `shovelshed.py`).
3. **`box` for small detail** (rivets, knobs, hinges, bulbs, lights): 24 corners, or fewer with
   `drop`. A bevelled `blk` costs about twice that. Small things also don't need `bev`.
4. **Cards instead of geometry** for clutter: a whole shelf of books, a hedge of flowers.
5. **Share between skins.** Put what every skin has in `body`, give a node to several skins
   (`wire~sclassic+berry`), and use `M.skin()` texture swaps instead of new geometry (section 10).
6. **Fewer, chunkier parts.** That is the style anyway: 2 to 4 roof courses a side, not 8.
7. **Segments only where it bends:** `segs=1` unless something sags visibly.
8. **Variants for free (kit only):** manifest aliases share one GLB and swap a texture (`retex`) or
   multiply a colour (`tint`). See `alias()` in `kit.py`.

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
| `src/world/painted.js` | paint | API: paintedModel(Sync), preloadPainted, paintStructure, paintObject, paintedDamage, paintedClock, paintedTick (drives ambient life), paintedWorkSpot / paintedAct (staff, section 12). |
| `src/world/skins.js` | paint | The skin registry and the per-type opt-in (section 10). |
| `src/ui/construct/SkinPicker.js`, `skins.css` | paint | The skin tags in the build menu and on a placed structure's card. |

Rebuilding everything is `$PY tools/blender/build_all.py`, which runs textures and sheets, the four
core scripts and every `models/*.py` (files starting with `_` are skipped). `--list` shows the
steps. Each script runs in its own process, and the textures are deterministic: rerunning them
rewrites the same bytes.

## 9. Detail level 2 (small buildings)

The bar for every small building (stalls, sheds, kiosks, props; not houses) from v34 on. The user
asked for "a lot a lot more detailed and live" small buildings, with staff working. Start from
`rs_icecream.py`, `shovelshed.py` or `mailbox.py`, not `_template.py`.

- **A story in props.** Each part of the footprint shows the building's job: the stall's tubs, cone
  rack, tip jar and chalk menu; the shed's pegboard, grindstone, anvil and the shovel in its dirt
  pile. Aim for 15 to 30 readable props on a 1 x 1, each with 2 to 4 parts.
- **Blocky, hand-shaped:**
  - boards as separate planks with gaps, a little wonky
  - courses of shingles or logs
  - bevels only on the big readable blocks
  - nothing round except octagons (`oct_prism`, `lathe` with 6 to 8 sides)
- **Ground dressing on the footprint:**
  - paving stones, moss or a dirt patch
  - tufts, ferns or flowers (cards)
  - one or two small loose items: a pinecone, a berry, a clod of soil
- **Ambient life on 3 to 6 nodes** (section 11): something the wind moves, something that turns or
  bobs, something that lights up at night, and smoke or steam if there is a stove.
- **A working beaver** (section 12) if the building has a job. Keep it **behind** the counter or the
  machine, facing out, so it never hides the building's front.
- **Read it from the game camera** (orthographic, 44° down). A lean-to faces the camera with its
  tall side. Canopy edges stay high and short of the counter, so the worker's head shows under them.
- **Budget:** section 5. A 1 x 1 with three skins and three colour variants is about 8,600 exported
  vertices, or 48 KB.

Template shape (see `shovelshed.py`):

    ID = '<type>'
    M, B, G, rnd = model(ID, seed=...)          # B = 'body' (shared by every skin), G = 'glow'
    # shared: floor, the job's props, life nodes, the @worker / @vendor anchor
    # per skin: one node per base, e.g. walls~sclassic / walls~sforest / walls~sberry, roof~..., door~..., sign~...
    M.skin('forest', retex={'boards': 'resort_bark'})       # optional whole-model swaps (section 10)
    finish(M, ID, 48, ao_dist=0.32, ao_strength=0.45, base_dark=0.9)

Preview one skin: `PT_SKIN=forest PT_PREVIEW=/tmp/f.png $PY tools/blender/models/<type>.py`, plus
`PT_VAR=<k>` for a colour variant. The preview applies `M.skin()` swaps as the game does.

## 10. Skins

A skin is a game-wide theme that each skinned building reads in its own way, through shape and
dressing as well as colour. There are three today:

- `classic`: today's look, and it keeps the seed colour variants
- `forest`: bark, logs, moss, toadstools, leaves, twigs, ferns, fireflies
- `berry`: plum or raspberry boards, cream trim, pink, gingham, strawberries, jam, bows

**The model.** Each GLB holds every skin. The name grammar, which `pt.check_node_name` enforces
(at most 63 bytes, the length Blender keeps; unknown skins and verbs give a warning):

    [@]<base>[~s<skin>[+<skin>...]][~v<k>][:k=v...][@<verb>[:k=v...]]...

**Which nodes show** (`painted.js pickNodes`, mirrored by `pt.skin_nodes`). Per base name:

- If any sibling lists the skin, only those show.
- Otherwise only the **unmarked** siblings show.

So `~s` lists are exclusive. A `trim~sclassic` with no `trim` sibling shows in classic only.

**Variants.** `~v<k>` variants are then picked among the nodes that show, by `seed % count`. Two
groups with the same count pick the same index, so `roof~sclassic~v1` and `door~sclassic~v1` match.
The kept node is renamed to its base, so it still rides the voxel part of that name.

**Whole-model swaps.** `M.skin(skin, retex={tex: other_tex}, tint={tex: 0xRRGGBB})` is stored in
`asset.extras.paintskins`. `painted.js` applies it to every mesh whose texture is `tex`:

- Give the swapped surfaces a texture nothing else in the model uses.
- The tint is a colour multiply, applied in linear space. That works out the same as multiplying
  sRGB channels, so the hex is `round(255 * target / source)` per sRGB channel (each ratio ≤ 1).
- `shovelshed.py` swaps `boards` to `resort_bark` for forest, and tints it `0xeb8aff` (honey to
  raspberry) for berry. That reskins its walls for no extra bytes.

**Opting a type in.** Add the type to `SKINNED` in `src/world/skins.js`, with the skins its model
has (`ALL` or a subset). After that:

- the build menu shows skin tags for it, and remembers the last pick in `game.state.skinPick`
- placed structures keep `s.skin`, saved as `ex.sk` (an old save, or no `sk`, loads as `classic`)
- the structure card shows the tags, and picking one calls `structures.setSkin(s, id)`: a rebuild,
  a squash pop, a sound and sparkles
- `?painted=0` ignores skins

A type that is not in `SKINNED` always paints as `classic`.

**Adding a skin.** Add an entry to `SKINS` in `skins.js` (`id`, `label`, `palette`, and a 10 x 10
pixel `icon` in `ICON_COLORS` letters), add the id to `pt.SKIN_IDS`, then give the skinned models
their `~s<id>` nodes.

## 11. Ambient life

Name a node `<base>@<verb>[:k=v...]` and it moves on its own. Driven by `paintedTick`:

- no allocation per frame
- frozen while the game is paused or the model is off screen
- a per-instance phase from the seed, so a row of stalls never moves in step

The node turns about its `pivot`, so set the pivot on the hinge.

| verb | does | defaults (amp, spd, axis, when) |
| --- | --- | --- |
| `sway` | Smooth rocking about an axis, scaled by the wind: signs, flags, lanterns, flowers, vanes. | 0.06 rad, 0.5 Hz, z, always |
| `flap` | Choppier flutter, scaled by the wind: bows, bunting, letters, cloth. | 0.1 rad, 1.4 Hz, x, always |
| `bob` | Up and down: toppers on springs, butterflies, floats. | 0.015, 0.7 Hz, y, always |
| `spin` | A steady turn: pinwheels, wheels, fans. `amp` is unused, `spd` is turns per second. | -, 0.4, y, always |
| `tick` | Steps of `amp` degrees with a quick ease: clock hands, counters. | 30°, 1 step/s, z, always |
| `blink` | On for `amp` of each cycle (duty): bulbs. | 0.7, 0.8 Hz, -, night |
| `flicker` | Shown and scale-wobbled: flames, fireflies, embers. | 0.12, 5 Hz, -, night |
| `drip` | A drop swells, then falls `amp`. | 0.1, 0.45 Hz, -, open |
| `steam` / `smoke` | Puff cards rise from the node. Takes `n`, `y` (offset up), `period`, `rise`, `drift`, `scale`. | -, -, -, open |

Shared params:

- `when=`: one or more of `always`, `open`, `closed`, `busy`, `idle`, `day`, `night`, joined with
  `+`. The states:
  - open: built and not removed, and for resort types `resort.isOpen(s)`
  - busy: staff working there, or guests using it
  - `obj.userData.life = { open, busy }` overrides both

  A gated node eases in and out.
- `busy=<k>`: a speed factor while busy.
- `ph=<cycles>`: a phase offset, to put twins out of step (`bulbsA` / `bulbsB` with `ph=0.5`).

Examples, from the showcase:

    pinwheel~sclassic@spin:axis=z:spd=0.5
    sign~sforest@sway:axis=x:amp=0.04:spd=0.35
    bow0~sberry@flap:amp=0.25:spd=1.1
    grind@spin:axis=z:spd=0.22:when=day+open
    pipecap@smoke:y=0.06:n=3:scale=0.42:rise=0.55:drift=0.16
    bulbsB~sclassic@blink:spd=0.7:amp=0.6:ph=0.5
    flame@flicker:spd=4:amp=0.15

Glow nodes (`blink`, `flicker`) use a `glow_lamp` material (`rs_bulb`, `rs_flame`, `rs_firefly`,
`rs_pinkbulb`), so they light up at night.

## 12. Staff and vendors

**`@worker`** is where a staff beaver works, for types whose def has `jobs`:

    M.anchor('worker:face=90:act=pickup1.4+serve3+fold1.6+talk1.2', (0.0, 0.0, -0.31))

- `face` is in degrees: 90 faces +z (the camera), 0 faces +x.
- `act` is a loop of BeaverChibi animations, each with its seconds.
- Add `worker1`, `worker2`... for more slots.
- `StaffSystem.workSpot` takes the spot from `paintedWorkSpot(s, i)`, rotated with the structure.
- A spot inside the footprint is reached through a waypoint beside it.
- `driveWork` plays `paintedAct(act, t)` and faces `face`.

The animations: `idle talk walk run carry pickup chop hammer weld type sweep fold serve plow cheer
wave sit stretch nervous tap_foot`. Some show a prop: `serve` a tray, `fold` towels, `sweep` a broom,
`hammer` a mallet with sparks.

**`@vendor`** is a beaver that comes with the building, for types with no staff job (a shed, a
kiosk):

    M.anchor('vendor:face=135:sc=0.8:act=hammer3+sweep2.4+pickup1.2+idle1.2', (0.43, 0.0, 0.1))

- The beaver is a `BeaverChibi` with a seeded random look and `outfit=` (default `apron`).
- `sc=` scales it (default 1). On a 1×1 building use about 0.8 and stand it beside the building, not in
  front: its big head otherwise hides the walls, signs and windows.
- It is shown while `when=` holds (default `day+open`).
- If staff work at a type that has `jobs`, the vendor stays home.

**Placing them.** A beaver is about 0.72 tall and 0.5 wide in a pose. Stand it behind the counter or
the machine, facing out, never in front of the building's face. Leave about 0.25 of clear depth.
