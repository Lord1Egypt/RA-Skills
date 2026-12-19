/* Pure record validation/merge/export. Every imported field remains untrusted text. */
(function(root){'use strict';
 const states=['pending','fixed','ignored'],kinds=['text','missing','code','image','link','other'];
 function text(v,n,required=false){if(typeof v!=='string'||v.length>n||(required&&!v.trim()))throw Error('字段缺失或长度超限');return v;}
 function path(v,folder,ext){text(v,2000,true);let p;try{p=decodeURIComponent(v);}catch{throw Error('文件路径编码无效');}if(!p.startsWith(folder+'/')||!p.endsWith(ext)||/[\\?#\x00-\x1f:]/.test(p)||p.split('/').some(x=>x==='..'||x==='.'||x===''))throw Error('只允许资料库内的相对路径');return v;}
 function record(x){
  if(!x||typeof x!=='object'||!/^c-[a-zA-Z0-9-]{1,100}$/.test(x.id))throw Error('纠错编号无效');
  if(!states.includes(x.status)||!kinds.includes(x.kind))throw Error('纠错状态或分类无效');
  for(const t of ['createdAt','updatedAt'])if(typeof x[t]!=='string'||x[t].length>40||!Number.isFinite(Date.parse(x[t])))throw Error('记录时间无效');
  const r={id:x.id,source:text(x.source,2000,true),docPath:path(x.docPath,'site','.html'),markdown:path(x.markdown,'docs','.md'),title:text(x.title,1000,true),anchor:text(x.anchor,2000,true),quote:text(x.quote,4000),prefix:text(x.prefix||'',160),suffix:text(x.suffix||'',160),note:text(x.note,2000,true),kind:x.kind,status:x.status,createdAt:x.createdAt,updatedAt:x.updatedAt};
  if(/[\x00-\x1f]/.test(r.anchor))throw Error('定位锚点无效');
  for(const k of ['sourceSha','markdownSha','blockHash']){if(x[k]!==undefined&&x[k]!==''&&!/^[a-f0-9]{64}$/.test(x[k]))throw Error('版本指纹无效');r[k]=x[k]||'';}
  r.scope=x.scope===undefined?'selection':x.scope;if(!['selection','article'].includes(r.scope))throw Error('纠错范围无效');
  r.page=r.scope!=='article'&&Number.isInteger(x.page)&&x.page>0&&x.page<100000?x.page:null;
  r.image=text(x.image||'',2000);r.endAnchor=text(x.endAnchor||'',2000);r.truncated=Boolean(x.truncated);
  return r;
 }
 function merge(a,b){const map=new Map();for(const raw of [...a,...b]){const r=record(raw),old=map.get(r.id);if(old&&(old.source!==r.source||old.createdAt!==r.createdAt))throw Error('同一编号指向不同记录，已拒绝合并');if(!old||Date.parse(r.updatedAt)>Date.parse(old.updatedAt))map.set(r.id,r);}if(map.size>10000)throw Error('记录超过10000条，请分批归档');return [...map.values()].sort((a,b)=>Date.parse(b.createdAt)-Date.parse(a.createdAt));}
 function pack(records){return {format:'codex-corrections',version:1,exportedAt:new Date().toISOString(),records:merge([],records)};}
 function unpack(x){if(!x||x.format!=='codex-corrections'||x.version!==1||!Array.isArray(x.records)||x.records.length>10000)throw Error('不是支持的纠错JSON文件');return merge([],x.records);}
 function markdown(records){const labels={pending:'待处理',fixed:'已修正',ignored:'不修改'};return '# 教程纠错记录\n\n请核对原件与正文后修改；不要仅按摘录全局替换。原始文档保持不变，修正阅读Markdown并重建HTML/搜索索引，记录处理依据与复验结果。\n\n'+records.map(raw=>{const r=record(raw);return '## '+r.title+'\n\n- 编号：'+r.id+'\n- 范围：'+(r.scope==='article'?'整篇有问题':'局部内容')+'\n- 状态：'+labels[r.status]+'\n- 源资料：'+r.source+'\n- Markdown：'+r.markdown+'\n- 定位：'+r.docPath+'#'+encodeURIComponent(r.anchor)+'\n- 原文页码：'+(r.page||'无')+'\n- 正文SHA256：'+r.markdownSha+'\n\n原文摘录：\n\n'+r.quote.split('\n').map(x=>'> '+x).join('\n')+'\n\n纠错说明：\n\n'+r.note+'\n\n上下文前：'+r.prefix+'\n\n上下文后：'+r.suffix+'\n';}).join('\n---\n\n');}
 const api={record,merge,pack,package:unpack,markdown};if(typeof module==='object'&&module.exports)module.exports=api;else root.CorrectionCore=api;
})(typeof window==='object'?window:globalThis);
