// [v35 ui-hud] Runtime art for HUD pieces whose base CSS lives in shared files (see hud35.css):
// the quest slip's torn edge and the creature-cam slate. Called once by the Hud (src/ui/Hud.js).
import './hud35.css';
import { tornEdgeURL, slateCSS } from './hudArt.js';

let done = false;
export function injectHud35() {
  if (done || typeof document === 'undefined') return;
  done = true;
  try {
    const st = document.createElement('style');
    st.id = 'tbme-hud35';
    st.textContent = `:root { --qn-torn: url("${tornEdgeURL('#fbf4e2', '#e0d0aa')}"); }
#ui .trackchip.tc35 { ${slateCSS()}; padding: 0 2px; }`;
    document.head.appendChild(st);
  } catch (e) { console.warn('hud35 art', e); }
}
