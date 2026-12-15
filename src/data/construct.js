// [v34 build] Free construction mode data (src/game/construct/, src/ui/construct/).
//
// Rooms on the tile grid (1 tile = 1 world unit): floor tiles, walls on tile EDGES (plain, door,
// window), corner posts where walls meet, roofs over enclosed rooms (gable / hip / flat), a paint
// tool (wall / floor / roof materials) and furniture that lives in the normal StructureSystem
// (STRUCTURES_CONSTRUCT is merged into STRUCTURES by structures.js: move / store / sell, beauty,
// rotation and saving all come for free). A room's furniture gives it a type and a cosy bonus
// that feeds game.beauty() (src/game/construct/rooms.js).

// ------------------------------------------------------------------ sizes (world units)
export const WALL_H = 1.8; // wall height above the floor
export const DOOR_H = 1.4; // door opening
export const ROOM_MAX = 64; // tiles: bigger enclosed areas don't get an automatic roof
export const UNDO_MAX = 40;

// ------------------------------------------------------------------ materials
// col: the swatch / tint colour; ramp: dark..light used by the TEMP voxel stand-ins (kit.js)
export const WALL_MATS = {
  planks: { name: 'Pine Planks', cost: 3, col: 0xc0905a, ramp: [0x6a4424, 0xa8784a, 0xb48452, 0xc0905a, 0xd4a46a] },
  logs: { name: 'Cabin Logs', cost: 4, col: 0x8a5a30, ramp: [0x553620, 0x6a4424, 0x7a4e2a, 0x8a5a30, 0xd8a868] },
  stone: { name: 'Fieldstone', cost: 6, col: 0x9a968c, ramp: [0x5e5a54, 0x7e7a72, 0x8a867e, 0x9a968c, 0xb4b0a4] },
  brick: { name: 'Red Brick', cost: 6, col: 0xb8583a, ramp: [0x7a3422, 0x9a4a30, 0xa85038, 0xb8583a, 0xd8c8b0] },
  birch: { name: 'Birch Bark', cost: 5, col: 0xeae4d4, ramp: [0x2a2a2a, 0xc8c2b4, 0xdcd6c6, 0xeae4d4, 0xfaf8f0] },
  cream: { name: 'Cream Plaster', cost: 4, col: 0xf0e2c0, plaster: true, ramp: [0xc8b48a, 0xdccaa2, 0xe8d8b4, 0xf0e2c0, 0xfaf0d8] },
  mint: { name: 'Mint Plaster', cost: 4, col: 0xa8d8b8, plaster: true, ramp: [0x6aa080, 0x88bc9c, 0x9accac, 0xa8d8b8, 0xc4ead0] },
  rose: { name: 'Rose Plaster', cost: 4, col: 0xf0b0a8, plaster: true, ramp: [0xb8706a, 0xd88e86, 0xe8a098, 0xf0b0a8, 0xfacac2] },
  sky: { name: 'Sky Plaster', cost: 4, col: 0xa8ccec, plaster: true, ramp: [0x6a8ab8, 0x88a8d0, 0x98bae0, 0xa8ccec, 0xc8e0f6] },
  butter: { name: 'Butter Plaster', cost: 4, col: 0xf6d878, plaster: true, ramp: [0xc0a040, 0xd8bc58, 0xeacc68, 0xf6d878, 0xfce8a8] },
};
export const FLOOR_MATS = {
  planks: { name: 'Plank Floor', cost: 1, col: 0xc0905a },
  walnut: { name: 'Walnut Parquet', cost: 2, col: 0x8a5a32 },
  flags: { name: 'Stone Flags', cost: 2, col: 0xa8a296 },
  checker: { name: 'Diner Tiles', cost: 3, col: 0xd84a3a },
  straw: { name: 'Straw Mats', cost: 1, col: 0xe0c87a },
  moss: { name: 'Mossy Cobble', cost: 2, col: 0x7a9a5a },
};
export const ROOF_STYLES = {
  gable: { name: 'Gable Roof' },
  hip: { name: 'Hip Roof' },
  flat: { name: 'Flat Roof' },
  none: { name: 'No Roof' },
};
// shingle colours: [base, dark, light, ridge]
export const ROOF_COLS = {
  red: { name: 'Barn Red', ramp: [0xc8443a, 0x8e2a26, 0xe0664a, 0x6a2018] },
  slate: { name: 'Blue Slate', ramp: [0x5a6a8a, 0x3e4a66, 0x7a8cac, 0x2e3850] },
  green: { name: 'Forest Green', ramp: [0x4f8a44, 0x35662e, 0x6aa858, 0x284a22] },
  cedar: { name: 'Cedar Shakes', ramp: [0xa8683a, 0x7a4624, 0xc8884e, 0x5a3418] },
  thatch: { name: 'Straw Thatch', ramp: [0xd8b860, 0xa88a3a, 0xeed488, 0x806428] },
  teal: { name: 'Lake Teal', ramp: [0x3a9a9a, 0x24706e, 0x5ab8b4, 0x1a5050] },
};
export const DEFAULT_WALL = 'planks', DEFAULT_FLOOR = 'planks', DEFAULT_ROOF = 'gable', DEFAULT_ROOF_COL = 'red';

export const WALL_KINDS = {
  wall: { name: 'Wall', extra: 0 },
  door: { name: 'Door', extra: 6 },
  window: { name: 'Window', extra: 4 },
};
export const ROOF_COST = 1; // per tile, when you restyle / recolour a roof
export const PAINT_COST = 1; // per piece repainted (floors / walls)
export const REFUND = 0.5; // erasing gives back half

// ------------------------------------------------------------------ furniture (merged into STRUCTURES)
// cx.tags: what the piece counts as for room types; cx.kit: painted kit model id (src/assets/models/kit)
// size [w, d] pieces that aren't square get a turned twin `<id>_r` (size swapped) for the R key.
const F = (o) => ({ place: 'landOrPlatform', category: 'furnish', unlock: 'start', hp: 2, smashable: true, ...o });
export const STRUCTURES_CONSTRUCT = {
  cx_table: F({ name: 'Dining Table', icon: 'picnic', cost: 30, beauty: 1, comfort: 1, cx: { tags: ['table'], kit: 'table' }, desc: 'A sturdy pine table. Tables + a counter make a Diner.' }),
  cx_chair: F({ name: 'Ladderback Chair', icon: 'chair', cost: 15, comfort: 1, cx: { tags: ['seat'], kit: 'chair' }, desc: 'Woven seat, ladder back.' }),
  cx_counter: F({ name: 'Counter', icon: 'pantry', cost: 40, beauty: 1, cx: { tags: ['counter'] }, desc: 'A service counter with a bell. Counter + tables = Diner, + stove = Kitchen.' }),
  cx_stove: F({ name: 'Wood Stove', icon: 'campfire', cost: 60, beauty: 1, comfort: 1, light: true, cx: { tags: ['stove', 'warm'] }, desc: 'Cast iron, always a kettle on. Puts a smoking chimney on the roof.' }),
  cx_bed: F({ name: 'Quilt Bed', icon: 'zzz', cost: 55, size: [1, 2], comfort: 2, beauty: 1, cx: { tags: ['bed'] }, desc: 'Patchwork quilt, fat pillow. One bed = Bedroom, two = Bunkhouse.' }),
  cx_shelf: F({ name: 'Bookshelf', icon: 'book', cost: 35, beauty: 2, cx: { tags: ['shelf', 'decor'] }, desc: 'Books, jars and a tiny Reynard bust. Two shelves + a seat = Library.' }),
  cx_lamp: F({ name: 'Floor Lamp', icon: 'lantern', cost: 25, beauty: 1, light: true, cx: { tags: ['lamp', 'decor'] }, desc: 'A warm fringed lamp. Lamps make any room cosier.' }),
  cx_rug: F({ name: 'Braided Rug', icon: 'flower', cost: 20, size: [2, 1], beauty: 1, comfort: 1, cx: { tags: ['rug', 'decor'], flat: true }, desc: 'A round braided rag rug. Walk-on-able.' }),
  cx_sofa: F({ name: 'Plaid Sofa', icon: 'bench', cost: 70, size: [2, 1], comfort: 3, beauty: 1, cx: { tags: ['seat', 'sofa'] }, desc: 'Deep, plaid and slightly furry. Sofa + lamp = Lounge.' }),
  cx_armchair: F({ name: 'Wingback Chair', icon: 'chair', cost: 45, comfort: 2, beauty: 1, cx: { tags: ['seat', 'sofa'] }, desc: 'The good chair. Nobody sits in the good chair.' }),
  cx_plant: F({ name: 'Potted Fern', icon: 'fern', cost: 12, beauty: 1, cx: { tags: ['plant', 'decor'] }, desc: 'Leafy. Forgiving. Cheap.' }),
  cx_tub: F({ name: 'Clawfoot Tub', icon: 'drop', cost: 90, size: [2, 1], comfort: 2, beauty: 2, cx: { tags: ['spa', 'bath'] }, desc: 'A bubble bath with brass feet. Tubs and saunas make a Spa.' }),
  cx_bench: F({ name: 'Workbench', icon: 'hammer', cost: 50, size: [2, 1], cx: { tags: ['bench'] }, desc: 'Vice, saws and sawdust. Makes a Workshop.' }),
  cx_dresser: F({ name: 'Painted Dresser', icon: 'pantry', cost: 40, beauty: 2, cx: { tags: ['decor', 'storage'] }, desc: 'Rosemaled drawers full of sweaters.' }),
  cx_clock: F({ name: 'Cuckoo Clock Stand', icon: 'clock', cost: 45, beauty: 2, cx: { tags: ['decor'] }, desc: 'Tick, tock, cuckoo.' }),
};
// turned twins for non-square furniture (hidden from the catalogue)
for (const [id, d] of Object.entries({ ...STRUCTURES_CONSTRUCT })) {
  const [w, dd] = d.size || [1, 1];
  if (w === dd) continue;
  STRUCTURES_CONSTRUCT[id + '_r'] = { ...d, size: [dd, w], cx: { ...d.cx, turned: id } };
}
export const FURNITURE = Object.keys(STRUCTURES_CONSTRUCT).filter((id) => !STRUCTURES_CONSTRUCT[id].cx.turned);
export const turnedOf = (id) => (STRUCTURES_CONSTRUCT[id + '_r'] ? id + '_r' : STRUCTURES_CONSTRUCT[id]?.cx?.turned || null);
export const baseOf = (id) => STRUCTURES_CONSTRUCT[id]?.cx?.turned || id;

// ------------------------------------------------------------------ existing facilities that belong indoors
// type -> room tags. Only unlocked ones show in the toolbox (crafted woodwork comes out of the inventory).
export const INDOOR_FACILITIES = {
  bar: ['counter', 'bar'], roundtable: ['table'], picnictable: ['table'], umbrellatable: ['table'], beercooler: ['counter'],
  jukebox: ['music'], menuboard: ['decor'], tipjar: ['decor'], pricesign: ['decor'], waitbench: ['seat'],
  wd_stool: ['seat'], wd_table: ['table'], wd_bench: ['seat'], wd_rocker: ['seat', 'sofa'], wd_shelf: ['shelf', 'decor'],
  wd_barrel: ['decor'], wd_crate: ['storage'], wd_planter: ['plant', 'decor'], an_chair: ['seat', 'sofa'], an_table: ['table'],
  an_clock: ['decor'], an_lamp: ['lamp', 'decor'],
  rs_hottub: ['spa'], rs_sauna: ['spa'], rs_spa: ['spa', 'bed'], rs_massagechair: ['spa', 'seat'], rs_towels: ['spa'], rs_lockers: ['spa'],
  rs_photo: ['music'], rs_souvenir: ['counter'], rs_infoboard: ['decor'],
  beaverbed: ['bed'], toolbox: ['bench'], gearstation: ['bench'], ind_shop: ['bench'], ind_assembly: ['bench'], ind_circuitfab: ['bench'],
  pantry: ['storage', 'counter'], snackbowl: ['decor'], hatchery: ['decor'], lantern: ['lamp'], stonelantern: ['lamp'], chair: ['seat'], bench: ['seat'],
};

// ------------------------------------------------------------------ room types (first match wins)
// need: { tag: count } ; bonus = cosy points (beauty) on top of the furniture's own
export const ROOM_TYPES = [
  { id: 'spa', name: 'Spa', icon: 'drop', need: { spa: 1 }, bonus: 5, line: 'Steamy! A Spa!' },
  { id: 'saloon', name: 'Saloon', icon: 'music', need: { bar: 1, music: 1 }, bonus: 6, line: 'Yee-haw! A Saloon!' },
  { id: 'diner', name: 'Diner', icon: 'food', need: { table: 1, counter: 1 }, bonus: 5, line: 'Order up! A Diner!' },
  { id: 'kitchen', name: 'Kitchen', icon: 'campfire', need: { stove: 1, counter: 1 }, bonus: 4, line: 'Something smells good!' },
  { id: 'workshop', name: 'Workshop', icon: 'hammer', need: { bench: 1 }, bonus: 3, line: 'A proper Workshop!' },
  { id: 'bunkhouse', name: 'Bunkhouse', icon: 'zzz', need: { bed: 2 }, bonus: 4, line: 'Lights out! A Bunkhouse!' },
  { id: 'bedroom', name: 'Bedroom', icon: 'zzz', need: { bed: 1 }, bonus: 3, line: 'So cosy. A Bedroom!' },
  { id: 'library', name: 'Library', icon: 'book', need: { shelf: 2, seat: 1 }, bonus: 4, line: 'Shhh... a Library!' },
  { id: 'lounge', name: 'Lounge', icon: 'heart', need: { sofa: 1, lamp: 1 }, bonus: 4, line: 'Feet up! A Lounge!' },
  { id: 'dining', name: 'Dining Room', icon: 'food', need: { table: 1, seat: 2 }, bonus: 3, line: 'Dinner is served!' },
];
export const COSY_CAP = 12; // per room

// facilities that make a room worth a chimney
export const CHIMNEY_TAGS = ['stove', 'warm'];
