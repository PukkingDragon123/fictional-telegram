// [v33 steam] game.steam: the bridge from the game's trophies to Steam achievements.
// Only does anything in the desktop build (desktop/preload.js exposes window.tbmeDesktop);
// in the browser it's inert. The game never depends on it:
//   - Game.checkAchievements emits 'achievement' (a) -> tbmeDesktop.achievement(a.id)
//   - on load / new game (and every 30 s) the earned list is synced, so trophies earned
//     before Steam was there (or offline) still pop on Steam.
// Each trophy id (src/data/achievements.js) is its Steam API name.
export function install(game) {
  const D = () => (typeof window !== 'undefined' ? window.tbmeDesktop : null);
  const sync = () => {
    const d = D(), ids = game.state?.achievements;
    if (!d?.syncAchievements || !Array.isArray(ids)) return;
    try { d.syncAchievements(ids.slice()); } catch (e) { console.warn('[steam] sync', e); }
  };
  game.on('achievement', (a) => {
    const d = D();
    if (!d?.achievement || !a?.id) return;
    try { d.achievement(a.id); } catch (e) { console.warn('[steam] unlock', e); }
  });
  let t = 3;
  return {
    get desktop() { return !!D(); },
    sync,
    onLoad() { t = 1; },
    onNewGame() { t = 1; },
    update(simDt, dt) {
      t -= dt || 0;
      if (t > 0) return;
      t = 30;
      sync();
    },
  };
}
