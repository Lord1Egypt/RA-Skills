export const meta={"slug":"bs-creatormotion-transition-polygon-wipe","name":"Polygon Scene Wipe","category":"transition","duration":6.8,"description":"Large angular planes cover one scene and open onto a brief title. A second geometric pass reveals the next scene with a clear editing boundary."};
export const defaults={"beforeTitle":"Too many moving parts","interstitialTitle":"Make it simpler","ordinal":"ONE CHANGE","afterTitle":"One clear next action"};

// Three full-frame stages swap under full-frame polygon masks. The before and after stages are hard splits, so the
// statement never sits on a face or in the caption band: landscape puts the photo edge to edge in one half (right
// for before, left for after) and the statement on the grid in the other; portrait puts the statement on top and the
// photo filling the lower part (from just above the middle, so a face stays clear of the caption band). The interstitial is a condensed uppercase stamp centred between the caption bands.
const layout={
 '16:9':{h1:96,label:26,mid:150,midMax:1500,ord:30,pad:96},
 '4:3':{h1:80,label:24,mid:128,midMax:1200,ord:28,pad:72},
 '3:4':{split:.48,h1:124,label:28,mid:190,midMax:940,ord:30,pad:70},
 '9:16':{split:.43,h1:150,label:32,mid:220,midMax:940,ord:32,pad:70},
};

export default function build({data:d,images={},esc:e,aspect='16:9',portrait,width:W,height:H,safe}){
 for(const key of ['before-image','after-image'])if(!images[key])throw new Error('Missing '+key+'. Use a bundled default or a user image.');
 const L=layout[aspect],sx=.82,half=portrait?Math.round(H*L.split):Math.round(W/2);
 // Regions [left, top, width, height] for the photo and the statement of each split stage.
 const rect=([l,t,w,h])=>`left:${l}px;top:${t}px;width:${w}px;height:${h}px`;
 const photo=side=>portrait?[0,half,W,H-half]:[side==='right'?half:0,0,W-half,H];
 const copy=side=>portrait?[L.pad,safe.top,W-2*L.pad,half-safe.top-48]:[side==='right'?L.pad:half+L.pad,safe.top,half-2*L.pad,H-safe.top-safe.bottom];
 const stage=(id,img,side,label,title,alt,pos)=>`<section class="polygon-scene split" id="${id}"><img class="scene-photo" style="${rect(photo(side))};object-position:${pos}" src="${e(images[img])}" alt="${alt}"/><div class="split-copy" style="${rect(copy(side))}"><span class="mono">${label}</span><h1>${e(title)}</h1></div></section>`;
 return {duration:6.8,
 html:`${stage('poly-before','before-image','right','BEFORE',d.beforeTitle,'Before scene','52% 28%')}<section class="polygon-scene" id="poly-middle"><h1><span class="poly-condensed">${e(d.interstitialTitle)}</span></h1><span class="mono">${e(d.ordinal)}</span></section>${stage('poly-after','after-image','left','AFTER',d.afterTitle,'After scene','45% 40%')}<div id="poly-a" class="poly-plane poly-a"></div><div id="poly-b" class="poly-plane poly-b"></div>`,
 css:`.polygon-scene{position:absolute;inset:0;background:var(--canvas-bg)}
#poly-middle,#poly-after{opacity:0}
.scene-photo{position:absolute;object-fit:cover;display:block}
.split-copy{position:absolute;display:flex;flex-direction:column;justify-content:center;gap:26px}
.split-copy .mono{font-size:${L.label}px;letter-spacing:.1em;color:var(--muted)}
.split-copy h1{font-size:${L.h1}px;line-height:1.02;letter-spacing:-.015em;text-wrap:balance}
#poly-middle{padding:${safe.top}px 0 ${safe.bottom}px;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:30px;text-align:center}
#poly-middle h1{width:${L.midMax}px;display:flex;justify-content:center}
.poly-condensed{flex:none;width:${Math.round(L.midMax/sx)}px;font-size:${L.mid}px;line-height:1;letter-spacing:-.01em;text-transform:uppercase;text-wrap:balance;transform:scaleX(${sx})}
#poly-middle .mono{font-size:${L.ord}px;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
.poly-plane{position:absolute;inset:0;background:var(--accent);pointer-events:none}.poly-a{clip-path:polygon(0 0,100% 0,0 100%)}.poly-b{clip-path:polygon(100% 0,100% 100%,0 100%)}`,
 js:`tl.from('#poly-before h1',{opacity:0,duration:.16},.12);tl.from('#poly-before .mono',{opacity:0,duration:.16},.12);tl.set('#poly-middle',{opacity:1},1.22);tl.set('#poly-after',{opacity:1},4.22);tl.set('#poly-before',{opacity:0},1.22);tl.set('#poly-middle',{opacity:0},4.22);tl.fromTo('#poly-a',{xPercent:-105,yPercent:-105},{xPercent:0,yPercent:0,duration:.28,ease:'power3.in'},.94);tl.fromTo('#poly-b',{xPercent:105,yPercent:105},{xPercent:0,yPercent:0,duration:.28,ease:'power3.in'},.94);tl.to('#poly-a',{xPercent:-105,yPercent:-105,duration:.30,ease:'power4.out'},1.24);tl.to('#poly-b',{xPercent:105,yPercent:105,duration:.30,ease:'power4.out'},1.24);tl.from('#poly-middle h1',{scale:.80,rotation:-6,duration:.34,ease:'power4.out'},1.31);tl.from('#poly-middle .mono',{opacity:0,duration:.18},1.68);tl.to('#poly-a',{xPercent:0,yPercent:0,duration:.28,ease:'power3.in'},3.94);tl.to('#poly-b',{xPercent:0,yPercent:0,duration:.28,ease:'power3.in'},3.94);tl.to('#poly-a',{xPercent:-105,yPercent:-105,duration:.32,ease:'power4.out'},4.24);tl.to('#poly-b',{xPercent:105,yPercent:105,duration:.32,ease:'power4.out'},4.24);`};
}
