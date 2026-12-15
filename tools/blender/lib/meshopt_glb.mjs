// [v34 skins] Lossless EXT_meshopt_compression for the painted GLBs (about 30% smaller once gzipped).
//   node tools/blender/lib/meshopt_glb.mjs <file.glb | file.glb.gz> ...   (rewrites each in place; idempotent)
// Every bufferView is byte-exact after decoding: vertex streams in ATTRIBUTES mode (strides are 4 / 8 by
// quantize_glb), index streams in TRIANGLES mode (same triangles in the same order, a triangle's corners may
// start at another one: same winding, same face). No quantization, no reordering, no filters: pixels and card
// UVs stay exactly as exported. src/world/painted.js decodes with three's MeshoptDecoder.
// Encoder: meshopt_encoder.module.js (meshoptimizer 0.22, MIT, Arseny Kapoulkine), vendored next to this file.
import fs from 'fs';
import zlib from 'zlib';
import { MeshoptEncoder } from './meshopt_encoder.module.js';

const CS = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }, NC = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

function parseGLB(b) {
  if (b.readUInt32LE(0) !== 0x46546c67) throw new Error('not a GLB');
  const jl = b.readUInt32LE(12);
  const J = JSON.parse(b.subarray(20, 20 + jl).toString());
  const bo = 20 + jl;
  const BIN = bo + 8 <= b.length ? b.subarray(bo + 8, bo + 8 + b.readUInt32LE(bo)) : Buffer.alloc(0);
  return { J, BIN };
}
function writeGLB(J, BIN) {
  let js = Buffer.from(JSON.stringify(J));
  js = Buffer.concat([js, Buffer.alloc((4 - (js.length % 4)) % 4, 0x20)]);
  const bin = Buffer.concat([BIN, Buffer.alloc((4 - (BIN.length % 4)) % 4)]);
  const h = Buffer.alloc(12); h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(12 + 8 + js.length + 8 + bin.length, 8);
  const c0 = Buffer.alloc(8); c0.writeUInt32LE(js.length, 0); c0.writeUInt32LE(0x4e4f534a, 4);
  const c1 = Buffer.alloc(8); c1.writeUInt32LE(bin.length, 0); c1.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([h, c0, js, c1, bin]);
}

export async function encodeGLB(glb) {
  await MeshoptEncoder.ready;
  const { J, BIN } = parseGLB(glb);
  if ((J.extensionsUsed || []).includes('EXT_meshopt_compression') || !J.bufferViews?.length) return null; // done / nothing to do
  const use = J.bufferViews.map(() => null);
  for (const m of J.meshes || []) for (const p of m.primitives) {
    if (p.indices != null) use[J.accessors[p.indices].bufferView] = p.mode == null || p.mode === 4 ? 'tri' : 'idx';
    for (const a of Object.values(p.attributes)) use[J.accessors[a].bufferView] ||= 'attr';
  }
  const parts = [];
  let off = 0;
  const pad = () => { while (off % 4) { parts.push(Buffer.alloc(1)); off++; } };
  const raw = [];
  J.bufferViews.forEach((v, i) => {
    if (v.buffer) return;
    const src = BIN.subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength);
    const acc = (J.accessors || []).find((a) => a.bufferView === i);
    let mode = null, stride = 0;
    if (acc && (use[i] === 'tri' || use[i] === 'idx')) {
      stride = CS[acc.componentType];
      mode = use[i] === 'tri' && (v.byteLength / stride) % 3 === 0 ? 'TRIANGLES' : 'INDICES';
    } else if (acc && use[i] === 'attr') {
      stride = v.byteStride || CS[acc.componentType] * NC[acc.type];
      if (stride % 4 === 0 && stride <= 256) mode = 'ATTRIBUTES';
    }
    if (!mode || v.byteLength % stride) { raw.push([v, src]); return; }
    const count = v.byteLength / stride;
    const enc = Buffer.from(MeshoptEncoder.encodeGltfBuffer(new Uint8Array(src), count, stride, mode));
    pad(); parts.push(enc);
    v.extensions = { ...(v.extensions || {}), EXT_meshopt_compression: { buffer: 0, byteOffset: off, byteLength: enc.length, byteStride: stride, count, mode } };
    v.buffer = 1; // the fallback buffer (no data): decoders write the plain bytes there
    off += enc.length;
  });
  for (const [v, src] of raw) { pad(); parts.push(Buffer.from(src)); v.byteOffset = off; off += src.length; }
  pad();
  J.buffers = [{ byteLength: off }, { byteLength: BIN.length, extensions: { EXT_meshopt_compression: { fallback: true } } }];
  J.extensionsUsed = [...new Set([...(J.extensionsUsed || []), 'EXT_meshopt_compression'])];
  J.extensionsRequired = [...new Set([...(J.extensionsRequired || []), 'EXT_meshopt_compression'])];
  return writeGLB(J, Buffer.concat(parts));
}

if (process.argv[1] && process.argv[1].endsWith('meshopt_glb.mjs')) {
  let before = 0, after = 0, n = 0;
  for (const f of process.argv.slice(2)) {
    const gz = f.endsWith('.gz');
    const data = fs.readFileSync(f);
    const glb = gz ? zlib.gunzipSync(data) : data;
    const out = await encodeGLB(glb);
    if (!out) continue;
    const bytes = gz ? zlib.gzipSync(out, { level: 9 }) : out;
    fs.writeFileSync(f, bytes);
    before += data.length; after += bytes.length; n++;
  }
  if (n > 1) console.log(`[meshopt] ${n} files: ${(before / 1024).toFixed(0)} KB -> ${(after / 1024).toFixed(0)} KB`);
}
