// Optional success-normalizer example. Align Config.responseMode with actual HTTP options.
// full: each input JSON is {body,headers,statusCode}; body: each input JSON is a business record.
// Never infer a wrapper merely because a business object has a field named "body".
const cfg=$('Config').first().json;
const mode=(cfg.config??cfg).responseMode;
if(!['full','body'].includes(mode))throw new Error('Response mode contract missing');
const records=[];
for(const item of $input.all()){
 if(mode==='full'&&!Object.hasOwn(item.json,'body'))throw new Error('Full response body missing');
 const body=mode==='full'?item.json.body:item.json;
 const values=Array.isArray(body)?body:[body];
 if(values.some(v=>v===null||typeof v!=='object'||Array.isArray(v)))throw new Error('Unexpected response record shape');
 records.push(...values);
}
return [{json:{status:records.length?'ok':'empty',httpStatus:200,recordCount:records.length,records}}];
