// [v34 build] The free-build data model: floor tiles, walls on tile edges, rooms.
//
// Edges are keyed by the tile line they sit on:
//   'h:x,z'  horizontal edge on line z under tile column x: between tiles (x, z-1) and (x, z),
//            from vertex (x, z) to (x+1, z)
//   'v:x,z'  vertical edge on line x beside tile row z: between tiles (x-1, z) and (x, z),
//            from vertex (x, z) to (x, z+1)
// A room is a connected set of floor tiles (crossing only edges without a wall). It is
// "enclosed" when every edge between it and the outside carries a wall (doors and windows
// count): enclosed rooms get an automatic roof, a type and a cosy bonus (rooms.js).
import { ROOM_MAX } from '../../data/construct.js';

export const hKey = (x, z) => `h:${x},${z}`;
export const vKey = (x, z) => `v:${x},${z}`;
export const tKey = (x, z) => `${x},${z}`;
export function parseEdge(k) {
  const d = k[0];
  const [x, z] = k.slice(2).split(',').map(Number);
  return { d, x, z, k };
}
export const parseTile = (k) => k.split(',').map(Number);

// the edge between tile (x, z) and its neighbour in direction (dx, dz) (4-neighbour)
export function edgeBetween(x, z, dx, dz) {
  if (dx === 1) return vKey(x + 1, z);
  if (dx === -1) return vKey(x, z);
  if (dz === 1) return hKey(x, z + 1);
  return hKey(x, z);
}
// the two tiles an edge separates: [[x, z] (the -side), [x, z] (the +side)]
export function edgeTiles(e) {
  return e.d === 'h' ? [[e.x, e.z - 1], [e.x, e.z]] : [[e.x - 1, e.z], [e.x, e.z]];
}
// centre of an edge in world xz
export function edgeCenter(e) {
  return e.d === 'h' ? [e.x + 0.5, e.z] : [e.x, e.z + 0.5];
}
// the 4 edges that meet at vertex (vx, vz)
export function vertexEdges(vx, vz) {
  return [hKey(vx - 1, vz), hKey(vx, vz), vKey(vx, vz - 1), vKey(vx, vz)];
}
// the two vertices of an edge
export function edgeVerts(e) {
  return e.d === 'h' ? [[e.x, e.z], [e.x + 1, e.z]] : [[e.x, e.z], [e.x, e.z + 1]];
}

// the edges of a straight run from vertex a to vertex b (snapped to the longer axis)
export function runEdges(a, b) {
  const out = [];
  const dx = b[0] - a[0], dz = b[1] - a[1];
  if (Math.abs(dx) >= Math.abs(dz)) {
    const x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]);
    for (let x = x0; x < x1; x++) out.push(hKey(x, a[1]));
  } else {
    const z0 = Math.min(a[1], b[1]), z1 = Math.max(a[1], b[1]);
    for (let z = z0; z < z1; z++) out.push(vKey(a[0], z));
  }
  return out;
}
// the perimeter edges of a tile rectangle (inclusive tile corners)
export function rectPerimeter(x0, z0, x1, z1) {
  const out = [];
  for (let x = x0; x <= x1; x++) { out.push(hKey(x, z0)); out.push(hKey(x, z1 + 1)); }
  for (let z = z0; z <= z1; z++) { out.push(vKey(x0, z)); out.push(vKey(x1 + 1, z)); }
  return out;
}
export function rectTiles(x0, z0, x1, z1) {
  const out = [];
  for (let z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) out.push([x, z]);
  return out;
}
export const normRect = (a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])];

const N4 = [[1, 0], [-1, 0], [0, 1], [0, -1]];

/**
 * Rooms from the floor + wall maps.
 * floors: Map 'x,z' -> rec ; walls: Map edgeKey -> rec
 * -> [{ id, tiles: [[x, z]], set: Set('x,z'), enclosed, edges: [edgeKey] (boundary), doors, windows, x0, z0, x1, z1 }]
 */
export function computeRooms(floors, walls) {
  const seen = new Set();
  const rooms = [];
  for (const k of floors.keys()) {
    if (seen.has(k)) continue;
    const [sx, sz] = parseTile(k);
    const tiles = [], set = new Set([k]);
    const stack = [[sx, sz]];
    seen.add(k);
    let enclosed = true;
    const edges = new Set();
    while (stack.length) {
      const [x, z] = stack.pop();
      tiles.push([x, z]);
      for (const [dx, dz] of N4) {
        const e = edgeBetween(x, z, dx, dz);
        const nk = tKey(x + dx, z + dz);
        if (walls.has(e)) { edges.add(e); continue; }
        if (!floors.has(nk)) { enclosed = false; edges.add(e); continue; }
        if (seen.has(nk)) continue;
        seen.add(nk); set.add(nk);
        stack.push([x + dx, z + dz]);
      }
    }
    // an inner wall (both sides in the room) isn't a boundary
    for (const e of [...edges]) {
      const [a, b] = edgeTiles(parseEdge(e));
      if (set.has(tKey(a[0], a[1])) && set.has(tKey(b[0], b[1]))) edges.delete(e);
    }
    let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
    for (const [x, z] of tiles) { x0 = Math.min(x0, x); z0 = Math.min(z0, z); x1 = Math.max(x1, x); z1 = Math.max(z1, z); }
    tiles.sort((a, b) => a[1] - b[1] || a[0] - b[0]);
    let doors = 0, windows = 0;
    for (const e of edges) { const w = walls.get(e); if (w?.[0] === 'door') doors++; else if (w?.[0] === 'window') windows++; }
    rooms.push({ id: tKey(tiles[0][0], tiles[0][1]), tiles, set, enclosed: enclosed && tiles.length <= ROOM_MAX, big: tiles.length > ROOM_MAX, edges: [...edges], doors, windows, x0, z0, x1, z1 });
  }
  return rooms;
}

// which side of a boundary edge is inside the room: +1 (the +side tile is in) or -1
export function insideSign(room, e) {
  const [, b] = edgeTiles(e);
  return room.set.has(tKey(b[0], b[1])) ? 1 : -1;
}

/** Split a tile set into rectangles (greedy: widest run, then as many full rows as fit). */
export function rectsOf(tiles) {
  const left = new Set(tiles.map(([x, z]) => tKey(x, z)));
  const sorted = [...tiles].sort((a, b) => a[1] - b[1] || a[0] - b[0]);
  const out = [];
  for (const [sx, sz] of sorted) {
    if (!left.has(tKey(sx, sz))) continue;
    let x1 = sx;
    while (left.has(tKey(x1 + 1, sz))) x1++;
    let z1 = sz;
    for (;;) {
      let ok = true;
      for (let x = sx; x <= x1; x++) if (!left.has(tKey(x, z1 + 1))) { ok = false; break; }
      if (!ok) break;
      z1++;
    }
    for (let z = sz; z <= z1; z++) for (let x = sx; x <= x1; x++) left.delete(tKey(x, z));
    out.push([sx, sz, x1, z1]);
  }
  return out;
}
