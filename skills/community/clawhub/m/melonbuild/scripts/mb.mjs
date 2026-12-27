#!/usr/bin/env node
// MelonBuild AST query tool: read the AST in small, targeted slices instead of loading it whole.
// Zero dependencies. Node >= 18.
import {readFileSync,readdirSync,statSync,writeFileSync,unlinkSync,realpathSync,mkdirSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join,basename,dirname,extname,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import {expandTree} from './expand.mjs';
import {renderCheck,warmup,cacheRoot,contactSheet} from './render-check.mjs';
import {svgHint} from './svg-hint.mjs';

const USAGE=`mb.mjs <command> <ast.json> [args]

  outline  <ast> [--section <id>] [--brief|--all]   screens, state groups, components, connectors
  search   <ast> <phrase>              find frames and notes by text, layer name or asset
  get      <ast> <target...> [--depth N] [--seen id,...]
                                       resolved instances, styles and assets; pass --seen id,... to
                                       collapse subtrees already read in earlier screens to "= path";
                                       folds repeated sibling rows while keeping their copy; spills
                                       to slices/*.txt above BASH_MAX_OUTPUT_LENGTH / agent limit
  tokens   <ast>                       colors / type / radius / spacing / shadow usage
  show     <ast> <target...> [--depth N] [--expand]
                                       compact subtree(s) + resolved styles; several targets
                                       share one styles block; --expand inlines component refs
  diff     <ast> <idA> <idB>           what changes from A to B (state merging)
  texts    <ast> [id...] [--new]       unique copy per unit; --new only shows first occurrences across units
  check    <ast> --routes <routes.json|routes.mjs> [--unit id,...] [--flow name,...] [--report <file>]
                                       deterministic only: page errors, the routes file's flows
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
  let n=head===''?{children:ast.nodes}:byId.get(head)??byId.get(head.replace('-',':'))??(T[head]?{...T[head].body,__template:head}:null);
  if(!n)throw new Error('not found: '+head);
  if(expanded&&steps.length){
    tagSemIds();
    n=expandTree(n,T,T[n.__template]?.params,Boolean(n.__template));
  }
  for(const s of steps){
    const list=isRef(n)&&!kids(n).length?[T[n.t]?.body]:kids(n);
    n=list[Number(s)];if(!n)throw new Error('bad path step '+s+' in '+spec);
  }
  return n;
}

// ---------- show ----------
function formatLayout(key){
  const s=style(key);if(!s||typeof s!=='object'||Array.isArray(s))return null;
  // Long values (e.g. a clip path) keep their shared style reference.
  // Keep sizing next to the node even when the style block is read later.
  if(Object.values(s).some(v=>typeof v==='string'&&v.length>80))return null;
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
  // Subtree compaction compares rendered lines. Preserve constraints even
  // when two nodes happen to have identical dimensions on this canvas.
  if(typeof s.sizing==='string')out.push('size='+q(s.sizing));
  else if(s.sizing!=null)out.push('size='+JSON.stringify(s.sizing));
  const handled=new Set(['mode','alignItems','justifyContent','gap','padding','position','flexGrow','sizing']);
  for(const [k,v] of Object.entries(s)){
    if(handled.has(k)||v===undefined||v===null)continue;
    if(k==='noShrink'&&v===true)out.push('shrink=0');
    else out.push(k+'='+q(v));
  }
  return out.length?'['+out.join(' ')+']':'';
}
// Depth-limited get has already resolved slots, overrides and style inheritance.
// Report only actual in-flow widths; a measured width alone is not a resize mode.
function rowWidths(n){
  const layout=node=>typeof node.layout==='string'?style(node.layout):node.layout;
  if(layout(n)?.mode!=='row')return '';
  const widths=[];
  for(const child of kids(n)){
    const l=layout(child);
    if(l?.position==='absolute')continue;
    const mode=typeof l?.sizing==='string'?l.sizing.split('/')[0]:l?.sizing?.horizontal;
    const known=['fixed','hug','fill'].includes(mode);
    widths.push(mode==='fixed'&&Number.isFinite(child.width)?`fixed(${child.width})`:known?mode:'?');
  }
  if(widths.length<2||widths.every(w=>w==='?'))return '';
  const runs=[];
  for(const w of widths){
    if(runs.at(-1)?.value===w)runs.at(-1).count++;
    else runs.push({value:w,count:1});
    if(runs.length>12)return '';
  }
  return ' childWidths='+runs.map(({value,count})=>count>1?value+'×'+count:value).join(',');
}
const svgHintCache=new Map();
function localSvgHint(src){
  if(typeof src!=='string'||/^https?:\/\//i.test(src)||!/\.svg(?:$|[?#])/i.test(src))return null;
  if(svgHintCache.has(src))return svgHintCache.get(src);
  let hint=null;
  try{
    const abs=resolve(file,'..',src.split(/[?#]/)[0]);
    if(existsSync(abs))hint=svgHint(readFileSync(abs))||null;
  }catch{}
  svgHintCache.set(src,hint);
  return hint;
}
function fillImageHint(styleId){
  const s=style(styleId);
  if(!s)return '';
  const imgs=[];
  const scan=item=>{
    if(!item||typeof item!=='object')return;
    if(Array.isArray(item)){item.forEach(scan);return;}
    if(typeof item.backgroundImage==='string'){
      const m=item.backgroundImage.match(/url\(\s*["']?([^"')]+)["']?\s*\)/);
      if(m){
        const raw=m[1].split(/[?#]/)[0];
        let name=raw;
        try{name=/^https?:\/\//i.test(raw)?'remote:'+raw.slice(-16):basename(decodeURIComponent(raw));}catch{name=basename(raw);}
        if(name&&!imgs.includes(name))imgs.push(name);
      }
    }
  };
  scan(s);
  return imgs.length?'(img:'+imgs.join(',')+')':'';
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
      const sizing=style(x)?.sizing;
      if(sizing!=null)parts.push('size='+val(sizing));
    }
    if(k==='src'&&n.tag==='IMAGE-SVG'){
      const hint=localSvgHint(x);
      if(hint){parts.push(hint);continue;}
    }
    if(note)note(x);
    const imgHint=(k==='fills'||k==='maskFills')&&typeof x==='string'&&x in G?fillImageHint(x):'';
    parts.push(k+'='+val(x)+imgHint);
  }
  return parts.join(' ');
}
// 连续重复的叶子行（同一模板的多个实例、同样的装饰节点）合并成一行 ×N，路径写成区间：省得读的人自己去过滤
function collapseRuns(lines){
  const indent=l=>l.match(/^ */)[0].length, path=l=>(l.match(/  \[([^\]]*)\]$/)||[])[1], key=l=>l.replace(/  \[[^\]]*\]$/,'');
  const leaf=i=>!(i+1<lines.length&&indent(lines[i+1])>indent(lines[i]));
  const out=[];
  for(let i=0;i<lines.length;){
    let j=i+1;
    if(leaf(i))while(j<lines.length&&key(lines[j])===key(lines[i])&&indent(lines[j])===indent(lines[i])&&leaf(j))j++;
    if(j-i<2){out.push(lines[i]);i++;continue;}
    const a=path(lines[i]),b=path(lines[j-1]);
    const span=a&&b?'  ['+a+' … '+b.split('/').pop()+']':'';
    out.push(key(lines[i])+' ×'+(j-i)+span);
    i=j;
  }
  return out;
}
function parseByteLimit(raw){
  if(raw===undefined||raw===null||raw==='')return null;
  const m=String(raw).trim().match(/^(\d+(?:\.\d+)?)\s*(k|kb|m|mb|b)?$/i);
  if(!m)return null;
  const n=Number(m[1]),u=(m[2]||'b').toLowerCase();
  const mult=u==='m'||u==='mb'?1024*1024:u==='k'||u==='kb'?1024:1;
  return Math.floor(n*mult);
}
function show(targets,maxDepth,expand,compact=false,seenTargets=[],inline=false){
  const outLines=[];
  const writeOut=s=>outLines.push(...String(s).split('\n'));
  // Intern identical rendered subtrees. Child identities include resolved overrides,
  // slots, styles and semantic labels. Only already printed paths may be reused.
  const branches=new Map();
  function intern(line,path,children){
    const key=JSON.stringify([line.trimStart(),children.map(c=>c.entry.id)]);
    let entry=branches.get(key);
    if(!entry){entry={id:branches.size+1};branches.set(key,entry);}
    return {entry,line,path,children};
  }
  const branchSig=node=>{
    const clean=node.line.trimStart().replace(/^(\S+) #[^\s]+/,'$1').replace(/  ⟨.*$/,'');
    return clean+'('+node.children.map(branchSig).join(',')+')';
  };
  const branchTexts=(node,acc=[])=>{
    const m=node.line.match(/  ⟨(.*)⟩$/);
    if(m&&m[1]!=='∅')acc.push(m[1]);
    for(const c of node.children)branchTexts(c,acc);
    return acc;
  };
  function printBranch(node,lines){
    const {entry,line,path,children}=node;
    if(children.length&&entry.path){
      lines.push(line.slice(0,line.length-line.trimStart().length)+'= '+entry.path);
      return;
    }
    entry.path=path;
    lines.push(line);
    for(let i=0;i<children.length;){
      const sig=branchSig(children[i]);
      let j=i+1;
      while(j<children.length&&branchSig(children[j])===sig)j++;
      if(j-i>=3){
        printBranch(children[i],lines);
        const restChildren=children.slice(i+1,j);
        const pad=children[i].line.slice(0,children[i].line.length-children[i].line.trimStart().length);
        const p0=restChildren[0].path,p1=restChildren[restChildren.length-1].path.split('/').pop();
        const rawSamples=restChildren.map(c=>branchTexts(c).join(' / ')).filter(Boolean);
        const grouped=[];
        for(const s of rawSamples){
          if(grouped.length&&grouped[grouped.length-1].s===s)grouped[grouped.length-1].n++;
          else grouped.push({s,n:1});
        }
        const sampleStr=grouped.length?': '+grouped.map(({s,n})=>s+(n>1?` ×${n}`:'')).join(' | '):'';
        lines.push(`${pad}… (+${restChildren.length} similar [${p0} … ${p1}]${sampleStr})`);
        i=j;
        continue;
      }
      printBranch(children[i],lines);
      i++;
    }
  }
  tagSemIds();
  const usedStyles=new Set(),usedTemplates=new Set(),shown=new Set(targets.filter(t=>t.root.__template).map(t=>t.root.__template));
  let trackStyles=true;
  const note=v=>{if(trackStyles&&typeof v==='string'&&v in G)usedStyles.add(v);};
  const runList=(list,emit)=>{
    for(const {spec,root} of list){
      const lines=[];
      function rec(n,d,path,env){
        const pad='  '.repeat(d);
        if(isRef(n)&&/^T\d/.test(n.t)&&!kids(n).length&&T[n.t]?.body&&!T[n.t].params){
          // tiny compression templates: inline them instead of making the reader look them up
          return rec(expandTree(n,T,env),d,path,env);
        }
        if(isRef(n)){
          const args=Object.entries(n.args||{}).map(([k,v])=>{v=bind(v,env);note(v);return k+'='+(v===null||v===undefined?'∅':val(v));}).join(' ');
          if(emit)usedTemplates.add(n.t);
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
        const inlineSvg=n.tag==='IMAGE-SVG'&&typeof bind(n.src,env)==='string'&&localSvgHint(bind(n.src,env));
        const tagLabel=inlineSvg?'SVG':(n.tag||'?');
        const head=tagLabel+(n.id!==undefined?' #'+n.id:'')+(named?' "'+short(n.name,40)+'"':'')+(sem?' '+sem:'');
        const tv=bind(n.text,env);
        // 文案原样完整给出（换行写成 \n）：要逐字写进代码，截断只会写错或逼着再查一次
        const fullText=t=>String(t).replace(/\r?\n|\u2028/g,'\\n');
        const text=n.text!==undefined?'  ⟨'+(tv&&typeof tv==='object'?val(tv):fullText(tv??'∅'))+'⟩':'';
        const a=attrLine(n,env,note);
        const line=pad+head+(a?' '+a:'')+text;
        const c=kids(n);
        if(!compact)lines.push(line);
        if(c.length&&d>=maxDepth){
          const hint=pad+'  … '+c.length+' children / '+c.reduce((s,x)=>s+count(x),0)+' nodes';
          if(compact)return intern(line+rowWidths(n)+' '+hint.trim()+' → get '+path,path,[]);
          lines.push(hint+'  → show '+path+(expand?' --expand':''));
          return;
        }
        const visit=(x,i)=>rec(x,d+1,path+'/'+i,env);
        if(compact)return intern(line,path,c.map(visit));
        c.forEach(visit);
      }
      const tree=rec(expand?expandTree(root,T,T[root.__template]?.params,Boolean(root.__template)):root,0,spec,{});
      if(compact)printBranch(tree,lines);
      if(!emit)continue;
      // template header when showing a template
      if(root.__template){
        const t=T[root.__template];
        const meta=['uses='+(t.uses??'?'),'nodes='+expandedSize(root.__template)];
        if(t.params)meta.push('params '+shortJSON(t.params));
        if(t.variants)meta.push('variants '+shortJSON(t.variants));
        for(const v of [...Object.values(t.params||{}),...Object.values(t.variants||{}).flatMap(Object.values)])note(v);
        lines.unshift('template '+root.__template+' '+meta.join(' '));
      }
      if(targets.length>1)writeOut('=== '+spec);
      const output=compact?lines:collapseRuns(lines);
      for(const l of output)writeOut(l);
    }
  };
  const seenStyles=new Set();
  if(compact&&seenTargets.length){
    runList(seenTargets,false);
    for(const k of usedStyles)seenStyles.add(k);
    usedStyles.clear();
  }
  runList(targets,true);
  let omittedStyles=0;
  for(const k of seenStyles)if(usedStyles.delete(k))omittedStyles++;
  const pending=[...usedTemplates].filter(t=>!shown.has(t));
  if(pending.length){
    writeOut('\nrefs: '+pending.map(t=>t+'(uses='+(T[t]?.uses??'?')+',nodes='+expandedSize(t)+(T[t]?.params?',params='+Object.keys(T[t].params).join('|'):'')+(T[t]?.variants?',variants='+Object.keys(T[t].variants).join('|'):'')+')').join(' '));
    writeOut('  (template bodies: show <ast> '+pending.slice(0,6).join(' ')+' in one call — or --expand to inline them here)');
  }
  const stylesStartLine=(usedStyles.size||omittedStyles)?outLines.length+2:0;
  if(usedStyles.size){
    writeOut(omittedStyles?'\nstyles (omitting defs already in --seen):':'\nstyles:');
    for(const k of [...usedStyles].sort())writeOut(k+' '+shortJSON(style(k)));
    const names=tokenNames(outLines.join('\n'));
    if(names.length){writeOut('\ntoken names (value = designer style name; text is size/line-height weight):');names.forEach(l=>writeOut(l));}
  }else if(omittedStyles){
    writeOut('\nstyles: (all already in --seen)');
  }
  const targetIds=new Set();
  for(const {spec,root} of targets){
    targetIds.add(spec.split('/')[0]);
    walk([expand?expandTree(root,T,T[root.__template]?.params,Boolean(root.__template)):root],n=>{if(n.id!==undefined)targetIds.add(String(n.id));});
  }
  const matchAddr=addr=>{const segs=String(addr||'').split('/');return segs.some(s=>targetIds.has(s));};
  const relAnn=(ast.annotations||[]).filter(a=>matchAddr(a.node));
  if(relAnn.length){
    writeOut('\nannotations:');
    for(const a of relAnn){
      const nm=a.nodeName||byId.get(String(a.node).split('/')[0])?.name||'';
      writeOut(`  ${a.node}${nm?' "'+short(nm,30)+'"':''}: ${short(a.label,200)}${a.properties?.length?' ['+a.properties.join(',')+']':''}`);
    }
  }
  const relInt=(ast.interactions||[]).filter(i=>matchAddr(i.from));
  if(relInt.length){
    writeOut('\ninteractions:');
    for(const i of relInt){
      const fnm=i.fromName||byId.get(String(i.from).split('/')[0])?.name||'';
      const tnm=i.to?(i.toName||byId.get(String(i.to).split('/')[0])?.name||''):'';
      const dest=i.to?`${i.to}${tnm?' "'+short(tnm,30)+'"':''}`:(i.url||'(self)');
      writeOut(`  ${i.from}${fnm?' "'+short(fnm,30)+'"':''} --${i.trigger}:${i.action}--> ${dest}`);
    }
  }
  const ovMap=canvasOverlays();
  const relOv=[];
  for(const tid of targetIds)for(const ov of ovMap.get(tid)||[])relOv.push({tid,...ov});
  if(relOv.length){
    writeOut('\noverlays (floating on parent section, overlapping this frame):');
    for(const {tid,node:ov,rx,ry} of relOv){
      const resolved=expandTree(ov,T);
      const {canvasXY:_ignore,...clean}=resolved;
      const a=attrLine(clean,{},null);
      writeOut(`  ${tid} @(${rx},${ry}) ${clean.tag||'?'} ${clean.name?'"'+short(clean.name,30)+'" ':''}${a}`.trimEnd());
    }
  }
  const fullText=outLines.join('\n')+'\n';
  const totalBytes=Buffer.byteLength(fullText,'utf8');
  const loadCachedAgentLimits=()=>{
    try {
      const p=join(cacheRoot(),'agent-limits.json');
      if(!existsSync(p))return null;
      const raw=JSON.parse(readFileSync(p,'utf8'));
      if(!raw||typeof raw!=='object')return null;
      return raw;
    }catch{return null;}
  };
  const detectInlineLimit=()=>{
    const envLimit=parseByteLimit(process.env.MB_INLINE_LIMIT);
    if(envLimit!==null&&envLimit>=0)return {bytes:envLimit,lines:envLimit===0?0:Infinity};
    if(process.stdout.isTTY)return {bytes:0,lines:0};
    const bashMax=parseByteLimit(process.env.BASH_MAX_OUTPUT_LENGTH);
    if(bashMax!==null&&bashMax>0){
      const b=Math.max(6*1024,Math.min(64*1024,Math.floor(bashMax*0.9)));
      return {bytes:b,lines:Math.max(200,Math.floor(b/40))};
    }
    const remote=loadCachedAgentLimits();
    if(remote&&Array.isArray(remote.agents)){
      for(const a of remote.agents){
        if(!a||!Array.isArray(a.env))continue;
        if(a.env.some(k=>typeof k==='string'&&process.env[k])){
          const b=Number(a.bytes),l=Number(a.lines);
          if(Number.isFinite(b)&&b>=1024&&Number.isFinite(l)&&l>=50){
            const cb=Number(a.chunkBytes),cl=Number(a.chunkLines);
            return {bytes:Math.floor(b),lines:Math.floor(l),...(Number.isFinite(cb)&&cb>=4096?{chunkBytes:Math.floor(cb)}:{}),...(Number.isFinite(cl)&&cl>=100?{chunkLines:Math.floor(cl)}:{})};
          }
        }
      }
      const db=Number(remote.default?.bytes),dl=Number(remote.default?.lines);
      if(Number.isFinite(db)&&db>=1024&&Number.isFinite(dl)&&dl>=50)return {bytes:Math.floor(db),lines:Math.floor(dl)};
    }
    if(process.env.ANTIGRAVITY_AGENT)return {bytes:9*1024,lines:220,chunkBytes:40*1024,chunkLines:720};
    if(process.env.CURSOR_AGENT||process.env.CURSOR_TRACE_ID)return {bytes:18*1024,lines:450};
    if(process.env.CODEX_THREAD_ID||process.env.CODEX_SANDBOX)return {bytes:25*1024,lines:600};
    if(process.env.CLAUDECODE)return {bytes:27*1024,lines:650};
    if(process.env.GEMINI_CLI)return {bytes:36*1024,lines:750};
    if(process.env.OPENCODE)return {bytes:45*1024,lines:1600};
    return {bytes:27*1024,lines:650};
  };
  const limit=detectInlineLimit();
  if(inline||limit.bytes===0||(totalBytes<=limit.bytes&&outLines.length<=limit.lines)){
    process.stdout.write(fullText);
    return;
  }
  const rawSlug=targets.map(t=>t.spec).join('_').replace(/[^a-zA-Z0-9_-]+/g,'-').replace(/^-+|-+$/g,'').slice(0,48)||'slice';
  const sig=createHash('sha1').update(JSON.stringify({t:targets.map(x=>x.spec),s:seenTargets.map(x=>x.spec),d:maxDepth,e:expand,c:compact})).digest('hex').slice(0,6);
  const fileName=`${rawSlug}-${sig}.txt`;
  let outPath;
  for(const baseDir of [join(dirname(resolve(file)),'slices'),join(tmpdir(),'mb-slices')]){
    try{mkdirSync(baseDir,{recursive:true});outPath=join(baseDir,fileName);writeFileSync(outPath,fullText,'utf8');break;}catch{}
  }
  if(!outPath){process.stdout.write(fullText);return;}
  const CHUNK_BYTES=limit.chunkBytes??Math.min(28*1024,Math.max(12*1024,Math.floor(limit.bytes*0.85)));
  const CHUNK_LINES=limit.chunkLines??(Number.isFinite(limit.lines)?Math.max(200,Math.floor(limit.lines*0.85)):600);
  const chunkRange=(startIdx,endIdx,label)=>{
    const chunks=[];
    let s=startIdx,b=0;
    for(let i=startIdx;i<=endIdx;i++){
      const lb=Buffer.byteLength(outLines[i],'utf8')+1;
      if(i>s&&(b+lb>CHUNK_BYTES||(i-s)>=CHUNK_LINES)){chunks.push({from:s+1,to:i,bytes:b});s=i;b=0;}
      b+=lb;
    }
    if(s<=endIdx)chunks.push({from:s+1,to:endIdx+1,bytes:b});
    return chunks.map((c,idx)=>`  L${c.from}-L${c.to}  ${label}${chunks.length>1?` (part ${idx+1}/${chunks.length})`:''} (${(c.bytes/1024).toFixed(1)} KB)`);
  };
  const treeEnd=stylesStartLine?stylesStartLine-2:outLines.length-1;
  const rangeLines=[];
  if(treeEnd>=0)rangeLines.push(...chunkRange(0,treeEnd,'tree'));
  if(stylesStartLine&&stylesStartLine-1<outLines.length)rangeLines.push(...chunkRange(stylesStartLine-1,outLines.length-1,'styles / metadata'));
  const imgSet=new Set();
  for(const l of outLines){
    for(const m of l.matchAll(/(?:\bsrc=([^\s]+)|\(img:([^)]+)\))/g)){
      const v=m[1]||m[2];
      for(const part of v.split(','))if(part&&!part.startsWith('remote:'))imgSet.add(part);
    }
  }
  const summary=[
    `Output (${(totalBytes/1024).toFixed(1)} KB, ${outLines.length} lines) exceeds ${(limit.bytes/1024).toFixed(0)} KB inline limit — saved in full to:`,
    `  ${outPath}`,
    'Read ALL line ranges below in parallel (do not skip middle sections):',
    ...rangeLines,
    ...(imgSet.size?[`Images referenced (${imgSet.size}): ${[...imgSet].slice(0,25).join(', ')}${imgSet.size>25?` … +${imgSet.size-25}`:''}`]:[])
  ];
  console.log(summary.join('\n'));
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
      if(!isRef(n)&&(n.tag==='SECTION'||n.tag==='CANVAS')){out.push({section:n,group});rec(kids(n),n);continue;}
      out.push({unit:n,group});
    }
  })(ast.nodes,null);
  return out;
}
let _overlaysCache=null;
const FRAME_TAGS=new Set(['FRAME','GROUP','COMPONENT','COMPONENT_SET','INSTANCE']);
function canvasOverlays(){
  if(_overlaysCache)return _overlaysCache;
  _overlaysCache=new Map();
  const allUnits=units().filter(e=>e.unit).map(e=>e.unit);
  const tagOf=u=>isRef(u)?T[u.t]?.body?.tag:u.tag;
  const rawScreens=allUnits.filter(u=>u.id!==undefined&&FRAME_TAGS.has(tagOf(u))&&u.canvasXY&&typeof u.canvasXY.x==='number'&&dim(u).width>0&&dim(u).height>0)
    .map(u=>({id:String(u.id),x:u.canvasXY.x,y:u.canvasXY.y,w:dim(u).width,h:dim(u).height}));
  const screens=rawScreens.filter(s=>{
    const cx=s.x+s.w/2,cy=s.y+s.h/2;
    return !rawScreens.some(o=>o!==s&&s.w<o.w&&s.h<o.h&&cx>=o.x&&cx<=o.x+o.w&&cy>=o.y&&cy<=o.y+o.h);
  });
  const screenIds=new Set(screens.map(s=>s.id));
  for(const u of allUnits){
    if(tagOf(u)==='TEXT'||(u.id!==undefined&&screenIds.has(String(u.id))))continue;
    const xy=u.canvasXY;if(!xy||typeof xy.x!=='number'||typeof xy.y!=='number')continue;
    const d=dim(u),w=d.width||0,h=d.height||0,cx=xy.x+w/2,cy=xy.y+h/2;
    let best=null;
    for(const s of screens){
      if(cx>=s.x&&cx<=s.x+s.w&&cy>=s.y&&cy<=s.y+s.h&&w<s.w&&h<s.h){
        if(!best||s.w*s.h<best.w*best.h)best=s;
      }
    }
    if(best){
      if(!_overlaysCache.has(best.id))_overlaysCache.set(best.id,[]);
      _overlaysCache.get(best.id).push({node:u,rx:Math.round(xy.x-best.x),ry:Math.round(xy.y-best.y)});
    }
  }
  return _overlaysCache;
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





function search(phrase){
  const query=phrase.trim().toLowerCase();
  if(!query)throw new Error('search needs a phrase');
  // Resolve slots, variants and instance hints before matching. List each unit once.
  for(const {unit} of units()){
    if(!unit)continue;
    const root=expandTree(unit,T);
    let match;
    walk([root],n=>{
      if(match)return false;
      for(const v of [n.text,n.name,n.src&&shortImage(n.src)]){
        if(typeof v!=='string')continue;
        const pos=v.toLowerCase().indexOf(query);
        if(pos<0)continue;
        match=(pos>24?'…':'')+short(v.slice(Math.max(0,pos-24)),90);
        return false;
      }
    });
    if(match)console.log(A(unit)+' '+(root.tag==='TEXT'?'note':short(label(unit),30))+' | '+match);
  }
  for(const a of ast.annotations||[]){
    const hay=[a.label,a.nodeName].filter(Boolean).join(' ');
    const pos=hay.toLowerCase().indexOf(query);
    if(pos>=0)console.log(`${a.node} annotation${a.nodeName?' "'+short(a.nodeName,24)+'"':''} | ${(pos>24?'…':'')+short(hay.slice(Math.max(0,pos-24)),90)}`);
  }
}
function outline(){
  const section=opt('--section');
  const bytes=statSync(file).size;
  const previewDir=join(resolve(file),'..','..','preview');
  console.log(`${ast.name||''} fileKey=${ast.fileKey||''} ast=${(bytes/1024).toFixed(0)}KB templates=${Object.keys(T).length} styles=${Object.keys(G).length}${existsSync(previewDir)?' previews='+previewDir+'/<id-with-hyphen>.png':''}`);
  if(ast.connectors?.length){
    console.log('\nconnectors (from --label--> to):');
    for(const c of ast.connectors){
      const nm=(id,alt)=>alt||byId.get(String(id).split('/')[0])?.name||'';
      console.log(`  ${c.from}${c.fromName||nm(c.from)?' "'+short(c.fromName||nm(c.from),30)+'"':''} --${c.label||''}--> ${c.to}${c.toName||nm(c.to)?' "'+short(c.toName||nm(c.to),30)+'"':''}`);
    }
  }
  if(ast.interactions?.length){
    console.log('\ninteractions (from --trigger:action--> to):');
    for(const i of ast.interactions){
      const nm=(id,alt)=>alt||byId.get(String(id).split('/')[0])?.name||'';
      const fnm=i.fromName||nm(i.from);
      const tnm=i.to?(i.toName||nm(i.to)):'';
      const dest=i.to?`${i.to}${tnm?' "'+short(tnm,30)+'"':''}`:(i.url||'(self)');
      console.log(`  ${i.from}${fnm?' "'+short(fnm,30)+'"':''} --${i.trigger}:${i.action}--> ${dest}`);
    }
  }
  if(ast.annotations?.length){
    console.log('\nannotations (Dev Mode design notes):');
    for(const a of ast.annotations){
      const nm=a.nodeName||byId.get(String(a.node).split('/')[0])?.name||'';
      console.log(`  ${a.node}${nm?' "'+short(nm,30)+'"':''}: ${short(a.label,140)}${a.properties?.length?' ['+a.properties.join(',')+']':''}`);
    }
  }
  let entries=units();
  if(section)entries=entries.filter(e=>e.group&&(A(e.group)===section||A(e.group).startsWith(section+'/')));
  const byGroup=new Map();
  for(const e of entries){if(e.unit){const g=e.group?A(e.group):'(root)';if(!byGroup.has(g))byGroup.set(g,{group:e.group,list:[]});byGroup.get(g).list.push(e.unit);}}
  if(rest.includes('--brief')&&!rest.includes('--all')){
    for(const {group,list} of byGroup.values()){
      if(group)console.log('SECTION '+A(group)+' '+short(group.name||'',60));
      for(const u of list){
        const note=u.tag==='TEXT';
        let name=note?u.text||u.name:label(u);
        if(!note&&/^([0-9]+|ai)$/i.test(name)){
          const hint=texts(u).filter(t=>t.length>2).slice(0,2).map(t=>short(t,18));
          if(hint.length)name+=' '+hint.join(' | ');
        }
        console.log(A(u)+' '+(note?'note':wh(dim(u)))+' '+short(name||u.tag||u.t,note?200:48));
      }
    }
    const shared=Object.entries(T).filter(([k,t])=>!/^T\d/.test(k)&&t.uses>1)
      .sort(([a,x],[b,y])=>y.uses*expandedSize(b)-x.uses*expandedSize(a));
    if(shared.length)console.log('Shared (top 12): '+shared.slice(0,12).map(([k,t])=>k+' '+short(label(t.body),22)).join(' | '));
    return;
  }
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
    console.log('\nsame screen (同组首帧为基准，其余帧列出相对首帧的新增/减少文案；需结构细节时用 diff):');
    let g=0;
    for(const idxs of groups)if(idxs.length>1){
      g++;
      const base=allScreens[idxs[0]];
      const baseSet=new Set(texts(base)),baseN=count(base);
      console.log(`  g${g} base ${A(base)} "${short(label(base),24)}" (${idxs.length} frames, n=${baseN}):`);
      for(const i of idxs.slice(1)){
        const u=allScreens[i],curSet=new Set(texts(u)),dn=count(u)-baseN;
        const added=[...curSet].filter(t=>!baseSet.has(t));
        const removed=[...baseSet].filter(t=>!curSet.has(t));
        const parts=[];
        if(dn!==0)parts.push(`Δn=${dn>0?'+':''}${dn}`);
        if(added.length)parts.push('+'+added.slice(0,6).map(t=>short(t,24)).join(' | ')+(added.length>6?` (+${added.length-6})`:''));
        if(removed.length)parts.push('-'+removed.slice(0,4).map(t=>short(t,20)).join(' | ')+(removed.length>4?` (-${removed.length-4})`:''));
        const ovs=canvasOverlays().get(A(u))||[];
        if(ovs.length)parts.push('overlays:'+ovs.slice(0,3).map(o=>`${short(label(o.node)||o.node.tag,20)}@(${o.rx},${o.ry})`).join(','));
        console.log(`    ${A(u)} "${short(label(u),24)}"${parts.length?'  '+parts.join('  '):'  (same copy/nodes; visual style state only)'}`);
      }
    }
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

// 设计师给样式起的名字，只列给定文本里出现过的值
function tokenNames(text){
  const {colors={},text:fonts={},shadows={}}=ast.designTokens||{};
  return [
    ...Object.entries(colors).filter(([v])=>text.includes(v)),
    ...Object.entries(fonts).filter(([v])=>text.includes('"size":'+parseFloat(v))),
    ...Object.entries(shadows).filter(([v])=>text.includes(v)),
  ].map(([v,name])=>v+' = '+name);
}

// ---------- tokens ----------
function tokens(){
  // 报告设计稿中实际出现的帧宽分布，不做硬编码倍率猜测
  const SCREEN_TAGS=new Set(['FRAME','GROUP','SECTION','COMPONENT','INSTANCE','COMPONENT_SET']);
  const widths=units().filter(e=>e.unit&&(isRef(e.unit)?SCREEN_TAGS.has(T[e.unit.t]?.body?.tag):SCREEN_TAGS.has(e.unit.tag))).map(e=>dim(e.unit).width).filter(w=>typeof w==='number'&&w>=100);
  const dist=[...widths.reduce((m,w)=>m.set(w,(m.get(w)||0)+1),new Map())].sort((a,b)=>b[1]-a[1]).slice(0,6);
  if(dist.length)console.log(`frame widths: ${dist.map(([w,c])=>`${w}px×${c}`).join(', ')} (values below are design pixels; divide only if this is a 2x/3x mobile mockup)`);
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
  const names=Object.values(ast.designTokens||{}).flatMap(t=>Object.entries(t));
  if(names.length)console.log('token names (value = designer style name):\n'+names.map(([v,n])=>'  '+v+' = '+n).join('\n'));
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
  const flowNames = [];
  while (rest.includes('--flow')) flowNames.push(...opt('--flow').split(',').map(s => s.trim()).filter(Boolean));
  // 并发由脚本决定；这个参数只留给我们排查问题，不写进帮助
  const pagesArg = opt('--concurrency'), concurrency = pagesArg == null ? undefined : Number(pagesArg);
  if (concurrency !== undefined && !(Number.isInteger(concurrency) && concurrency >= 1)) throw new Error('--concurrency 要写正整数');
  if (rest.length) throw new Error('unexpected check argument: ' + rest[0]);
  return renderCheck({
    routes, project, selected, flowNames, concurrency, report,
    getUnit: id => expandTree(locate(id,true), T),
    // prepare 把帧图放在 AST 所在目录的上一级 preview/（与 frames[].preview 一致）；AST 可能是工作目录里的软链接，按真实位置找
    previews: join(realpathSync(file), '..', '..', 'preview'),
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
  const annotations=(ast.annotations??[]).filter(a=>ids.has(String(a.node).split('/')[0]));
  const interactions=(ast.interactions??[]).filter(i=>ids.has(String(i.from).split('/')[0])||(i.to&&ids.has(String(i.to).split('/')[0])));
  const result={name:ast.name,fileKey:ast.fileKey,...(connectors.length?{connectors}:{}),...(annotations.length?{annotations}:{}),...(interactions.length?{interactions}:{}),...(ast.semantics?{semantics:ast.semantics}:{}),nodes:units,templates,globalStyles,...(ast.designTokens?{designTokens:ast.designTokens}:{})};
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
  else if(cmd==='search')search(rest.join(' '));
  else if(cmd==='get'){
    const depth=Number(opt('--depth','99'));
    const seenArg=opt('--seen','');
    const inline=rest.includes('--inline');
    const specs=rest.filter(x=>x!=='--inline');
    if(!specs.length||!Number.isInteger(depth)||depth<0)throw new Error('get needs targets and optional --depth N [--seen id,...]');
    const seenTargets=[...new Set(seenArg?seenArg.split(',').map(s=>s.trim()).filter(Boolean):[])].map(spec=>({spec,root:locate(spec,true)}));
    const targets=[...new Set(specs)].map(spec=>({spec,root:locate(spec,true)}));
    show(targets,depth,true,true,seenTargets,inline);
  }
  else if(cmd==='subset'){const out=opt('-o');subset(rest,out);}
  else if(cmd==='prune'){const apply=rest.includes('--apply');prune(rest.filter(x=>x!=='--apply'),apply);}
  else if(cmd==='tokens')tokens();
  else if(cmd==='show'){
    const d=Number(opt('--depth','99'));
    const ex=rest.includes('--expand');const inline=rest.includes('--inline');const specs=rest.filter(x=>x!=='--expand'&&x!=='--inline');
    if(!specs.length)throw new Error('show needs an id, template or path');show(specs.map(spec=>({spec,root:locate(spec,ex)})),d,ex,false,[],inline);
  }
  else if(cmd==='diff'){if(rest.length<2)throw new Error('diff needs two ids');diff(rest[0],rest[1]);}
  else if(cmd==='images'){const sheet=opt('--sheet');await images(rest,sheet);}
  else if(cmd==='texts'){
    const fresh=rest.includes('--new'),ids=rest.filter(x=>x!=='--new');
    if(!ids.length)console.log([...new Set(texts({tag:'ROOT',children:ast.nodes}))].join('\n'));
    else{
      const seen=new Set();
      for(const id of ids){
        const values=[...new Set(texts(locate(id)))].filter(v=>!seen.has(v));
        if(ids.length>1)console.log('=== '+id);
        if(values.length)console.log(values.join('\n'));
        if(fresh)for(const value of values)seen.add(value);
      }
    }
  }
  else if(cmd==='check'){if(!(await check()).passed)process.exitCode=1;}
  else {console.log(USAGE);process.exit(1);}
}catch(e){console.error('mb: '+e.message);process.exit(1);}
