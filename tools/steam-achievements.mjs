// [v33 steam] Exports the trophies (src/data/achievements.js) for Steamworks:
//   steam/achievements/icons/<api_name>_ACHIEVED.png / _UNACHIEVED.png   256x256 (src/ui/achBadge.js)
//   steam/achievements/achievements.csv                   one row each: names, description, spoiler, icons
//   steam/achievements/achievements-definitions.csv       Steamworks Bulk Import: definitions
//   steam/achievements/achievements-localization.csv      Steamworks Bulk Import: names + descriptions (english)
// Steam's spec (partner.steamgames.com/doc/features/achievements/ach_guide, checked Nov 2026): 256x256
// PNG recommended (JPG accepted, 64x64 min), square; bulk icons named <API_NAME>_ACHIEVED.png and
// <API_NAME>_UNACHIEVED.png; "hidden" is now called "spoiler".
//
// Run from the repo root:  node tools/steam-achievements.mjs   (needs Playwright: npx playwright / NODE_PATH)
// It starts its own Vite dev server, renders the badges in Chromium and writes the files.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';
import { createServer } from 'vite';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const outDir = path.join(root, 'steam', 'achievements');
const iconDir = path.join(outDir, 'icons');
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch { console.error('Playwright not found (npm i -D playwright, or set NODE_PATH)'); process.exit(1); }

const server = await createServer({
  root, configFile: false, logLevel: 'error', cacheDir: path.join(root, 'node_modules', '.vite-steam-ach'),
  optimizeDeps: { noDiscovery: true, include: [] }, server: { port: 0, hmr: false, watch: { ignored: ['**/*'] } },
});
await server.listen();
const port = server.httpServer.address().port;
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.goto(`http://localhost:${port}/src/ui/achBadge.js`);
  const rows = await page.evaluate(async () => {
    await import('/src/ui/faces3d.js'); // [v33 steam2] installs the 3D face renderer (badges with a.face)
    const m = await import('/src/ui/achBadge.js');
    const { ACHIEVEMENTS } = await import('/src/data/achievements.js');
    return ACHIEVEMENTS.map((a) => ({
      id: a.id, name: a.name, desc: a.desc, hidden: !!a.hidden, reward: a.reward, tier: ['bronze', 'silver', 'gold', 'grand'][m.badgeTier(a.reward)],
      on: m.steamIconCanvas(a.id, false).toDataURL('image/png'), off: m.steamIconCanvas(a.id, true).toDataURL('image/png'),
    }));
  });
  fs.rmSync(iconDir, { recursive: true, force: true });
  fs.mkdirSync(iconDir, { recursive: true });
  const png = (u) => Buffer.from(u.split(',')[1], 'base64');
  const q = (s) => `"${String(s).replace(/"/g, '""')}"`;
  const summary = ['api_name,display_name,description,hidden,coins,tier,icon_achieved,icon_unachieved'];
  const defs = ['api_name,setid,permission,spoiler,archived,progress_stat_name,progress_stat_min,progress_stat_max'];
  const loc = ['api_name,field,english'];
  for (const r of rows) {
    const on = `${r.id}_ACHIEVED.png`, off = `${r.id}_UNACHIEVED.png`;
    fs.writeFileSync(path.join(iconDir, on), png(r.on));
    fs.writeFileSync(path.join(iconDir, off), png(r.off));
    summary.push([r.id, q(r.name), q(r.desc), r.hidden, r.reward, r.tier, `icons/${on}`, `icons/${off}`].join(','));
    defs.push([r.id, '', 'Client', r.hidden, 'false', '', '', ''].join(','));
    loc.push([r.id, 'name', q(r.name)].join(','), [r.id, 'description', q(r.desc)].join(','));
  }
  fs.writeFileSync(path.join(outDir, 'achievements.csv'), summary.join('\n') + '\n');
  fs.writeFileSync(path.join(outDir, 'achievements-definitions.csv'), defs.join('\n') + '\n');
  fs.writeFileSync(path.join(outDir, 'achievements-localization.csv'), loc.join('\n') + '\n');
  console.log(`[steam-achievements] ${rows.length} achievements -> ${path.relative(root, outDir)}`);
} finally {
  await browser.close();
  await server.close();
}
