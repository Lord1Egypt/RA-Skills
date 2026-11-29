export const meta={"slug":"bs-creatormotion-type-topic-cloud","name":"Topic Cloud Behind Presenter","category":"type","duration":6.8,"description":"A large topic title appears behind the presenter as related terms gather around it. Varied text sizes communicate a growing field of ideas while the face stays clear."};
export const defaults={"topic":"CREATIVE PRACTICE","terms":["Curiosity","Notes","Experiments","Drafts","Feedback","Repetition","Questions","Attention"]};

// Every position is derived from the canvas and the presenter's face, never from one fixed framing.
// Landscape: the topic splits into two tall groups flanking the head, terms cluster above them in the upper
// corners and below them beside the body. Portrait: the topic stacks above the head and the terms form two
// columns beside the head and neck. All type stays behind the cutout and above the caption band.
const layout={
 '16:9':{mode:'gap',max:300,margin:96,sizes:[82,62,70,56,52,74,48,58]},
 '4:3':{mode:'gap',max:250,margin:64,sizes:[66,50,58,46,44,60,40,48]},
 '3:4':{mode:'stack',max:190,margin:48,sizes:[56,44,50,42,48,40,52,40]},
 '9:16':{mode:'stack',max:210,margin:44,sizes:[62,48,56,46,52,44,58,44]},
};
const units=s=>[...s].reduce((u,c)=>u+(/[\u3000-\u9fff\uff00-\uffef]/.test(c)?1:c===' '?.26:/[A-Z0-9]/.test(c)?.58:/[a-z]/.test(c)?.5:.4),0);
const split=t=>{const w=t.split(/\s+/).filter(Boolean);if(w.length>1){let best=1,diff=1e9;for(let i=1;i<w.length;i++){const d=Math.abs(units(w.slice(0,i).join(' '))-units(w.slice(i).join(' ')));if(d<diff){diff=d;best=i}}return [w.slice(0,best).join(' '),w.slice(best).join(' ')]}const c=[...t];if(c.length<2)return [t];const h=Math.ceil(c.length/2);return [c.slice(0,h).join(''),c.slice(h).join('')];};
const faceAt=(z,f,w,h,pos)=>{if(!z)return {x:w/2,y:h*.42,sw:w,sh:h};const s=Math.max(w/z.width,h/z.height),sw=z.width*s,sh=z.height*s,[px,py]=pos.split(' ').map(parseFloat);return {x:(w-sw)*px/100+sw*f.x,y:(h-sh)*py/100+sh*f.y,sw,sh};};

export default function build({data:d,media,images={},esc:e,aspect='16:9',width:W,height:H,safe,frame,mediaSize,focus}){
 if(!images['presenter-matte'])throw new Error('An aligned presenter-matte alpha video is required.');
 const L=layout[aspect],pos=frame(W,H,{x:.5,y:.44}),F=faceAt(mediaSize,focus||{x:.5,y:.4},W,H,pos),sk=.0699;
 const topic=String(d.topic??defaults.topic).trim(),parts=split(topic),terms=(d.terms||defaults.terms).slice(0,8);
 const text=(s,x,y,anchor,len,fs)=>`<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${anchor}" font-size="${fs.toFixed(1)}" textLength="${len.toFixed(1)}" lengthAdjust="spacingAndGlyphs" transform="translate(${(sk*y).toFixed(1)} 0) skewX(-4)">${e(s)}</text>`;
 let svg='',zones=[],capTop,base;
 const floor=H-safe.bottom-12;
 if(L.mode==='gap'&&parts.length===2){
  const g=[F.x-.145*F.sw,F.x+.145*F.sw],side=[g[0]-L.margin,W-L.margin-g[1]],u=parts.map(units);
  const fs=Math.min(L.max,...u.map((v,i)=>side[i]/(v*.42)));
  base=Math.min(F.y+.12*F.sh,floor-150);capTop=base-.8*fs;
  svg=text(parts[0],g[0],base,'end',Math.min(side[0],u[0]*fs*1.15),fs)+text(parts[1],g[1],base,'start',Math.min(side[1],u[1]*fs*1.15),fs);
  // Upper corners beside/above the head, lower clusters beside the body.
  const body=[F.x-.2*F.sw,F.x+.2*F.sw];
  zones=[{x0:L.margin,x1:g[0],y0:safe.top+16,y1:capTop-20,al:'l'},{x0:g[1],x1:W-L.margin,y0:safe.top+16,y1:capTop-20,al:'r'},{x0:L.margin,x1:body[0],y0:base+34,y1:floor,al:'l'},{x0:body[1],x1:W-L.margin,y0:base+34,y1:floor,al:'r'}];
 }else{
  const lines=L.mode==='gap'?[topic]:parts,avail=W-2*L.margin;
  base=L.mode==='gap'?F.y+.12*F.sh:F.y-.155*F.sh+2;
  const fs=Math.min(L.max,(base-safe.top-12)/(lines.length*.8+(lines.length-1)*.2),...lines.map(s=>avail/(units(s)*.42)));
  capTop=base-(lines.length-1)*fs-.8*fs;
  svg=lines.map((s,i)=>{const y=base-(lines.length-1-i)*fs;return text(s,W/2,y,'middle',Math.min(avail,units(s)*fs*1.15),fs);}).join('');
  const head=[F.x-.18*F.sw,F.x+.18*F.sw],shoulder=Math.min(floor,F.y+.105*F.sh);
  zones=[{x0:L.margin,x1:head[0],y0:base+40,y1:shoulder,al:'l'},{x0:head[1],x1:W-L.margin,y0:base+40,y1:shoulder,al:'r'}];
 }
 // Deal terms round-robin into the zones, size each to fit its zone, then spread each zone's rows evenly.
 const placed=terms.map((t,i)=>({t,i,z:zones[i%zones.length]}));
 const spans=[];
 for(const z of zones){
  const rows=placed.filter(p=>p.z===z),zw=z.x1-z.x0;
  rows.forEach(p=>{p.fs=Math.max(28,Math.min(L.sizes[p.i],zw/(units(p.t.toUpperCase())*1.05)))});
  const total=rows.reduce((a,p)=>a+p.fs,0),gap=rows.length>1?Math.max(8,(z.y1-z.y0-total)/(rows.length-1)):0;
  let y=rows.length>1?z.y0:z.y0+(z.y1-z.y0-total)/2;
  rows.forEach((p,k)=>{const ind=k%2?Math.min(60,Math.max(0,zw-units(p.t.toUpperCase())*p.fs*1.05)):0;
   spans.push(`<span id="cloud-term-${p.i}" data-layout-allow-occlusion style="top:${y.toFixed(0)}px;${z.al==='l'?`left:${(z.x0+ind).toFixed(0)}px`:`right:${(W-z.x1+ind).toFixed(0)}px;text-align:right`};font-size:${p.fs.toFixed(0)}px;max-width:${zw.toFixed(0)}px">${e(p.t)}</span>`);y+=p.fs+gap;});
 }
 return {duration:6.8,html:`<video id="cloud-base" class="cloud-video" src="${e(media)}" muted playsinline data-start="0" data-duration="6.8" data-track-index="0"></video><div class="cloud-tint"></div><div id="cloud-field" class="cloud-field"><div id="cloud-title" data-layout-allow-occlusion><svg role="img" aria-label="${e(topic)}" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${svg}</svg></div>${spans.join('')}</div><video id="cloud-matte" class="cloud-video cloud-foreground" src="${e(images['presenter-matte'])}" muted playsinline data-start="0" data-duration="6.8" data-track-index="1"></video>`,
 css:`.cloud-video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:${pos}}.cloud-tint{position:absolute;inset:0;background:#000;opacity:.47}.cloud-field{position:absolute;inset:0;color:#F5F5F5}#cloud-title{position:absolute;inset:0;transform-origin:${(F.x/W*100).toFixed(1)}% ${(base/H*100).toFixed(1)}%}#cloud-title svg{display:block}#cloud-title text{font-family:var(--font),"Noto Sans SC",sans-serif;fill:currentColor}.cloud-field>span{position:absolute;color:var(--accent);letter-spacing:-.01em;line-height:1;white-space:nowrap;text-transform:uppercase}.cloud-foreground{pointer-events:none}`,
 js:`tl.from('#cloud-title',{opacity:0,scale:.77,duration:.33,ease:'power4.out'},.25);${terms.map((_,i)=>`tl.from('#cloud-term-${i}',{opacity:0,scale:.83,duration:.20,ease:'power4.out'},${(.95+i*.37).toFixed(2)});`).join('')}`};
}
