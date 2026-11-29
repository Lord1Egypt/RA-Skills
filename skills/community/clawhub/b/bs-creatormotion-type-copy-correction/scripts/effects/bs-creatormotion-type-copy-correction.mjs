export const meta={"slug":"bs-creatormotion-type-copy-correction","name":"Copy Card Correction","category":"type","duration":6.8,"description":"An incorrect phrase is crossed out, then replaced with a stronger version on a fresh card. Clear symbols make the correction readable even without narration."};
export const defaults={"before":"Do more.","after":"Finish one useful thing."};

// Both paper strips share one reading position, centred between the top margin and the caption band.
// Portrait strips are narrower and taller so the copy wraps to two balanced lines at a larger size.
const layout={
 '16:9':{w:1450,fs:100,px:110,py:60,badge:104},
 '4:3':{w:1180,fs:90,px:90,py:54,badge:96},
 '3:4':{w:900,fs:112,px:70,py:64,badge:100},
 '9:16':{w:940,fs:128,px:70,py:76,badge:112},
};
const units=s=>[...s].reduce((u,c)=>u+(/[\u3000-\u9fff\uff00-\uffef]/.test(c)?1:c===' '?.26:/[A-Z0-9]/.test(c)?.6:/[a-z]/.test(c)?.46:.4),0);

export default function build({data:d,esc:e,aspect='16:9',safe}){
 const L=layout[aspect];
 // One shared strip width, sized to the longer phrase: compact for short copy, capped so long copy wraps.
 const cw=Math.round(Math.min(L.w,Math.max(L.w*.55,Math.max(units(String(d.before??'')),units(String(d.after??'')))*L.fs+2*L.px+20)));
 return {duration:6.8,html:`<section class="correction-stage"><div id="correction-before" class="correction-card"><h1 data-layout-allow-occlusion><span class="correction-struck">${e(d.before)}<i id="correction-strike"></i></span></h1><strong id="correction-cross" class="correction-badge">×</strong></div><div id="correction-after" class="correction-card"><h1>${e(d.after)}</h1><strong id="correction-check" class="correction-badge">✓</strong></div></section>`,
 css:`.correction-stage{position:absolute;inset:0;padding:${safe.top+L.badge/2}px 0 ${safe.bottom}px;display:grid;place-items:center}.correction-card{grid-area:1/1;position:relative;width:${cw}px;min-height:${Math.round(L.fs*2.4)}px;padding:${L.py}px ${L.px}px;background:var(--surface);border:2px solid var(--ink);border-radius:10px;box-shadow:12px 14px 0 var(--ink);transform-origin:20% 100%;display:flex;align-items:center;justify-content:center}.correction-card h1{font-size:${L.fs}px;line-height:1.06;letter-spacing:-.02em;text-align:center;text-wrap:balance}.correction-badge{position:absolute;right:-${Math.round(L.badge*.3)}px;top:-${Math.round(L.badge*.43)}px;width:${L.badge}px;height:${L.badge}px;border-radius:50%;display:grid;place-items:center;font-size:${Math.round(L.badge*.68)}px;font-weight:400;line-height:1;background:var(--ink);color:var(--bg);border:3px solid var(--bg)}#correction-check{background:var(--accent);color:var(--accent-ink)}.correction-struck{position:relative;display:inline-block}#correction-strike{position:absolute;left:-14px;right:-14px;top:54%;height:6px;background:var(--ink);transform-origin:0 50%}`,
 js:`tl.from('#correction-before',{opacity:0,y:24,duration:.28,ease:'power3.out'},.16);tl.from('#correction-strike',{scaleX:0,duration:.35,ease:'none'},.90);tl.from('#correction-cross',{scale:.70,opacity:0,duration:.20,ease:'power3.out'},1.18);tl.to('#correction-before',{rotation:10,y:350,opacity:0,duration:.34,ease:'power3.in'},2.05);tl.from('#correction-after',{rotation:-3,y:-60,opacity:0,duration:.34,ease:'power4.out'},2.40);tl.from('#correction-check',{scale:.7,opacity:0,duration:.20,ease:'power3.out'},2.92);`};
}
