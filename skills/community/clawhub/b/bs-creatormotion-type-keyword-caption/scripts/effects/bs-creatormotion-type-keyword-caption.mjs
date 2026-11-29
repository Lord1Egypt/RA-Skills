export const meta={"slug":"bs-creatormotion-type-keyword-caption","name":"Keyword Caption Build","category":"type","duration":6.8,"description":"A compact caption builds with the spoken idea while key words use the accent color. Two balanced lines keep it readable over the presenter."};
export const defaults={"lines":["Small steps create","visible progress."],"accentWords":["Small","visible"]};

// A caption-style effect: the two lines sit directly above the caption band (never inside it), centred, on a
// quiet lower shade. The face stays clear above them; the bottom band is left to the creator's own subtitles.
const layout={
 '16:9':{fs:58,side:240,lift:18},
 '4:3':{fs:54,side:120,lift:18},
 '3:4':{fs:62,side:64,lift:22},
 '9:16':{fs:72,side:56,lift:28},
};

export default function build({data:d,media,images={},esc:e,aspect='16:9',width:W,height:H,safe,frame}){
 const L=layout[aspect],lines=(d.lines||defaults.lines).slice(0,2),accent=d.accentWords||[],words=lines.flatMap(x=>x.split(/\s+/));let ix=0;
 const bottom=safe.bottom+L.lift,shadeTop=H-bottom-lines.length*L.fs*1.3-140;
 return {duration:6.8,html:`<video id="caption-video" class="caption-video" src="${e(media)}" muted playsinline data-start="0" data-duration="6.8" data-track-index="0"></video><div class="caption-shade"></div><div id="caption-box" class="caption-box">${lines.map(line=>`<div class="caption-line">${line.split(/\s+/).map(w=>`<span id="caption-word-${ix++}" class="caption-word ${accent.includes(w)?'emphasized':''}">${e(w)}</span>`).join(' ')}</div>`).join('')}</div>`,
 css:`.caption-video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:${frame(W,H,{x:.5,y:.42})}}.caption-shade{position:absolute;left:0;right:0;top:${shadeTop.toFixed(0)}px;bottom:0;background:linear-gradient(transparent,rgba(0,0,0,.55) 45%,rgba(0,0,0,.6))}.caption-box{position:absolute;left:${L.side}px;right:${L.side}px;bottom:${bottom}px;text-align:center}.caption-line{font-size:${L.fs}px;line-height:1.24;letter-spacing:-.01em;color:#F5F5F5;margin-top:10px;text-wrap:balance}.caption-word{display:inline-block;color:#F5F5F5;text-shadow:0 2px 6px #000B}.caption-word.emphasized{color:color-mix(in srgb,var(--accent) 45%,#FFFFFF);text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:8px}`,
 js:`${words.map((_,i)=>`tl.from('#caption-word-${i}',{opacity:0,duration:.10,ease:'none'},${(.7+i*(3.25/Math.max(1,words.length-1))).toFixed(3)});`).join('')}`};
}
