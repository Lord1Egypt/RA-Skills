// Finite, project-declared contracts. No expression/condition evaluation or network.
import {isDeepStrictEqual} from 'node:util';
export function checkContracts(workflow, contract, baseline) {
  const issues = [];
  const add = (code,node='',location='',message='') => issues.push({severity:'error',code,node,path:location,message});
  const nodes = new Map(workflow.nodes.map(n=>[n.name,n]));
  const get = (obj,p) => String(p).split('.').reduce((v,k)=>v?.[k],obj);
  const outgoing = (name,port) => (workflow.connections[name]?.main || []).flatMap((a,i)=>port===undefined || i===port ? (a || []).map(e=>e.node) : []);
  const reachable = starts => {const found=new Set(),pending=[...starts]; while(pending.length){const n=pending.pop();if(found.has(n))continue;found.add(n);pending.push(...outgoing(n));}return found;};
  for(const rule of contract?.entrypoints || []) {
    if(!nodes.has(rule.node)){add('entrypoint_missing',rule.node);continue;}
    const seen=reachable([rule.node]);
    for(const name of rule.required || [])if(!seen.has(name))add('entrypoint_required_unreachable',name);
  }
  for(const rule of contract?.edges || []) {
    const edges=workflow.connections[rule.source]?.main?.[rule.port];
    if(!nodes.has(rule.source)||!nodes.has(rule.target)||!Array.isArray(edges)||!edges.some(e=>e.node===rule.target&&e.index===(rule.input??0)))add('required_edge_missing',rule.source);
  }
  // Match a node to an explicit, version-matched exported exemplar; not full schema.
  for (const rule of contract?.baseline_nodes || []) {
    const n=nodes.get(rule.node), b=baseline?.nodes?.find(x=>x.name===rule.exemplar);
    if(!n || !b){add('baseline_node_missing',rule.node);continue;}
    for(const p of ['type','typeVersion',...(rule.paths || [])]) {
      if(get(b,p)===undefined)add('baseline_path_missing',n.name,p);
      else if(!isDeepStrictEqual(get(n,p),get(b,p))) add('baseline_contract_mismatch',n.name,p);
    }
  }
  for(const rule of contract?.bindings || []) {
    const n=nodes.get(rule.node);
    if(!n){add('contract_node_missing',rule.node);continue;}
    if(!Object.hasOwn(rule,'equals') || !isDeepStrictEqual(get(n,rule.path),rule.equals)) add('binding_contract_mismatch',n.name,rule.path);
  }
  for(const rule of contract?.http || []) {
    const n=nodes.get(rule.node);
    if(n?.type!=='n8n-nodes-base.httpRequest'){add('http_contract_node_missing',rule.node);continue;}
    if(n.onError!=='continueErrorOutput')add('http_error_mode_missing',n.name,'onError');
    if(!rule.error_target || !outgoing(n.name,1).includes(rule.error_target))add('http_error_target_missing',n.name);
    if(rule.response_node && !reachable(outgoing(n.name,1)).has(rule.response_node))add('http_error_reply_unreachable',n.name);
    // URL expression is shared by the gate and request by project contract, not guessed.
    if(rule.url_binding!==undefined && n.parameters?.url!==rule.url_binding) add('http_url_source_mismatch',n.name,'parameters.url');
    if(Object.hasOwn(rule,'response_options') && !isDeepStrictEqual(n.parameters?.options?.response ?? {},rule.response_options))add('http_response_contract_mismatch',n.name,'parameters.options.response');
    if(rule.gate) {
      const g=nodes.get(rule.gate.node);
      if(!g || !Object.hasOwn(rule.gate,'equals') || !isDeepStrictEqual(get(g,rule.gate.path),rule.gate.equals))add('http_gate_source_mismatch',n.name);
    }
  }
  for(const rule of contract?.routes || []) {
    if(!nodes.has(rule.source) || !Number.isInteger(rule.port) || rule.port<0){add('route_contract_invalid',rule.source);continue;}
    const targets=outgoing(rule.source,rule.port), seen=reachable(targets);
    if(!targets.length)add('route_output_unwired',rule.source);
    for(const n of rule.required || [])if(!seen.has(n))add('required_node_unreachable',rule.source,'',n);
    for(const n of rule.forbidden || [])if(seen.has(n))add('forbidden_node_reachable',rule.source,'',n);
  }
  return issues;
}
// Conservative graph check for known trigger types; reachability does not prove execution order.
export function checkTriggerReferences(workflow) {
  const names=new Set(workflow.nodes.map(n=>n.name)),seen=new Set();
  const pending=workflow.nodes.filter(n=>['n8n-nodes-base.webhook','n8n-nodes-base.manualTrigger','n8n-nodes-base.scheduleTrigger','n8n-nodes-base.executeWorkflowTrigger','@n8n/n8n-nodes-langchain.chatTrigger'].includes(n.type)).map(n=>n.name);
  if(!pending.length)return [];
  while(pending.length){const name=pending.pop();if(seen.has(name))continue;seen.add(name);for(const edges of workflow.connections[name]?.main || [])if(Array.isArray(edges))for(const e of edges)pending.push(e.node);}
  const issues=[];
  for(const node of workflow.nodes) {
    if(!seen.has(node.name))continue;
    const refs=new Set();
    const inspect=v=>{if(typeof v==='string')for(const m of v.matchAll(/\$\(['"]([^'"\n]+)['"]\)/g))refs.add(m[1]);else if(Array.isArray(v))v.forEach(inspect);else if(v&&typeof v==='object')Object.values(v).forEach(inspect);};
    inspect(node.parameters || {});
    for(const name of refs)if(names.has(name)&&!seen.has(name))issues.push({severity:'error',code:'referenced_node_not_trigger_reachable',node:node.name,path:'parameters',message:'Referenced output node is not reachable from any recognized trigger: '+name});
  }
  return issues;
}
export function checkLiteralUrl(value) {
  if(typeof value!=='string' || !value.trim())return 'http_url_missing';
  if(value.trim().startsWith('='))return null; // Requires actual bindings/runtime; never declare ready.
  try {
    if(value!==value.trim() || /\s/.test(value))throw Error();
    const u=new URL(value);
    if(!['http:','https:'].includes(u.protocol) || !u.hostname || u.username || u.password || u.hash || u.port==='0')throw Error();
    if(!/^[a-z0-9.:[\]-]+$/i.test(u.hostname))throw Error();
    return null;
  } catch {return 'http_url_invalid';}
}
