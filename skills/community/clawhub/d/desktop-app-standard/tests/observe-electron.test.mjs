import {test} from 'node:test';
import {EventEmitter} from 'node:events';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {mkdtempSync,writeFileSync,rmSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {observeWindow,observeExternal,observeIpc,observeNoUpdate} from '../scripts/observe-electron.mjs';

function workspace(t) {
  const dir=mkdtempSync(join(tmpdir(),'release app '));
  // Electron subprocesses can briefly retain handles to the isolated profile on Windows.
  t.after(()=>rmSync(dir,{recursive:true,force:true,maxRetries:8,retryDelay:100}));
  return dir;
}
function check(dir,rows,expected=0,...args) {
  writeFileSync(join(dir,'report.json'),JSON.stringify(rows));
  const result=spawnSync(process.execPath,[fileURLToPath(new URL('../scripts/check-evidence.mjs',import.meta.url)),'report.json',...args],{cwd:dir,encoding:'utf8'});
  assert.equal(result.status,expected,result.stderr);
  return result.stderr;
}
test('observe release bytes and current renderer without exporting CSP or URL secrets',async t=>{
  const dir=workspace(t), file=join(dir,'bundle.asar');
  writeFileSync(file,'code');
  const win={webContents:{id:5,isLoadingMainFrame:()=>false,isDestroyed:()=>false,getURL:()=>'https://app.test/',
    getLastWebPreferences:()=>({sandbox:true,contextIsolation:true,webSecurity:true,nodeIntegration:false}),
    isDevToolsOpened:()=>false,executeJavaScriptInIsolatedWorld:async()=>null}};
  const response={resourceType:'mainFrame',url:'https://app.test/',webContentsId:5,responseHeaders:{'Content-Security-Policy':["script-src 'nonce-private'"]}};
  const policy=['https://app.test'];
  const ipc=observeIpc({senderFrame:{origin:policy[0]},sender:{id:5}},'read',policy,['read'],
    {id:'ipc-5',origin:policy[0],command:'read',validated:true,invalidAttempts:2,rejected:2,invalidEffects:0,args:'private'});
  const rows=[await observeWindow(win,[file],response),observeExternal('https://app.test/?token=private',policy),ipc];
  assert.ok(!JSON.stringify(rows).includes('private'));
  check(dir,rows);
  check(dir,[await observeWindow(win,[file])],1);
  await assert.rejects(observeWindow(win,[file],{...response,webContentsId:7}),/belong/);
  writeFileSync(file,' '.repeat(65534)+'ghp_'+'a'.repeat(36));
  const row=await observeWindow(win,[file],response);
  assert.equal(row.ciTokens,1);
  check(dir,[row],1);
});
test('window observation waits for load completion and releases listeners on interruption', async t => {
  const file=join(workspace(t),'app.js');
  writeFileSync(file,'fixture');
  for (const event of ['did-stop-loading','destroyed','did-start-navigation']) {
    let loading=true;
    const webContents=Object.assign(new EventEmitter(),{
      id:1, isDestroyed:()=>false, isLoadingMainFrame:()=>loading, getURL:()=>'file:///index.html',
      getLastWebPreferences:()=>({}), isDevToolsOpened:()=>false,
      executeJavaScriptInIsolatedWorld:async()=>"default-src 'self'"
    });
    const pending=observeWindow({webContents},[file]);
    webContents.emit('did-start-navigation',{isMainFrame:false});
    loading=false;
    webContents.emit(event);
    if (event==='did-stop-loading') assert.equal((await pending).kind,'electron');
    else await assert.rejects(pending,/Navigation or destruction/);
    assert.deepEqual(webContents.eventNames(),[]);
  }
});

test('IPC rejection counts belong to one handler, origin and scenario', t => {
  const dir=workspace(t), origin='app://main';
  const args=[{senderFrame:{origin},sender:{id:5}},'save',[origin,'app://other'],['read','save']];
  const evidence={id:'ipc-5',command:'save',origin,validated:true,invalidAttempts:1,rejected:1,invalidEffects:0};
  for (const patch of [{command:'read'},{origin:'app://other'},{id:'ipc-6'}])
    assert.throws(()=>observeIpc(...args,{...evidence,...patch}),/binding/);
  check(dir,[observeIpc(...args,evidence)],0,'--require','ipc');
  for (const key of ['id','origin','command']) {
    const partial = {...evidence};
    delete partial[key];
    const row = observeIpc(...args,partial);
    const optional = {...partial,[key]:undefined};
    assert.deepEqual(observeIpc(...args,optional),observeIpc(...args,JSON.parse(JSON.stringify(optional))));
    assert.throws(()=>observeIpc(...args,{...partial,[key]:null}),/binding/);
    assert.match(check(dir,[row]),/LEGACY/);
    assert.match(check(dir,[row],1,'--require','ipc'),/binding/);
    assert.throws(()=>observeIpc(...args,{...partial,command:'read'}),/binding/);
  }
  assert.throws(()=>observeIpc(...args,{origin:'app://other'}),/binding/);
  assert.throws(()=>observeIpc(...args,{id:'other'}),/binding/);
  check(dir,[observeIpc(...args)]);
  check(dir,[observeIpc(...args,{...evidence,id:'edit'},'edit')]);
});
test('sample updater events until UI readback, then unsubscribe',async t=>{
  const dir=workspace(t), bus=new EventEmitter();
  for(const emit of [false,true]) {
    const row=await observeNoUpdate(bus,async()=>{
      if(emit) bus.emit('download-progress');
      return new Response(null,{status:204});
    },()=> 'current');
    check(dir,[row],Number(emit));
    assert.deepEqual(bus.eventNames(),[]);
  }
});

test('read a real Electron BrowserWindow with isolated session',
  {skip: !process.env.DESKTOP_TEST_ELECTRON && 'set DESKTOP_TEST_ELECTRON to an Electron executable'},t=>{
  const dir=workspace(t);
  const moduleUrl=new URL('../scripts/observe-electron.mjs',import.meta.url).href;
  writeFileSync(join(dir,'main.cjs'),`
    const {app,BrowserWindow}=require('electron');
    app.setPath('userData',__dirname);
    app.whenReady().then(async()=>{
      const {observeWindow}=await import(process.env.OBSERVER_MODULE_URL);
      const w=new BrowserWindow({show:false,webPreferences:{sandbox:true,webSecurity:true,nodeIntegration:false,contextIsolation:true}});
      await w.loadFile('index.html');
      const row=await observeWindow(w,[__filename]);
      require('fs').writeFileSync('out.json',JSON.stringify(row));
      app.exit();
    }).catch(e=>{console.error(e);app.exit(1)});
  `);
  writeFileSync(join(dir,'index.html'),`<meta http-equiv="Content-Security-Policy" content="default-src 'none'">`);
  const result=spawnSync(process.env.DESKTOP_TEST_ELECTRON,['main.cjs'],{cwd:dir,encoding:'utf8',timeout:20000,env:{...process.env,OBSERVER_MODULE_URL:moduleUrl}});
  assert.equal(result.status,0,result.stderr);
  check(dir,[JSON.parse(readFileSync(join(dir,'out.json')))]);
});
