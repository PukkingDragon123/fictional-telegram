// The Bear Must Eat desktop: what the game sees as window.tbmeDesktop.
// The web build checks for it (title Quit plank, window fullscreen setting, Steam trophies in
// src/game/ext/steam.js) and behaves exactly like the browser version without it.
'use strict';
const { contextBridge, ipcRenderer } = require('electron');

let info = { fullscreen: false, steam: false, version: '', platform: '' };
try { info = ipcRenderer.sendSync('tbme:sync-info') || info; } catch { /* keep defaults */ }
const fsSubs = new Set();
ipcRenderer.on('tbme:fullscreen', (_e, on) => {
  info.fullscreen = !!on;
  for (const fn of fsSubs) { try { fn(info.fullscreen); } catch { /* page callback */ } }
});
const sent = new Set(); // each achievement goes over IPC once per session
const idOk = (id) => typeof id === 'string' && /^[A-Za-z0-9_]{1,64}$/.test(id);

contextBridge.exposeInMainWorld('tbmeDesktop', {
  isDesktop: true,
  version: info.version,
  platform: info.platform,
  steam: !!info.steam,
  quit: () => ipcRenderer.send('tbme:quit'),
  isFullscreen: () => info.fullscreen,
  setFullscreen: (on) => ipcRenderer.send('tbme:fullscreen', !!on),
  onFullscreen: (fn) => { if (typeof fn === 'function') { fsSubs.add(fn); return () => fsSubs.delete(fn); } return () => {}; },
  achievement: (id) => { if (!idOk(id) || sent.has(id)) return; sent.add(id); ipcRenderer.send('tbme:achievement', id); },
  syncAchievements: (ids) => {
    if (!Array.isArray(ids)) return;
    const fresh = ids.filter((id) => idOk(id) && !sent.has(id));
    if (!fresh.length) return;
    for (const id of fresh) sent.add(id);
    ipcRenderer.send('tbme:achievements-sync', fresh);
  },
});
