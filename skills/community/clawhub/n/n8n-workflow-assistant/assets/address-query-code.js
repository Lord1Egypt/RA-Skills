// Optional Code-node example for an address-query project, not a universal n8n policy.
// Run once for all items; expected trigger input is {body:{input:string}}.
const text=String($input.first()?.json.body?.input??'').trim();
const isPing=/(^|[^a-z0-9_])ping(?=$|[^a-z0-9_])/i.test(text);
// Capture complete candidates BEFORE validating. No octet/group-count cap here.
// Independent passes prevent labels like "ping:192.0.2.1" from consuming part of an IP.
const scan=text.replace(/(^|[^a-z0-9_])ping(?=$|[^a-z0-9_])(?:\s*[:：])?/ig,'$1 ');
const ipSpans=[...scan.matchAll(/\d+(?:\.\d+)+/g)].map(m=>({raw:m[0],start:m.index,end:m.index+m[0].length}));
const macSpans=[...scan.matchAll(/[A-Za-z0-9]+(?:[:-]+[A-Za-z0-9]*)+/g),...scan.matchAll(/(?<![A-Za-z0-9])[0-9A-Fa-f]{10,}(?![A-Za-z0-9])/g)]
 .map(m=>({raw:m[0],start:m.index,end:m.index+m[0].length}))
 .filter(m=>!ipSpans.some(p=>m.start<p.end&&m.end>p.start));
const candidates=[...ipSpans,...macSpans].sort((a,b)=>a.start-b.start).map(m=>m.raw);
const targets=[],invalid=[],seen=new Set();
for(const raw of candidates){
 let value,type,reason;
 if(raw.includes('.')){
  const parts=raw.split('.');
  if(parts.length===4&&parts.every(x=>/^(0|[1-9]\d{0,2})$/.test(x)&&Number(x)<=255)){type='ip';value=raw;}
  else reason='IPv4段数或取值不合法';
 }else if(/^(?:[0-9a-f]{12}|[0-9a-f]{2}(?::[0-9a-f]{2}){5}|[0-9a-f]{2}(?:-[0-9a-f]{2}){5})$/i.test(raw)){
  type='mac';value=raw.replace(/[:-]/g,'').toUpperCase().match(/.{2}/g).join(':');
 }else reason='MAC格式或分隔符不合法';
 if(reason){invalid.push({value:raw,reason});continue;}
 const key=type+':'+value;if(!seen.has(key)){seen.add(key);targets.push({type,value});}
}
if(!candidates.length&&!isPing)invalid.push({value:text,reason:'未识别到地址'});
const ips=targets.filter(x=>x.type==='ip');
const route=isPing?(invalid.length?'ping_invalid':targets.length===1&&ips.length===1?'ping':'ping_invalid'):(targets.length?'asset':'invalid');
return [{json:{input:text,isPing,route,targets,invalid,targetCount:targets.length,pingIp:route==='ping'?ips[0].value:''}}];
