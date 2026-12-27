import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';

function evidenceProject(t) {
  const cwd = fs.mkdtempSync(join(tmpdir(), 'target evidence '));
  t.after(() => fs.rmSync(cwd, {force:true, recursive:true}));
  const write = (file, value) => fs.writeFileSync(join(cwd,file), typeof value === 'string' ? value : JSON.stringify(value));
  const run = (data, status, ...args) => {
    write('results.json',data);
    const result = spawnSync(process.execPath,[join(import.meta.dirname,'../scripts/check-evidence.mjs'),'results.json',...args],{cwd,encoding:'utf8'});
    assert.equal(result.status,status,result.stderr);
    return result.stderr;
  };
  return {cwd,write,run};
}

function busyRows(sample) {
  const [major,minor] = sample.before.version.split('.');
  const target = major+'.'+(Number(minor)+1)+'.0';
  const upgrade = {...sample,action:'upgrade',target,running:target,expectedPayload:'c'.repeat(64),
    final:{...sample.before,version:target,payload:'c'.repeat(64)}};
  return [sample,upgrade].flatMap(row=>['locked','running'].map(condition=>({
    ...row,id:condition+'-'+row.action,condition,stillRunning:condition==='running'
  })));
}

test('busy matrix requires four distinct combinations without changing single-case checks', t => {
  const {run} = evidenceProject(t);
  const sample = JSON.parse(fs.readFileSync(join(import.meta.dirname,'../templates/evidence.example.json'),'utf8'))
    .find(r=>r.kind==='busy' && r.action==='uninstall' && r.blocked);
  const rows = busyRows(sample);
  const strict = '--busy-matrix';
  run([sample],0,'--require','busy');
  assert.match(run([sample],1,strict),/running\/upgrade/);
  run(rows,0,strict);
  const before = {...sample.before,version:'1.0.0'};
  const newer = busyRows({...sample,before,first:{...before}});
  run(newer,0,strict);
  const downgrade = newer.map(r=>r.action==='upgrade' ? {...r,target:'0.4.0',running:'0.4.0',
    final:{...r.final,version:'0.4.0'}} : r);
  assert.match(run(downgrade,1,strict),/incomplete upgrade/);
  run([...rows,{...sample,id:'repeat'}],0,'--require','busy',strict);
  assert.match(run([...rows.slice(1),{...rows[1],id:'repeat'}],1,strict),/locked\/uninstall/);
  assert.match(run([...rows.slice(1),{...rows[0],id:rows[1].id}],1,strict),/duplicate/i);
  assert.match(run(rows.map((r,i)=>({...r,framework:i?'electron':'tauri'})),1,strict),/incomplete/i);
  assert.match(run(rows,1,strict,'--require','ipc'),/Missing required evidence: ipc/);
  const identity = {installerSid:'S-1-5-21-1-2-3-500',userSid:'S-1-5-21-1-2-3-1002',
    holderSid:'S-1-5-21-1-2-3-1002',pid:510,aliveAfterAttempt:true,sharingViolation:32};
  const other = snapshot=>({...snapshot,otherData:'d'.repeat(64)});
  const cross = rows.map(r=>({...r,crossAccount:identity,before:other(r.before),first:other(r.first),final:other(r.final)}));
  run(cross,0,strict);
  assert.match(run([cross[0],...rows.slice(1)],1,strict),/incomplete/i);
  assert.match(run([{...rows[0],released:false},...rows.slice(1)],1,strict),/missing retry/);
});

test('target observations check every documented scenario and reject drift', t => {
  const {cwd,write,run} = evidenceProject(t);
  const rows = JSON.parse(fs.readFileSync(join(import.meta.dirname,'../templates/evidence.example.json'),'utf8'));
  const config = {version:'../package.json', identifier:'app', app:{security:{csp:"default-src 'self'"}},
    plugins:{updater:{pubkey:'key',endpoints:['https://example.org/feed']}},
    bundle:{createUpdaterArtifacts:true, windows:{webviewInstallMode:{type:'offlineInstaller'}}}};
  write('tauri.conf.json',config);
  const reader = {windows:['main'],permissions:[{identifier:'fs:allow-read-file',allow:[{path:'$APPDATA/data/*'}]}]};
  write('reader.json',reader);
  write('previous.json',config);
  write('app-update.yml','provider: github');
  write('app.bin','abc');
  write('copy.bin','abc');
  fs.mkdirSync(join(cwd,'.github/scripts'),{recursive:true});
  for (const script of ['release-version','release-state','release-assets']) write('.github/scripts/'+script+'.mjs','throw Error("must not execute")');
  fs.copyFileSync(join(import.meta.dirname,'../references/version-targets.json'),join(cwd,'.github/desktop-version-targets.json'));
  for (const dir of ['profile','test/data','test/backup']) fs.mkdirSync(join(cwd,dir),{recursive:true});
  run(rows,0);
  run(rows,0,'--require','electron,package');
  assert.match(run([rows[0]],1,'--require','electron,package'), /Missing required evidence: package/);
  run(rows,2,'--require','unknown');
  for (const invalid of [[],[null],[{kind:'unknown',id:'s'}],{},'bad']) run(invalid,2);
  const sample = kind => rows.find(r => r.kind === kind);
  const ipc = sample('ipc');
  for (const patch of [{invalidAttempts:undefined},{invalidAttempts:0},{rejected:0},{invalidEffects:1},
    {validated:false},{origin:'app://other'},{command:'unknown'}])
    assert.match(run([{...ipc,...patch}],1,'--require','ipc'), /ipc/);
  const legacy = {kind:'ipc',id:ipc.id,origin:ipc.origin,command:ipc.command,
    allowedOrigins:[ipc.origin,'app://other'],allowedCommands:['read','save']};
  for (const row of [legacy,{...ipc,binding:undefined}]) {
    assert.match(run([row],0),/LEGACY.*binding/);
    assert.match(run([ipc,row],1,'--require','ipc'),/binding/);
  }
  run([{...legacy,command:'bad'}],1);
  run([{...legacy,invalidAttempts:1}],1);
  for (const patch of [{origin:'app://other'},{command:'save'},{id:'other'}])
    assert.match(run([{...ipc,...legacy,...patch}],1),/binding/);
  const delivery = sample('delivery');
  fs.linkSync(join(cwd,delivery.local),join(cwd,'alias.bin'));
  for (const download of [delivery.local, 'alias.bin'])
    assert.match(run([{...delivery,download}],1), /independent/);
  write('blank.bin','');
  write('empty.bin','');
  assert.match(run([{...delivery,local:'blank.bin',download:'empty.bin'}],1), /empty/);
  const changes = {
    lockInstalled:{installed:'44.0.0'}, artifact:{sha256:'0'.repeat(64)},
    storage:{plaintextWrites:1}, capability:{window:'settings'}, noUpdate:{feedback:'error'},
    handoff:{pendingEdits:1}, lock:{write:3},
    template:{stack:'electron'},version:{target:'46.0.0'},plugin:{rust:'2.11.0'},telemetry:{firstSend:1},
    testRun:{queued:5},channel:{opened:'other'},winget:{submitters:['central','app']},delivery:{feed:'2'},
    electron:{preferences:{...rows[0].preferences,sandbox:false}}, permission:{check:'media'},
    external:{opened:'https://example.org.evil/'}, ipc:{command:'exec'}, tauri:{mode:'manual'}, appUpdate:{channel:'beta'},
    rust:{toolchain:'1.90.0'}, native:{loadedArch:'x64'}, login:{tray:false}, identity:{after:'other'},
    isolated:{data:'test/../profile'}, invalidProfile:{writes:1}, parallel:{installedPort:3001},
    window:{restored:[0,0,100,100]}, titlebar:{dragClicks:1}, lifecycle:{callbacksAfterClose:1},
    protected:{snapshots:['b'.repeat(64)]}, settings:{reopened:{a:'',b:'k',c:3}}, migration:{retried:27},
    cleanup:{remaining:16}, busy:{released:false}, package:{sha256:'f'.repeat(64)}, upgrade:{running:'1'},
    updateFailure:{feedback:'current'}, webdav:{headers:{}}, sync:{events:['unknownWrite','write']},
    performance:{after:{...sample('performance').after,power:'battery'}}
  };
  const broken = rows.map(r => ({...r,...changes[r.kind]}));
  const errors = run(broken,1);
  for (const row of rows) assert.ok(errors.includes(JSON.stringify(row.id) + ':'),row.kind);
  const bad = (kind, extra) => run([{...sample(kind),...extra}],1);
  bad('performance',{after:{...sample('performance').after,count:3}});
  bad('sync',{events:['decryptFailed','304-fast']});
  bad('sync',{retries:4});
  bad('plugin',{name:'updater',js:'2.12.1',rust:'2.12.0'});
  const older = {...sample('rust'),toolchain:'1.91.0',msrv:['1.90.0'],tauri:'2.12.0'};
  run([older],0);
  assert.match(bad('rust',{...older,tauri:'2.13.0'}),/1\.92/);
  bad('version',{installed:'44.0.0'});
  bad('upgrade',{retained:{},reopened:{}});
  const before = {version:'0.3.0',payload:'a'.repeat(64),shortcut:true,uninstaller:true,userData:'b'.repeat(64)};
  const final = {...before,version:null,payload:null,shortcut:false,uninstaller:false,remainingManaged:0};
  const busy = {kind:'busy',id:'locked-uninstall',action:'uninstall',condition:'locked',blocked:true,
    firstExit:0,released:true,retryExit:0,before,first:before,final};
  run([busy],0,'--require','busy');
  const identity = {installerSid:'S-1-5-21-1-2-3-500',userSid:'S-1-5-21-1-2-3-1002',
    holderSid:'S-1-5-21-1-2-3-1002',pid:510,aliveAfterAttempt:true,sharingViolation:32};
  const state = {...before,otherData:'d'.repeat(64)};
  const cross = {...busy,crossAccount:identity,before:state,first:state,final:{...final,otherData:state.otherData}};
  run([cross],0);
  run([{...cross,condition:'running',stillRunning:true}],0);
  for (const patch of [{installerSid:identity.userSid},{holderSid:identity.installerSid},{pid:0},
    {aliveAfterAttempt:false},{sharingViolation:5}])
    run([{...cross,crossAccount:{...identity,...patch}}],1);
  run([{...cross,final}],1);
  for (const patch of [{first:{...before,uninstaller:false}},{released:false},{retryExit:1},
    {final:{...final,remainingManaged:1}},{final:{...final,userData:'c'.repeat(64)}},{condition:'running'}])
    run([{...busy,...patch}],1);
  const next = {...before,version:'0.4.0',payload:'c'.repeat(64)};
  const live = {kind:'busy',id:'live-upgrade',action:'upgrade',condition:'running',blocked:false,
    firstExit:0,closedNormally:true,before,first:next,final:next,target:next.version,running:next.version,expectedPayload:next.payload};
  run([live],0,'--require','busy');
  for (const patch of [{closedNormally:false},{expectedPayload:before.payload},{running:before.version}])
    run([{...live,...patch}],1);
  bad('storage',{syncCalls:1});
  bad('lock',{competingWritesAccepted:1});
  bad('handoff',{installed:'portable',asset:'portable'});
  bad('handoff',{installAt:1});
  bad('handoff',{platform:'linux'});
  for (const override of [{webviews:{}},{remote:{}},{local:false}]) {
    write('reader.json',{...reader,...override});
    bad('capability',{});
  }
  write('reader.json',{...reader,windows:['main','*']});
  bad('capability',{});
  write('reader.json',{...reader,permissions:[{identifier:'fs:allow-read-file',allow:[{path:'*'}]}]});
  bad('capability',{});
  write('copy.bin','abc1');
  bad('delivery',{});
  bad('webdav',{mode:'update',etag:'W/"abc"',headers:{'if-match':'W/"abc"'}});
  bad('webdav',{mode:'update',etag:'"abc"',headers:{'If-Match':'"abc"','if-match':'"abc"'}});
  bad('cleanup',{entries:[{state:'paste',bytes:7,exists:false}]});
  write('app-update.yml','provider: github\ntoken: private-test');
  assert.doesNotMatch(bad('appUpdate',{}),/private-test/);
  for (const [field, value, reason] of [
    ['identifier','different',/identifier/], ['app',{},/CSP/], ['version','1.0.0',/version/],
    ['bundle',{...config.bundle,createUpdaterArtifacts:false},/createUpdater/],
    ['plugins',{updater:{...config.plugins.updater,pubkey:'new'}},/trust/],
    ['plugins',{updater:{...config.plugins.updater,endpoints:['http://example.org']}},/endpoints/],
  ]) {
    write('tauri.conf.json',{...config,[field]:value});
    assert.match(bad('tauri',{}),reason);
  }
  write('tauri.conf.json',{...config,bundle:{...config.bundle,createUpdaterArtifacts:'v1Compatible'}});
  run([{...sample('tauri'),mode:'v1Compatible'}],0);
});
