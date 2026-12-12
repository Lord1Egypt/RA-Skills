const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const helper = path.resolve(__dirname, '../secrets.cjs');
const bridge = path.resolve(__dirname, '../bridge-credential.cjs');
function fixture() { const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'amber-vault-test-')); return { dir, cleanup() { fs.rmSync(dir, { recursive: true, force: true }); } }; }
function run(source, env = {}) { return spawnSync(process.execPath, ['-e', source], { env: { PATH: process.env.PATH, HOME: process.env.HOME, ...env }, encoding: 'utf8' }); }
function refs(dir, items) { fs.writeFileSync(path.join(dir, 'secrets.json'), JSON.stringify({ version: 1, items })); }
const ref = name => ({ provider: '1password', reference: `op://vault/item/${name}` });
test('legacy bridge stable owner-only token', () => {
 const f=fixture(); try { const a=require(bridge).resolveBridgeCredential(f.dir); assert.match(a,/^[a-f0-9]{64}$/); assert.equal(require(bridge).resolveBridgeCredential(f.dir),a); assert.equal(fs.statSync(path.join(f.dir,'data/bridge-api-token')).mode&0o777,0o600); } finally {f.cleanup();}
});
test('vault refuses plaintext overrides, missing explicit file, missing bridge', () => {
 for(const variant of ['override','missing','bridge']) { const f=fixture(); try {
 if(variant==='missing') fs.writeFileSync(path.join(f.dir,'.env'),'AMBER_SECRETS_FILE=absent.json');
 else {refs(f.dir,variant==='bridge'?{}:{BRIDGE_API_TOKEN:ref('BRIDGE_API_TOKEN')}); if(variant==='override') fs.writeFileSync(path.join(f.dir,'.env'),'OPENAI_API_KEY=do-not-print');}
 const r=run(`require(${JSON.stringify(helper)}).loadConfig(${JSON.stringify(f.dir)})`); assert.notEqual(r.status,0);assert.ok(!r.stderr.includes('do-not-print'));assert.ok(!fs.existsSync(path.join(f.dir,'data/bridge-api-token')));
 } finally {f.cleanup();}}
});
test('vault lazy resolution, bridge-only reads, no provider secret environment export', () => {
 const f=fixture();try {
 const bin=path.join(f.dir,'op');fs.writeFileSync(bin,'#!/bin/sh\ncase "$3" in *OPENAI_API_KEY) printf api-secret;; *BRIDGE_API_TOKEN) printf bridge-secret;; *) exit 1;; esac\n',{mode:0o700});
 refs(f.dir,{BRIDGE_API_TOKEN:ref('BRIDGE_API_TOKEN'),OPENAI_API_KEY:ref('OPENAI_API_KEY')});
 const src=`const cfg=require(${JSON.stringify(helper)}).loadConfig(${JSON.stringify(f.dir)}); if(cfg.OPENAI_API_KEY!=='api-secret'||process.env.OPENAI_API_KEY) process.exit(1); if(require(${JSON.stringify(bridge)}).resolveBridgeCredential(${JSON.stringify(f.dir)})!=='bridge-secret') process.exit(2);`;
 const r=run(src,{PATH:`${f.dir}:${process.env.PATH}`});assert.equal(r.status,0,r.stderr);
 fs.writeFileSync(bin,'#!/bin/sh\ncase "$3" in *BRIDGE_API_TOKEN) printf bridge-secret;; *) exit 1;; esac\n',{mode:0o700});
 assert.equal(run(`require(${JSON.stringify(bridge)}).resolveBridgeCredential(${JSON.stringify(f.dir)})`,{PATH:`${f.dir}:${process.env.PATH}`}).status,0);
 }finally{f.cleanup();}
});
test('vault failure redacts output, empty value rejected, no plaintext fallback',()=>{
 const f=fixture();try{
 refs(f.dir,{BRIDGE_API_TOKEN:ref('BRIDGE_API_TOKEN')}); const bin=path.join(f.dir,'op');
 fs.writeFileSync(bin,'#!/bin/sh\nprintf leaked-secret\nprintf leaked-secret >&2\nexit 1\n',{mode:0o700});
 const r=run(`require(${JSON.stringify(bridge)}).resolveBridgeCredential(${JSON.stringify(f.dir)})`,{PATH:`${f.dir}:${process.env.PATH}`});assert.notEqual(r.status,0);assert.ok(!r.stderr.includes('leaked-secret'));assert.ok(!fs.existsSync(path.join(f.dir,'data')));
 fs.writeFileSync(bin,'#!/bin/sh\nexit 0\n',{mode:0o700});assert.notEqual(run(`require(${JSON.stringify(bridge)}).resolveBridgeCredential(${JSON.stringify(f.dir)})`,{PATH:`${f.dir}:${process.env.PATH}`}).status,0);
 }finally{f.cleanup();}
});
function fakeVault(dir) {
 const executable=path.join(dir,'op.cjs');
 fs.writeFileSync(path.join(dir,'op'), '#!/bin/sh\nexec node "$(dirname "$0")/op.cjs" "$@"\n', {mode:0o700});
 fs.writeFileSync(executable, `#!/usr/bin/env node
const fs=require('fs'),path=require('path');
const data=path.join(__dirname,'vault-data.json');
fs.appendFileSync(path.join(__dirname,'argv.jsonl'),JSON.stringify(process.argv.slice(2))+'\\n');
if(process.env.OPENAI_API_KEY) process.exit(88);
if(process.argv[2]==='item') {
 const input=JSON.parse(fs.readFileSync(0,'utf8'));
 fs.writeFileSync(data,JSON.stringify(input));
 console.log(JSON.stringify({id:'itemid',vault:{id:'vaultid'}}));
} else {
 const key=process.argv[4].split('/').pop();
 const value=JSON.parse(fs.readFileSync(data)).fields.find(f=>f.id===key)?.value;
 if(!value)process.exit(1);process.stdout.write(value);
}
`, {mode:0o700});
}
test('1Password writes secrets via stdin, verifies readback, sanitizes child environment',()=>{
 const f=fixture();try{
 fakeVault(f.dir);
 const modulePath=path.resolve(__dirname,'../vault-config.cjs');
 const source=`const refs=require(${JSON.stringify(modulePath)}).createReferences({BRIDGE_API_TOKEN:'bridge-fixture',OPENAI_API_KEY:'api-fixture'},'1password','testvault'); if(refs.items.OPENAI_API_KEY.reference!=='op://vaultid/itemid/OPENAI_API_KEY')process.exit(1);`;
 const r=run(source,{PATH:`${f.dir}:${process.env.PATH}`,OPENAI_API_KEY:'inherited-do-not-forward'});assert.equal(r.status,0,r.stderr);
 const args=fs.readFileSync(path.join(f.dir,'argv.jsonl'),'utf8');assert.ok(!args.includes('api-fixture'));assert.ok(!args.includes('bridge-fixture'));assert.ok(!r.stdout.includes('api-fixture'));
 }finally{f.cleanup();}
});
test('migration preserves bridge credential, strips secret assignments, rewrites references only',()=>{
 const f=fixture();try{
 fakeVault(f.dir);
 for(const file of ['migrate-secrets.js','secrets.cjs','bridge-credential.cjs','vault-config.cjs'])fs.copyFileSync(path.resolve(__dirname,'..',file),path.join(f.dir,file));
 fs.writeFileSync(path.join(f.dir,'package.json'),' {"type":"module"}');
 fs.symlinkSync(path.resolve(__dirname,'../node_modules'),path.join(f.dir,'node_modules'));
 fs.writeFileSync(path.join(f.dir,'.env'),'OPENAI_API_KEY="api-fixture"\nBRIDGE_API_TOKEN=bridge-fixture\nPORT=8123\nOPERATOR_NAME="Abe Test"\n');
 const r=spawnSync(process.execPath,[path.join(f.dir,'migrate-secrets.js'),'1password','testvault'],{env:{PATH:`${f.dir}:${process.env.PATH}`,HOME:process.env.HOME},encoding:'utf8'});
 assert.equal(r.status,0,r.stderr);
 const text=fs.readFileSync(path.join(f.dir,'.env'),'utf8');assert.ok(!text.includes('api-fixture'));assert.ok(!text.includes('bridge-fixture'));assert.ok(text.includes('PORT=8123'));
 const post=run(`const s=require(${JSON.stringify(helper)}).loadConfig(${JSON.stringify(f.dir)});if(s.OPENAI_API_KEY!=='api-fixture')process.exit(1); if(require(${JSON.stringify(bridge)}).resolveBridgeCredential(${JSON.stringify(f.dir)})!=='bridge-fixture')process.exit(2);`,{PATH:`${f.dir}:${process.env.PATH}`});assert.equal(post.status,0,post.stderr);
 }finally{f.cleanup();}
});
test('failed vault migration leaves original plaintext config intact',()=>{
 const f=fixture();try{
 for(const file of ['migrate-secrets.js','secrets.cjs','bridge-credential.cjs','vault-config.cjs'])fs.copyFileSync(path.resolve(__dirname,'..',file),path.join(f.dir,file));
 fs.writeFileSync(path.join(f.dir,'package.json'),'{"type":"module"}');fs.symlinkSync(path.resolve(__dirname,'../node_modules'),path.join(f.dir,'node_modules'));
 const text='OPENAI_API_KEY=original-fixture\nBRIDGE_API_TOKEN=bridge-fixture\n';fs.writeFileSync(path.join(f.dir,'.env'),text);
 fs.writeFileSync(path.join(f.dir,'op'),'#!/bin/sh\nprintf private-error >&2\nexit 1\n',{mode:0o700});
 const r=spawnSync(process.execPath,[path.join(f.dir,'migrate-secrets.js'),'1password','testvault'],{env:{PATH:`${f.dir}:${process.env.PATH}`,HOME:process.env.HOME},encoding:'utf8'});
 assert.notEqual(r.status,0);assert.equal(fs.readFileSync(path.join(f.dir,'.env'),'utf8'),text);assert.ok(!r.stderr.includes('private-error'));
 }finally{f.cleanup();}
});
test('local helpers do not inherit vault authentication or legacy provider keys',()=>{
 const moduleUrl=require('node:url').pathToFileURL(path.resolve(__dirname,'../dist/local-helper-runner.js')).href;
 const source=`import(${JSON.stringify(moduleUrl)}).then(async ({runLocalHelper})=>{ const output=await runLocalHelper(process.execPath,['-e', 'process.stdout.write(JSON.stringify(process.env))'],{allowedBinaries:[process.execPath]}); const env=JSON.parse(output); if(env.OPENAI_API_KEY||env.OP_SERVICE_ACCOUNT_TOKEN||!env.PATH) process.exit(1); });`;
 const r=run(source,{OPENAI_API_KEY:'legacy-fixture',OP_SERVICE_ACCOUNT_TOKEN:'vault-bootstrap-fixture'});assert.equal(r.status,0,r.stderr);
});
function migrationFixture() {
 const f=fixture();fakeVault(f.dir);
 for(const file of ['migrate-secrets.js','secrets.cjs','bridge-credential.cjs','vault-config.cjs'])fs.copyFileSync(path.resolve(__dirname,'..',file),path.join(f.dir,file));
 fs.writeFileSync(path.join(f.dir,'package.json'),'{"type":"module"}');fs.symlinkSync(path.resolve(__dirname,'../node_modules'),path.join(f.dir,'node_modules'));
 f.migrate=()=>spawnSync(process.execPath,[path.join(f.dir,'migrate-secrets.js'),'1password','testvault'],{env:{PATH:`${f.dir}:${process.env.PATH}`,HOME:process.env.HOME},encoding:'utf8'});return f;
}
test('migration never removes unused token path and removes only consumed generated credential',()=>{
 for(const explicit of [true,false]) {const f=migrationFixture();try{
 const token=explicit?'private unrelated note':'a'.repeat(64)+'\n';fs.writeFileSync(path.join(f.dir,'private-note'),token,{mode:0o600});
 fs.writeFileSync(path.join(f.dir,'.env'),`AMBER_BRIDGE_TOKEN_FILE=private-note\n${explicit?'BRIDGE_API_TOKEN=explicit-bridge\n':''}`);
 const r=f.migrate();assert.equal(r.status,0,r.stderr);
 assert.equal(fs.existsSync(path.join(f.dir,'private-note')),explicit);
 if(explicit)assert.equal(fs.readFileSync(path.join(f.dir,'private-note'),'utf8'),token);
 }finally{f.cleanup();}}
});
test('migration roundtrips dotenv quotes, hashes, Windows paths, multiline and literal escapes exactly',()=>{
 const f=migrationFixture();try{
 const input=`BRIDGE_API_TOKEN=bridge-fixture
OPERATOR_NAME='Abe "Quoted" Test'
WINDOWS_PATH='C:\\new\\runtime\\file'
LITERAL='literal\\n and \\r'
NEWLINES="line1\\nline2\\rcarriage"
HASH='a # b'
MIXED=\`single' double" slash\\back\`
MULTILINE='first
second'
`;
 const original=require('dotenv').parse(input);delete original.BRIDGE_API_TOKEN;
 fs.writeFileSync(path.join(f.dir,'.env'),input);
 const r=f.migrate();assert.equal(r.status,0,r.stderr);
 const after=require('dotenv').parse(fs.readFileSync(path.join(f.dir,'.env')));delete after.AMBER_SECRETS_FILE;
 assert.deepEqual(after,original);
 }finally{f.cleanup();}
});
test('OpenClaw version probe does not receive provider credentials or vault bootstrap',()=>{
 const f=fixture();try{
 fs.writeFileSync(path.join(f.dir,'openclaw'),'#!/bin/sh\nexec node "$(dirname "$0")/probe.cjs"\n',{mode:0o700});
 fs.writeFileSync(path.join(f.dir,'probe.cjs'),`if(process.env.OPENAI_API_KEY||process.env.OP_SERVICE_ACCOUNT_TOKEN||process.env.TWILIO_AUTH_TOKEN||!process.env.PATH)process.exit(55);console.log(JSON.stringify({eligible:true,clawhub:{installedVersion:'fixture'}}));`);
 const moduleUrl=require('node:url').pathToFileURL(path.resolve(__dirname,'../first-call-check.js')).href;
 const r=run(`import(${JSON.stringify(moduleUrl)}).then(async m=>{if(await m.loadedSkillVersion()!=='fixture')process.exit(1)})`,{PATH:`${f.dir}:${process.env.PATH}`,OPENAI_API_KEY:'sentinel',TWILIO_AUTH_TOKEN:'sentinel',OP_SERVICE_ACCOUNT_TOKEN:'sentinel'});
 assert.equal(r.status,0,r.stderr);
 }finally{f.cleanup();}
});
test('CRM uses configured dotenv database across fresh processes without exporting secrets',()=>{
 const f=fixture();try{
 const runtime=path.join(f.dir,'runtime'),crmDir=path.join(f.dir,'amber-skills/crm');fs.mkdirSync(runtime,{recursive:true});fs.mkdirSync(crmDir,{recursive:true});
 fs.copyFileSync(path.resolve(__dirname,'../../amber-skills/crm/handler.js'),path.join(crmDir,'handler.cjs'));
 fs.copyFileSync(helper,path.join(runtime,'secrets.cjs'));
 fs.symlinkSync(path.resolve(__dirname,'../node_modules'),path.join(runtime,'node_modules'));
 const db=path.join(f.dir,'existing-crm.sqlite');
 fs.writeFileSync(path.join(runtime,'.env'),`AMBER_CRM_ENABLED=true\nAMBER_CRM_DB_PATH=${db}\nOPENAI_API_KEY=private-fixture\n`);
 const source=`const assert=require('assert/strict'),fs=require('fs');const crm=require(${JSON.stringify(path.join(crmDir,'handler.cjs'))});
 (async()=>{const action=process.argv[1];const r=await crm({action:action==='seed'?'upsert_contact':'lookup_contact',phone:'+12025550142',...(action==='seed'?{name:'Existing Contact'}:{})},{});assert.equal(r.success,true,JSON.stringify(r));assert.equal((action==='seed'?r.result:r.result.contact).name,'Existing Contact');assert.ok(fs.existsSync(${JSON.stringify(db)}));assert.equal(process.env.OPENAI_API_KEY,undefined)})().catch(e=>{console.error(e);process.exitCode=1})`;
 for(const action of ['seed','read']) {const r=spawnSync(process.execPath,['-e',source,action],{env:{PATH:process.env.PATH,HOME:f.dir},encoding:'utf8'});assert.equal(r.status,0,r.stderr);}
 }finally{f.cleanup();}
});
test('MCP extended contact setting honors dotenv without resolving provider credentials',()=>{
 const f=fixture();try{
 fs.mkdirSync(path.join(f.dir,'dist'));
 fs.copyFileSync(path.resolve(__dirname,'../dist/config.js'),path.join(f.dir,'dist/config.js'));
 for(const file of ['secrets.cjs','bridge-credential.cjs','realtime-models.cjs'])fs.copyFileSync(path.resolve(__dirname,'..',file),path.join(f.dir,file));
 fs.symlinkSync(path.resolve(__dirname,'../node_modules'),path.join(f.dir,'node_modules'));
 fs.writeFileSync(path.join(f.dir,'package.json'),'{"type":"module"}');
 fs.writeFileSync(path.join(f.dir,'.env'),'AMBER_CONTACTS_EXTENDED=yes\nBRIDGE_API_TOKEN=test-bridge\nOPENAI_API_KEY=private-fixture\n');
 const url=require('node:url').pathToFileURL(path.join(f.dir,'dist/config.js')).href;
 const r=run(`import(${JSON.stringify(url)}).then(m=>{if(!m.CONTACTS_EXTENDED||process.env.OPENAI_API_KEY)process.exit(1)})`);assert.equal(r.status,0,r.stderr);
 }finally{f.cleanup();}
});
test('failed configuration activation retains durable vault references and original configuration',()=>{
 const f=fixture();try{
 const modulePath=path.resolve(__dirname,'../vault-config.cjs');
 fs.writeFileSync(path.join(f.dir,'.env'),'BRIDGE_API_TOKEN=old-fixture\n');
 const source=`const fs=require('fs');const config=require(${JSON.stringify(modulePath)});const original=fs.renameSync;fs.renameSync=()=>{throw new Error('simulated interruption')};try{config.persist(${JSON.stringify(f.dir)},'PORT=8123',{version:1,items:{BRIDGE_API_TOKEN:${JSON.stringify(ref('BRIDGE_API_TOKEN'))}}})}catch{}finally{fs.renameSync=original}`;
 const r=run(source);assert.equal(r.status,0,r.stderr);assert.equal(fs.readFileSync(path.join(f.dir,'.env'),'utf8'),'BRIDGE_API_TOKEN=old-fixture\n');
 const files=fs.readdirSync(f.dir);const recovery=files.find(name=>name.startsWith('secrets-'));assert.ok(recovery);assert.equal(fs.statSync(path.join(f.dir,recovery)).mode&0o777,0o600);assert.deepEqual(JSON.parse(fs.readFileSync(path.join(f.dir,recovery))).items.BRIDGE_API_TOKEN,ref('BRIDGE_API_TOKEN'));
 }finally{f.cleanup();}
});

test('shell preflight OpenClaw probe excludes provider and vault credentials',()=>{
 const f=fixture();try{
 const marker=path.join(f.dir,'probe-result');
 fs.writeFileSync(path.join(f.dir,'openclaw'),['#!/bin/sh', 'if [ -n "${OPENAI_API_KEY:-}${TWILIO_AUTH_TOKEN:-}${OP_SERVICE_ACCOUNT_TOKEN:-}" ]; then exit 55; fi', `printf checked > '${marker}'`, 'printf fixture-version'].join('\n'),{mode:0o700});
 spawnSync('/bin/bash',[path.resolve(__dirname,'../../scripts/validate_voice_env.sh')],{env:{PATH:`${f.dir}:${process.env.PATH}`,HOME:f.dir,OPENAI_API_KEY:'sentinel',TWILIO_AUTH_TOKEN:'sentinel',OP_SERVICE_ACCOUNT_TOKEN:'sentinel'},encoding:'utf8'});
 assert.equal(fs.readFileSync(marker,'utf8'),'checked');
 }finally{f.cleanup();}
});
