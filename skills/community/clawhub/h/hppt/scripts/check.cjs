#!/usr/bin/env node
'use strict';
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),{execFileSync}=require('child_process'),assert=require('assert');
const file=path.resolve(process.argv[2]),html=fs.readFileSync(file,'utf8');const count=(html.match(/<section class="slide /g)||[]).length;assert(count);
const ratioMatch=html.match(/data-ratio="([^"]+)"/);const ratio=ratioMatch?ratioMatch[1]:'16:9';const VIEWS={'16:9':[[1920,1080],[1600,900],[1600,1000],[1363,583],[1024,768]],'4:3':[[1600,1200],[1366,1024],[1024,768],[1920,1080],[1600,1000]],'21:9':[[2560,1080],[3440,1440],[1920,1080],[1600,1000],[1600,900]]};
assert(VIEWS[ratio],'未知比例 '+ratio);require('./single.cjs')(html);for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new Function(m[1]);console.log('静态检查通过：',count,'页 /',ratio);if(process.argv.includes('--static'))process.exit();
const session='htmlppt'+process.pid;const ab=(...args)=>execFileSync('agent-browser',['--session',session,'--allow-file-access',...args],{encoding:'utf8',timeout:45000,maxBuffer:4194304}).trim();const act=(...args)=>{const x=ab(...args);ab('snapshot');return x};const ev=s=>JSON.parse(act('eval',s));
async function inspect(){
 const [aw,ah]=(document.body.dataset.ratio||'16:9').split(':').map(Number),AR=aw/ah;
 await document.fonts.ready;await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));const warnings=new Set();
 let errors=[],slides=Array.from(document.querySelectorAll('.slide')),start=deck.page;
 const style=document.createElement('style');style.textContent='*{transition:none!important;animation:none!important}';document.head.append(style);
 await Promise.all([...document.images].map(im=>im.decode().catch(()=>errors.push('图片无法解码'))));
 const box=e=>e.getBoundingClientRect(),hit=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2;
 const gl=document.querySelector('#gl'),hasGL=!!(window.deck&&window.deck.gl);
 const sw=Math.min(innerWidth,innerHeight*AR),sh=sw/AR,sx=(innerWidth-sw)/2,sy=(innerHeight-sh)/2,S={left:sx,right:sx+sw,top:sy,bottom:sy+sh};
 const gr=box(gl);
 if(Math.abs(gr.width-sw)>1.5||Math.abs(gr.height-sh)>1.5||Math.abs(gr.left-sx)>1.5||Math.abs(gr.top-sy)>1.5)errors.push('粒子画布不等于舞台');
 const base=getComputedStyle(document.body,'::after');
 if(Math.abs(parseFloat(base.width)-sw)>1.5||Math.abs(parseFloat(base.height)-sh)>1.5)errors.push('舞台底色尺寸错误');
 if(getComputedStyle(document.documentElement).backgroundColor!=='rgb(0, 0, 0)')errors.push('根背景不是纯黑');
 const baseZ=Number(base.zIndex),glZ=Number(getComputedStyle(gl).zIndex);
 if(!(baseZ<glZ))errors.push('图层顺序错误：底色遮挡粒子');
 let anchor=null;
 for(const [i,s] of slides.entries()){
   deck.show(i);
   await Promise.all([...s.querySelectorAll('img')].map(im=>im.decode().catch(()=>errors.push(`${i+1}: 图片解码失败`))));
   const fail=t=>errors.push(`${i+1}: ${t}`),root=s.querySelector('.inner'),r=box(root);
   if(!s.classList.contains('on')||document.querySelectorAll('.slide.on').length!==1)fail('当前页');
   if(slides.filter(el=>el.getClientRects().length).length!==1)fail('多页同时可见');if(!s.getClientRects().length)fail('当前页隐藏');
   if(getComputedStyle(s).backgroundColor!=='rgba(0, 0, 0, 0)')fail('页面有不透明底色，可能遮挡粒子');
   if(r.left<sx-1||r.right>sx+sw+1||r.top<sy-1||r.bottom>sy+sh+1)fail('内容超出舞台');
   if(+s.dataset.scale*18<12)fail('正文过小，需精简或改用合适视口');
   if(s.classList.contains('content')){
     if(getComputedStyle(root).height!=='720px')fail('内容画布高度未固定为 720px');
     if(Number(getComputedStyle(root).zIndex)<=glZ)fail('正文图层低于粒子');
     const ht=r.top-sy,h1=s.querySelector('.inner h1'),tt=h1?box(h1).top-sy:null;
     if(anchor===null)anchor={ht,tt};else{if(Math.abs(anchor.ht-ht)>2)fail('内容区顶部未对齐');if(tt!==null&&anchor.tt!==null&&Math.abs(anchor.tt-tt)>2)fail('标题基线未对齐')}
   }
   if(s.dataset.scene&&hasGL){
     if(+getComputedStyle(gl).opacity<.05)fail('场景粒子未显示');
     if(Math.abs((gl.width/gl.height)-AR)/AR>0.03)fail('粒子缓冲比例不等于舞台');
   }
   for(const svg of root.querySelectorAll('.chartbox svg,.art svg')){const v=box(svg),labels=[];for(const t of svg.querySelectorAll('text')){const b=box(t);if(b.left<v.left-1||b.right>v.right+1||b.top<v.top-1||b.bottom>v.bottom+1||labels.some(z=>hit(z,b)))fail('图表标签重叠或越界 '+t.textContent);labels.push(b)}}
   const zones=[...document.querySelectorAll('nav,.brand:not([hidden]),#number,.on .glyph')].map(box),text=[];let w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
   const scale=r.width/root.offsetWidth||1, media=[...root.querySelectorAll('img,video')].filter(e=>!e.closest('[data-decorative]')&&getComputedStyle(e).visibility!=='hidden').map(box);
   const warn=(msg,e)=>warnings.add(`${i+1}: ${msg} ${e.textContent.trim().slice(0,16)}`);
   const lines=new Map(),cards=new Map(),groups=new Map();
   while(w.nextNode()){
     const n=w.currentNode,e=n.parentElement;if(!n.textContent.trim()||getComputedStyle(e).visibility==='hidden')continue;
     if(!e.closest('code,pre,svg')&&/\S(?:[ ]{2,}|　+)\S/u.test(n.textContent))warn('空格对齐',e);
     const range=document.createRange();range.selectNodeContents(n);
     const block=e.closest('p,li,h1,h2,h3,blockquote,.label-row>span,[data-center-text],.txt>div'),card=e.closest('article,[data-card],[data-center-text],.label-row');
     for(const b of range.getClientRects()){
       if(!b.width||!b.height)continue;
       if(b.left<S.left-1||b.right>S.right+1||b.top<S.top-1||b.bottom>S.bottom+1||zones.some(z=>hit(z,b))||text.some(z=>hit(z,b)))fail('文字重叠或越界 '+n.textContent.slice(0,15));
       if(media.some(z=>hit(z,b)))fail('图文碰撞 '+n.textContent.slice(0,15));text.push(b);
       for(const [key,map] of [[block,lines],[card,cards]])if(key){if(!map.has(key))map.set(key,[]);map.get(key).push(b)}
     }
   }
   for(const [e,rects] of lines){
     const cs=getComputedStyle(e),fs=parseFloat(cs.fontSize),lh=parseFloat(cs.lineHeight)/fs;
     if(!fs)continue;const rows=[];
     for(const b of rects){let row=rows.find(x=>Math.abs(x.y-b.top)<fs*scale*.5);if(!row){row={y:b.top,l:b.left,r:b.right};rows.push(row)}row.l=Math.min(row.l,b.left);row.r=Math.max(row.r,b.right)}
     if(rows.length<2)continue;
     if(lh<1.1||lh>1.95)warn('行距异常',e);
     const last=rows.at(-1);if((last.r-last.l)<1.35*fs*scale&&/[一-鿿]$/u.test(e.textContent.trim()))warn('末行疑似孤字',e);
     if(e.matches('.label-row>span')&&rows.some(x=>Math.abs(x.l-rows[0].l)>3*scale))warn('续行错位',e);
   }
   for(const [e,rs] of cards){
     const c=box(e),g=[Math.min(...rs.map(b=>b.left-c.left)),Math.min(...rs.map(b=>c.right-b.right)),Math.min(...rs.map(b=>b.top-c.top)),Math.min(...rs.map(b=>c.bottom-b.bottom))].map(x=>x/scale);
     if(Math.min(...g)<-3)fail('文字越出卡片 '+e.textContent.slice(0,12));else if(Math.min(...g)<7)warn('卡片贴边',e);
     if(e.matches('[data-center-text]')&&Math.abs(g[2]-g[3])>6)warn('上下留白不均',e);
     if(e.matches('.label-row')&&e.children.length===2){const a=box(e.children[0]),b=box(e.children[1]);if((b.left-a.right)/scale<6)warn('标签间隔过小',e)}
     if(!groups.has(e.parentElement))groups.set(e.parentElement,[]);groups.get(e.parentElement).push(e);
   }
   for(const [parent,els] of groups){
     if(els.length<2)continue;
     for(const prop of ['paddingLeft','paddingTop']){const vals=els.map(e=>parseFloat(getComputedStyle(e)[prop]));if(Math.max(...vals)-Math.min(...vals)>5)warn('同组内距不一致',parent)}
     if(parent.matches('[data-equal-row]')&&els.length>2){const rects=els.map(box).sort((a,b)=>a.left-b.left),gaps=rects.slice(1).map((b,j)=>b.left-rects[j].right);if(Math.max(...gaps)-Math.min(...gaps)>4*scale)warn('同组间隔不均',parent)}
   }
   for(const btn of root.querySelectorAll('.zoom-image'))if(['marginTop','marginRight','marginBottom','marginLeft'].some(k=>Math.abs(parseFloat(getComputedStyle(btn)[k]))>1))warn('图片按钮额外边距',btn);
   for(let el of root.querySelectorAll('article,h1,h2,li,p,.layers>div,.rows button'))if(el.scrollWidth>el.clientWidth+3)fail('横向溢出 '+el.tagName);
   const zoom=root.querySelector('.zoom-image');if(zoom){zoom.click();const dlg=document.querySelector('dialog');if(!dlg.open||!dlg.querySelector('img'))fail('图片放大');dlg.close()}
   const nodes=root.querySelectorAll('.node');if(nodes.length&&root.querySelectorAll('.track').length!==nodes.length-1+root.querySelectorAll('.outputs article').length)fail('连线数');
 }
 for(const b of document.querySelectorAll('[data-go]')){b.click();if(slides[deck.page-1].id!==b.dataset.go)errors.push('目录目标错误')}
 style.remove();deck.show(start-1);return {width:innerWidth,warnings:[...warnings],errors:[...new Set(errors)]}
}
const temp=fs.mkdtempSync(path.join(require('os').homedir(),'.ppt-qa-')),copy=path.join(temp,'only.html');
try{fs.copyFileSync(file,copy);act('open','about:blank');act('set','offline','true');act('open',pathToFileURL(copy).href);assert.equal(ev('navigator.onLine'),false);assert.equal(ev('deck.page'),1);let errors=[];for(const [w,h] of VIEWS[ratio]){act('set','viewport',String(w),String(h));const res=ev(`(${inspect.toString()})()`);assert.equal(res.width,w);console.log(w,h,'ERROR',res.errors.length,'WARNING',res.warnings.length);for(const msg of res.warnings)console.warn('WARNING',msg);for(const msg of res.errors)console.error('ERROR',msg);errors.push(...res.errors)}if(count>1){act('press','ArrowRight');act('reload');assert.equal(ev('deck.page'),2);act('press','Home');assert.equal(ev('deck.page'),1)}assert.equal(ev(`performance.getEntriesByType('resource').filter(e=>!e.name.startsWith('data:')).length`),0,'发现外部资源');console.log('单 HTML 隔离断网检查通过');const err=ab('errors');if(err)throw Error('浏览器异常：'+err.slice(0,500));assert(!errors.length,'排版检查未通过');console.log('舞台比例、标题基线、图层、翻页与刷新检查通过')}finally{try{ab('close')}catch{}fs.rmSync(copy,{force:true});fs.rmdirSync(temp)}
