// Writes one self-contained HTML file. No server, and its own policy forbids loading or sending anything.
import path from 'node:path';
import { home, writeFile } from './util.mjs';
import { everything, driftText } from './store.mjs';

const CSS = `
:root{--bg:#f4f5f1;--sheet:#fdfdfb;--ink:#1d2420;--soft:#5d6862;--rule:#d9ded7;--mark:#0f6b57;--wash:#e4efe9;--warn:#9a4a12}
@media(prefers-color-scheme:dark){:root{--bg:#141816;--sheet:#1b201d;--ink:#e6ebe7;--soft:#98a49d;--rule:#2f3833;--mark:#6cc9ae;--wash:#20332c;--warn:#e5a06b}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:40px 20px 80px}
h1{font-size:1.7rem;line-height:1.2;margin:0 0 4px;letter-spacing:-.01em}
.sub{color:var(--soft);margin:0 0 24px}
.bar{position:sticky;top:0;background:var(--bg);padding:12px 0;display:flex;gap:10px;flex-wrap:wrap;z-index:1}
input,select{font:inherit;color:inherit;background:var(--sheet);border:1px solid var(--rule);border-radius:8px;padding:9px 12px;min-height:44px}
input{flex:1 1 240px;min-width:0}select{max-width:100%}
input:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--mark);outline-offset:2px}
h2{font-size:1rem;margin:30px 0 8px;color:var(--soft);font-weight:600}
details{background:var(--sheet);border:1px solid var(--rule);border-radius:10px;margin:8px 0}
summary{cursor:pointer;list-style:none;padding:12px 16px;display:grid;grid-template-columns:92px 1fr;gap:2px 14px;border-radius:10px}
summary::-webkit-details-marker{display:none}
.kind{color:var(--mark);font-weight:600;font-size:.88rem;line-height:1.7}.session .kind{color:var(--soft)}
.title{overflow-wrap:anywhere}.meta{grid-column:2;color:var(--soft);font-size:.86rem;overflow-wrap:anywhere}
.warn{color:var(--warn)}
.old .title{text-decoration:line-through;color:var(--soft)}
.body{border-top:1px solid var(--rule);padding:4px 16px 16px;overflow-wrap:anywhere}
.body h3{font-size:.9rem;margin:16px 0 4px}.body ul{margin:0;padding-left:20px}.body p{margin:8px 0;white-space:pre-wrap}
code{font:.88em ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:var(--wash);border-radius:4px;padding:1px 4px}
.none{color:var(--soft);padding:24px 0}
@media(max-width:520px){summary{grid-template-columns:1fr}.meta{grid-column:1}}
`;

const JS = `
const data=JSON.parse(document.getElementById('data').textContent);
const $=(s)=>document.querySelector(s),el=(t,c,x)=>{const n=document.createElement(t);if(c)n.className=c;if(x!==undefined)n.textContent=x;return n};
const inline=(node,text)=>{text.split(/(\`[^\`]+\`)/).forEach(p=>node.append(p[0]==='\`'&&p.length>2?el('code','',p.slice(1,-1)):p));return node};
function body(text){const box=el('div','body');let list=null;for(const line of text.split('\\n')){
 if(/^# /.test(line)||!line.trim()){list=null;continue}
 if(/^## /.test(line)){list=null;box.append(el('h3','',line.slice(3)));continue}
 if(/^- /.test(line)){if(!list){list=el('ul');box.append(list)}list.append(inline(el('li'),line.slice(2)));continue}
 list=null;box.append(inline(el('p'),line))}return box}
const date=(w)=>{const d=new Date(w);return isNaN(d)?'':d.toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'})};
function card(r){const d=el('details',r.type+(r.replaced_by?' old':'')),s=el('summary');
 s.append(el('span','kind',r.type==='note'?r.kind:'session'),el('span','title',r.type==='note'?r.body.split('\\n')[0]:r.title));
 const m=el('span','meta',[r.id,date(r.when),data.many?r.project:'',r.branch||'',r.files.slice(0,3).join(', ')+(r.files.length>3?' +'+(r.files.length-3):''),r.pinned?'pinned':''].filter(Boolean).join(' · '));
 if(r.replaced_by)m.append(el('span','warn',' · replaced by '+r.replaced_by));else if(r.drift)m.append(el('span','warn',' · '+r.drift));
 s.append(m);d.append(s,body(r.body));return d}
function draw(){const q=$('#q').value.toLowerCase().split(/\\s+/).filter(Boolean),k=$('#k').value,p=$('#p')?.value;
 const hit=data.records.filter(r=>(!k||(k==='session'?r.type==='session':r.kind===k))&&(!p||r.project===p)&&q.every(w=>(r.id+' '+r.title+' '+r.body+' '+r.files.join(' ')).toLowerCase().includes(w)));
 const out=$('#out');out.textContent='';
 for(const [name,type] of [['Decided and learned','note'],['Sessions','session']]){const part=hit.filter(r=>r.type===type);if(part.length){out.append(el('h2','',name+' ('+part.length+')'));part.forEach(r=>out.append(card(r)))}}
 if(!hit.length)out.append(el('p','none',data.records.length?'Nothing matches those words.':'Nothing has been recorded yet. Work through a session with hindcraft on, then make this page again.'))}
const kinds=[...new Set(data.records.map(r=>r.type==='session'?'session':r.kind))];kinds.forEach(k=>$('#k').append(new Option(k,k)));
if(data.many)[...new Set(data.records.map(r=>r.project))].forEach(p=>$('#p').append(new Option(p,p)));else $('#p').remove();
['#q','#k','#p'].forEach(s=>$(s)?.addEventListener('input',draw));draw();
`;

export function writePage(projects, file = path.join(home(), 'page.html')) {
  const records = projects.flatMap((p) => everything(p).map(({ file: _, session: __, ...r }) => ({ ...r, drift: driftText({ ...r }, p) })));
  const many = projects.length > 1;
  const title = many ? 'All projects' : projects[0]?.name || 'hindcraft';
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
  // Escaping < keeps recorded text from ever closing the data block.
  const json = JSON.stringify({ many, records }).replace(/</g, '\\u003c').replace(/[\u2028\u2029]/g, ' ');
  writeFile(file, `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>${esc(title)} · hindcraft</title><style>${CSS}</style></head>
<body><main><h1>${esc(title)}</h1><p class="sub">What your sessions left behind, as of ${esc(new Date().toLocaleString('en-US', { dateStyle: 'medium', timeStyle: 'short' }))}.</p>
<div class="bar"><input id="q" type="search" placeholder="Search words, files or ids" aria-label="Search"><select id="k" aria-label="Kind"><option value="">Everything</option></select><select id="p" aria-label="Project"><option value="">Every project</option></select></div>
<div id="out"></div></main>
<script type="application/json" id="data">${json}</script><script>${JS}</script></body></html>
`);
  return file;
}
