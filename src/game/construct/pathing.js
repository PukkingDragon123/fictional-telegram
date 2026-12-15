// [v34 build] Walls block bears (doors don't). The bear flow fields (grid.bearField /
// grid.descend, used by BearSystem) only know tiles, so while any wall stands these two are
// swapped on the grid instance for edge-aware copies: a step that crosses a wall is not taken,
// and a diagonal step is only taken when none of the 4 edges at the corner it cuts carries a wall.
// With no walls the original functions run untouched.
import { N8 } from '../../world/grid.js';

export function installPathing(cx) {
  const g = cx.game.grid;
  if (g._cxPatched) return;
  g._cxPatched = true;
  const W = g.w, Hh = g.h;
  // blocking walls: horizontal edges (W x (H+1)), vertical edges ((W+1) x H)
  const EH = new Uint8Array(W * (Hh + 1));
  const EV = new Uint8Array((W + 1) * Hh);
  cx.edgeMask = { EH, EV, n: 0 };
  const origField = g.bearField.bind(g);
  const origDescend = g.descend.bind(g);
  const hb = (x, z) => x >= 0 && x < W && z >= 0 && z <= Hh && EH[z * W + x] === 1;
  const vb = (x, z) => x >= 0 && x <= W && z >= 0 && z < Hh && EV[z * (W + 1) + x] === 1;
  // can a bear step from (cx, cz) by (dx, dz)?
  const open = (x, z, dx, dz) => {
    if (dx && !dz) return !vb(dx > 0 ? x + 1 : x, z);
    if (dz && !dx) return !hb(x, dz > 0 ? z + 1 : z);
    const vx = x + (dx > 0 ? 1 : 0), vz = z + (dz > 0 ? 1 : 0);
    return !hb(vx - 1, vz) && !hb(vx, vz) && !vb(vx, vz - 1) && !vb(vx, vz);
  };
  cx.stepOpen = open;

  g.bearField = function (starts, out, mult = null) {
    if (!cx.edgeMask.n) return origField(starts, out, mult);
    const w = this.w, h = this.h, n = w * h;
    const pass = this.bearPassMap();
    const dist = out || new Float32Array(n);
    dist.fill(Infinity);
    const heap = this._heap;
    if (!heap) return origField(starts, out, mult); // first call builds the heap
    heap.clear();
    for (const i of starts) { dist[i] = 0; heap.push(i, 0); }
    while (heap.size) {
      const cd = heap.topValue();
      const c = heap.pop();
      if (cd > dist[c]) continue;
      const cx0 = c % w, cz0 = (c - cx0) / w;
      for (let k = 0; k < 8; k++) {
        const dx = N8[k][0], dz = N8[k][1];
        const nx = cx0 + dx, nz = cz0 + dz;
        if (nx < 0 || nz < 0 || nx >= w || nz >= h) continue;
        const ni = nz * w + nx;
        const p = pass[ni];
        if (!p) continue;
        if (dx !== 0 && dz !== 0 && (!pass[cz0 * w + nx] || !pass[nz * w + cx0])) continue;
        if (!open(cx0, cz0, dx, dz)) continue;
        let cost = dx !== 0 && dz !== 0 ? 1.414 : 1;
        if (p === 2) cost *= 1.5;
        if (mult) cost *= mult[ni];
        const nd = cd + cost;
        if (nd < dist[ni]) { dist[ni] = nd; heap.push(ni, nd); }
      }
    }
    return dist;
  };

  g.descend = function (field, x, z) {
    if (!cx.edgeMask.n) return origDescend(field, x, z);
    const w = this.w;
    const pass = this.bearPassMap();
    let best = field[z * w + x], bx = -1, bz = -1;
    for (let k = 0; k < 8; k++) {
      const dx = N8[k][0], dz = N8[k][1];
      const nx = x + dx, nz = z + dz;
      if (!this.inb(nx, nz)) continue;
      if (dx !== 0 && dz !== 0 && (!pass[z * w + nx] || !pass[nz * w + x])) continue;
      if (!open(x, z, dx, dz)) continue;
      const d = field[nz * w + nx];
      if (d < best - 1e-4) { best = d; bx = nx; bz = nz; }
    }
    return bx >= 0 ? [bx, bz] : null;
  };
}

// rebuild the blocking-edge masks from the wall map (doors let bears through)
export function refreshPathing(cx) {
  const m = cx.edgeMask;
  if (!m) return;
  const g = cx.game.grid;
  m.EH.fill(0); m.EV.fill(0);
  let n = 0;
  for (const [k, w] of cx.walls) {
    if (w[0] === 'door') continue;
    const d = k[0];
    const [x, z] = k.slice(2).split(',').map(Number);
    if (d === 'h') { if (x >= 0 && x < g.w && z >= 0 && z <= g.h) { m.EH[z * g.w + x] = 1; n++; } }
    else if (x >= 0 && x <= g.w && z >= 0 && z < g.h) { m.EV[z * (g.w + 1) + x] = 1; n++; }
  }
  m.n = n;
  g.version++; // cached flow fields (BearSystem.entryField) rebuild
}
