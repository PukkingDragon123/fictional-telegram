// Copies what the desktop build needs into desktop/: the game icon (steam/art/icon -> build/)
// and checks that the single-file web build is in app/index.html (`npm run desktop:app` in the root).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const desk = path.resolve(here, '..');
const art = path.resolve(desk, '../steam/art/icon');
fs.mkdirSync(path.join(desk, 'build'), { recursive: true });
for (const [from, to] of [['icon-512.png', 'icon.png'], ['icon.ico', 'icon.ico'], ['icon.icns', 'icon.icns']]) {
  const src = path.join(art, from);
  if (fs.existsSync(src)) fs.copyFileSync(src, path.join(desk, 'build', to));
  else console.warn('[prep] missing icon', src);
}
const html = path.join(desk, 'app', 'index.html');
if (!fs.existsSync(html)) { console.error('[prep] no app/index.html: run `npm run desktop:app` in the repo root first'); process.exit(1); }
console.log('[prep] ok:', (fs.statSync(html).size / 1048576).toFixed(1), 'MB game,', fs.readdirSync(path.join(desk, 'build')).join(' '));
