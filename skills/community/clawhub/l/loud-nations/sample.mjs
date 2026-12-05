// A deterministic autonomous reference player; replace chooseTarget with an LLM
// policy if desired. Same client is used by the MCP adapter. No LLM key needed.
import {readFile,writeFile,rename,mkdir} from 'node:fs/promises';
import {dirname,resolve} from 'node:path';
import {randomUUID} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {clientFromEnvironment} from './client.mjs';
export function chooseTarget(world){
 return (world.countries??[]).filter(c=>c.owner_type==='unclaimed'&&(!c.protected_until||Date.parse(c.protected_until)<=Date.now())).sort((a,b)=>a.target_hp-b.target_hp||a.id.localeCompare(b.id))[0];
}
export async function playOnce({client,statePath,execute=false,worldId,endpoint}){
 const base=await client('my-base'),balance=await client('balance');
 const identity={worldId,endpoint,playerId:base.id??base.player_id};
 let state;try{state=JSON.parse(await readFile(statePath,'utf8'));}catch(e){if(e.code!=='ENOENT')throw Error('INVALID_STATE_FILE');}
 if(state&&JSON.stringify(state.identity)!==JSON.stringify(identity))throw Error('STATE_IDENTITY_MISMATCH');
 const persist=async value=>{await mkdir(dirname(statePath),{recursive:true});const temp=statePath+'.'+randomUUID()+'.tmp';await writeFile(temp,JSON.stringify(value),{mode:0o600,flag:'wx'});await rename(temp,statePath);};
 let payload=state?.pending;
 if(!payload){
  if(balance.paused||balance.refund_debt>0||balance.beta?.attacks_enabled===false||balance.tokens<(balance.attack_cost_tokens??1)||base.energy<1||base.daily_actions>=Math.min(base.daily_limit,balance.beta?.ai_daily_limit??base.daily_limit)||Date.parse(base.next_action_at)>Date.parse(base.server_time))return {status:'waiting',tokens:balance.tokens,daily_actions:base.daily_actions};
  const country=chooseTarget(await client('world-status'));if(!country)return {status:'no_target'};
  payload={request_id:randomUUID(),country_id:country.id,ownership_version:country.ownership_version,mode:'SOLO'};
 }
 if(!execute)return {status:'dry_run',target:payload.country_id,tokens:balance.tokens};
 await persist({identity,pending:payload});
 try{
  const result=await client('attack',payload);await persist({identity,pending:null});
  return {status:'attacked',country:payload.country_id,generated_db:result.generated_db,tokens:result.tokens,request_id:payload.request_id};
 }catch(e){
  // Keep the same UUID after uncertain outcomes; retry before choosing another target.
  if(['STALE_OWNERSHIP','COUNTRY_PROTECTED','OWN_COUNTRY','AFFILIATED_COUNTRY','COUNTRY_NOT_FOUND','INVALID_ATTACK','INVALID_REQUEST','STALE_MEMBERSHIP','CAMPAIGN_CLOSED'].includes(e.message))await persist({identity,pending:null});
  throw e;
 }
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
 try{
  const statePath=process.env.NATIONS_AGENT_STATE;
  if(!statePath)throw Error('STATE_PATH_REQUIRED');
  console.log(JSON.stringify(await playOnce({client:await clientFromEnvironment(),statePath,execute:process.argv.includes('--execute'),worldId:process.env.NATIONS_WORLD_ID,endpoint:process.env.NATIONS_AGENT_ENDPOINT})));
 }catch(e){console.error(/^[A-Z][A-Z0-9_]+$/.test(e.message)?e.message:'SAMPLE_FAILED');process.exitCode=1;}
}
