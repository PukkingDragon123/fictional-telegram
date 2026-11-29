// Copies the electron-builder folders (desktop/out) into the Steam depot folders and zips each:
//   out/win-unpacked   -> steam/content/windows        steam/TheBearMustEat-windows-x64-<v>.zip
//   out/linux-unpacked -> steam/content/linux          steam/TheBearMustEat-linux-x64-<v>.zip
//   out/mac            -> steam/content/macos          steam/TheBearMustEat-macos-x64-<v>.zip   (Intel; runs on Apple Silicon via Rosetta)
//   out/mac-arm64      -> steam/content/macos-arm64    steam/TheBearMustEat-macos-arm64-<v>.zip (needs signing first, see steam/README.md)
// Folders that weren't built are skipped. Zips keep symlinks (-y: the macOS frameworks need them).
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
import { fileURLToPath } from 'url';
const desk = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const steam = path.resolve(desk, '../steam');
const v = JSON.parse(fs.readFileSync(path.join(desk, 'package.json'), 'utf8')).version;
const plan = [['win-unpacked', 'windows', 'windows-x64'], ['linux-unpacked', 'linux', 'linux-x64'], ['mac', 'macos', 'macos-x64'], ['mac-arm64', 'macos-arm64', 'macos-arm64']];
const only = process.argv.slice(2);
for (const [from, to, zipName] of plan) {
  if (only.length && !only.includes(to)) continue;
  const src = path.join(desk, 'out', from);
  if (!fs.existsSync(src)) continue;
  const dst = path.join(steam, 'content', to);
  fs.rmSync(dst, { recursive: true, force: true });
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  fs.cpSync(src, dst, { recursive: true, verbatimSymlinks: true });
  const zip = path.join(steam, `TheBearMustEat-${zipName}-${v}.zip`);
  fs.rmSync(zip, { force: true });
  try {
    execFileSync('zip', ['-r', '-y', '-q', '-9', zip, '.'], { cwd: dst, stdio: 'inherit' });
    console.log(`[stage] ${to}: ${(fs.statSync(zip).size / 1048576).toFixed(0)} MB -> ${path.relative(steam, zip)}`);
  } catch (e) { console.warn(`[stage] ${to}: copied; zip failed (${e.message})`); }
}
