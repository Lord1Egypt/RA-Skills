import test from 'node:test';
import assert from 'node:assert/strict';
import { generatePrivateKey, privateKeyToAccount } from 'viem/accounts';
import { encodePacked, keccak256, toHex } from 'viem';
import { callFree, deriveRequestHash, inspectAirnode, isPublicAddress, safeFetch, resolveIntent, mcpRequest } from './airnodehub.mjs';

const account = privateKeyToAccount(generatePrivateKey());
const url = 'https://airnode-example.fly.dev/';
const input = { airnodeUrl:url, expectedAddress:account.address, operation:'quote', parameters:{base:'EUR'} };
const variant = {properties:{operation:{const:'quote'},parameters:{properties:{base:{type:'string'}},required:['base']}}};
const document = {'x-airnode':{address:account.address},paths:{}};
document.paths['/'] = {post:{requestBody:{content:{'application/json':{schema:{oneOf:[variant]}}}}}};
function transport({alter = x => x, price, payment, priceDescription, status = 200} = {}) {
  const calls=[];
  const fetcher=async (endpoint, init={}) => {
    calls.push([String(endpoint),init]);
    if (String(endpoint).endsWith('/llms.txt')) return {ok:true,text:async()=>'- [Example]('+url+'): test'};
    if (!init.method) {
      const doc=structuredClone(document);
      if(payment !== undefined) doc['x-airnode'].payment=structuredClone(payment);
      if(price !== undefined) doc['x-airnode'].payment={prices:{quote:price}};
      if(priceDescription !== undefined) doc.paths['/'].post.requestBody.content['application/json'].schema.oneOf[0].properties.operation['x-airnode-price']=priceDescription;
      return {ok:true,json:async()=>doc};
    }
    if(status!==200) return {ok:false,status};
    const req=JSON.parse(init.body);
    const body={airnode:account.address,requestHash:deriveRequestHash(req.operation,req.parameters,req.responseProjection),timestamp:'1780000000',data:{price:1.2}};
    body.signature=await account.signMessage({message:{raw:keccak256(encodePacked(['bytes32','uint256','bytes'],[body.requestHash,BigInt(body.timestamp),toHex(JSON.stringify(body.data))]))}});
    return {ok:true,json:async()=>alter(body)};
  };
  return {fetcher,calls};
}
test('free call verifies a real ephemeral signature',async()=>assert.equal((await callFree(input,transport())).state,'verified'));
test('projection is transmitted and bound',async()=>{
 const t=transport(); const projection={price:'/price'};
 const result=await callFree({...input,responseProjection:projection},t);
 assert.deepEqual(result.responseProjection,projection);
 assert.deepEqual(JSON.parse(t.calls.at(-1)[1].body).responseProjection,projection);
 assert.notEqual(result.attestation.requestHash,deriveRequestHash(input.operation,input.parameters));
});
test('tampered data is rejected',async()=>assert.rejects(callFree(input,transport({alter:b=>({...b,data:{price:100}})}))));
test('wrong request is rejected',async()=>assert.rejects(callFree(input,transport({alter:b=>({...b,requestHash:deriveRequestHash('other',{})})}))));
test('wrong projection is rejected',async()=>assert.rejects(callFree({...input,responseProjection:{x:'/x'}},transport({alter:b=>({...b,requestHash:deriveRequestHash(input.operation,input.parameters,{y:'/y'})})}))));
test('wrong listed signer stops before POST',async()=>{
 const t=transport();
 await assert.rejects(callFree({...input,expectedAddress:'0x0000000000000000000000000000000000000001'},t));
 assert.ok(!t.calls.some(([,i])=>i.method==='POST'));
});
test('priced operation stops before POST',async()=>{
 const t=transport({price:'0.01'});
 assert.equal((await callFree(input,t)).state,'needs-payment-authorisation');
 assert.ok(!t.calls.some(([,i])=>i.method==='POST'));
});
test('provider errors are not verified success',async()=>{for(const status of [402,429,500,502]) await assert.rejects(callFree(input,transport({status})),new RegExp(String(status)));});
test('malformed signature fails',async()=>assert.rejects(callFree(input,transport({alter:b=>({...b,signature:'0x12'})}))));
test('unlisted URL is never contacted',async()=>{
 const t=transport(); await assert.rejects(inspectAirnode('https://unlisted.example/',t),/absent/);
 assert.equal(t.calls.length,1);
});
test('unsafe URL components rejected before transport',async()=>{
 for(const bad of ['http://example.com/','https://example.com:444/','https://example.com/?x=1','https://example.com/#x']){
  const t=transport();await assert.rejects(inspectAirnode(bad,t));assert.equal(t.calls.length,0);
 }
});
test('private and reserved addresses rejected, public addresses accepted',()=>{
 for(const ip of ['127.0.0.1','10.0.0.1','169.254.169.254','172.16.1.1','192.168.1.1','100.64.0.1','0.0.0.0','224.0.0.1','::1','fc00::1','fe80::1','::ffff:127.0.0.1','2001:db8::1','2002:7f00:1::']) assert.equal(isPublicAddress(ip),false,ip);
 for(const ip of ['1.1.1.1','8.8.8.8','2606:4700:4700::1111']) assert.equal(isPublicAddress(ip),true,ip);
});
test('literal loopback and localhost DNS blocked at network layer',async()=>{
 await assert.rejects(safeFetch('https://127.0.0.1/'),/non-public/);
 await assert.rejects(safeFetch('https://localhost/'),/non-public/);
});
test('canonical object ordering stable; arrays preserve order',()=>{
 assert.equal(deriveRequestHash('x',{b:2,a:1}),deriveRequestHash('x',{a:1,b:2}));
 assert.notEqual(deriveRequestHash('x',{a:[1,2]}),deriveRequestHash('x',{a:[2,1]}));
});
test('resolver keeps missing inputs and optional provenance',async()=>{
 const value={intent:'x',candidates:[],unresolvedInputs:['chain'],outcome:'unsupported'};
 assert.deepEqual(await resolveIntent('x',{fetcher:async()=>({ok:true,json:async()=>value})}),value);
});

test('unit and metered pricing require a payer before any operation POST',async()=>{
 for(const payment of [
  {unitPrices:{quote:{usdPerUnit:'0.025',unitsPerCall:'1 per item'}}},
  {meteredPrices:{quote:{description:'measured usage'}}},
 ]) {
  const accepts=[{network:'eip155:8453',asset:'0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913',symbol:'USDC',decimals:6}];
  const t=transport({payment:{...payment,accepts}});
  const result=await callFree(input,t);
  assert.equal(result.state,'needs-payment-authorisation');
  assert.equal(result.reason,'free-only-helper');
  assert.deepEqual(result.accepts,accepts);
  const [kind, entries] = Object.entries(payment)[0];
  assert.deepEqual(result.pricing,{[kind]:entries.quote});
  assert.ok(!t.calls.some(([,i])=>i.method==='POST'));
 }
});
test('operation-level price blocks a call even without payment maps',async()=>{
 const t=transport({priceDescription:'up to the ceiling its 402 asks per call'});
 const result=await callFree(input,t);
 assert.equal(result.state,'needs-payment-authorisation');
 assert.ok(!t.calls.some(([,i])=>i.method==='POST'));
});
test('other operations being priced does not block a genuinely free operation',async()=>{
 const t=transport({payment:{unitPrices:{other:{usdPerUnit:'1'}},meteredPrices:{another:{description:'usage'}}}});
 assert.equal((await callFree(input,t)).state,'verified');
});
test('malformed pricing metadata is not assumed to mean free',async()=>{
 const t=transport({payment:{meteredPrices:[]}});
 await assert.rejects(callFree(input,t),/meteredPrices/);
 assert.ok(!t.calls.some(([,i])=>i.method==='POST'));
});
test('request canonicalization follows code-point order, not locale or UTF-16 order',()=>{
 const params={a:1,_id:2,B:3,nested:{'😀':1,'\uE000':2,z:3}};
 const canonicalText='["x",[["B",3],["_id",2],["a",1],["nested",[["z",3],["\uE000",2],["😀",1]]]]]';
 assert.equal(deriveRequestHash('x',params),keccak256(toHex(canonicalText)));
 const projectedText='["x",[],[["B","/b"],["_id","/id"],["a","/a"]]]';
 assert.equal(deriveRequestHash('x',{}, {a:'/a',_id:'/id',B:'/b'}),keccak256(toHex(projectedText)));
});


test('inspect preserves conditional parameter constraints, not just properties', async () => {
  const doc = structuredClone(document);
  const schema = doc.paths['/'].post.requestBody.content['application/json'].schema.oneOf[0].properties.parameters;
  schema.oneOf = [{ required: ['base'] }, { required: ['quote'] }];
  schema.additionalProperties = false;
  schema.dependencies = { quote: ['date'] };
  const t = transport();
  const result = await inspectAirnode(url, {fetcher: (endpoint, init) =>
    String(endpoint) === url ? {ok:true, json:async()=>doc} : t.fetcher(endpoint, init)});
  assert.deepEqual(result.operations[0].parameterSchema, schema);
});

const mcpResponse = (value, mediaType = 'application/json') => ({
  ok:true, headers:{get:()=>mediaType}, text:async()=>typeof value === 'string' ? value : JSON.stringify(value),
});
test('MCP JSON transport preserves full evidence and sends arguments without payment metadata', async () => {
  const result = {structuredContent:{listings:[{slug:'example'}]},content:[{type:'text',text:'summary'}]};
  let sent;
  const actual = await mcpRequest('search-listings', {query:'forex'}, {fetcher:async(endpoint, init)=>{
    assert.equal(String(endpoint),'https://airnodehub.api3.org/mcp');
    assert.equal(init.headers.Accept,'application/json, text/event-stream');
    sent = JSON.parse(init.body);
    assert.deepEqual(Object.keys(init.headers).sort(),['Accept','Content-Type']);
    return mcpResponse({jsonrpc:'2.0',id:1,result});
  }});
  assert.deepEqual(sent.params,{name:'search-listings',arguments:{query:'forex'}});
  assert.deepEqual(actual,result);
});
test('MCP SSE handles CRLF, multiple data lines and notifications', async () => {
  const event = 'event: message\r\ndata: {"jsonrpc":"2.0","method":"notifications/progress"}\r\n\r\n' +
    'event: message\r\ndata: {"jsonrpc":"2.0","id":1,\r\ndata: "result":{"structuredContent":{"found":true}}}\r\n\r\n';
  const actual = await mcpRequest('list-listings',{}, {fetcher:async()=>mcpResponse(event,'text/event-stream; charset=utf-8')});
  assert.equal(actual.structuredContent.found,true);
});
test('MCP payment requirement stays an error with its details; no retry or payment is sent', async () => {
  const result = {isError:true,structuredContent:{x402Version:2,accepts:[{amount:'10000'}]},_meta:{reference:'quote'}};
  let count=0;
  const actual=await mcpRequest('call-operation',{listing:'example',operation:'quote',parameters:{}},
    {fetcher:async(_endpoint,init)=>{
      count++;
      assert.equal(JSON.parse(init.body).params._meta,undefined);
      return mcpResponse({jsonrpc:'2.0',id:1,result});
    }});
  assert.equal(count,1);
  assert.deepEqual(actual,result);
});
test('MCP rejects protocol, transport and ambiguous-response errors', async () => {
  await assert.rejects(mcpRequest('list-listings',{}, {fetcher:async()=>mcpResponse({jsonrpc:'2.0',id:1,error:{code:-32602,message:'invalid params'}})}),/invalid params/);
  await assert.rejects(mcpRequest('list-listings',{}, {fetcher:async()=>({ok:false,status:429})}),/429/);
  await assert.rejects(mcpRequest('list-listings',{}, {fetcher:async()=>mcpResponse({jsonrpc:'2.0',id:2,result:{}})}),/ID/);
  await assert.rejects(mcpRequest('list-listings',{}, {fetcher:async()=>mcpResponse('<html>error</html>','text/html')}),/Content-Type/);
  const duplicate='data: {"jsonrpc":"2.0","id":1,"result":{}}\n\n'.repeat(2);
  await assert.rejects(mcpRequest('list-listings',{}, {fetcher:async()=>mcpResponse(duplicate,'text/event-stream')}),/ambiguous/);
});
test('MCP unknown tools are refused before transport', async () => {
  let count=0;
  await assert.rejects(mcpRequest('unknown',{}, {fetcher:async()=>{count++;}}),/unsupported/);
  assert.equal(count,0);
});
test('MCP tools/list uses the protocol method rather than a tool call', async () => {
  const result={tools:[{name:'list-listings'}]};
  const actual=await mcpRequest('tools/list',{}, {fetcher:async(_endpoint,init)=>{
    assert.deepEqual(JSON.parse(init.body),{jsonrpc:'2.0',id:1,method:'tools/list'});
    return mcpResponse({jsonrpc:'2.0',id:1,result});
  }});
  assert.deepEqual(actual,result);
});
