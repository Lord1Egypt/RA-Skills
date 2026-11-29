export const meta={slug:'bs-creatormotion-type-question-bubble',name:'Question Bubble Pause',category:'type',duration:5.2,description:'A solid speech balloon lands quickly. It holds an oversized question beside a dimensional thinking mark.'};
export const defaults={question:'What would make this easier to repeat?'};

// One block — balloon plus thinking mark — centred between the top margin and the caption band.
// Landscape: a wide balloon with the mark low on the right; portrait: a taller balloon with the mark beneath
// its tail, so the question wraps to more lines at a larger size.
const layout={
 '16:9':{block:[1696,740],bubble:[1440,470],mark:[1356,400,340],size:[116,99,82]},
 '4:3':{block:[1260,700],bubble:[1060,460],mark:[960,400,300],size:[104,90,76]},
 '3:4':{block:[960,990],bubble:[960,610],mark:[620,650,340],size:[118,104,88]},
 '9:16':{block:[980,1150],bubble:[980,720],mark:[570,750,400],size:[132,116,98]},
};

export default function build({data:d,esc:e,images={},style,aspect='16:9',width:W,height:H,safe}){
 const text=String(d.question).trim();
 if(!text || text.length>110)throw new Error('Use a question of 1–110 characters; longer copy needs a separate reading shot.');
 const dark=['midnight-ice','charcoal-lime'].includes(style);
 const L=layout[aspect],size=text.length>70?L.size[2]:text.length>48?L.size[1]:L.size[0];
 if(!images.thinker)throw new Error('Supply thinker in --images. A rendered thinking-face image is required.');
 const thinker=`<img src="${e(images.thinker)}" alt="Thinking face">`;
 const [bw,bh]=L.bubble,body=bh-100,r=64,padX=Math.round(bw*.055),padY=40,maskW=bw-2*padX,maskH=body-2*padY;
 const path=`M${r} 0 H${bw-r} Q${bw} 0 ${bw} ${r} V${body-r} Q${bw} ${body} ${bw-r} ${body} H${Math.round(bw*.85)} L${Math.round(bw*.9)} ${body+60} L${Math.round(bw*.71)} ${body} H${r} Q0 ${body} 0 ${body-r} V${r} Q0 0 ${r} 0 Z`;
 const left=(W-L.block[0])/2,top=safe.top+(H-safe.top-safe.bottom-L.block[1])/2;
 return {duration:5.2,html:`<section class="bubble-stage"><div class="bubble-layout"><div id="bubble-question"><svg class="bubble-shape" viewBox="0 0 ${bw} ${bh}" aria-hidden="true"><path d="${path}"/></svg><div class="bubble-copy-mask"><p id="bubble-copy">${e(text)}</p></div></div><div id="bubble-thinker">${thinker}</div></div></section>`,css:`
.bubble-stage{position:absolute;inset:0}
.bubble-layout{position:absolute;left:${left.toFixed(0)}px;top:${top.toFixed(0)}px;width:${L.block[0]}px;height:${L.block[1]}px}
#bubble-question{position:absolute;top:0;left:0;width:${bw}px;height:${bh}px;transform-origin:72% 90%}
.bubble-shape{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.bubble-shape path{fill:${dark?'var(--ink)':'var(--surface)'};stroke:${dark?'none':'var(--ink)'};stroke-width:3;stroke-linejoin:round}
.bubble-copy-mask{position:absolute;left:${padX}px;width:${maskW}px;top:${padY}px;height:${maskH}px;display:flex;align-items:center;justify-content:center;overflow:hidden}
#bubble-copy{width:100%;font-size:${size}px;line-height:1.04;letter-spacing:-.02em;text-align:center;text-wrap:balance;color:${dark?'var(--bg)':'var(--ink)'};transform:skewX(-6deg) scaleX(.97)}
#bubble-thinker{position:absolute;left:${L.mark[0]}px;top:${L.mark[1]}px;width:${L.mark[2]}px;height:${L.mark[2]}px;display:grid;place-items:center;transform:rotate(-8deg);transform-origin:50% 75%}
#bubble-thinker img{width:100%;height:100%;object-fit:contain;${style==='midnight-ice'?'filter:grayscale(1) brightness(1.18);':''}}
`,js:`
const copy=document.getElementById('bubble-copy');
function fitQuestion(){
 copy.style.fontSize='${size}px';
 let px=${size};
 while((copy.scrollHeight>${maskH-8}||copy.scrollWidth>${maskW})&&px>56)copy.style.fontSize=(--px)+'px';
}
fitQuestion();
new ResizeObserver(fitQuestion).observe(document.querySelector('.bubble-copy-mask'));
tl.from('#bubble-question',{scale:.92,y:24,rotation:-1.8,opacity:0,duration:.28,ease:'expo.out'},.16);
tl.from('#bubble-copy',{y:36,opacity:0,duration:.18,ease:'power2.out'},.25);
tl.from('#bubble-thinker',{scale:.82,y:32,rotation:2,opacity:0,duration:.36,ease:'power3.out'},.33);
// A held question is the beat: no floating, blinking, typing or fade to an empty frame.
tl.to('#bubble-thinker',{rotation:-4,duration:.5,ease:'sine.inOut'},1.05);
`};
}
