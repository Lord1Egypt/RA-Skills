(()=>{
 'use strict';const root=document.documentElement,key='codex-reader-theme',system=matchMedia('(prefers-color-scheme: dark)');let choice=null;
 try{const v=localStorage.getItem(key);if(v==='dark'||v==='light')choice=v;}catch{}
 function apply(){const dark=(choice|| (system.matches?'dark':'light'))==='dark';root.dataset.theme=dark?'dark':'light';document.querySelectorAll('.theme-toggle').forEach(b=>{b.textContent=dark?'☀ 浅色模式':'☾ 深色模式';b.setAttribute('aria-pressed',String(dark));b.setAttribute('aria-label',dark?'切换到浅色模式':'切换到深色模式');});}
 apply();system.addEventListener('change',()=>{if(!choice)apply();});addEventListener('storage',e=>{if(e.key!==key&&e.key!==null)return;choice=e.newValue==='dark'||e.newValue==='light'?e.newValue:null;apply();});
 document.addEventListener('DOMContentLoaded',()=>{
  let holder=document.querySelector('.sticky-reading-tools');
  if(!holder){holder=document.createElement('div');holder.className='sticky-reading-tools';const main=document.querySelector('main');if(!main)return;main.prepend(holder);}
  let bar=holder.querySelector('.reader-toolbar');if(!bar){bar=document.createElement('nav');bar.className='theme-toolbar';bar.setAttribute('aria-label','外观设置');holder.append(bar);}
  const b=document.createElement('button');b.className='theme-toggle';b.type='button';b.addEventListener('click',()=>{choice=root.dataset.theme==='dark'?'light':'dark';try{localStorage.setItem(key,choice);}catch{}apply();});bar.prepend(b);apply();
  const measure=()=>root.style.setProperty('--reading-top-offset',Math.ceil(holder.getBoundingClientRect().height+24)+'px');
  new ResizeObserver(measure).observe(holder);measure();
 });
})();
