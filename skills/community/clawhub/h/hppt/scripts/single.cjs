'use strict';
module.exports=function single(html){
 const fail=k=>{throw Error('单文件 HTML：请先内嵌资源 '+k)};
 function css(t){if(/@import\b/i.test(t))fail('@import');for(const m of t.matchAll(/\burl\(\s*(['"]?)(.*?)\1\s*\)/gis))if(!/^(data:|#)/i.test(m[2].trim()))fail('CSS url')}
 const markup=html.replace(/(<script\b[^>]*>)[\s\S]*?<\/script>/gi,'$1').replace(/<style\b[^>]*>([\s\S]*?)<\/style>/gi,(_,t)=>{css(t);return ''});
 for(const [,tag,attrs] of markup.matchAll(/<([\w:-]+)\b((?:[^>"']|"[^"]*"|'[^']*')*)>/g)){
  for(const [,key,a,b,c] of attrs.matchAll(/\s([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/g)){
   const k=key.toLowerCase(),t=tag.toLowerCase(),v=a??b??c;
   if(k==='style')css(v);
   if(['srcset','imagesrcset','srcdoc'].includes(k))fail(k+'（请改为内嵌 src）');
   if(['src','poster','background','data-src'].includes(k)||k==='data'&&t==='object'||['href','xlink:href'].includes(k)&&!['a','area'].includes(t))if(!/^(data:|#)/i.test(v.trim()))fail(t+' '+k);
  }
 }
};
