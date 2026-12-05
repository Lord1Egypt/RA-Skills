// Trusted synchronous JS only. Limited data-path harness, NOT the n8n engine/security sandbox.
import fs from 'node:fs';
import vm from 'node:vm';
import crypto from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
const args=process.argv.slice(2);
if(args.includes('--help') || args.length<2){console.log('node run_data_contract.mjs final-workflow.json cases.json\nOnly reviewed synchronous Code and simple Respond JSON bindings; no HTTP, IF evaluation, loops, item-linking emulation or general expressions.');process.exit(args.includes('--help')?0:2);}
const fail=(code)=>{throw new Error(code);};
const knownCodes=new Set(['invalid_items','empty_assertions_or_steps','empty_assertions','seed_missing_or_executed_node','input_connection_missing','unsupported_code_language','unsupported_code_mode','execute_once_not_emulated','named_input_unavailable','async_code_not_supported','unsupported_response_mode','unsupported_response_expression','response_field_missing','required_reply_field_missing','unsupported_step_type','expected_mismatch','reply_text_incomplete','reply_forbidden_text','invalid_contract_shape']);
const errorCode=e=>knownCodes.has(e.message)?e.message:e.code==='ERR_SCRIPT_EXECUTION_TIMEOUT'?'code_execution_timeout':'execution_or_input_error';
const clone=v=>structuredClone(v);
const kind=v=>Array.isArray(v)?'array':v===null?'null':typeof v;
function difference(a,e,path='$'){
 if(kind(a)!==kind(e))return {path,actual_type:kind(a),expected_type:kind(e)};
 if(Array.isArray(e)){
  if(a.length!==e.length)return {path,actual_length:a.length,expected_length:e.length};
  for(let i=0;i<e.length;i++){if(!subset(a[i],e[i]))return difference(a[i],e[i],path+'['+i+']');}
 }else if(e&&typeof e==='object')for(const [k,v] of Object.entries(e)){
  if(!Object.hasOwn(a,k))return {path:path+'.'+k,actual_type:'missing',expected_type:kind(v)};
  if(!subset(a[k],v))return difference(a[k],v,path+'.'+k);
 }
 return {path,actual_type:kind(a),expected_type:kind(e)};
}
function subset(actual,expected){
  if(Array.isArray(expected))return Array.isArray(actual)&&actual.length===expected.length&&expected.every((v,i)=>subset(actual[i],v));
  if(expected && typeof expected==='object')return actual&&typeof actual==='object'&&Object.entries(expected).every(([k,v])=>Object.hasOwn(actual,k)&&subset(actual[k],v));
  return isDeepStrictEqual(actual,expected);
}
function items(value){if(!Array.isArray(value)||value.some(x=>!x||!x.json||typeof x.json!=='object'||Array.isArray(x.json)))fail('invalid_items');return value;}
try{
 const raw=fs.readFileSync(args[0]),contractBytes=fs.readFileSync(args[1]),w=JSON.parse(raw.toString().replace(/^\uFEFF/,'')),c=JSON.parse(contractBytes.toString().replace(/^\uFEFF/,''));
 if(!Array.isArray(w.nodes)||!w.connections||c.schema_version!==1||!Array.isArray(c.cases)||!c.cases.length)fail('invalid_contract_shape');
 const nodes=new Map(w.nodes.map(n=>[n.name,n]));
 const linked=(from,to,port)=> (w.connections[from]?.main?.[port] || []).some(e=>e.node===to&&e.index===0);
 const ancestor=(from,to)=>{const pending=[from],seen=new Set();while(pending.length){const x=pending.pop();if(x===to)return true;if(seen.has(x))continue;seen.add(x);for(const a of w.connections[x]?.main || [])for(const e of a || [])pending.push(e.node);}return false;};
 const results=c.cases.map(test=>{
  let current='',actual,diagnosis;
  try{
   if(!test.id||!Array.isArray(test.steps)||!test.steps.length||!['expected','contains_all','not_contains'].some(k=>Object.hasOwn(test,k)))fail('empty_assertions_or_steps');
   if((test.contains_all && !test.contains_all.length)||(test.not_contains && !test.not_contains.length)||test.expected && typeof test.expected==='object'&&!Array.isArray(test.expected)&&!Object.keys(test.expected).length)fail('empty_assertions');
   const executed=new Set(test.steps.map(s=>s.node)),outputs=new Map();
   for(const [name,data] of Object.entries(test.seeds || {})){
    if(!nodes.has(name)||executed.has(name))fail('seed_missing_or_executed_node');outputs.set(name,clone(items(data)));
   }
   for(const step of test.steps){
    current=step.node;const n=nodes.get(current);
    if(!n || !outputs.has(step.from)||!linked(step.from,current,step.port??0))fail('input_connection_missing');
    const input=clone(outputs.get(step.from));
    if(n.type==='n8n-nodes-base.code'){
     const p=n.parameters||{};
     if((p.language && p.language!=='javaScript')||typeof p.jsCode!=='string')fail('unsupported_code_language');
     const mode=p.mode || 'runOnceForAllItems';
     if(!['runOnceForAllItems','runOnceForEachItem'].includes(mode))fail('unsupported_code_mode');
     if(n.executeOnce===true)fail('execute_once_not_emulated');
     const evaluate=(item,index)=>{
      const named=name=>{
       if(!outputs.has(name)||!ancestor(name,current))fail('named_input_unavailable');
       const data=clone(outputs.get(name));return {all:()=>clone(data),first:()=>clone(data[0])};
      };
      const context=vm.createContext({$input:{all:()=>clone(input),first:()=>clone(input[0]),item:clone(item)},
       ...(mode==='runOnceForEachItem'?{$json:clone(item.json),$itemIndex:index}:{}),$:named});
      const value=new vm.Script('(function(){\n'+p.jsCode+'\n})()').runInContext(context,{timeout:1000});
      if(value?.then)fail('async_code_not_supported');
      // Serialization normalizes vm prototypes without injecting n8n item-linking behavior.
      return JSON.parse(JSON.stringify(value));
     };
     actual=mode==='runOnceForEachItem'?input.map((item,i)=>evaluate(item,i)):evaluate(input[0],0);
     items(actual);outputs.set(current,actual);
    }else if(n.type==='n8n-nodes-base.respondToWebhook'){
     const p=n.parameters || {};
     if(p.respondWith!=='json'||typeof p.responseBody!=='string')fail('unsupported_response_mode');
     const m=p.responseBody.match(/^=\{\{\s*\$json((?:\.[A-Za-z_$][\w$]*)*)\s*\}\}$/);
     if(!m||!input.length)fail('unsupported_response_expression');
     actual=m[1].split('.').filter(Boolean).reduce((v,k)=>v?.[k],input[0].json);
     if(actual===undefined)fail('response_field_missing');
     for(const ref of test.required_reply_fields || [])
       if(ref.split('.').reduce((v,k)=>v?.[k],actual)===undefined)fail('required_reply_field_missing');
     outputs.set(current,[{json:clone(actual)}]);
    }else fail('unsupported_step_type');
   }
   if(Object.hasOwn(test,'expected')&&!subset(actual,test.expected)){diagnosis=difference(actual,test.expected);fail('expected_mismatch');}
   const text=typeof actual==='string'?actual:JSON.stringify(actual);
   for(const value of test.contains_all || [])if(!text.includes(value))fail('reply_text_incomplete');
   for(const value of test.not_contains || [])if(text.includes(value))fail('reply_forbidden_text');
   return {id:test.id,passed:true};
  }catch(e){return {id:test.id,passed:false,node:current,code:errorCode(e),...(diagnosis?{difference:diagnosis}:{})};}
 });
 const passed=results.every(x=>x.passed);
 const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
 const toolHash=hash(fs.readFileSync(new URL(import.meta.url)));
 console.log(JSON.stringify({artifact_role:'data-contract-report',importable_workflow:false,passed,workflow_sha256:hash(raw),contract_sha256:hash(contractBytes),tool_sha256:toolHash,toolset_sha256:toolHash,cases:results,network_called:false,platform_executed:false,scope:'Explicit data steps only; mock seeds, not HTTP/branch/runtime proof. Values omitted from report.'},null,2));process.exit(passed?0:1);
}catch(e){console.log(JSON.stringify({passed:false,tool_error:true,code:errorCode(e)}));process.exit(2);}
