// [v34 cine] game.physics: the props / tumbles / hanging-lines physics world (src/game/physics/).
// Stepped from the render hook, after the bears are posed, so a tumbling bear rides its capsule.
// Debug: window.__cine (src/game/physics/debug.js) and ?cine=feast|boss|dig|opening|physics.
import { PhysicsWorld } from '../physics/World.js';
import { cineDebug, cineFromUrl } from '../physics/debug.js';

export function install(game) {
  const P = new PhysicsWorld(game);
  P.render = (realDt) => P.frame(realDt); // (not `update`: the ext update hook runs on game time and stops while a scene pauses the game)
  P.onNewGame = () => P.clear();
  P.onLoad = () => { P.clear(); P.decorate(); };
  try {
    const D = cineDebug(game);
    if (typeof window !== 'undefined') window.__cine = D;
    cineFromUrl(game, D);
  } catch (e) { console.warn('[physics] debug', e); }
  return P;
}
