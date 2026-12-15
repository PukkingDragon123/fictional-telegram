// [v34 build] What a room is for: its furniture (and the existing facilities inside it) gives it
// tags, the tags give it a type (ROOM_TYPES, first match wins) and the type + the cosy bits
// (lamps, plants, rugs, windows, a warm stove) give a cosy bonus that feeds game.beauty().
// A room only counts when it's enclosed (walls all round) and has a door.
import { STRUCTURES } from '../../data/structures.js';
import { INDOOR_FACILITIES, ROOM_TYPES, COSY_CAP, CHIMNEY_TAGS } from '../../data/construct.js';
import { tKey } from './model.js';

export function tagsOf(s) {
  const d = s.def || STRUCTURES[s.type];
  if (d?.cx?.tags) return d.cx.tags;
  return INDOOR_FACILITIES[s.type] || (d?.model && INDOOR_FACILITIES[d.model]) || null;
}

// structures standing on a room's tiles (each once)
export function structuresIn(game, room) {
  const out = [];
  const g = game.grid;
  const seen = new Set();
  for (const [x, z] of room.tiles) {
    const s = g.structAt(x, z);
    if (!s || seen.has(s.id) || !s.built) continue;
    seen.add(s.id);
    out.push(s);
  }
  return out;
}

/** fills room.type (ROOM_TYPES entry or null), room.cosy, room.counts, room.chimney, room.items */
export function classifyRoom(game, room) {
  const counts = {};
  const items = structuresIn(game, room);
  let furniture = 0;
  for (const s of items) {
    const tags = tagsOf(s);
    if (!tags) continue;
    furniture++;
    for (const t of tags) counts[t] = (counts[t] || 0) + 1;
  }
  room.items = items;
  room.counts = counts;
  room.furniture = furniture;
  room.chimney = CHIMNEY_TAGS.some((t) => counts[t]);
  room.type = null;
  room.cosy = 0;
  room.why = null;
  if (!room.enclosed) { room.why = room.big ? 'too big for a roof' : 'needs walls all round'; return room; }
  if (!room.doors) { room.why = 'needs a door'; return room; }
  for (const rt of ROOM_TYPES) {
    if (Object.entries(rt.need).every(([t, n]) => (counts[t] || 0) >= n)) { room.type = rt; break; }
  }
  let c = room.type ? room.type.bonus : 0;
  c += Math.min(3, (counts.lamp || 0) * 0.75);
  c += Math.min(2, (counts.plant || 0) * 0.5);
  c += Math.min(2, (counts.rug || 0) * 0.75);
  c += Math.min(2, (counts.decor || 0) * 0.25);
  c += Math.min(1.5, room.windows * 0.5);
  if (counts.warm) c += 1;
  // a big empty barn isn't cosy: furniture density matters
  const density = Math.min(1, (furniture + 1) / Math.max(2, room.tiles.length * 0.35));
  room.cosy = Math.round(Math.min(COSY_CAP, c * (0.5 + 0.5 * density)) * 10) / 10;
  if (!room.type && !furniture) room.why = 'add furniture';
  return room;
}

// a signature of the structures standing on floored tiles (re-classify when it changes)
export function furnitureSignature(game, floors) {
  const g = game.grid;
  let h = 0;
  for (const k of floors.keys()) {
    const [x, z] = k.split(',').map(Number);
    const s = g.structAt(x, z);
    if (s) h = (h * 31 + s.id * 7 + (s.built ? 1 : 0) + x * 3 + z) | 0;
  }
  return h;
}

export function roomAt(rooms, x, z) {
  const k = tKey(Math.floor(x), Math.floor(z));
  return rooms.find((r) => r.set.has(k)) || null;
}
