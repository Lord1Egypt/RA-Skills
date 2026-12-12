#!/usr/bin/env node
// MelonBuild AST query tool: read the AST in small, targeted slices instead of loading it whole.
// Zero dependencies. Node >= 18.
import {readFileSync,readdirSync,statSync,writeFileSync,unlinkSync,realpathSync,mkdirSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join,basename,extname,resolve} from 'node:path';
import {expandTree} from './expand.mjs';
import {renderCheck,warmup,cacheRoot,contactSheet} from './render-check.mjs';

const USAGE=`mb.mjs <command> <ast.json> [args]

  outline  <ast> [--section <id>] [--all]   screens, state groups, components, connectors
  tokens   <ast>                       colors / type / radius / spacing / shadow usage
  show     <ast> <target...> [--depth N] [--expand]
                                       compact subtree(s) + resolved styles; several targets
                                       share one styles block; --expand inlines component refs
  diff     <ast> <idA> <idB>           what changes from A to B (state merging)
  texts    <ast> [id]                  all text content (deduped)
  check    <ast> --routes <file> [--unit id,...] [--report <file>]
                                       deterministic only: broken images, page errors, the routes file's flows
                                       (interaction steps) and widths (overflow); screenshots each unit next to
                                       its preview frame for you to compare with the design
  images   <ast> [id...] [--sheet <png>]  node → image file; --sheet also saves one picture of all those images
  subset   <ast> <id...> -o <out>      keep only these units (+ the templates and styles they use);
                                       then: melonbuild download-images <out> --image-dir … --output …
  workdir  [project-dir]               (no AST) print this project's work dir (global cache, not in the project)
  warmup   [project-dir]               (no AST) prepare Playwright + a browser for check; run in the background
  prune    <ast> <code-dir...> [--apply]  列出代码未引用的已下载素材；加 --apply 删除

path = <id or template>/<childIndex>/... e.g. 12:34/0/2`;

/** 每个项目一个目录：<全局缓存>/projects/<项目目录名>-<路径哈希>，同名项目互不覆盖 */
function workdir(project){
  let abs=resolve(project);try{abs=realpathSync(abs);}catch{}
  const dir=join(cacheRoot(),'projects',basename(abs).replace(/[^\w.-]+/g,'_').slice(0,40)+'-'+createHash('sha1').update(abs).digest('hex').slice(0,8));
  try{mkdirSync(dir,{recursive:true});return dir;}catch(e){
    if(['EPERM','EACCES','EROFS'].includes(e?.code)){const fallback=join(abs,'.melonbuild');mkdirSync(fallback,{recursive:true});return fallback;}
    throw e;
  }
}
const [cmd,file,...rest]=process.argv.slice(2);
// warmup 不读 AST：生码一开始就在后台跑，准备 check 要用的 Playwright 库和浏览器
if(cmd==='warmup'){await warmup(file&&!file.startsWith('-')?file:'.');process.exit(0);}
// workdir 不读 AST：本项目在全局缓存目录下的工作目录（AST、帧图、检查清单都放这里，不进项目）
if(cmd==='workdir'){console.log(workdir(file&&!file.startsWith('-')?file:'.'));process.exit(0);}
const wantsHelp=[cmd,file,...rest].some(a=>a==='-h'||a==='--help');
if(!cmd||!file||wantsHelp){console.log(USAGE);process.exit(cmd?0:1);}
const ast=JSON.parse(readFileSync(file,'utf8'));
const T=ast.templates||{},G=ast.globalStyles||{};
const S_COMP=ast.semantics?.annotations||{},S_ICON=ast.semantics?.icons||{};
const semTag=(n,path)=>{
  const id=n?.id!==undefined?String(n.id):null;
  const sid=n?.__semId||null;
  const t=isRef(n)?n.t:null;
  const comp=(id&&S_COMP[id])||(sid&&S_COMP[sid])||S_COMP[path]||(t&&S_COMP[t]);
  const icon=(id&&S_ICON[id])||(sid&&S_ICON[sid])||S_ICON[path]||(t&&S_ICON[t]);
  return [comp?`[role:${comp}]`:'',icon?`[icon:${icon}]`:''].filter(Boolean).join(' ');
};
const opt=(name,def)=>{const i=rest.indexOf(name);if(i<0)return def;const v=rest[i+1];rest.splice(i,2);return v;};

// ---------- basics ----------
const isRef=n=>n&&typeof n.t==='string';
const kids=n=>Array.isArray(n?.children)?n.children:[];
const tagSemIds=()=>{for(const [k,t] of Object.entries(T))(function tag(n,base){if(!n||typeof n!=='object')return;if(n.id===undefined)n.__semId=base;kids(n).forEach((c,i)=>tag(c,base+'/'+i));})(t.body,k);};
const STYLE_ATTRS=['layout','fills','fontStyle','strokes','effects'];
const short=(s,n)=>{s=String(s).replace(/\s+/g,' ');return s.length>n?s.slice(0,n-1)+'…':s;};
// 图片链接只显示短标识：远程签名 URL 取图片 id 前 8 位，本地路径取文件名
const shortImage=v=>v.replace(/https:\/\/[^\s"')]*?\/images\/([0-9a-f-]{8})[^\s"')]*/g,'img:$1').replace(/(?:\.{0,2}\/)?(?:[^\s"'(),]*\/)+([^\/\s"'(),]+\.(?:svg|png|jpe?g|webp|gif))/g,'$1');
const shortJSON=v=>shortImage(JSON.stringify(v));
const val=v=>{
  if(v&&typeof v==='object'){
    if(typeof v.$param==='string')return '{'+v.$param+'}';
    if('x' in v&&'y' in v&&Object.keys(v).length===2)return v.x+','+v.y;
    return JSON.stringify(v);
  }
  if(typeof v==='string'){
    v=shortImage(v);
    return /^[^\s"=]+$/.test(v)?v:JSON.stringify(v);
  }
  return String(v);
};
const resolved=new Map();
function style(key){
  if(resolved.has(key))return resolved.get(key);
  let v=G[key];
  if(v&&typeof v==='object'&&!Array.isArray(v)&&typeof v.extends==='string'){
    const {extends:ext,...own}=v;let base={};
    for(const b of ext.split(',').map(s=>s.trim()).filter(Boolean)){const bv=style(b);if(bv&&typeof bv==='object')base={...base,...bv};}
    v={...base,...own};
  }
  resolved.set(key,v);return v;
}
// template parameter environment of a ref: params → variant → args (args may point to an outer env)
function envOf(ref,outer={}){
  const t=T[ref.t]||{};const e={...(t.params||{}),...(t.variants?.[ref.args?.variant]||{}),...(ref.args||{})};
  for(const k in e){const v=e[k];if(v&&typeof v==='object'&&typeof v.$param==='string'&&v.$param in outer)e[k]=outer[v.$param];}
  return e;
}
const bind=(v,env)=>v&&typeof v==='object'&&typeof v.$param==='string'&&env&&v.$param in env?env[v.$param]:v;
const imgName=s=>{const m=String(s).match(/url\(([^)]+)\)/);return basename((m?m[1]:String(s)).replace(/["']/g,''));};
const rootHint=(n,key)=>{
  const override=n.nodeHints?.['.'];
  return Object.hasOwn(override??{},key)?override[key]:T[n.t]?.body?.[key];
};

// walk every concrete node; refs are visited as refs, template bodies are walked separately
function walk(list,fn,depth=0,parent=null){for(const n of list){if(fn(n,depth,parent)===false)continue;walk(kids(n),fn,depth+1,n);}}
const bodies=()=>Object.entries(T).map(([name,t])=>[name,t.body]);
function count(n){if(!n)return 0;if(isRef(n))return expandedSize(n.t)+kids(n).reduce((s,c)=>s+count(c),0);return 1+kids(n).reduce((s,c)=>s+count(c),0);}
const sizeMemo=new Map();
function expandedSize(name){if(sizeMemo.has(name))return sizeMemo.get(name);sizeMemo.set(name,0);const s=count(T[name]?.body);sizeMemo.set(name,s);return s;}

// index page-tree ids
const byId=new Map();
walk(ast.nodes,n=>{if(n.id!==undefined&&!byId.has(String(n.id)))byId.set(String(n.id),n);});
for(const [,b] of bodies())walk([b],n=>{if(n.id!==undefined&&!byId.has(String(n.id)))byId.set(String(n.id),n);});
function locate(spec,expanded=false){
  const [head,...steps]=spec.split('/');
  let n=byId.get(head)??byId.get(head.replace('-',':'))??(T[head]?{...T[head].body,__template:head}:null);
  if(!n)throw new Error('not found: '+head);
  if(expanded&&steps.length)n=expandTree(n,T,T[n.__template]?.params,Boolean(n.__template));
  for(const s of steps){
    const list=isRef(n)&&!kids(n).length?[T[n.t]?.body]:kids(n);
    n=list[Number(s)];if(!n)throw new Error('bad path step '+s+' in '+spec);
  }
  return n;
}

// ---------- show ----------
function formatLayout(key){
  const s=style(key);if(!s||typeof s!=='object'||Array.isArray(s))return null;
  for(const v of Object.values(s))if(typeof v==='string'&&v.length>80)return null;
  const q=v=>{const str=String(v);return /\s/.test(str)?`"${str}"`:str;};
  const out=[];
  if(s.mode==='row')out.push('row');
  else if(s.mode==='column')out.push('col');
  else if(s.mode&&s.mode!=='none')out.push(s.mode);
  if(s.alignItems)out.push('align='+s.alignItems);
  if(s.justifyContent&&s.justifyContent!=='flex-start')out.push('justify='+s.justifyContent);
  if(s.gap!==undefined)out.push('gap='+q(s.gap));
  if(s.padding!==undefined)out.push('pad='+q(String(s.padding).replace(/\b0px\b/g,'0')));
  if(s.position==='absolute')out.push('abs');
  else if(s.position==='relative')out.push('rel');
  else if(s.position)out.push('position='+q(s.position));
  if(s.flexGrow===true)out.push('grow');
  else if(s.flexGrow!==undefined&&s.flexGrow!==false)out.push('flexGrow='+q(s.flexGrow));
  if(typeof s.sizing==='string'){
    const [sw,sh]=s.sizing.split('/');
    if(sw==='fill')out.push('w=fill');
    if(sh==='fill')out.push('h=fill');
  }
  const handled=new Set(['mode','alignItems','justifyContent','gap','padding','position','flexGrow','sizing','noShrink','isolation']);
  for(const [k,v] of Object.entries(s)){
    if(handled.has(k)||v===undefined||v===null)continue;
    if(k==='flexBasis'&&s.flexGrow===true&&String(v)==='0')continue;
    out.push(k+'='+q(v));
  }
  if(s.noShrink===false)out.push('noShrink=false');
  return out.length?'['+out.join(' ')+']':'';
}
function attrLine(n,env,note){
  const parts=[];const v=k=>bind(n[k],env);
  for(const k of Object.keys(n)){
    if(['tag','t','id','name','children','text','args','nodeHints','__template','__path','__semId'].includes(k))continue;
    if(k==='width'&&'height' in n){parts.push(val(v('width'))+'x'+val(v('height')));continue;}
    if(k==='height'&&'width' in n)continue;
    const x=v(k);if(x===null||x===undefined)continue; // param resolved to "absent"
    if(k==='layout'&&typeof x==='string'&&x in G){
      const inlined=formatLayout(x);
      if(inlined!==null){if(inlined)parts.push(inlined);continue;}
    }
    if(note)note(x);
    parts.push(k+'='+val(x));
  }
  return parts.join(' ');
}
function show(targets,maxDepth,expand){
  tagSemIds();
  const usedStyles=new Set(),usedTemplates=new Set(),shown=new Set(targets.filter(t=>t.root.__template).map(t=>t.root.__template));
  const note=v=>{if(typeof v==='string'&&v in G)usedStyles.add(v);};
  for(const {spec,root} of targets){
    const lines=[];
    (function rec(n,d,path,env){
      const pad='  '.repeat(d);
      if(isRef(n)&&/^T\d/.test(n.t)&&!kids(n).length&&T[n.t]?.body&&!T[n.t].params){
        // tiny compression templates: inline them instead of making the reader look them up
        return rec(expandTree(n,T,env),d,path,env);
      }
      if(isRef(n)){
        const args=Object.entries(n.args||{}).map(([k,v])=>{v=bind(v,env);note(v);return k+'='+(v===null||v===undefined?'∅':val(v));}).join(' ');
        usedTemplates.add(n.t);
        const name=rootHint(n,'name');
        const heading=name&&!AUTO.test(name)?' "'+short(name,40)+'"':'';
        const sem=semTag(n,path);
        lines.push(pad+'<'+n.t+(n.id!==undefined?' #'+n.id:'')+heading+(sem?' '+sem:'')+(args?' '+args:'')+(kids(n).length?'>':' />')+'  ['+path+']');
        if(kids(n).length&&d<maxDepth)kids(n).forEach((c,i)=>rec(c,d+1,path+'/'+i,env));
        return;
      }
      // TEXT 的图层名多半是内容的旧副本（实例改过文字、图层名还是主组件里的），只会误导；有内容就只给内容
      const named=n.name&&!AUTO.test(n.name)&&!(n.tag==='TEXT'&&String(n.text??'')===n.name);
      const sem=semTag(n,path);
      const head=(n.tag||'?')+(n.id!==undefined?' #'+n.id:'')+(named?' "'+short(n.name,40)+'"':'')+(sem?' '+sem:'');
      const tv=bind(n.text,env);
      // 文案原样完整给出（换行写成 \n）：要逐字写进代码，截断只会写错或逼着再查一次
      const fullText=t=>String(t).replace(/\r?\n|\u2028/g,'\\n');
      const text=n.text!==undefined?'  ⟨'+(tv&&typeof tv==='object'?val(tv):fullText(tv??'∅'))+'⟩':'';
      const a=attrLine(n,env,note);
      lines.push(pad+head+(a?' '+a:'')+text);
      const c=kids(n);
      if(!c.length)return;
      if(d>=maxDepth){lines.push(pad+'  … '+c.length+' children / '+c.reduce((s,x)=>s+count(x),0)+' nodes  → show '+path+(expand?' --expand':''));return;}
      c.forEach((x,i)=>rec(x,d+1,path+'/'+i,env));
    })(expand?expandTree(root,T,T[root.__template]?.params,Boolean(root.__template)):root,0,spec,{});
    // template header when showing a template
    if(root.__template){
      const t=T[root.__template];
      const meta=['uses='+(t.uses??'?'),'nodes='+expandedSize(root.__template)];
      if(t.params)meta.push('params '+shortJSON(t.params));
      if(t.variants)meta.push('variants '+shortJSON(t.variants));
      for(const v of [...Object.values(t.params||{}),...Object.values(t.variants||{}).flatMap(Object.values)])note(v);
      lines.unshift('template '+root.__template+' '+meta.join(' '));
    }
    if(isRef(root)&&!expand)lines.push('  (instance of '+root.t+': show '+root.t+' for its body; use --expand for instance styles and layer names)');
    if(targets.length>1)console.log('=== '+spec);
    console.log(lines.join('\n'));
  }
  const pending=[...usedTemplates].filter(t=>!shown.has(t));
  if(pending.length){
    console.log('\nrefs: '+pending.map(t=>t+'(uses='+(T[t]?.uses??'?')+',nodes='+expandedSize(t)+(T[t]?.params?',params='+Object.keys(T[t].params).join('|'):'')+(T[t]?.variants?',variants='+Object.keys(T[t].variants).join('|'):'')+')').join(' '));
    console.log('  (read several at once: show <ast> '+pending.slice(0,6).join(' ')+' — or --expand to inline them here)');
  }
  if(usedStyles.size){
    console.log('\nstyles:');
    for(const k of [...usedStyles].sort())console.log(k+' '+shortJSON(style(k)));
  }
}

// ---------- units & similarity ----------
// address of a node: its id when it has one, else nearest ancestor id + child indexes
const addr=new Map();
(function rec(list,base){list.forEach((n,i)=>{const a=n.id!==undefined?String(n.id):base+'/'+i;addr.set(n,a);if(!isRef(n))rec(kids(n),a);});})(ast.nodes,'');
const A=n=>addr.get(n)||String(n.id??'?');
function units(){
  const out=[];
  (function rec(list,group){
    for(const n of list){
      // a SECTION about the size of a screen is one screen made of parts, not a board of screens
      if(!isRef(n)&&n.tag==='SECTION'&&group&&dim(n).width&&dim(n).width<=2000&&dim(n).height<=6000){out.push({unit:n,group});continue;}
      if(!isRef(n)&&(n.tag==='SECTION'||n.tag==='CANVAS')){out.push({section:n,group});rec(kids(n),n);continue;}
      out.push({unit:n,group});
    }
  })(ast.nodes,null);
  return out;
}
const normName=s=>String(s||'').replace(/[\d\s_\-]+/g,'').toLowerCase().slice(0,24);
function bag(n,depth=0,b=new Map()){
  if(!n||depth>5)return b;
  const key=depth+':'+(isRef(n)?n.t:n.tag+':'+normName(n.name));
  b.set(key,(b.get(key)||0)+1);
  const c=isRef(n)?kids(n):kids(n);
  for(const x of c)bag(x,depth+1,b);
  return b;
}
function jaccard(a,b){let i=0,u=0;const keys=new Set([...a.keys(),...b.keys()]);for(const k of keys){const x=a.get(k)||0,y=b.get(k)||0;i+=Math.min(x,y);u+=Math.max(x,y);}return u?i/u:0;}
// 自身没有宽高（内容撑开）的屏幕级节点，设计稿尺寸记在 canvasXY 里
const dim=n=>{
  const c=n?.canvasXY||{};
  if(!isRef(n))return {...n,width:n.width??c.width,height:n.height??c.height};
  const b=T[n.t]?.body||{},e=envOf(n);return {...b,width:bind(b.width,e)??c.width,height:bind(b.height,e)??c.height};
};
const wh=d=>(typeof d.width==='number'?d.width:'?')+'x'+(typeof d.height==='number'?d.height:'?');
function texts(n,acc=[],env={}){
  if(!n)return acc;
  if(isRef(n)){
    const t=T[n.t];const e={...(t?.params||{}),...(t?.variants?.[n.args?.variant]||{}),...(n.args||{})};
    for(const k in e){const v=e[k];if(v&&typeof v==='object'&&v.$param)e[k]=env[v.$param];}
    texts(t?.body,acc,e);for(const s of kids(n))kids(s).forEach(c=>texts(c,acc,env));return acc;
  }
  if(n.text!==undefined){const v=typeof n.text==='object'&&n.text?.$param?env[n.text.$param]:n.text;if(typeof v==='string'&&v.trim())acc.push(v.trim());}
  for(const c of kids(n))texts(c,acc,env);
  return acc;
}
// expand a ref one level for similarity purposes (shell template + slot contents)
const flatRef=n=>isRef(n)?{tag:'REF',name:n.t,children:[T[n.t]?.body,...kids(n).flatMap(kids)].filter(Boolean)}:n;
const statePrefix=n=>{const nm=String((isRef(n)?rootHint(n,'name'):n.name)||'');const m=nm.match(/^(.{2,20}?)\s*[-_—–·|｜/]\s*\S/);return m&&!AUTO.test(m[1])?m[1].replace(/页$/,'').trim():null;};
function clusters(list){
  const bags=list.map(u=>bag(flatRef(u))),parent=list.map((_,i)=>i),near=list.map(()=>null);
  const find=i=>parent[i]===i?i:(parent[i]=find(parent[i]));
  for(let i=0;i<list.length;i++)for(let j=i+1;j<list.length;j++){
    if(isRef(list[i])&&isRef(list[j])&&list[i].t===list[j].t&&/^S/.test(list[i].t)){parent[find(j)]=find(i);continue;}
    // designers name state frames "<screen>-<state>": same prefix + same width = same screen
    const pi=statePrefix(list[i]),pj=statePrefix(list[j]);
    if(pi&&pi===pj&&dim(list[i]).width===dim(list[j]).width){parent[find(j)]=find(i);continue;}
    const a=dim(list[i]),b=dim(list[j]);
    if(!a.width||!b.width||Math.abs(a.width-b.width)/Math.max(a.width,b.width)>0.08)continue;
    const s=jaccard(bags[i],bags[j]);
    if(s>=0.5)parent[find(j)]=find(i);
    else if(s>=0.25){if(!near[i]||near[i][1]<s)near[i]=[j,s];if(!near[j]||near[j][1]<s)near[j]=[i,s];}
  }
  const groups=new Map();list.forEach((_,i)=>{const r=find(i);if(!groups.has(r))groups.set(r,[]);groups.get(r).push(i);});
  return {groups:[...groups.values()],near};
}
const AUTO=/^(Frame|Group|Rectangle|Vector|Ellipse|Line|Union|Subtract|image|Mask group)\b[\s\d]*$/i;
function label(n){
  const nm=isRef(n)?rootHint(n,'name'):n.name;
  if(nm&&!AUTO.test(nm))return nm;
  const tx=texts(n)[0];if(tx)return '⟨'+tx+'⟩';
  const src=JSON.stringify(isRef(n)?T[n.t]?.body:n).match(/([^"/\\]+)\.svg/);return src?src[1]+'.svg':nm||'';
}
function skeleton(n){if(!n)return '';if(isRef(n))return n.t;return (n.tag||'')+'('+kids(n).map(skeleton).join(',')+')';}





function outline(){
  const section=opt('--section');
  const bytes=statSync(file).size;
  console.log(`${ast.name||''} fileKey=${ast.fileKey||''} ast=${(bytes/1024).toFixed(0)}KB templates=${Object.keys(T).length} styles=${Object.keys(G).length}`);
  if(ast.connectors?.length){
    console.log('\nconnectors (from --label--> to):');
    for(const c of ast.connectors){
      const nm=(id,alt)=>alt||byId.get(String(id).split('/')[0])?.name||'';
      console.log(`  ${c.from}${c.fromName||nm(c.from)?' "'+short(c.fromName||nm(c.from),30)+'"':''} --${c.label||''}--> ${c.to}${c.toName||nm(c.to)?' "'+short(c.toName||nm(c.to),30)+'"':''}`);
    }
  }
  let entries=units();
  if(section)entries=entries.filter(e=>e.group&&(A(e.group)===section||A(e.group).startsWith(section+'/')));
  const byGroup=new Map();
  for(const e of entries){if(e.unit){const g=e.group?A(e.group):'(root)';if(!byGroup.has(g))byGroup.set(g,{group:e.group,list:[]});byGroup.get(g).list.push(e.unit);}}
  const all=rest.includes('--all');
  const isNote=u=>!isRef(u)&&u.tag==='TEXT';
  const allScreens=[...byGroup.values()].flatMap(g=>g.list).filter(u=>!isNote(u)&&count(u)>12);
  // global clustering so states split across sections still group together
  const {groups,near}=clusters(allScreens);
  const gOf=new Map();let gi=0;
  for(const idxs of groups)if(idxs.length>1){gi++;for(const i of idxs)gOf.set(allScreens[i],gi);}
  const nearOf=new Map(allScreens.map((u,i)=>[u,near[i]&&!gOf.has(u)?allScreens[near[i][0]]:null]));
  // distinctive texts: drop those present in many screens (nav, headers)
  const big=allScreens.filter(u=>count(u)>100);
  const df=new Map();for(const u of big)for(const t of new Set(texts(u)))df.set(t,(df.get(t)||0)+1);
  const common=big.length<4?Infinity:Math.max(3,big.length*0.25);
  const line=u=>{const d=dim(u);
    const tx=[...new Set(texts(u))].filter(t=>(df.get(t)||0)<common).slice(0,5).map(s=>short(s,20)).join(' | ');
    return `${gOf.has(u)?'≈g'+gOf.get(u)+' ':''}${A(u)} ${isRef(u)?'<'+u.t+'> ':''}"${short(label(u),30)}" ${wh(d)} n=${count(u)}${tx?'  '+tx:''}${nearOf.get(u)?'  ~'+A(nearOf.get(u)):''}`;};
  console.log('\nunits (n=nodes; ≈gN = similar frames; ~id = partly similar):');
  const printList=(list,pad)=>{
    const notes=list.filter(isNote);
    const screens=list.filter(u=>allScreens.includes(u)),small=list.filter(u=>!isNote(u)&&!allScreens.includes(u));
    for(const u of screens)console.log(pad+line(u));
    if(all)for(const u of small)console.log(pad+'· '+line(u));
    if(small.length&&!all){const by=new Map();for(const u of small){const k=short(label(u),24);by.set(k,(by.get(k)||0)+1);}
      console.log(pad+'small parts ('+small.length+'): '+[...by].map(([k,c])=>k+(c>1?'×'+c:'')).join(', ')+'  (--all to list)');}
    const txt=n=>String(n.text??n.name??'');
    const ann=notes.filter(n=>!(txt(n).length<=10&&!/[，。,.:：；;!?！？]/.test(txt(n))));
    if(ann.length)console.log(pad+'notes (requirements): '+ann.map(n=>'"'+short(txt(n),all?400:90)+'"').join(' ; '));
  };
  for(const {group,list} of byGroup.values()){
    console.log(group?`SECTION ${A(group)} "${short(group.name||'',50)}" ${list.length} units`:'(root)');
    printList(list,'  ');
    const txt=n=>String(n.text??n.name??'');
    const titles=list.filter(isNote).filter(n=>txt(n).length<=10&&!/[，。,.:：；;!?！？]/.test(txt(n)));
    if(titles.length)console.log('  titles: '+titles.map(n=>'"'+txt(n)+'"').join(' ; '));
  }
  if(gi){
    console.log('\nsame screen (结构相近或同名前缀的帧，可能是同一界面的不同状态；用 diff 看差异):');
    let g=0;
    for(const idxs of groups)if(idxs.length>1){g++;console.log(`  g${g}: `+idxs.map(i=>`${A(allScreens[i])} "${short(label(allScreens[i]),24)}"`).join(' ; '));}
  }

  // components: rank by uses × size, the reuse value
  const comps=Object.entries(T).filter(([k])=>!/^T\d/.test(k)).map(([k,t])=>({k,t,n:expandedSize(k)}));
  comps.sort((a,b)=>(b.t.uses||1)*b.n-(a.t.uses||1)*a.n);
  if(comps.length){
    const shown=all?comps:comps.slice(0,40);
    console.log('\ncomponents by reuse value (C=component, S=screen shell; ×uses n=nodes):');
    for(const {k,t,n} of shown){
      const api=[t.params&&'props:'+Object.keys(t.params).join(','),t.variants&&'variants:'+Object.keys(t.variants).join(','),
        [...new Set(JSON.stringify(t.body).match(/"tag":"slot\d+"/g)?.map(s=>s.match(/slot\d+/)[0]))].join(',')].filter(Boolean).join(' ');
      console.log(`  ${k} ×${t.uses??'?'} n=${n} "${short(label(t.body),28)}"${api?' '+api:''}`);
    }
    if(comps.length>shown.length)console.log(`  … +${comps.length-shown.length} smaller (--all)`);
    const sk=new Map();
    for(const {k,t} of comps){const s=skeleton(t.body);if(s.length<12)continue;if(!sk.has(s))sk.set(s,[]);sk.get(s).push(k);}
    const merges=[...sk.values()].filter(v=>v.length>1);
    if(merges.length)console.log('\nsame skeleton, different values:\n  '+merges.map(v=>v.join('≈')).join('  '));
    // 同名模板按引用次数列出。
    const byName=new Map();
    for(const {k,t,n} of comps){const nm=String(t.body?.name??'');if(!nm||AUTO.test(nm)||n<8)continue;if(!byName.has(nm))byName.set(nm,[]);byName.get(nm).push({k,uses:t.uses??1});}
    const variants=[...byName].filter(([,v])=>v.length>1);
    if(variants.length){
      console.log('\nsame name, drawn differently (同名组件画了几版；diff <A> <B> 看差异):');
      for(const [nm,v] of variants){v.sort((a,b)=>b.uses-a.uses);console.log(`  "${short(nm,20)}": ${v.map(x=>x.k+'×'+x.uses).join(' ')}`);}
    }
  }
}

// ---------- tokens ----------
function tokens(){
  // 数值都是设计稿像素：按屏宽提示倍率，免得把 2x 的值直接写进 CSS
  const SCREEN_TAGS=new Set(['FRAME','GROUP','SECTION','COMPONENT','INSTANCE','COMPONENT_SET']);
  const widths=units().filter(e=>e.unit&&(isRef(e.unit)?SCREEN_TAGS.has(T[e.unit.t]?.body?.tag):SCREEN_TAGS.has(e.unit.tag))).map(e=>dim(e.unit).width).filter(w=>typeof w==='number'&&w>=320&&w<=1300);
  const mode=[...widths.reduce((m,w)=>m.set(w,(m.get(w)||0)+1),new Map())].sort((a,b)=>b[1]-a[1])[0]?.[0];
  if(mode){const scale=mode>=1100?3:mode>=700?2:1;
    console.log(scale>1?`note: 屏宽多为 ${mode}，是 ${scale}x 稿：下面的数值都要 ÷${scale} 再写成 CSS（同一文件里 375/390/414 宽的帧是 1x，单独判断）`:`note: 屏宽多为 ${mode}，1x 稿，数值直接用`);}
  const refs=new Map();
  const src=JSON.stringify({n:ast.nodes,t:T});
  for(const m of src.matchAll(/"([A-Za-z]+_?[A-Za-z0-9]+)"/g))if(m[1] in G)refs.set(m[1],(refs.get(m[1])||0)+1);
  const tally=new Map();const add=(cat,k,w)=>{if(!tally.has(cat))tally.set(cat,new Map());const t=tally.get(cat);t.set(k,(t.get(k)||0)+w);};
  const colorsIn=v=>JSON.stringify(v).match(/#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)/g)||[];
  for(const [k,w] of refs){
    const v=style(k);if(!v)continue;
    const s=JSON.stringify(v);
    if(Array.isArray(v)||v.backgroundImage||v.gradient||v.fontColor){for(const c of colorsIn(v))add('fill',c.replace(/\s+/g,''),w);if(s.includes('gradient'))add('gradient',s.match(/(linear|radial|conic)-gradient\([^"]*\)/)?.[0]||k,w);continue;}
    if(v.family||v.size){add('type',`${v.family||''} ${v.size||''}${v.lineHeight?'/'+v.lineHeight:''} w${v.weight||''}`,w);if(v.color)add('text-color',String(v.color).replace(/\s+/g,''),w);continue;}
    if(v.colors||v.strokeWeight){for(const c of colorsIn(v.colors))add('stroke',c.replace(/\s+/g,'')+' '+(v.strokeWeight||''),w);continue;}
    if(v.boxShadow||v.backdropFilter||v.filter||v.textShadow){add('effect',v.boxShadow||v.textShadow||v.backdropFilter||v.filter,w);continue;}
    if(v.gap)add('gap',v.gap,w);if(v.padding)add('padding',v.padding,w);
  }
  const zero=r=>/^(0(px)?\s*)+$/.test(String(r).trim());
  walk(ast.nodes,n=>{if(n.borderRadius&&typeof n.borderRadius==='string'&&!zero(n.borderRadius))add('radius',n.borderRadius,1);});
  for(const [,b] of bodies())walk([b],n=>{if(n.borderRadius&&typeof n.borderRadius==='string'&&!zero(n.borderRadius))add('radius',n.borderRadius,1);});
  for(const [cat,t] of tally){
    const top=[...t].sort((a,b)=>b[1]-a[1]).slice(0,cat==='effect'||cat==='gradient'?8:20);
    console.log(cat+': '+top.map(([k,c])=>short(k,cat==='effect'||cat==='gradient'?90:48)+' ×'+c).join(' ; '));
  }
}

// ---------- diff ----------
// 模板参数作用在哪个图层上：参数名 → 「图层名 字段」，diff 里标出来，下游不用再去翻模板
const whereMemo=new Map();
function paramWhere(name){
  if(whereMemo.has(name))return whereMemo.get(name);
  const out={};
  whereMemo.set(name,out); // 先占位，防止模板互相引用时死循环
  walk([T[name]?.body].filter(Boolean),n=>{
    for(const [k,v] of Object.entries(n))if(v&&typeof v==='object'&&typeof v.$param==='string'&&!out[v.$param])
      out[v.$param]=(n.name&&!AUTO.test(n.name)?n.name:n.tag)+' '+(k==='text'?'文字':k);
    // 参数继续传给内层模板：跟到内层，标出最终作用的图层
    if(isRef(n))for(const [ak,av] of Object.entries(n.args||{}))if(av&&typeof av==='object'&&typeof av.$param==='string'&&!out[av.$param]){
      const inner=paramWhere(n.t)[ak];out[av.$param]=inner||(T[n.t]?.body?.name||n.t)+' '+ak;
    }
  });
  whereMemo.set(name,out);return out;
}
function diff(aSpec,bSpec){
  const A=locate(aSpec),B=locate(bSpec);let out=[],limit=250;
  const key=n=>isRef(n)?(/^T/.test(n.t)&&!kids(n).length?T[n.t]?.body?.tag??'@'+n.t:'@'+n.t):n.tag;
  const emit=s=>{if(out.length<limit)out.push(s);else if(out.length===limit)out.push('… truncated; diff a deeper path');};
  const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
  (function rec(a,b,path,root){
    if(isRef(a)!==isRef(b)||(isRef(a)&&a.t!==b.t)){ // compare a template instance with inline content via its body
      if(isRef(a)&&!kids(a).length)a=T[a.t]?.body||a;
      if(isRef(b)&&!kids(b).length)b=T[b.t]?.body||b;
    }
    if(!root&&key(a)!==key(b)){emit(`± ${path} ${key(a)} → ${key(b)} n=${count(b)}${texts(b).length?' ⟨'+short(texts(b).slice(0,4).join(' | '),80)+'⟩':''}`);return;}
    const ka=new Set(Object.keys(a)),kb=new Set(Object.keys(b));
    for(const k of new Set([...ka,...kb])){
      if(['children','id','canvasXY'].includes(k))continue;
      if(k==='args'&&isRef(a)&&isRef(b)&&a.t===b.t){
        // 同一模板的两个实例：比最终生效的值（参数默认值 → 变体 → 实例参数），不比实例上写了什么，
        // 否则「→ ∅」（回到默认值）、「variant → v2」都看不出实际变成了什么
        const ea=envOf(a),eb=envOf(b),where=paramWhere(a.t);
        if((a.args?.variant)!==(b.args?.variant))emit(`~ ${path} variant: ${a.args?.variant??'默认'} → ${b.args?.variant??'默认'}`);
        for(const q of new Set([...Object.keys(ea),...Object.keys(eb)])){
          if(q==='variant'||same(ea[q],eb[q]))continue;
          const v=x=>x===undefined||x===null?'∅':short(val(x),60);
          emit(`~ ${path} ${q}${where[q]?' ('+where[q]+')':''}: ${v(ea[q])} → ${v(eb[q])}`);
        }
        continue;
      }
      if(k==='args'||k==='params'){const x=a[k]||{},y=b[k]||{};for(const q of new Set([...Object.keys(x),...Object.keys(y)]))if(!same(x[q],y[q]))emit(`~ ${path} ${k}.${q}: ${x[q]===undefined?'∅':short(val(x[q]),60)} → ${y[q]===undefined?'∅':short(val(y[q]),60)}`);continue;}
      if(!same(a[k],b[k]))emit(`~ ${path} ${k}: ${a[k]===undefined?'∅':short(val(a[k]),70)} → ${b[k]===undefined?'∅':short(val(b[k]),70)}`);
    }
    const ca=kids(a),cb=kids(b);
    // LCS alignment on keys
    const m=ca.length,n=cb.length,L=Array.from({length:m+1},()=>new Array(n+1).fill(0));
    for(let i=m-1;i>=0;i--)for(let j=n-1;j>=0;j--)L[i][j]=key(ca[i])===key(cb[j])?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
    let i=0,j=0;
    while(i<m||j<n){
      if(i<m&&j<n&&key(ca[i])===key(cb[j])){rec(ca[i],cb[j],path+'/'+j,false);i++;j++;}
      else if(j<n&&(i>=m||L[i][j+1]>=L[i+1][j])){emit(`+ ${path}/${j} ${key(cb[j])}${cb[j].id!==undefined?' #'+cb[j].id:''} n=${count(cb[j])}${texts(cb[j]).length?' ⟨'+short(texts(cb[j]).slice(0,4).join(' | '),80)+'⟩':''}`);j++;}
      else {emit(`- ${path}/${i}(A) ${key(ca[i])} n=${count(ca[i])}${texts(ca[i]).length?' ⟨'+short(texts(ca[i]).slice(0,4).join(' | '),80)+'⟩':''}`);i++;}
    }
  })(A,B,bSpec,true);
  const total=count(B);
  console.log(`diff ${aSpec} → ${bSpec}: ${out.length} changes (B has ${total} nodes; paths are B-side)`);
  console.log(out.join('\n'));
  const st=new Set();for(const l of out)for(const m of l.matchAll(/(?:→|:)\s*([A-Za-z]+_?[A-Za-z0-9]+)\b/g))if(m[1] in G)st.add(m[1]);
  if(st.size){console.log('\nstyles:');for(const k of [...st].sort())console.log(k+' '+shortJSON(style(k)));}
}

// ---------- check ----------
async function check() {
  const routes = opt('--routes');
  const project = opt('--project', '.');
  const report = opt('--report');
  if (!routes || routes.startsWith('--')) throw new Error('provide --routes <单元 → 地址清单>');
  const selected = [];
  while (rest.includes('--unit')) selected.push(...opt('--unit').split(',').map(s => s.trim()).filter(Boolean));
  if (rest.length) throw new Error('unexpected check argument: ' + rest[0]);
  return renderCheck({
    routes, project, selected, report,
    getUnit: id => expandTree(locate(id,true), T),
  });
}

// ---------- local image references ----------
const LOCAL_IMAGE=/(^|[\/("'])([^\/("'\s]+\.(?:svg|png|jpe?g|webp|gif))(?=$|["')])/i;
function localImageRefs(){
  const out=[],seen=new Set();
  const visit=v=>{
    if(typeof v==='string'){if(/https?:\/\//.test(v))return;for(const m of v.matchAll(new RegExp(LOCAL_IMAGE.source,'gi'))){const full=v.slice(0,m.index+m[0].length).replace(/^.*url\(\s*["']?/,'').replace(/^["']/,'');const file=m[2];if(!seen.has(file)){seen.add(file);out.push({file,path:full});}}return;}
    if(Array.isArray(v))return v.forEach(visit);if(v&&typeof v==='object')Object.values(v).forEach(visit);};
  visit({n:ast.nodes,t:T,g:G});return out;
}
/** 图片目录：AST 里的本地路径相对 AST 文件 */
function imageDir(){
  const ref=localImageRefs()[0];if(!ref)return null;
  const rel=ref.path.slice(0,ref.path.length-ref.file.length);
  return join(file,'..',rel);
}

// ---------- images ----------
// 节点 → 图片文件：src 和 fills 里的背景图都算；同一文件列出所有用到它的节点
async function images(specs,sheet){
  tagSemIds();
  const roots=specs.length?specs.map(sp=>({spec:sp,node:expandTree(locate(sp,true),T)})):[{spec:'',node:{tag:'ROOT',children:ast.nodes.map(n=>expandTree(n,T))}}];
  const fileOf=v=>{const m=String(v).match(/url\(\s*["']?([^"')]+)["']?\s*\)/);const u=(m?m[1]:String(v)).split(/[?#]/)[0];return /^https?:/.test(u)?'remote:'+shortImage(u):basename(decodeURIComponent(u));};
  const uses=new Map();
  for(const {spec,node} of roots)(function rec(n,path){
    const add=v=>{if(typeof v!=='string'||!/\.(svg|png|jpe?g|webp|gif)|^https?:|url\(/i.test(v))return;const f=fileOf(v);if(!uses.has(f))uses.set(f,[]);const ic=semTag(n,path);uses.get(f).push(`${spec||'·'} ${path} "${short(n.name||n.tag,24)}"${ic?' '+ic:''} ${typeof n.width==='number'?n.width+'x'+n.height:''}`.trim());};
    if(typeof n.src==='string')add(n.src);
    for(const v of [n.fills].flat()){
      const fill=typeof v==='string'&&Object.hasOwn(G,v)?style(v):v;
      for(const layer of [fill].flat()){
        if(typeof layer==='string')add(layer);
        else if(layer&&typeof layer==='object'){add(layer.backgroundImage);add(layer.src);}
      }
    }
    kids(n).forEach((c,i)=>rec(c,path==='.'?String(i):path+'/'+i));
  })(node,'.');
  for(const [f,list] of uses)console.log(`${f}  ← ${list.length>4?list.slice(0,4).join(' ; ')+` …共 ${list.length} 处`:list.join(' ; ')}`);
  console.log(`\n${uses.size} 个文件`);
  if(sheet){
    const dir=imageDir();
    const files=[...uses.keys()].filter(f=>!f.startsWith('remote:')).map(f=>dir?join(dir,f):null).filter(f=>f&&existsSync(f));
    if(!files.length){console.log('没有本地文件：先用 melonbuild download-images 下载，再对下载后的 AST 运行');return;}
    await contactSheet(files,sheet);console.log('素材总览图：'+sheet);
  }
}

// ---------- subset ----------
// 只保留选中的单元，以及它们用到的模板、样式、连线：先拉不带图片的 AST 决定范围，再只下这部分图片
function subset(specs,out){
  if(!specs.length||!out)throw new Error('subset needs unit ids and -o <file>');
  const units=specs.map(spec=>structuredClone(locate(spec)));
  const used=new Set();
  const visit=n=>{if(!n||typeof n!=='object')return;if(Array.isArray(n))return n.forEach(visit);
    if(typeof n.t==='string'&&!used.has(n.t)&&T[n.t]){used.add(n.t);visit(T[n.t].body);}
    Object.values(n).forEach(v=>{if(v&&typeof v==='object')visit(v);});};
  units.forEach(visit);
  const templates=Object.fromEntries([...used].map(k=>[k,T[k]]));
  const keys=new Set();const collect=v=>{if(typeof v==='string'){if(v in G&&!keys.has(v)){keys.add(v);const e=G[v];if(e&&typeof e.extends==='string')e.extends.split(',').map(x=>x.trim()).forEach(collect);}return;}
    if(Array.isArray(v))return v.forEach(collect);if(v&&typeof v==='object')Object.values(v).forEach(collect);};
  collect({units,templates});
  const globalStyles=Object.fromEntries(Object.keys(G).filter(k=>keys.has(k)).map(k=>[k,G[k]]));
  const ids=new Set();walk(units,n=>{if(n.id!==undefined)ids.add(String(n.id));});
  const connectors=(ast.connectors??[]).filter(c=>ids.has(String(c.from).split('/')[0])||ids.has(String(c.to).split('/')[0]));
  const result={name:ast.name,fileKey:ast.fileKey,...(connectors.length?{connectors}:{}),...(ast.semantics?{semantics:ast.semantics}:{}),nodes:units,templates,globalStyles};
  writeFileSync(out,JSON.stringify(result));
  const remote=new Set(JSON.stringify(result).match(/https:\/\/[^"\\)]+/g)??[]);
  console.log(`subset: ${units.length} units, ${used.size}/${Object.keys(T).length} templates, ${keys.size}/${Object.keys(G).length} styles, ${remote.size} image links → ${out}`);
}

// ---------- prune ----------
// 生码完成后删掉代码里没有引用的图片（只动 AST 图片目录里的图片文件）
function prune(dirs,apply){
  const dir=imageDir();if(!dir)throw new Error('此 AST 没有本地素材');
  const astPath=resolve(file);
  let code='';const exts=new Set(['.js','.jsx','.ts','.tsx','.vue','.svelte','.html','.css','.scss','.less','.json','.md','.mjs']);
  const rd=p=>{if(resolve(p)===astPath)return;let s;try{s=statSync(p);}catch{return;}
    if(s.isDirectory()){if(/^(node_modules|\.git|dist|build|\.next|\.melonbuild)$/.test(basename(p)))return;for(const f of readdirSync(p))rd(join(p,f));}
    else if(exts.has(extname(p))&&s.size<2e6)code+=readFileSync(p,'utf8')+'\n';};
  for(const d of dirs.length?dirs:['.'])rd(d);
  // 只动这份 AST 下载的图片：资源目录里用户原有的文件（别的模块、手放的图）一律不碰
  const ours=new Set(localImageRefs().map(r=>r.file));
  const files=readdirSync(dir).filter(f=>/\.(svg|png|jpe?g|webp|gif)$/i.test(f)&&ours.has(f));
  const unused=files.filter(f=>!code.includes(f)&&!code.includes(encodeURI(f)));
  const bytes=unused.reduce((s,f)=>s+statSync(join(dir,f)).size,0);
  console.log(`${files.length-unused.length}/${files.length}  张素材已被代码引用，${unused.length} 张未引用（${(bytes/1e6).toFixed(1)} MB）。目录：${dir}`);
  if(!apply){if(unused.length)console.log('  '+unused.slice(0,30).join('\n  ')+(unused.length>30?'\n  … +'+(unused.length-30):'')+'\n加 --apply 删除未引用的素材。');return;}
  for(const f of unused)unlinkSync(join(dir,f));
  console.log(`已删除 ${unused.length} 个文件`);
}

try{
  if(cmd==='outline')outline();
  else if(cmd==='subset'){const out=opt('-o');subset(rest,out);}
  else if(cmd==='prune'){const apply=rest.includes('--apply');prune(rest.filter(x=>x!=='--apply'),apply);}
  else if(cmd==='tokens')tokens();
  else if(cmd==='show'){const d=Number(opt('--depth','99'));const ex=rest.includes('--expand');const specs=rest.filter(x=>x!=='--expand');
    if(!specs.length)throw new Error('show needs an id, template or path');show(specs.map(spec=>({spec,root:locate(spec,ex)})),d,ex);}
  else if(cmd==='diff'){if(rest.length<2)throw new Error('diff needs two ids');diff(rest[0],rest[1]);}
  else if(cmd==='images'){const sheet=opt('--sheet');await images(rest,sheet);}
  else if(cmd==='texts'){const n=rest[0]?locate(rest[0]):{tag:'ROOT',children:ast.nodes};console.log([...new Set(texts(n))].join('\n'));}
  else if(cmd==='check'){if(!(await check()).passed)process.exitCode=1;}
  else {console.log(USAGE);process.exit(1);}
}catch(e){console.error('mb: '+e.message);process.exit(1);}
