document.querySelectorAll('[data-fx]').forEach(b=>{b.onclick=()=>{let k=b.dataset.fx,on=b.getAttribute('aria-pressed')!=='true';if(k==='replay'){document.querySelectorAll('.opening rect').forEach(r=>r.getAnimations().forEach(a=>{a.currentTime=0;a.play()}));return}b.setAttribute('aria-pressed',String(on));if(k==='amp'){document.body.dataset.amp=on?'1.8':'1';b.textContent=on?'减弱声场 −':'增强声场 ＋'}else{document.body.dataset.cluster=on?'1':'0';b.textContent=on?'展开向量 ↙':'聚合向量 ↗'}}});
const mode6=document.body.dataset.exhibit;
function cue6(host,label,run){if(!host)return;let b=document.createElement('button');b.type='button';b.className='cue6';b.textContent=label;host.append(b);b.onclick=()=>run(b)}
if(mode6==='neural'){
 const dots=[...document.querySelectorAll('#model .art circle')],names=['输入特征','隐藏层','向量分量'];let step=-1;
 cue6(document.querySelector('#model .arttext'),'逐层点亮 →',b=>{step=(step+1)%4;dots.forEach(d=>{let i=[85,300,515].indexOf(+d.getAttribute('cx'));d.classList.toggle('dim6',step<3&&i!==step);d.classList.toggle('light6',step===i)});b.textContent=step===3?'逐层点亮 →':`${step+1} / 3 · ${names[step]} →`});
}
if(mode6==='demo')document.querySelectorAll('.steps').forEach(row=>{const steps=[...row.querySelectorAll('.step')];let j=-1;cue6(row.parentElement,'分步讲解 →',b=>{j=(j+1)%(steps.length+1);steps.forEach((s,i)=>{s.classList.toggle('dim6',i!==j&&j<steps.length);s.classList.toggle('light6',i===j)});b.textContent=j===steps.length?'分步讲解 →':(j+1)+' / '+steps.length+' →'})});
if(mode6==='tea')cue6(document.querySelector('#mark .arttext'),'重绘纹样 ↻',()=>document.querySelectorAll('#mark .art path').forEach(p=>p.getAnimations().forEach(a=>{a.currentTime=0;a.play()})));
queueMicrotask(()=>{if(!window.deck.gl&&['audio','neural','demo'].includes(mode6))document.body.classList.add('fallback6')});
