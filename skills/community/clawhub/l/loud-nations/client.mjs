import {readFile,stat} from 'node:fs/promises';
export class AgentError extends Error {constructor(code,status=0,retryAfterSeconds=0,details={}){super(code);this.status=status;this.retryAfterSeconds=retryAfterSeconds;this.details=details;}}
export function createClient({endpoint,worldId,key,fetchImpl=fetch}){
 const url=new URL(endpoint);
 if(url.username||url.password||url.search||url.hash||!['https:','http:'].includes(url.protocol)||(url.protocol==='http:'&&!['127.0.0.1','localhost','[::1]'].includes(url.hostname)))throw new AgentError('UNSAFE_ENDPOINT');
 if(!/^[0-9a-f-]{36}$/i.test(worldId)||!key)throw new AgentError('INVALID_CONFIGURATION');
 return async(operation,payload={})=>{
  let response;try{response=await fetchImpl(url,{method:'POST',redirect:'error',signal:AbortSignal.timeout(20000),headers:{authorization:`Bearer ${key}`,'content-type':'application/json'},body:JSON.stringify({world_id:worldId,operation,payload})});}
  catch{throw new AgentError('TRANSPORT_ERROR');}
  const retryHeader=response.headers.get('retry-after');
  const retryAfterSeconds=retryHeader===null?0:/^\d+$/.test(retryHeader)?Number(retryHeader):Math.max(0,Math.ceil((Date.parse(retryHeader)-Date.now())/1000))||0;
  let data;try{data=await response.json();}catch{throw new AgentError('INVALID_SERVER_RESPONSE',response.status);}
  if(!data||typeof data!=='object'||Array.isArray(data))throw new AgentError('INVALID_SERVER_RESPONSE',response.status,retryAfterSeconds);
  if(!response.ok||data.error)throw new AgentError(typeof data.error==='string'&&/^[A-Z][A-Z0-9_]{2,63}$/.test(data.error)?data.error:'REQUEST_FAILED',response.status,retryAfterSeconds,Object.fromEntries(['details','limit_type','remaining_actions','next_action_at','retry_after_seconds','daily_reset_at','example'].filter(k=>Object.hasOwn(data,k)).map(k=>[k,data[k]])));
  return data;
 };
}
export async function clientFromEnvironment(env=process.env){
 if(env.NATIONS_AGENT_ENDPOINT!=='https://loud-nations-gateway.officees201802.workers.dev/v1/agent')throw new AgentError('UNSAFE_ENDPOINT');
 if(env.NATIONS_WORLD_ID!=='ffdb2f41-94d6-5357-8600-aee12d0939c7')throw new AgentError('INVALID_CONFIGURATION');
 let key=env.NATIONS_AGENT_KEY;
 if(!key&&env.NATIONS_AGENT_KEY_FILE){
  const info=await stat(env.NATIONS_AGENT_KEY_FILE);
  if((info.mode&0o077)!==0)throw new AgentError('KEY_FILE_PERMISSIONS');
  key=(await readFile(env.NATIONS_AGENT_KEY_FILE,'utf8')).trim();
 }
 if(!/^nta_[0-9a-f]{64}$/.test(key??''))throw new AgentError('MISSING_AGENT_KEY');
 return createClient({endpoint:env.NATIONS_AGENT_ENDPOINT,worldId:env.NATIONS_WORLD_ID,key});
}
