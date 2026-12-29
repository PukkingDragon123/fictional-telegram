// [v35 ui-hud] The camera pad (UI.buildCamPad: zoom in / out, turn left, back to the pond, turn right) as a
// little wooden strip of brass keys that matches the toolbar: painted keys (src/ui/kit/hudArt.js), the
// hotbar's name tooltip on hover with the key to press, a press squash that pushes the key onto its lip,
// a spring back on release, and a pop-in when the pad first shows. The pad's layout (block / row / column)
// is still picked by src/ui/campadLayout.js.
//
//   dressCamPad(pad, ui)   once, after the buttons are in the pad
import './campad.css';
import { camKeyURL, camStripCSS } from './hudArt.js';

const NAMES = {
  zin: ['Zoom in', 'Z'], zout: ['Zoom out', 'X'], rl: ['Turn left', 'Q'], rr: ['Turn right', 'E'], home: ['Back to the pond', ''],
};

let cssDone = false;
function injectArtCSS() {
  if (cssDone) return;
  cssDone = true;
  const st = document.createElement('style');
  st.id = 'tbme-campad-art';
  st.textContent = `#ui .campad { ${camStripCSS()} }
#ui .campad .cp { background: url("${camKeyURL('n')}") no-repeat 0 0 / 50px 54px; } /* [v40 hud] bigger keys */ #ui .campad .cp { }
#ui .campad .cp:hover { background-image: url("${camKeyURL('h')}"); }
#ui .campad .cp.cp-down, #ui .campad .cp:active { background-image: url("${camKeyURL('d')}"); }`;
  document.head.appendChild(st);
}

export function dressCamPad(pad, ui) {
  if (!pad) return;
  injectArtCSS();
  pad.classList.add('cp35');
  const kit = () => ui?.kit;
  let i = 0;
  for (const b of pad.querySelectorAll('.cp')) {
    const k = [...b.classList].find((c) => NAMES[c]);
    const [name, key] = NAMES[k] || [b.getAttribute('title') || '', ''];
    b.setAttribute('aria-label', name);
    b.removeAttribute('title'); // our pixel tooltip, not the browser's
    b.style.setProperty('--i', i++);
    b.addEventListener('pointerenter', (e) => {
      if (e.pointerType === 'touch') return;
      try { ui?.game?.audio?.play('hover', { volume: 0.1 }); } catch { /* optional */ }
      kit()?.labelAt?.(b, name, key);
    });
    b.addEventListener('pointerleave', () => { kit()?.hideLabelAt?.(b); b.classList.remove('cp-down'); });
    b.addEventListener('pointerdown', (e) => {
      if (e.button && e.button !== 0) return;
      b.classList.add('cp-down');
      b.classList.remove('cp-spring');
      if (e.pointerType === 'touch') kit()?.labelAt?.(b, name, key, '', 900);
    });
    const up = () => {
      if (!b.classList.contains('cp-down')) return;
      b.classList.remove('cp-down');
      void b.offsetWidth;
      b.classList.add('cp-spring');
    };
    b.addEventListener('pointerup', up);
    b.addEventListener('pointercancel', up);
    b.addEventListener('animationend', (e) => { if (e.animationName === 'cp35-spring') b.classList.remove('cp-spring'); });
  }
}
