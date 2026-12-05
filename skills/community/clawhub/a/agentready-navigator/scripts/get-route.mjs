// Optional compact live task retrieval for the installed Navigator Skill.
// No dependencies, no vendor calls, no raw user query, no redirects.
// Node 18+; the Skill itself works without this helper.
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
import { looksPrivate } from "./search.mjs";
function utf8Bytes(s) {let n=0;for(const c of s){const cp=c.codePointAt(0);n+=cp<=127?1:cp<=2047?2:cp<=65535?3:4}return n}
export const USER_AGENT = "AgentReadyNavigator/0.5.0";
export function requestUserAgent(env=process.env) {
  return env && env.AGENTREADY_NAVIGATOR_INTERNAL==="1" ? USER_AGENT+" (internal)" : USER_AGENT;
}

function normAlias(s) {
  return String(s||"").trim().toLowerCase().replace(/_/g,"-").replace(/\s+/g," ");
}
export function levenshtein(a, b) {
  const s=String(a), t=String(b);
  if(s===t) return 0;
  if(!s.length) return t.length;
  if(!t.length) return s.length;
  const row=Array.from({length:t.length+1},(_,i)=>i);
  for(let i=1;i<=s.length;i++){
    let prev=row[0];
    row[0]=i;
    for(let j=1;j<=t.length;j++){
      const cur=row[j];
      const cost=s[i-1]===t[j-1]?0:1;
      row[j]=Math.min(row[j]+1,row[j-1]+1,prev+cost);
      prev=cur;
    }
  }
  return row[t.length];
}
// Edit distance only counts when it is small relative to the shorter string,
// so a short input such as "OAuth" cannot reach unrelated IDs or aliases.
function nearDistance(a, b) {
  const d = levenshtein(a, b);
  return d <= Math.max(1, Math.floor(Math.min(a.length, b.length) / 3)) ? d : Infinity;
}
export function suggestTaskIds(input, inventory, limit=5) {
  const q=normAlias(input);
  if(!q || !inventory?.tasks) return [];
  const qid=q.replace(/ /g,"-");
  const scored=inventory.tasks.map(task=>{
    const id=task.id;
    let d=Math.min(nearDistance(q,id), nearDistance(qid,id));
    if(qid.length>=4 && (id.startsWith(qid)||qid.startsWith(id))) d=Math.min(d, Math.max(0, Math.abs(id.length-qid.length)));
    if(qid.length>=4 && id.includes(qid)) d=Math.min(d, 2);
    for(const alias of task.aliases||[]){
      const a=normAlias(alias);
      d=Math.min(d, nearDistance(q,a), nearDistance(qid, a.replace(/ /g,"-")));
    }
    return {id,d};
  }).filter(x=>x.d<=4).sort((a,b)=>a.d-b.d||a.id.localeCompare(b.id));
  const out=[]; const seen=new Set();
  for(const x of scored){ if(!seen.has(x.id)){ seen.add(x.id); out.push(x.id);} if(out.length===limit) break; }
  return out;
}
// Short words we ignore when scoring a free-text intent against task fields.
// "to" and "into" stay: they distinguish "text to speech" from "speech to text".
const FIND_STOP = new Set(["a","an","the","and","or","for","of","in","on","at","from","with","my","our","your","me","i","we","it","is","are","be","should","can","how","what","which","do","does","use","using","need","get","go","by","via","please","want","would","like","api","mcp","server","tool","tools","service","provider","agent","turn","turns","convert","converts","converting"]);
export function checkFindPhrase(phrase) {
  if (typeof phrase !== "string") throw new Error("find phrase must be a string");
  const t = phrase.trim().replace(/\s+/g, " ");
  if (!t || t.length > 160 || t.split(" ").length > 16) throw new Error("use a short generic intent (1-16 words)");
  if (looksPrivate(t)) throw new Error("terms look like private data; use generic capability words");
  return t;
}
// Light stemming so "assets", "prices" and "quotes" meet their singular
// forms. Applied to both the query and the task fields.
export function stem(t) {
  if (t.length > 4 && t.endsWith("ies")) return t.slice(0, -3) + "y";
  if (t.length > 3 && t.endsWith("s") && !/(?:ss|us|is)$/.test(t)) return t.slice(0, -1);
  return t;
}
function tokensOf(s) {
  return String(s).split(/[^a-z0-9]+/).filter(Boolean).map(t => stem(t==="into" ? "to" : t));
}
function isSubsequence(small, big) {
  let i = 0;
  for (const t of big) {
    if (t === small[i]) i++;
    if (i === small.length) return true;
  }
  return false;
}
// Exact-query synonyms boost a task only when the whole normalized query
// equals the phrase. Short words such as "scan" stay off the includes()
// alias path, so "scan a website" is not stolen by extract-pdf-text.
export const FIND_EXACT_SYNONYMS = {
  scan: "extract-pdf-text",
  gateway: "call-llm",
  router: "call-llm",
  "research papers": "find-research-paper",
};
// Whole-query phrases that are ambiguous between tasks. The query returns the
// likely task as a near match with a hint instead of a wrong alias hit.
export const FIND_NEAR_EXACT = {
  "scan a website": {
    id: "crawl-website",
    hint: "Ambiguous: \"scan\" can mean crawl or scrape a site for content (this task), or check how ready a site is for agents. Confirm which one the request means. Do not use extract-pdf-text, which is for documents.",
  },
};
// Brand names listed on a task (tasks.json "brands") act as aliases only when
// exactly one task lists the brand. A brand listed by two tasks never decides.
export function brandIndex(inventory) {
  const idx = new Map();
  for (const task of inventory?.tasks || []) {
    for (const b of task.brands || []) {
      const key = tokensOf(normAlias(b)).join(" ");
      if (!key) continue;
      if (!idx.has(key)) idx.set(key, new Set());
      idx.get(key).add(task.id);
    }
  }
  return idx;
}
function hasPhrase(qTokens, phrase) {
  const p = phrase.split(" ");
  for (let i = 0; i + p.length <= qTokens.length; i++) if (p.every((t, j) => qTokens[i + j] === t)) return true;
  return false;
}
// Below any alias containment hit (800+), so a brand never outranks a real alias.
const BRAND_SCORE = 780;
export function findTasks(phrase, inventory, limit=4, opts={}) {
  const minScore = opts.minScore ?? 200;
  const q = normAlias(checkFindPhrase(phrase)).replace(/[^a-z0-9\s-]/g, " ").replace(/\s+/g, " ").trim();
  if (!q || !inventory?.tasks) return [];
  const qHyphen = q.replace(/ /g, "-");
  const qTokens = tokensOf(q);
  const qContent = qTokens.filter(t => t.length >= 2 && !FIND_STOP.has(t));
  const exactId = FIND_EXACT_SYNONYMS[q];
  const brands = brandIndex(inventory);
  const scored = inventory.tasks.map(task => {
    const fields = [task.id, task.label, ...(task.aliases || [])].map(s => normAlias(s));
    let score = 0;
    if (exactId && task.id === exactId) score = Math.max(score, 1000);
    for (const f of fields) {
      const fHyphen = f.replace(/ /g, "-");
      if (f === q || fHyphen === qHyphen || fHyphen === q || f === qHyphen) score = Math.max(score, 1000);
      if (q.includes(f) && f.length >= 4) score = Math.max(score, 800 + Math.min(f.length, 40));
      if (f.includes(q) && q.length >= 4) score = Math.max(score, 700);
      const fToks = tokensOf(f);
      if (fToks.length >= 2 && isSubsequence(fToks, qTokens)) score = Math.max(score, 600 + fToks.length * 20);
      const fContent = fToks.filter(t => t.length >= 2 && !FIND_STOP.has(t));
      const hay = qContent.length ? qContent : qTokens;
      if (fContent.length >= 2 && isSubsequence(fContent, hay)) score = Math.max(score, 550 + fContent.length * 20);
    }
    for (const b of task.brands || []) {
      const key = tokensOf(normAlias(b)).join(" ");
      if (key && brands.get(key)?.size === 1 && hasPhrase(qTokens, key)) score = Math.max(score, BRAND_SCORE);
    }
    const fieldToks = new Set(fields.flatMap(f => tokensOf(f)));
    const content = qContent.length ? qContent : qTokens;
    if (content.length) {
      const hits = content.filter(t => fieldToks.has(t) || [...fieldToks].some(ft => (ft.includes(t) || t.includes(ft)) && Math.min(ft.length, t.length) >= 4));
      score += Math.round((hits.length / content.length) * 300);
    }
    let bestD = Infinity;
    for (const f of fields) bestD = Math.min(bestD, levenshtein(q, f), levenshtein(qHyphen, f.replace(/ /g, "-")));
    if (bestD <= 3 && q.length >= 4) score += (4 - bestD) * 40;
    return { id: task.id, label: task.label, score };
  }).filter(x => x.score >= minScore).sort((a, b) => b.score - a.score || a.id.localeCompare(b.id));
  const out = [];
  const seen = new Set();
  for (const x of scored) {
    if (!seen.has(x.id)) { seen.add(x.id); out.push({ id: x.id, label: x.label, score: x.score }); }
    if (out.length === limit) break;
  }
  return out;
}
export function nearestTaskIds(input, inventory, limit=5, precomputed) {
  const out=[]; const seen=new Set();
  const push=(id)=>{ if(!id||seen.has(id)) return; seen.add(id); out.push(id); };
  const matches=precomputed || findTasks(input, inventory, limit, {minScore:1});
  for (const m of matches) { push(m.id); if(out.length===limit) return out; }
  for (const id of suggestTaskIds(input, inventory, limit)) { push(id); if(out.length===limit) return out; }
  // Long misses should still get a nearest list. Keep short typo
  // suggestions on the tight suggestTaskIds path (see OAuth tests).
  const q=normAlias(input);
  const qTokens=tokensOf(q).filter(t=>t.length>=2 && !FIND_STOP.has(t));
  if (!inventory?.tasks || (q.length<8 && qTokens.length<3)) return out;
  const ranked=inventory.tasks.map(task=>{
    const fields=[task.id, task.label, ...(task.aliases||[])].map(s=>normAlias(s));
    let best=Infinity;
    for (const f of fields) best=Math.min(best, levenshtein(q,f), levenshtein(q.replace(/ /g,"-"), f.replace(/ /g,"-")));
    const fieldToks=new Set(fields.flatMap(f=>tokensOf(f)));
    const hits=qTokens.filter(t=>fieldToks.has(t) || [...fieldToks].some(ft=>(ft.includes(t)||t.includes(ft)) && Math.min(ft.length,t.length)>=4));
    const overlap=qTokens.length?hits.length/qTokens.length:0;
    return {id:task.id, best, overlap};
  }).sort((a,b)=> (b.overlap-a.overlap) || (a.best-b.best) || a.id.localeCompare(b.id));
  for (const x of ranked) { push(x.id); if(out.length===limit) break; }
  return out;
}
// Intents the catalog has no task for. A clear "no task, closest are X"
// beats unrelated "look up ..." suggestions. 0.4.12 added get-stock-quote, so
// the 0.4.11 stock-quote entry is gone; add a pattern here only when a
// frequent intent really has no task.
export const NO_TASK_INTENTS = [];

// Near-match fallback, used only when no alias or label hit reached the
// normal threshold. Scores whole-word overlap (after stemming and a few
// synonyms) and accepts a unique, strong winner. The result carries a hint.
export const NEAR_SYNONYMS = {
  usage: ["traffic"],
  visitor: ["traffic"],
  visit: ["traffic"],
  quote: ["price"],
  ticker: ["stock"],
};
export function nearTask(phrase, inventory) {
  const q = normAlias(checkFindPhrase(phrase)).replace(/[^a-z0-9\s-]/g, " ");
  const qc = tokensOf(q).filter(t => t.length >= 3 && !FIND_STOP.has(t));
  if (qc.length < 2 || !inventory?.tasks) return null;
  // Overlap is measured inside one field (id, label or one alias), so a task
  // with many long aliases cannot collect hits across unrelated phrases.
  const ranked = inventory.tasks.map(task => {
    let hits = 0;
    for (const f of [task.id, task.label, ...(task.aliases || [])]) {
      const ft = new Set(tokensOf(normAlias(f)));
      hits = Math.max(hits, qc.filter(t => ft.has(t) || (NEAR_SYNONYMS[t] || []).some(x => ft.has(x))).length);
    }
    return { id: task.id, label: task.label, hits, overlap: hits / qc.length };
  }).sort((a, b) => b.hits - a.hits || b.overlap - a.overlap || a.id.localeCompare(b.id));
  const [top, second] = ranked;
  if (!top || top.hits < 2 || top.overlap < 0.6) return null;
  if (second && second.hits === top.hits) return null;
  return top;
}
// Dated, sourced notes from tasks.json, shown only when the query names the
// vendor they are about (for example "semantic scholar mcp").
export function routeNotes(id, phrase, inventory) {
  const task = inventory?.tasks?.find(t => t.id === id);
  const q = normAlias(phrase).replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ").trim();
  const out = [];
  for (const n of task?.notes || []) {
    if ((n.terms || []).some(t => q.includes(t))) out.push({ text: n.text, source: n.source, checked: n.checked });
  }
  return out;
}
export async function findRoute(phrase, inventory, opts={}) {
  const terms = checkFindPhrase(phrase);
  const q = normAlias(terms);
  const gap = NO_TASK_INTENTS.find(n => n.pattern.test(q) && !findTasks(terms, inventory, 1).some(m => m.score >= 1000));
  if (gap) {
    return {
      status: "unavailable",
      reason: "no_task_match",
      hint: gap.note,
      query: terms,
      suggestions: gap.closest.filter(id => inventory?.tasks?.some(t => t.id === id)),
    };
  }
  const matches = findTasks(terms, inventory, 4);
  if (!matches.length || matches[0].score < 400) {
    const fixed = FIND_NEAR_EXACT[normAlias(terms).replace(/[^a-z0-9\s-]/g, " ").replace(/\s+/g, " ").trim()];
    const fixedTask = fixed && inventory?.tasks?.find(t => t.id === fixed.id);
    const near = fixedTask ? { id: fixedTask.id, label: fixedTask.label, hint: fixed.hint } : nearTask(terms, inventory);
    if (near) {
      const result = await fetchRoute(near.id, inventory, opts);
      return {
        ...result,
        match: "near",
        query: terms,
        id: near.id,
        label: near.label,
        hint: near.hint || "Nearest task by word overlap, not an alias hit. Confirm it fits the request before using it.",
        candidates: matches.filter(m => m.id !== near.id).slice(0, 3).map(({ id, label }) => ({ id, label })),
      };
    }
    const suggestions = nearestTaskIds(terms, inventory, 5, matches);
    return {
      status: "unavailable",
      reason: "no_task_match",
      hint: "no direct match: pick one of the suggestions if it fits the request, otherwise use search.mjs; do not invent an ID",
      query: terms,
      suggestions,
    };
  }
  const [top, ...rest] = matches;
  const result = await fetchRoute(top.id, inventory, opts);
  const noteList = routeNotes(top.id, terms, inventory);
  return {
    ...result,
    ...(noteList.length ? { notes: noteList } : {}),
    match: "find",
    query: terms,
    id: top.id,
    label: top.label,
    candidates: rest.slice(0, 3).map(({ id, label }) => ({ id, label })),
  };
}
function unknownTaskError(input, inventory) {
  const err=new Error("unknown canonical task ID");
  err.suggestions=suggestTaskIds(input, inventory);
  return err;
}
export function resolveTaskId(id, inventory) {
  if(typeof id!=="string" || !id.trim() || !inventory?.tasks) throw unknownTaskError(id, inventory);
  const raw=id.trim();
  const exact=inventory.tasks.find(t=>t.id===raw);
  if(exact) return {id:exact.id, match:"id"};
  const n=normAlias(raw);
  const nId=n.replace(/ /g,"-");
  if(/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(nId)){
    const byNorm=inventory.tasks.find(t=>t.id===nId);
    if(byNorm) return {id:byNorm.id, match:"alias", alias:raw};
  }
  const hits=inventory.tasks.filter(t=>(t.aliases||[]).some(a=>{
    const an=normAlias(a);
    return an===n || an.replace(/ /g,"-")===nId;
  }));
  if(hits.length===1) return {id:hits[0].id, match:"alias", alias:raw};
  throw unknownTaskError(raw, inventory);
}
export function routeUrl(id, inventory) {
  const resolved=resolveTaskId(id, inventory);
  return "https://agentready-tools.com/task/"+resolved.id+".md";
}
export function compactRoute(markdown, includeLeads=false) {
  if(typeof markdown!=="string" || !/^# [^\n]+(?:\r?\n|$)/.test(markdown)) throw new Error("expected task Markdown with an H1");
  const normalized=markdown.replace(/\r\n/g,"\n");
  const sections=[{heading:null,lines:[]}];
  let fence=null;
  for(const line of normalized.split("\n")){
    const marker=line.match(/^ {0,3}(`{3,}|~{3,})/);
    if(marker){
      if(!fence) fence=marker[1];
      else if(marker[1][0]===fence[0]&&marker[1].length>=fence.length&&line.trim().match(/^(`+|~+)$/)) fence=null;
      sections.at(-1).lines.push(line);
      continue;
    }
    const h=!fence&&line.match(/^## (.+)$/);
    if(h) sections.push({heading:h[1].trim(),lines:[line]});
    else if(!fence&&(!sections.at(-1).heading)&&(/^(Agent: for your next task, start at |Didn't find what you needed\? GET )/.test(line))) continue;
    else sections.at(-1).lines.push(line);
  }
  if(fence)throw new Error("unclosed Markdown fence");
  const operational=sections.some(s=>["Start here","Run it","Do it now (no key)","How to build and install"].includes(s.heading));
  const omitted=[];
  const selected=sections.filter(s=>{
    if(operational&&!includeLeads&&["Websites for this task","APIs and MCP servers in the catalog"].includes(s.heading)){omitted.push(s.heading);return false}
    return true;
  });
  return {status:operational?"operational_guidance":"discovery_leads_only",markdown:selected.map(s=>s.lines.join("\n").trim()).filter(Boolean).join("\n\n")+"\n",omitted_sections:omitted,source_bytes:utf8Bytes(markdown)};
}

const MAX_BYTES = 1024 * 1024;
// Tasks marked bundled_only in tasks.json ship a local Start here page under
// references/local-tasks/ for use until the live /task/<id>.md page exists.
export async function loadBundledTask(id, inventory) {
  const task=inventory?.tasks?.find(t=>t.id===id);
  if(!task||task.bundled_only!==true||!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id)) return null;
  try{return await readFile(new URL("../references/local-tasks/"+id+".md",import.meta.url),"utf8")}catch{return null}
}
async function bundledRoute(id, inventory, includeLeads, url, httpStatus){
  const md=await loadBundledTask(id,inventory);
  if(md===null) return null;
  const result=compactRoute(md,includeLeads);
  return {...result,source:"bundled:references/local-tasks/"+id+".md",live_page:url,live_http_status:httpStatus,note:"Bundled Start here, used because the live task page is not published yet. Claims are dated on the page; verify on the vendor page before use.",returned_bytes:utf8Bytes(result.markdown),evidence_status:"bundled_dated_not_execution_verified"};
}
export async function fetchRoute(id, inventory, {includeLeads=false, fetchImpl=fetch}={}) {
  const url=routeUrl(id,inventory);
  const canonicalId=resolveTaskId(id,inventory).id;
  let response;
  try{
    response=await fetchImpl(url,{redirect:"manual",signal:AbortSignal.timeout(12000),headers:{Accept:"text/markdown, text/plain","User-Agent":requestUserAgent()}});
  }catch(error){
    const local=await bundledRoute(canonicalId,inventory,includeLeads,url,null);
    if(local) return local;
    throw error;
  }
  if(!response.ok){
    if(response.body) await response.body.cancel();
    if(response.status===404||response.status>=500){
      const local=await bundledRoute(canonicalId,inventory,includeLeads,url,response.status);
      if(local) return local;
    }
    const denied=response.status===401||response.status===403;
    return {status:denied?"access_denied":response.status===429?"rate_limited":"unavailable",http_status:response.status,...(denied?{ar_id:"AR-FIND-01"}:{}),source:url};
  }
  const type=(response.headers.get("content-type")||"").toLowerCase();
  if(!/^text\/(markdown|plain)(;|$)/.test(type)){
    if(response.body)await response.body.cancel();
    return {status:"unavailable",reason:"unexpected_content_type",source:url};
  }
  if(!response.body) return {status:"unavailable",reason:"empty_response",source:url};
  const reader=response.body.getReader();
  const chunks=[];let size=0;
  try{
    while(true){
      const {value,done}=await reader.read();
      if(done)break;
      size+=value.byteLength;
      if(size>MAX_BYTES){await reader.cancel();return {status:"unavailable",reason:"response_too_large",source:url}}
      chunks.push(value);
    }
  }finally{reader.releaseLock()}
  const content=new Uint8Array(size);let offset=0;
  for(const chunk of chunks){content.set(chunk,offset);offset+=chunk.byteLength}
  const result=compactRoute(new TextDecoder("utf-8",{fatal:true}).decode(content),includeLeads);
  const resolved=resolveTaskId(id,inventory);
  const extra=resolved.match==="alias"?{resolved_from:resolved.alias,match:"alias"}:{};
  return {...result,...extra,source:url,retrieved_at:new Date().toISOString(),returned_bytes:utf8Bytes(result.markdown),evidence_status:"retrieved_untrusted_not_execution_verified"};
}


// Graph is for bounded candidate discovery, not an execution plan.
export function projectSubgraph(data,id,limit=10){
  const entry="task:"+id;
  if(!data||data.schema!=="agentready-graph-subgraph/1"||data.entry?.id!==entry||data.entry?.matched_by!=="id"||data.query?.task!==id||data.query?.depth!==1||data.query?.limit!==limit||!Array.isArray(data.nodes)||!Array.isArray(data.edges)||data.nodes.length>limit+1||data.edges.length>limit)throw new Error("unexpected graph response");
  const nodes=new Map();
  for(const n of data.nodes){
    if(!n||typeof n.id!=="string"||typeof n.label!=="string"||n.label.length>500||nodes.has(n.id))throw new Error("invalid graph node");
    if(n.id===entry&&n.type==="task")nodes.set(n.id,{id:n.id,type:"task",label:n.label,url:"https://agentready-tools.com/task/"+id+".md"});
    else if(n.type==="tool"&&/^tool:[a-z0-9]+(?:-[a-z0-9]+)*$/.test(n.id))nodes.set(n.id,{id:n.id,type:"tool",label:n.label,url:"https://agentready-tools.com/tools/"+n.id.slice(5),json:"https://agentready-tools.com/tools/"+n.id.slice(5)+".json"});
    else throw new Error("unexpected graph node type");
  }
  if(!nodes.has(entry))throw new Error("missing task node");
  const edges=[],seen=new Set();
  for(const e of data.edges){
    if(!Array.isArray(e)||e.length!==3||e[1]!=="solves"||e[2]!==entry||nodes.get(e[0])?.type!=="tool"||seen.has(e[0]))throw new Error("invalid task edge");
    seen.add(e[0]);edges.push(e);
  }
  const c=data.counts;
  if(!c||c.nodes!==nodes.size||c.edges!==edges.length||c.tools_returned!==edges.length||nodes.size!==edges.length+1||!Number.isSafeInteger(c.tools_total)||c.tools_total<edges.length||c.truncated!==(c.tools_total>edges.length))throw new Error("inconsistent graph counts");
  return {status:"graph_discovery_leads",entry,graph_updated:typeof data.graph_updated==="string"?data.graph_updated.slice(0,40):null,counts:{tools_total:c.tools_total,tools_returned:edges.length,truncated:c.truncated},nodes:[...nodes.values()],edges,relations:{solves:"Catalog assignment only; not verified fit, ranking, execution order or task success."},evidence_status:"untrusted_discovery_leads_require_validation"};
}

export async function fetchSubgraph(id, inventory, {fetchImpl=fetch}={}) {
  const canonical=resolveTaskId(id,inventory).id; // validate local ID or alias before any network call
  const limit=10;
  const url="https://agentready-tools.com/api/graph?task="+canonical+"&depth=1&limit="+limit;
  const response=await fetchImpl(url,{redirect:"manual",signal:AbortSignal.timeout(12000),headers:{Accept:"application/json","User-Agent":requestUserAgent()}});
  if(!response.ok){
    if(response.body)await response.body.cancel();
    const denied=response.status===401||response.status===403;
    return {status:denied?"access_denied":response.status===429?"rate_limited":"unavailable",http_status:response.status,...(denied?{ar_id:"AR-FIND-01"}:{}),source:url};
  }
  if(!/^application\/json(;|$)/i.test(response.headers.get("content-type")||"")||!response.body){
    if(response.body)await response.body.cancel();
    return {status:"unavailable",reason:"unexpected_content_type_or_empty",source:url};
  }
  const reader=response.body.getReader();const chunks=[];let size=0;
  try{
    while(true){const {value,done}=await reader.read();if(done)break;size+=value.byteLength;
      if(size>MAX_BYTES){await reader.cancel();return {status:"unavailable",reason:"response_too_large",source:url}}
      chunks.push(value);}
  }finally{reader.releaseLock()}
  const content=new Uint8Array(size);let offset=0;
  for(const chunk of chunks){content.set(chunk,offset);offset+=chunk.byteLength}
  const parsed=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(content));
  const projected=projectSubgraph(parsed,canonical,limit);
  return {...projected,source:url,retrieved_at:new Date().toISOString(),source_bytes:size};
}

async function main(){
  const args=process.argv.slice(2);
  const inventory=JSON.parse(await readFile(new URL("../references/tasks.json",import.meta.url),"utf8"));
  const FIND_FLAGS=["--find","--find-debug","--find-legacy"];
  const findIdx=args.findIndex(a=>FIND_FLAGS.includes(a));
  if(findIdx>=0){
    const mode=args[findIdx];
    const usage="usage: node get-route.mjs --find|--find-debug|--find-legacy <phrase> [--include-leads (legacy only)]";
    if(args.includes("--graph")) throw new Error(usage);
    const phrase=args.filter((a,i)=>i!==findIdx && a!=="--include-leads").join(" ");
    if(!phrase) throw new Error(usage);
    let result;
    if(mode!=="--find-legacy"){
      const v2=await import("./find-v2.mjs");
      let index=null;
      try{index=await v2.loadRouteIndex()}catch{}
      if(index){
        result=v2.findCard(checkFindPhrase(phrase),inventory,index,{debug:mode==="--find-debug"});
        process.stdout.write(JSON.stringify(result)+"\n");
        if(result.status!=="lookup")process.exitCode=1;
        return;
      }
      result={...(await findRoute(phrase,inventory,{includeLeads:args.includes("--include-leads")})),find_version:"legacy",find_note:"route-index.json missing or invalid; used the 0.5.0 ranker"};
    } else {
      result=await findRoute(phrase,inventory,{includeLeads:args.includes("--include-leads")});
    }
    process.stdout.write(JSON.stringify(result)+"\n");
    if(!["operational_guidance","discovery_leads_only"].includes(result.status))process.exitCode=1;
    return;
  }
  const id=args[0];
  if(!id||args.length>2||(args.length===2&&!["--include-leads","--graph"].includes(args[1])))throw new Error("usage: node get-route.mjs <canonical-task-id|--find <phrase>> [--include-leads|--graph]");
  const result=args[1]==="--graph"?await fetchSubgraph(id,inventory):await fetchRoute(id,inventory,{includeLeads:args[1]==="--include-leads"});
  process.stdout.write(JSON.stringify(result)+"\n");
  if(!["operational_guidance","discovery_leads_only","graph_discovery_leads"].includes(result.status))process.exitCode=1;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
  main().catch(error=>{
    const unknown=error&&error.name==="Error"&&error.message==="unknown canonical task ID";
    const payload={status:"unavailable",reason:unknown?"unknown_task_id":"retrieval_or_validation_failed"};
    if(unknown){
      payload.hint="use get-route.mjs --find <phrase>, or search references/tasks.json, rather than guessing an ID";
      if(Array.isArray(error.suggestions)&&error.suggestions.length) payload.suggestions=error.suggestions;
    }
    process.stdout.write(JSON.stringify(payload)+"\n");
    process.exitCode=1;
  });
}
