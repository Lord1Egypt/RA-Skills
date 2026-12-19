(()=>{
 'use strict';document.documentElement.classList.add('has-reader');let size=17;
 try{size=Number(localStorage.getItem('codex-reader-size'))||17;}catch{}
 function setSize(n){size=Math.max(14,Math.min(23,n));document.documentElement.style.setProperty('--reader-size',size+'px');try{localStorage.setItem('codex-reader-size',size);}catch{}}
 setSize(size);document.querySelectorAll('[data-font]').forEach(button=>button.addEventListener('click',()=>setSize(button.dataset.font==='reset'?17:size+Number(button.dataset.font))));
 function legacyCopy(text){
  const focus=document.activeElement,field=document.createElement('textarea');field.value=text;field.readOnly=true;field.setAttribute('aria-hidden','true');
  field.style.cssText='position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;pointer-events:none';document.body.append(field);
  let ok=false;try{field.select();field.setSelectionRange(0,field.value.length);ok=document.execCommand('copy');}catch{}
  field.remove();try{focus?.focus({preventScroll:true});}catch{}return ok;
 }
 document.querySelectorAll('[data-copy-folder]').forEach(button=>button.addEventListener('click',async()=>{
  const text=button.dataset.copyFolder;let ok=false;try{await navigator.clipboard.writeText(text);ok=true;}catch{ok=legacyCopy(text);}
  button.textContent=ok?'目录路径已复制':'复制受限，请查看视频总表的完整路径';setTimeout(()=>button.textContent='复制目录路径',2500);
 }));
 document.querySelectorAll('.snippet-frame').forEach(frame=>{
  const pre=frame.querySelector('pre code'),bar=frame.querySelector('.snippet-toolbar');if(!pre||!bar)return;
  const button=document.createElement('button');button.type='button';button.textContent='复制代码';
  button.addEventListener('click',async()=>{
   let ok=false;try{await navigator.clipboard.writeText(pre.textContent);ok=true;}catch{ok=legacyCopy(pre.textContent);}
   button.textContent=ok?'已复制':'复制受限，请下载TXT';setTimeout(()=>button.textContent='复制代码',ok?1800:5000);
  });bar.append(button);
 });
})();

// Persistent chapter navigation; the article and existing anchor IDs stay intact.
(()=>{
 'use strict';
 const panel=document.querySelector('.article-outline'),toc=document.getElementById('article-toc');
 if(!panel||!toc)return;
 document.body.classList.add('has-outline');panel.id='outline-panel';
 const toggle=document.createElement('button');toggle.type='button';toggle.className='outline-toggle';toggle.textContent='☰ 本文目录';toggle.setAttribute('aria-controls',panel.id);toggle.setAttribute('aria-expanded','false');
 const backdrop=document.createElement('button');backdrop.type='button';backdrop.className='outline-backdrop';backdrop.setAttribute('aria-label','关闭目录');backdrop.tabIndex=-1;
 document.body.append(toggle,backdrop);
 const closeButton=panel.querySelector('.outline-close'),small=matchMedia('(max-width:1399px)');let previous=null;
 function close(restore=true){document.body.classList.remove('outline-open');toggle.setAttribute('aria-expanded','false');panel.removeAttribute('role');panel.removeAttribute('aria-modal');if(restore&&previous?.isConnected)previous.focus({preventScroll:true});}
 function open(){if(!small.matches)return;previous=document.activeElement;toc.open=true;document.body.classList.add('outline-open');toggle.setAttribute('aria-expanded','true');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');closeButton.focus({preventScroll:true});}
 toggle.addEventListener('click',open);closeButton.addEventListener('click',()=>close());backdrop.addEventListener('click',()=>close());
 document.querySelectorAll('a[href="#article-toc"]').forEach(a=>a.addEventListener('click',e=>{if(small.matches){e.preventDefault();open();}}));
 toc.querySelector('summary').addEventListener('click',e=>e.preventDefault());
 small.addEventListener('change',()=>{close(false);toc.open=true;});
 document.addEventListener('keydown',e=>{
  if(!document.body.classList.contains('outline-open'))return;
  if(e.key==='Escape'){e.preventDefault();close();}
  if(e.key==='Tab'){
   const items=[...panel.querySelectorAll('button,a[href],summary')].filter(el=>el.getClientRects().length),first=items[0],last=items.at(-1);
   if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
   else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
  }
 });
 const links=[...toc.querySelectorAll('a[href^="#"]')],targets=links.map(a=>document.getElementById(decodeURIComponent(a.hash.slice(1))));
 links.forEach((a,i)=>a.addEventListener('click',()=>{if(small.matches){close(false);const h=targets[i];if(h){h.tabIndex=-1;h.focus({preventScroll:true});}}}));
 let pending=false;
 function highlight(){pending=false;let current=0;const limit=Math.max(100,(document.querySelector('.sticky-reading-tools')?.getBoundingClientRect().bottom||0)+30);targets.forEach((h,i)=>{if(h&&h.getBoundingClientRect().top<=limit)current=i;});links.forEach((a,i)=>{if(i===current)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');});}
 addEventListener('scroll',()=>{if(!pending){pending=true;requestAnimationFrame(highlight);}},{passive:true});highlight();
})();
