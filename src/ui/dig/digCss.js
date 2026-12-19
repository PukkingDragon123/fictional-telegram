// [v32 dig] Styles for the dig tray, the lab bench and the vial button (injected once).
// Pixel look: hard 2-3px ink borders, hard offset shadows, the game's pixel fonts,
// no blur and no smooth gradients.
let done = false;
export function injectDigCSS() {
  if (done) return;
  done = true;
  const st = document.createElement('style');
  st.id = 'dig-css';
  st.textContent = `
.dg-wrap{position:fixed;inset:0;z-index:80;display:flex;align-items:center;justify-content:center;background:rgba(18,12,8,.72);pointer-events:auto;animation:dgIn .22s steps(4) both}
.dg-wrap.out{animation:dgOut .2s steps(4) both}
@keyframes dgIn{from{opacity:0}to{opacity:1}} @keyframes dgOut{to{opacity:0}}
.dg-box{display:flex;flex-direction:column;gap:6px;width:var(--dgw,680px)}
.dg-head,.dg-foot{display:flex;align-items:center;gap:10px;justify-content:space-between}
.dg-site{display:flex;flex-direction:column;line-height:1}
.dg-site b{font-family:var(--font-title);font-weight:400;font-size:24px;color:#fff6e4;text-shadow:2px 2px 0 #2a1a14}
.dg-site em{font-style:normal;font-family:var(--font-title);font-size:15px;text-shadow:1px 1px 0 #2a1a14}
.dg-cond{display:flex;align-items:center;gap:6px;background:#f4e8c8;border:3px solid #2a1a14;box-shadow:3px 3px 0 #2a1a14;padding:3px 8px 2px;transform:rotate(-1.5deg)}
.dg-cond canvas,.dg-tape canvas{image-rendering:pixelated;display:block}
.dg-cname{font-family:var(--font-title);font-size:16px;text-shadow:1px 1px 0 #2a1a14}
.dg-stage{position:relative}
.dg-cv{display:block;image-rendering:pixelated;cursor:none;touch-action:none}
.dg-tip{position:absolute;left:50%;bottom:4px;transform:translate(-50%,0);z-index:2;font-family:var(--font-title);font-size:16px;color:#2a1a14;background:#fff6e4;border:3px solid #2a1a14;box-shadow:3px 3px 0 #2a1a14;padding:3px 10px 1px;white-space:nowrap;pointer-events:none}
.dg-tip.bad{background:#ffd8c8;color:#8a1a14}
.dg-tip.pop{animation:dgPop .3s steps(3)}
@keyframes dgPop{0%{transform:translate(-50%,0) scale(1.25)}100%{transform:translate(-50%,0) scale(1)}}
.dg-tools{display:flex;gap:6px}
.dg-tool:not(.pk-btn),.dg-leave:not(.pk-btn),.dg-rok:not(.pk-btn){display:inline-flex;align-items:center;gap:5px;font-family:var(--font-title);font-size:17px;color:#2a1a14;background:#e8d4a8;border:3px solid #2a1a14;box-shadow:0 4px 0 #2a1a14;padding:3px 10px 2px;cursor:pointer;position:relative;top:0}
.dg-tool:not(.pk-btn):hover,.dg-leave:not(.pk-btn):hover,.dg-rok:not(.pk-btn):hover{background:#f6e6c0;top:-1px}
.dg-tool:not(.pk-btn):active,.dg-leave:not(.pk-btn):active,.dg-rok:not(.pk-btn):active{top:3px;box-shadow:0 1px 0 #2a1a14}
.dg-tool.on:not(.pk-btn){background:#ffd23f;box-shadow:0 4px 0 #2a1a14,inset 0 0 0 2px #fff6c0}
.dg-tool kbd,.dg-leave kbd,.dg-rok kbd{font-family:var(--font-title);font-size:11px;background:#2a1a14;color:#f4e8c8;padding:0 3px;border-radius:0}
.dg-ico{image-rendering:pixelated}
/* [v35 ui-panels] plank buttons (physical/panelKit.js): tools are wooden plaques, the one in hand is gold and sits pressed in */
.dg-tool.pk-btn,.dg-leave.pk-btn,.dg-rok.pk-btn{height:46px;padding:0 6px;gap:6px;font-size:19px}
.dg-tool.pk-btn.on{transform:translateY(2px)}
.dg-tool.pk-btn kbd,.dg-leave.pk-btn kbd,.dg-rok.pk-btn kbd{font-family:var(--font-title);font-size:14px;line-height:1;background:#2a1a14;color:#f4e8c8;padding:2px 4px 1px;border-radius:0;text-shadow:none}
.dg-leave:not(.pk-btn){background:#c8a890}
.dg-tape{display:flex;align-items:center;gap:6px;font-family:var(--font-title);font-size:16px;color:#fff6e4;text-shadow:1px 1px 0 #2a1a14}
.dg-result{position:absolute;display:flex;flex-direction:column;align-items:center;gap:4px;background:#f4e8c8;border:3px solid #2a1a14;box-shadow:4px 4px 0 #2a1a14;padding:8px 16px 10px;animation:dgCard .35s steps(5) both;max-width:46%}
@keyframes dgCard{from{margin-top:30px;opacity:0}to{margin-top:0;opacity:1}}
.dg-rtag{font-family:var(--font-title);font-size:14px;color:#fff;background:var(--rc);border:2px solid #2a1a14;padding:1px 8px 0;text-shadow:1px 1px 0 #2a1a14}
.dg-rname{font-family:var(--font-title);font-size:22px;color:#2a1a14}
.dg-rstamp{font-family:var(--font-title);font-size:20px;color:var(--sc);border:3px solid var(--sc);padding:0 8px;transform:rotate(-6deg);text-shadow:1px 1px 0 #2a1a14;animation:dgStamp .3s steps(3) .25s both}
@keyframes dgStamp{from{transform:rotate(-6deg) scale(2.2);opacity:0}to{transform:rotate(-6deg) scale(1);opacity:1}}
.dg-rline{font-family:var(--font-body);font-size:14px;color:#4a2a14;text-align:center}
/* ---------------- the lab bench */
.lb-wrap{position:fixed;inset:0;z-index:78;display:flex;align-items:center;justify-content:center;background:rgba(18,12,8,.6);pointer-events:auto;animation:dgIn .2s steps(4) both}
.lb-wrap.out{animation:dgOut .2s steps(4) both}
/* [v35 ui-panels] Snapp's bench is a framed wooden board (src/ui/physical/panelKit.js): a nameplate, folder tabs,
   a parchment sheet, a wood-dark specimen crate with paper tags, speech in a comic bubble, plank buttons */
.lb-box{position:relative;width:min(880px,96vw);max-height:94vh;display:flex;flex-direction:column;padding:4px 8px 8px;font-family:var(--font-body);color:#2a1a14}
.lb-top{display:flex;align-items:flex-end;gap:10px;margin:-6px 0 0;padding:0 2px;position:relative;z-index:3}
.lb-face{position:relative;overflow:hidden;width:96px;height:96px;flex:none;margin-top:-44px}
.lb-face>*{position:absolute;left:0;top:0}
.lb-top h2.pk-plaque{margin:0 0 6px;font-size:24px;height:40px;padding:0 10px}
.lb-tabs{flex:1;display:flex;gap:4px;justify-content:flex-end;align-self:flex-end;margin-bottom:-4px}
.lb-top .pk-x{align-self:flex-start;margin:-14px -14px 0 4px}
.lb-body{display:flex;gap:10px;min-height:0;overflow:auto;padding:2px 4px 4px;scrollbar-width:none}
.lb-body::-webkit-scrollbar{display:none}
.lb-crate{width:168px;flex:none;display:flex;flex-direction:column;gap:6px;max-height:62vh;overflow:auto;scrollbar-width:none;padding:2px 0}
.lb-crate::-webkit-scrollbar{display:none}
.lb-crate h3,.lb-side h3{margin:0 0 2px;font-family:var(--font-title);font-weight:400;font-size:20px;color:#fff3d0;text-shadow:2px 2px 0 #2a1a0c;text-align:center}
.lb-spec{display:flex;align-items:center;gap:6px;background:#f4e4bc;box-shadow:0 0 0 2px #2a1a14,2px 3px 0 2px rgba(26,14,6,.45);margin:2px 2px 0;padding:3px 5px;cursor:pointer;font-family:var(--font-title);font-size:16px;line-height:1.05;transform:rotate(-1deg);transition:transform .08s steps(2)}
.lb-spec:nth-child(odd){transform:rotate(1deg)}
.lb-spec:hover{transform:translateY(-2px) rotate(0)}
.lb-spec.on{background:#ffe27a;box-shadow:0 0 0 2px #2a1a14,0 0 0 4px #ffd23f,2px 3px 0 4px rgba(26,14,6,.45);transform:none}
.lb-spec img{image-rendering:pixelated}
.lb-spec i{display:block;width:8px;height:8px;box-shadow:0 0 0 2px #2a1a14;flex:none;margin:0 2px 2px}
.lb-empty{font-size:18px;color:#fff3d0;text-shadow:1px 1px 0 #2a1a0c;text-align:center;line-height:1.2}
.lb-crate .pk-empty{margin:18px 4px 0;max-width:none;transform:rotate(2deg)}
.lb-crate .pk-empty span{font-size:17px}
.lb-mid{flex:1;display:flex;flex-direction:column;align-items:center;gap:12px;min-width:0;padding:6px 8px 10px}
.lb-cv{display:block;image-rendering:pixelated;cursor:none;touch-action:none;box-shadow:0 0 0 3px #2a1a14,4px 5px 0 3px rgba(26,14,6,.4)}
.lb-say{max-width:100%;padding:0 8px;margin-bottom:12px;font-size:19px}
.lb-card{display:flex;gap:12px;align-items:center;padding:0 6px;width:100%;box-sizing:border-box}
.lb-card .nm{font-family:var(--font-title);font-size:24px}
.lb-card .er{font-size:17px;color:#7a5a3a}
.lb-card .fc{font-size:18px}
.lb-card>img{image-rendering:pixelated;flex:none}
.lb-btns{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin-top:4px}
.lb-b{height:46px}
.lb-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:10px;width:100%}
.lb-cell{position:relative;display:flex;flex-direction:column;align-items:center;gap:3px;background:#fffaf0;box-shadow:0 0 0 2px #2a1a14,2px 3px 0 2px rgba(26,14,6,.3);padding:5px 3px 4px;font-family:var(--font-title);font-size:15px;line-height:1.05;text-align:center;cursor:pointer;transition:transform .08s steps(2)}
.lb-cell:hover{transform:translateY(-2px)}
.lb-cell.unk{background:#e8d6aa;cursor:default;color:#8a6a44}
.lb-cell.unk:hover{transform:none}
.lb-cell.shown{background:#fff2b0;box-shadow:0 0 0 2px #2a1a14,0 0 0 4px #ffb020,2px 3px 0 4px rgba(26,14,6,.3)}
.lb-cell b{position:absolute;right:2px;top:2px;font-size:14px;font-weight:400;background:#2a1a14;color:#fff6e4;padding:1px 3px 0}
.lb-cell img{image-rendering:pixelated}
.lb-group{font-family:var(--font-title);font-size:20px;color:#6a3a14;margin:6px 0 0;align-self:flex-start}
.lb-vial{display:flex;flex-direction:column;align-items:center;gap:12px;width:100%}
.lb-slots{display:flex;gap:8px;align-items:center;font-family:var(--font-title);font-size:26px}
.lb-slot{width:60px;height:60px;display:flex;align-items:center;justify-content:center;background:#fffaf0;box-shadow:0 0 0 2px #b0906a;outline:2px dashed #8a6a44;outline-offset:-6px}
.lb-slot.ok{box-shadow:0 0 0 2px #2a1a14,2px 3px 0 2px rgba(26,14,6,.3);outline:0}
.lb-slot img{image-rendering:pixelated}
.lb-note{font-size:18px;text-align:center;max-width:560px;line-height:1.25}
.fsc-btn.vial{background:#c8f0a0}
/* [v36 ui-boards] lab bench empty states: a note on a bed of packing straw in the crate, three pinned how-to
   cards under the mat (find a flag, dig it out, scrub it here) */
.lb-crate.empty{overflow:hidden}
.lb-crate .pk-empty b{font-size:20px}
.lb-straw{flex:1;min-height:60px;margin:6px 2px 0;background-repeat:repeat;background-size:96px 48px;image-rendering:pixelated;box-shadow:inset 0 4px 0 rgba(20,10,4,.55)}
.lb-how{display:flex;align-items:center;justify-content:center;gap:4px;padding:6px 0 2px}
.lb-hstep{position:relative;width:150px;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;gap:1px;padding:4px 2px 2px;text-align:center;color:#5a3a10;transform:rotate(var(--r));box-shadow:3px 4px 0 rgba(60,30,4,.3);animation:lb-pin .3s steps(4) var(--d) both}
.lb-hstep b{font-family:var(--font-title);font-weight:400;font-size:19px;line-height:1;color:#6a3a14}
.lb-hstep span{font-size:15px;line-height:1.1}
.lb-hart{line-height:0}.lb-hart img{image-rendering:pixelated}
.lb-hstep:nth-of-type(3) .lb-hart{animation:lb-scrub .5s steps(2) infinite}
.lb-harrow{flex:none;width:16px;height:12px;background:linear-gradient(90deg,#8a6a3a 0 10px,transparent 10px) 0 4px/16px 4px no-repeat;position:relative}
.lb-harrow::after{content:'';position:absolute;right:0;top:0;width:6px;height:12px;background:linear-gradient(#8a6a3a,#8a6a3a) 0 2px/2px 8px no-repeat,linear-gradient(#8a6a3a,#8a6a3a) 2px 4px/2px 4px no-repeat}
@keyframes lb-pin{0%{opacity:0;transform:translateY(-12px) rotate(var(--r))}70%{opacity:1;transform:translateY(2px) rotate(var(--r))}}
@keyframes lb-scrub{50%{transform:translateX(3px) rotate(-8deg)}}
@media (prefers-reduced-motion: reduce){.lb-hstep,.lb-hart{animation:none!important}}
/* [v36 ui-boards] dig game HUD: the hint is a pinned sticky note on the frame (was a flat white box), the result a
   parchment sheet, the subtitle and key caps at readable sizes */
.dg-tip.f-sticky_note{background:none;box-shadow:3px 4px 0 rgba(30,16,6,.4);padding:2px 8px 0;font-size:18px;color:#5a3a10;bottom:-10px;transform:translate(-50%,0) rotate(-1.5deg)}
.dg-tip.f-sticky_note::before{content:'';position:absolute;left:50%;top:-8px;width:10px;height:10px;margin-left:-5px;background:#d9453b;box-shadow:0 0 0 2px #2a1a14,inset -2px -2px 0 #80202e,inset 2px 2px 0 #ff9a7a}
.dg-tip.f-sticky_note.bad{color:#a8201a}
.dg-tip.f-sticky_note.pop{animation:dgTip .3s steps(3)}
@keyframes dgTip{0%{transform:translate(-50%,-10px) rotate(4deg) scale(1.15)}100%{transform:translate(-50%,0) rotate(-1.5deg)}}
.dg-site em{font-size:17px}
.dg-result.pk-sheet{background:none;border-width:12px 12px 14px 12px;box-shadow:5px 6px 0 rgba(26,14,6,.45);padding:2px 10px 4px}
.dg-result .dg-rline{font-size:16px;line-height:1.2}

`;
  document.head.appendChild(st);
}
