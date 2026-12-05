// Reviewed synchronous code only. Finite single-path model, NOT n8n or a security sandbox.
import fs from 'node:fs';
import vm from 'node:vm';
import crypto from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {checkLiteralUrl} from './contract_checks.mjs';
const args=process.argv.slice(2);
if(args.includes('--help')||args.length<2){console.log('node run_graph_contract.mjs workflow.json graph-cases.json\nExplicit trigger input; actual single-path main edges; synchronous JS Code, strict simple IF, mocked JSON HTTP and actual JSON Respond. Unsupported semantics fail. No network. Trusted code only.');process.exit(args.includes('--help')?0:2);}
const fail=code=>{const e=new Error(code);e.contractCode=code;throw e;};
const clone=value=>structuredClone(value);
const isObject=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const type=v=>Array.isArray(v)?'array':v===null?'null':typeof v;
function mismatch(a,e,path='$'){
 if(Array.isArray(e)) {
  if(!Array.isArray(a))return {path,actual_type:type(a),expected_type:'array'};
  if(a.length!==e.length)return {path,actual_length:a.length,expected_length:e.length};
  for(let i=0;i<e.length;i++){const m=mismatch(a[i],e[i],path+'['+i+']');if(m)return m;}return null;
 }
 if(isObject(e)){
  if(!isObject(a))return {path,actual_type:type(a),expected_type:'object'};
  for(const k of Object.keys(e)){if(!Object.hasOwn(a,k))return {path:path+'.'+k,actual_type:'missing',expected_type:type(e[k])};const m=mismatch(a[k],e[k],path+'.'+k);if(m)return m;}return null;
 }
 return isDeepStrictEqual(a,e)?null:{path,actual_type:type(a),expected_type:type(e)};
}
function items(v){if(!Array.isArray(v)||v.some(x=>!isObject(x)||!isObject(x.json)))fail('invalid_items');return v;}
function prop(v,tail){for(const key of tail.split('.').filter(Boolean)){if(['__proto__','constructor','prototype'].includes(key))fail('unsafe_property');v=v?.[key];}return v;}
function atom(value,input,outputs){
 if(typeof value!=='string'||!value.startsWith('='))return clone(value);
 let m=value.match(/^=\{\{\s*\$json((?:\.[A-Za-z_$][\w$]*|\.[0-9]+)*)\s*\}\}$/);
 if(m)return clone(prop(input[0]?.json,m[1]));
 m=value.match(/^=\{\{\s*\$\(['"]([^'"\n]+)['"]\)\.first\(\)\.json((?:\.[A-Za-z_$][\w$]*|\.[0-9]+)*)\s*\}\}$/);
 if(m){if(!outputs.has(m[1]))fail('referenced_node_unexecuted');return clone(prop(outputs.get(m[1])[0]?.json,m[2]));}
 fail('unsupported_expression');
}
function runCode(n,input,outputs){
 const p=n.parameters||{},mode=p.mode||'runOnceForAllItems';
 if(n.executeOnce||n.disabled||(p.language&&p.language!=='javaScript')||!['runOnceForAllItems','runOnceForEachItem'].includes(mode)||typeof p.jsCode!=='string')fail('unsupported_code_configuration');
 const evaluate=(item,index)=>{
  const named=name=>{if(!outputs.has(name))fail('referenced_node_unexecuted');const data=outputs.get(name);return {all:()=>clone(data),first:()=>clone(data[0])};};
  const context=vm.createContext({$input:{all:()=>clone(input),first:()=>clone(input[0]),item:clone(item)},$:named,
    ...(mode==='runOnceForEachItem'?{$json:clone(item.json),$itemIndex:index}:{})});
  const data=new vm.Script('(function(){\n'+p.jsCode+'\n})()').runInContext(context,{timeout:1000});
  if(data?.then)fail('async_code_not_supported');
  return JSON.parse(JSON.stringify(data));
 };
 return items(mode==='runOnceForAllItems'?evaluate(input[0],0):input.map(evaluate));
}
function chooseIf(n,input,outputs){
 const p=n.parameters?.conditions;
 if(!p||p.options?.typeValidation!=='strict'||!['and','or'].includes(p.combinator)||!p.conditions?.length)fail('unsupported_if_configuration');
 const results=p.conditions.map(c=>{
  const v=atom(c.leftValue,input,outputs),r=atom(c.rightValue,input,outputs),op=c.operator;
  if(!op||!['boolean','number','string'].includes(op.type))fail('unsupported_if_operator');
  if(op.operation==='notEmpty')return v!==undefined&&v!==null&&v!=='';
  if(type(v)!==op.type)fail('if_operand_type_mismatch');
  if(op.type==='boolean'&&op.operation==='true')return v===true;
  if(op.type==='boolean'&&op.operation==='false')return v===false;
  if(op.operation==='equals'){if(type(r)!==op.type)fail('if_operand_type_mismatch');return isDeepStrictEqual(v,r);}
  fail('unsupported_if_operator');
 });
 return (p.combinator==='and'?results.every(Boolean):results.some(Boolean))?0:1;
}
function mockHttp(n,input,outputs,mock){
 if(!mock||!isObject(mock.expected_request))fail('http_mock_or_request_contract_missing');
 const p=n.parameters||{},response=p.options?.response?.response||{};
 if(p.options?.pagination||p.sendQuery||p.sendHeaders||n.credentials||n.retryOnFail||!['json','autodetect',undefined].includes(response.responseFormat)||p.authentication&&p.authentication!=='none')fail('unsupported_http_configuration');
 const url=atom(p.url,input,outputs);
 if(checkLiteralUrl(url))fail('http_resolved_url_invalid');
 let body;
 if(p.sendBody){
  if(p.specifyBody!=='json')fail('unsupported_http_body');
  body=atom(p.jsonBody,input,outputs);
  if(typeof body==='string'){try{body=JSON.parse(body);}catch{fail('unsupported_http_body');}}
 }
 const request={url,method:p.method||'GET',...(p.sendBody?{body}:{})};
 if(mismatch(request,mock.expected_request))fail('http_request_contract_mismatch');
 if(mock.error || mock.status>=400&&!response.neverError){
  if(n.onError!=='continueErrorOutput')fail('http_error_unhandled');
  return {port:1,data:[{json:{error:clone(mock.error||{statusCode:mock.status})}}]};
 }
 if(!Number.isInteger(mock.status)||mock.status<100||mock.status>599||!Object.hasOwn(mock,'body'))fail('invalid_http_mock');
 let data;
 if(response.fullResponse)data=[{json:{statusCode:mock.status,headers:clone(mock.headers||{}),body:clone(mock.body)}}];
 else data=Array.isArray(mock.body)?mock.body.map(v=>({json:clone(v)})):[{json:clone(mock.body)}];
 if(!data.length&&n.alwaysOutputData)data=[{json:{}}];
 return {port:0,data:items(data)};
}
function execute(w,test){
 const nodes=new Map(w.nodes.map(n=>[n.name,n])),outputs=new Map(),trace=[],http=[];
 const trigger=nodes.get(test.trigger);
 if(!trigger||!['n8n-nodes-base.webhook','n8n-nodes-base.manualTrigger'].includes(trigger.type))fail('unsupported_trigger');
 if(Object.hasOwn(test,'seeds')||Object.hasOwn(test,'config'))fail('manual_output_injection_forbidden');
 let current=trigger.name,input=items(clone(test.input)),port=0,response,status;
 const visited=new Set();
 for(let step=0;step<200;step++){
  const n=nodes.get(current);if(!n)fail('missing_node');if(visited.has(current))fail('cycle_not_supported');visited.add(current);trace.push(current);
  if(n.disabled)fail('disabled_node_not_supported');
  if(current!==trigger.name){
   if(!input.length)fail('response_not_reached_empty_items');
   if(n.type==='n8n-nodes-base.code'){input=runCode(n,input,outputs);port=0;}
   else if(n.type==='n8n-nodes-base.if'){port=chooseIf(n,input,outputs);}
   else if(n.type==='n8n-nodes-base.httpRequest'){const m=mockHttp(n,input,outputs,test.http_mocks?.[current]);input=m.data;port=m.port;http.push(current);}
   else if(n.type==='n8n-nodes-base.respondToWebhook'){
    const p=n.parameters||{};
    if(p.respondWith!=='json')fail('unsupported_response_mode');
    response=atom(p.responseBody,input,outputs);
    if(typeof response==='string'){try{response=JSON.parse(response);}catch{fail('invalid_response_json');}}
    if(response===undefined)fail('response_field_missing');
    status=atom(p.options?.responseCode??200,input,outputs);
    if(!Number.isInteger(status)||status<100||status>599)fail('invalid_response_status');
    break;
   }else fail('unsupported_node_type');
  }
  outputs.set(current,clone(input));
  const edges=w.connections[current]?.main?.[port];
  if(!Array.isArray(edges)||edges.length!==1)fail(edges?.length?'fanout_not_supported':'selected_output_unwired');
  const e=edges[0];if(e.type!=='main'||e.index!==0)fail('unsupported_input_port');current=e.node;
 }
 if(response===undefined)fail('response_not_reached');
 return {response,status,trace,http};
}
try{
 const raw=fs.readFileSync(args[0]),contractBytes=fs.readFileSync(args[1]),w=JSON.parse(raw.toString().replace(/^\uFEFF/,'')),c=JSON.parse(contractBytes.toString().replace(/^\uFEFF/,''));
 if(!Array.isArray(w.nodes)||!isObject(w.connections)||c.schema_version!==1||!c.cases?.length)fail('invalid_contract_shape');
 const cases=c.cases.map(test=>{
  try{
   if(!test.id||!Object.hasOwn(test,'expected')||!Number.isInteger(test.expected_status)||!Array.isArray(test.expected_http_nodes))fail('missing_final_response_assertions');
   if(isObject(test.expected)&&!Object.keys(test.expected).length)fail('empty_final_response_assertion');
   const r=execute(w,test),m=mismatch(r.response,test.expected);
   if(m)return {id:test.id,passed:false,code:'response_expected_mismatch',difference:m};
   if(r.status!==test.expected_status)fail('response_status_mismatch');
   if(!isDeepStrictEqual(r.http,test.expected_http_nodes))fail('http_trace_mismatch');
   for(const name of test.required_nodes||[])if(!r.trace.includes(name))fail('required_trace_node_missing');
   for(const name of test.forbidden_nodes||[])if(r.trace.includes(name))fail('forbidden_trace_node_executed');
   for(const text of test.contains_all||[])if(!JSON.stringify(r.response).includes(text))fail('reply_text_incomplete');
   for(const text of test.not_contains||[])if(JSON.stringify(r.response).includes(text))fail('reply_forbidden_text');
   return {id:test.id,passed:true,trace:r.trace,mocked_http_nodes:r.http};
  }catch(e){return {id:test.id,passed:false,code:e.contractCode||(e.code==='ERR_SCRIPT_EXECUTION_TIMEOUT'?'code_execution_timeout':'execution_or_input_error')};}
 });
 const coveredNodes=new Set(cases.filter(x=>x.passed).flatMap(x=>x.trace||[]));
 const coveredHttp=new Set(cases.filter(x=>x.passed).flatMap(x=>x.mocked_http_nodes||[]));
 const issues=[];
 for(const name of c.required_coverage?.nodes||[])if(!coveredNodes.has(name))issues.push({severity:'error',code:'required_trace_coverage_missing',node:name});
 for(const name of c.required_coverage?.http_nodes||[])if(!coveredHttp.has(name))issues.push({severity:'error',code:'required_http_coverage_missing',node:name});
 const passed=cases.every(x=>x.passed)&&!issues.length;
 const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
 const toolBytes=fs.readFileSync(new URL(import.meta.url));
 console.log(JSON.stringify({artifact_role:'graph-contract-report',importable_workflow:false,passed,workflow_sha256:hash(raw),contract_sha256:hash(contractBytes),tool_sha256:hash(toolBytes),toolset_sha256:hash(Buffer.concat([toolBytes,fs.readFileSync(new URL('./contract_checks.mjs',import.meta.url))])),cases,issues,coverage:{nodes:[...coveredNodes],mocked_http_nodes:[...coveredHttp]},network_called:false,platform_executed:false,scope:'Finite single-path model, strict IF atoms, synchronous Code, explicit mocked JSON HTTP; not n8n engine or general expressions. Trusted code only.'},null,2));process.exit(passed?0:1);
}catch{console.log(JSON.stringify({passed:false,tool_error:true,code:'invalid_workflow_or_contract'}));process.exit(2);}
