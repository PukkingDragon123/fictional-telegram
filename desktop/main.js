// The Bear Must Eat: desktop (Steam) shell.
// Loads the single-file web build (app/index.html, made by `npm run desktop:app` in the repo
// root) in one window: no menu bar, 1280x720 minimum, F11 / Alt+Enter fullscreen, a
// single-instance lock, saves in localStorage under the app's userData folder, and Steam
// achievements through steamworks.js when Steam is there (the game runs fine without it).
'use strict';
const { app, BrowserWindow, ipcMain, Menu, shell, session } = require('electron');
const path = require('path');
const fs = require('fs');

// ============================================================================================
// STEAM APP ID. 480 is Valve's public test app ("Spacewar"). Put the game's real AppID here
// (and in steam_appid.txt for runs outside Steam) before uploading a build. See steam/README.md.
const STEAM_APP_ID = 480;
// Relaunch through Steam when started from the exe directly (only for the real AppID, release builds).
const RESTART_VIA_STEAM = false;
// ============================================================================================

const DEV = process.argv.includes('--dev') || !!process.env.TBME_DEV;
const STUB = !!process.env.TBME_STEAM_STUB; // log the achievement calls instead of calling Steam (tests)
const log = (...a) => { if (DEV || STUB || process.env.TBME_LOG) console.log('[tbme]', ...a); };

app.setName('The Bear Must Eat');
// Linux: Chromium's SUID sandbox helper can't be set up inside a Steam depot (no setuid bits) or the
// Steam Linux Runtime container. The switch has to be on the real command line, so Steam launches
// TheBearMustEat.sh (build/linux-launcher.sh), which adds --no-sandbox. The app only loads its own files.

// ---------------------------------------------------------------- single instance
if (!app.requestSingleInstanceLock()) {
  app.quit();
  process.exit(0);
}

// ---------------------------------------------------------------- Steam (optional)
let steam = null; // the steamworks.js client, or null
function appIdFromFile() {
  for (const p of [path.join(path.dirname(process.execPath), 'steam_appid.txt'), path.join(__dirname, 'steam_appid.txt')]) {
    try { const n = parseInt(fs.readFileSync(p, 'utf8').trim(), 10); if (n > 0) return n; } catch { /* none */ }
  }
  return 0;
}
function initSteam() {
  if (STUB) {
    const got = new Set();
    steam = {
      stub: true,
      achievement: {
        activate: (id) => { console.log('[steam-stub] activate', id); got.add(id); return true; },
        isActivated: (id) => got.has(id),
      },
      localplayer: { getName: () => 'Stub Player' },
    };
    console.log('[steam-stub] init');
    return;
  }
  if (process.env.TBME_NO_STEAM) return;
  const appId = parseInt(process.env.SteamAppId || '', 10) || appIdFromFile() || STEAM_APP_ID;
  try {
    const sw = require('steamworks.js');
    if (RESTART_VIA_STEAM && app.isPackaged && appId !== 480 && sw.restartAppIfNecessary(appId)) { app.quit(); return; }
    steam = sw.init(appId);
    log('steam ok, app', appId, 'player', steam.localplayer?.getName?.());
    try { sw.electronEnableSteamOverlay(); } catch (e) { log('overlay off', e.message); }
  } catch (e) {
    steam = null; // no Steam client running, no AppID, or no native lib: play on without it
    log('steam unavailable:', e && e.message);
  }
}
initSteam();

function unlock(id) {
  if (!steam || typeof id !== 'string' || !/^[A-Za-z0-9_]{1,64}$/.test(id)) return false;
  try {
    if (steam.achievement.isActivated(id)) return true;
    const ok = steam.achievement.activate(id);
    log('achievement', id, ok);
    return ok;
  } catch (e) { log('achievement failed', id, e && e.message); return false; }
}

// ---------------------------------------------------------------- window settings (fullscreen)
const prefsFile = () => path.join(app.getPath('userData'), 'window.json');
function readPrefs() { try { return JSON.parse(fs.readFileSync(prefsFile(), 'utf8')); } catch { return {}; } }
function writePrefs(p) { try { fs.writeFileSync(prefsFile(), JSON.stringify(p)); } catch { /* read-only disk */ } }

let win = null;
function setFullscreen(on) {
  if (!win) return;
  win.setFullScreen(!!on);
}

function createWindow() {
  const prefs = readPrefs();
  const fullscreen = process.env.TBME_WINDOWED || process.argv.includes('--windowed') ? false : prefs.fullscreen !== false; // first run: fullscreen
  win = new BrowserWindow({
    width: 1280,
    height: 720,
    minWidth: 1280,
    minHeight: 720,
    useContentSize: true,
    fullscreen,
    fullscreenable: true,
    autoHideMenuBar: true,
    backgroundColor: '#0d0a10',
    title: 'The Bear Must Eat',
    icon: path.join(__dirname, 'build', 'icon.png'),
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false,
      backgroundThrottling: false,
      zoomFactor: 1,
      devTools: DEV,
    },
  });
  win.setMenuBarVisibility(false);
  win.once('ready-to-show', () => win.show());
  const send = () => { try { win.webContents.send('tbme:fullscreen', win.isFullScreen()); } catch { /* closing */ } };
  win.on('enter-full-screen', () => { writePrefs({ ...readPrefs(), fullscreen: true }); send(); });
  win.on('leave-full-screen', () => { writePrefs({ ...readPrefs(), fullscreen: false }); send(); });

  const wc = win.webContents;
  // crisp pixels: no page zoom, no pinch zoom (the game scales itself to the window)
  wc.setVisualZoomLevelLimits(1, 1).catch(() => {});
  wc.on('did-finish-load', () => { wc.setZoomFactor(1); send(); });
  wc.on('before-input-event', (e, input) => {
    if (input.type !== 'keyDown') return;
    const k = input.key;
    if (k === 'F11' || (k === 'Enter' && input.alt)) { e.preventDefault(); setFullscreen(!win.isFullScreen()); return; }
    if ((input.control || input.meta) && ['=', '+', '-', '0'].includes(k)) { e.preventDefault(); return; } // no zoom
    if (!DEV && ((input.control || input.meta) && (k === 'r' || k === 'R') || k === 'F5')) { e.preventDefault(); return; } // no accidental reload
    if (DEV && k === 'F12') wc.toggleDevTools();
  });
  // stay on the game: links open in the browser, nothing navigates the window away
  wc.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//i.test(url)) shell.openExternal(url).catch(() => {});
    return { action: 'deny' };
  });
  wc.on('will-navigate', (e, url) => { if (!url.startsWith('file://')) { e.preventDefault(); if (/^https?:\/\//i.test(url)) shell.openExternal(url).catch(() => {}); } });
  wc.on('render-process-gone', (_e, d) => log('renderer gone', d && d.reason));
  if (process.env.TBME_LOG_CONSOLE) wc.on('console-message', (...a) => { const ev = a[0]; const m = ev && ev.message != null ? ev.message : a[2]; console.log('[page]', m); });

  const q = process.env.TBME_QUERY ? { search: process.env.TBME_QUERY } : undefined; // tests: '?autostart=new&notut=1'
  win.loadFile(path.join(__dirname, 'app', 'index.html'), q);
}

// ---------------------------------------------------------------- IPC from preload
ipcMain.on('tbme:sync-info', (e) => {
  e.returnValue = { fullscreen: !!win?.isFullScreen(), steam: !!steam, version: app.getVersion(), platform: process.platform };
});
ipcMain.on('tbme:quit', () => app.quit());
ipcMain.on('tbme:fullscreen', (_e, on) => setFullscreen(!!on));
ipcMain.on('tbme:achievement', (_e, id) => unlock(id));
ipcMain.on('tbme:achievements-sync', (_e, ids) => { if (Array.isArray(ids)) for (const id of ids.slice(0, 200)) unlock(id); });

// ---------------------------------------------------------------- lifecycle
Menu.setApplicationMenu(null);
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); } });
app.whenReady().then(() => {
  // the game asks for nothing (no camera, mic, notifications...)
  session.defaultSession.setPermissionRequestHandler((_wc, perm, cb) => cb(perm === 'fullscreen' || perm === 'pointerLock'));
  createWindow();
});
// make sure the localStorage save is on disk before we go
app.on('before-quit', () => { try { session.defaultSession.flushStorageData(); } catch { /* ignore */ } });
app.on('window-all-closed', () => app.quit());
