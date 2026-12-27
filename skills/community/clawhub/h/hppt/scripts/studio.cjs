'use strict';
module.exports=function(s,e,img,check){
 const {layout='split',art='',labels=[],values=[]}=s;
 check(['split','poster','portrait','flip','verse','ledger','classroom'].includes(layout),'未知 studio 构图');
 const A='var(--a)',B='var(--b)',I='var(--ink)',P='var(--panel)',bg='var(--bg)';
 const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
 const path=(d,c=A,w=2,cls='')=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" class="${cls}" stroke-linecap="round"/>`,disk=(x,y,r,c)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`,txt=(x,y,t,c=I,z=21)=>`<text x="${x}" y="${y}" fill="${c}" font-size="${z}" text-anchor="middle" font-weight="600">${e(t)}</text>`;
 const line=(x,y,u,v,c,w)=>path(`M${x} ${y}L${u} ${v}`,c,w),pt=(a,r)=>[300+r*Math.cos(a),218+r*Math.sin(a)];let g='';
 const custom=require('./project-visuals.cjs').art;
 if(Object.hasOwn(custom,art)){g=custom[art](s,e);check(typeof g==='string'&&g.trim(),'原创 SVG 不能为空')}else if(art==='resonance'){
  check(labels.length===2,'resonance 需两个标签');g=seq(10,i=>`<ellipse cx="${130+i*34}" cy="211" rx="${34+i*5}" ry="${52+i*12}" fill="none" stroke="${i===0?A:I}" stroke-opacity="${1-i*.053}" stroke-width="${i?2.2:5}"/>`)+line(35,211,566,211,A)+disk(130,211,9,A)+disk(520,211,6,A)+txt(130,418,labels[0])+txt(475,418,labels[1]);
 }else if(art==='network'){
  check(labels.length===3,'network 需三个标签');let pos=[[65,186],[106,242],[155,294]];
  for(let j=0;j<2;j++)for(let y of pos[j])for(let v of pos[j+1])g+=line(85+j*215,y,300+j*215,v,B,2.3);
  pos.forEach((ys,i)=>{ys.forEach(y=>{let x=85+i*215;g+=disk(x,y,31,P)+disk(x,y,12,i===1?B:A)});g+=txt(85+i*215,408,labels[i])});g+=path('M85 186L300 106L515 155',A,5,'inkline');
 }else if(art==='orbit'){
  check(labels.length===4,'orbit 需四个标签');g=`<circle cx="300" cy="218" r="158" fill="none" stroke="${B}" stroke-width="3" class="inkline"/>`+disk(300,218,96,A)+txt(300,226,labels[0],bg,24);g+=seq(3,i=>{let [x,y]=pt(i*2*Math.PI/3-Math.PI/2,158);return disk(x,y,59,P)+txt(x,y+6,labels[i+1],I,19)});
 }else if(art==='leaf'){
  g=seq(19,i=>path(`M15 ${365+i*3} Q160 ${135+i*12} 295 ${300+i*4} T590 ${258+i*7}`,B,1.2));g+=`<path d="M224 242 Q205 68 439 25 Q433 234 224 242" fill="${A}"/>`+path('M169 285Q318 160 409 61',bg,3)+seq(6,i=>path(`M${242+i*25} ${220-i*24}l${6+i*2} -${63-i*4} M${242+i*25} ${220-i*24}l${82-i*6} -7`,bg,1.7))+disk(118,80,30,B);
 }else if(art==='bridge'){
  check(values.length>=3&&values.length<=6&&labels.length===values.length&&values.every(Number.isFinite),'bridge 需3–6组数值，首尾为合计');let sum=values[0],levels=[0,sum];values.slice(1,-1).forEach(v=>levels.push(sum+=v));check(Math.abs(sum-values.at(-1))<1e-6&&Math.min(...levels)>=0&&Math.max(...levels)>0,'桥图合计或范围错误');const step=560/values.length,Y=v=>368-v*289/Math.max(...levels);g=line(12,369,588,369,I,1);g+=seq(values.length,i=>{const last=i===values.length-1,a=last?0:levels[i],v=values[i],b=a+v,x=20+step*i,y=Math.min(Y(a),Y(b));return `<rect x="${x+12}" y="${y}" width="${step-24}" height="${Math.abs(Y(b)-Y(a))}" fill="${i===0||last?I:v<0?B:A}"/>`+txt(x+step/2,y-13,(i&&!last&&v>0?'+':'')+v,I,22)+txt(x+step/2,400,labels[i],I,18)+(last?'':line(x+step-12,Y(b),x+step+12,Y(b),I,1))});g+=txt(300,440,s.unit||'',I,15)
 }else check(!art,'未知图解');
 const visual=s.image?`<button class="zoom-image art" aria-label="放大图片"><img alt="${e(s.alt||s.title)}" src="${img(s.image)}"></button>`:`<div class="art">${g?`<svg role="img" aria-label="${e(s.alt||s.title)}" viewBox="0 0 600 460">${g}</svg>`:''}</div>`;
 return `<div class="folio"><b>${e(s.series)}</b><span>${e(s.index)}</span></div><div class="mainart ${layout}"><div class="arttext">${s.kicker?`<div class="accent">${e(s.kicker)}</div>`:''}${s.stat?`<strong class="stat">${e(s.stat)}</strong>`:''}<h1>${e(s.title)}</h1><p>${e(s.text)}</p>${s.answer?`<button class="reveal6" aria-expanded="false">揭晓答案</button><div class="answer" aria-hidden="true">${e(s.answer)}</div>`:''}</div>${visual}</div><div class="credit"><span>${e(s.note)}</span><span>${e(s.caption)}</span></div>`;
};
