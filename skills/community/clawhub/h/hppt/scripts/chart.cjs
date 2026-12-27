module.exports=function chart(s,e){
 const {kind:k,items:a,unit=''}=s,ring=k==='donut',bar=k==='bar';
 const valid=(x,m)=>{if(!x)throw Error(s.id+': '+m)};
 valid(['line','column','bar','donut'].includes(k),'kind');valid(Array.isArray(a)&&a.length>=2&&a.length<=(ring?5:bar?6:9),'图表项数超限');
 valid(a.every(q=>typeof q.title==='string'&&q.title.trim()&&Number.isFinite(q.value)&&q.value>=0),'需要名称与非负数值');
 const values=a.map(q=>q.value),sum=values.reduce((n,x)=>n+x,0),max=Math.max(...values);valid(sum>0&&Number.isFinite(sum),'数据总和必须为正且有限');
 const fmt=x=>Number(x.toPrecision(10)).toLocaleString('zh-CN',{maximumSignificantDigits:10}),colors=['var(--a)','var(--b)','#de9241','#9668cd','#bd5168'];
 const txt=(x,y,t,anchor='middle',cls='')=>`<text x="${x}" y="${y}" text-anchor="${anchor}" class="${cls}">${e(t)}</text>`;
 const line=(x,y,u,v)=>`<path d="M${x} ${y}L${u} ${v}" class="chart-rule"/>`;
 const group=(q,i,g)=>`<g class="datum" style="--i:${i}"><title>${e(q.title+'：'+fmt(q.value)+unit)}</title>${g}</g>`;
 let g='';if(ring){let offset=0;g+=txt(270,189,'合计')+txt(270,239,fmt(sum)+unit,'middle','chart-total');
 a.forEach((q,i)=>{let pct=q.value/sum*100,c=colors[i],y=210+(i-(a.length-1)/2)*66;
 g+=group(q,i,`<circle cx="270" cy="210" r="147" pathLength="100" stroke="${c}" fill="none" stroke-width="59" transform="rotate(-90 270 210)" stroke-dasharray="${pct} ${100-pct}" stroke-dashoffset="${-offset}"/><circle cx="576" cy="${y-7}" r="8" fill="${c}"/>`+txt(604,y,q.title,'start')+txt(946,y,fmt(q.value)+unit,'end')+txt(1092,y,fmt(+pct.toFixed(1))+'%','end','chart-bold'));offset+=pct})
 }else if(bar){a.forEach((q,i)=>{let h=376/a.length,y=22+h*(i+.5),w=727*q.value/max;
 g+=group(q,i,txt(206,y+7,q.title,'end')+`<rect x="230" y="${y-15}" width="${w}" height="30" rx="5" fill="${q.value===max?'var(--b)':'var(--a)'}"/>`+txt(249+w,y+7,fmt(q.value)+unit,'start','chart-bold'))})
 }else{let step=max/4,base=10**Math.floor(Math.log10(step));step=Math.ceil(step/base)*base;valid(step>0&&isFinite(step*4),'数值超出范围');let w=1000/a.length,X=i=>113+w*(i+.5),Y=v=>350-v/(4*step)*280;
 for(let j=0;j<=4;j++)g+=line(113,350-j*70,1113,350-j*70)+txt(96,357-j*70,fmt(j*step),'end');g+=txt(113,27,unit?'单位：'+unit:'','start');
 if(k==='line')g+=`<polyline points="${values.map((v,i)=>`${X(i)},${Y(v)}`).join(' ')}" fill="none" stroke="var(--a)" stroke-width="4" stroke-linejoin="round"/>`;
 a.forEach((q,i)=>{let x=X(i),y=Y(q.value),c=q.value===max?'var(--b)':'var(--a)',b=Math.min(86,w*.55);g+=group(q,i,(k==='line'?`<circle cx="${x}" cy="${y}" r="8" stroke="var(--panel)" stroke-width="3" fill="${c}"/>`:`<rect x="${x-b/2}" y="${y}" width="${b}" height="${350-y}" rx="4" fill="${c}"/>`)+txt(x,y-16,fmt(q.value),'middle','chart-bold')+txt(x,389,q.title))})}
 return `<figure class="chartbox"><svg viewBox="0 0 1152 420" role="img" aria-label="${e(s.title+'。'+a.map(q=>q.title+fmt(q.value)+unit).join('，'))}">${g}</svg></figure>`;
};
