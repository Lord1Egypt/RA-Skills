import test from 'node:test';
import assert from 'node:assert/strict';
import {linkSync,mkdtempSync,mkdirSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname} from 'node:path';
import {spawnSync} from 'node:child_process';

test('collect project, configuration, artifacts, HAR and snapshots without project code',t => {
  const cwd = mkdtempSync(join(tmpdir(),'standalone collect '));
  t.after(() => rmSync(cwd,{recursive:true,force:true}));
  function put(path,data) {
    mkdirSync(dirname(join(cwd,path)),{recursive:true});
    writeFileSync(join(cwd,path),typeof data === 'string' ? data : JSON.stringify(data));
  }
  function run(script,status,...args) {
    const p = spawnSync(process.execPath,[join(import.meta.dirname,'../scripts',script+'.mjs'),...args],{cwd,encoding:'utf8'});
    assert.doesNotMatch(p.stdout+p.stderr,/SECRET/);
    assert.equal(p.status,status,p.stderr+p.stdout);
    return p;
  }
  const check = (status,...args) => {
    const out = run('collect',0,...args).stdout;
    put('results.json',out);
    run('check-evidence',status,'results.json');
    return JSON.parse(out);
  };
  const help = run('collect',0,'--help').stdout;
  put('src-tauri/tauri.conf.json',{identifier:'demo',app:{security:{csp:'default-src self'}}});
  run('collect',2,'project');
  put('src-tauri/Cargo.toml','[dependencies]\ntauri="2.13.1"');
  assert.deepEqual(check(0,'project','--mode','manual').map(r=>r.kind),['tauri']);
  put('package-lock.json',{});
  run('collect',2,'project');
  for (const flag of ['--new','--offline','--cargo','--previous','--mode']) assert.ok(help.includes(flag));
  const manifest = {dependencies:{'@tauri-apps/api':'2.11.0'},scripts:{postinstall:'exit 1'}};
  const lock = {packages:{'node_modules/@tauri-apps/api':{version:'2.11.0'}}};
  for (const root of ['.','old']) {
    put(root+'/package.json',manifest);
    put(root+'/package-lock.json',lock);
    put(root+'/src-tauri/tauri.conf.json',{identifier:'demo',app:{security:{csp:'default-src self'}}});
  }
  put('node_modules/@tauri-apps/api/package.json',{name:'@tauri-apps/api',version:'2.11.0'});
  put('src-tauri/Cargo.lock','[[package]]\nname = "tauri"\nversion = "2.11.1"');
  assert.deepEqual(check(0).map(x=>x.kind),['lockInstalled','plugin','tauri']);
  assert.equal(check(0,'project','--previous','old')[0].kind,'version');
  check(1,'project','--mode','online');
  put('node_modules/@tauri-apps/api/package.json',{name:'@tauri-apps/api',version:'2.12.0'});
  check(1);
  put('yarn.lock','');
  assert.equal(run('collect',2).stdout,'');
  put('package.json',{build:{publish:{provider:'github'}}});
  put('dist/win-unpacked/resources/app-update.yml','provider: github');
  check(0);
  put('dist/win-unpacked/resources/app-update.yml','provider: github\ntoken: SECRET');
  check(1);
  const grant = {windows:['main'],permissions:[{identifier:'fs:read',allow:[{path:'data'}]}]};
  put('approved',grant);
  put('reader',grant);
  check(0,'capability','approved','reader');
  put('reader',{...grant,windows:['*']});
  check(1,'capability','approved','reader');
  put('metadata',{packages:[{name:'tauri',version:'2.12.0',rust_version:'1.85'}]});
  put('compiler','rustc 1.90.0 (build)');
  check(0,'rust','metadata','compiler','--modern');
  check(1,'rust','metadata','compiler','--windows7');
  put('sums','ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad  my app');
  put('my app','abc');
  check(0,'artifact','sums','my app');
  put('my app','xyz');
  check(1,'artifact','sums','my app');
  const get = {request:{url:'SECRET',method:'GET'},response:{status:200,headers:[{name:'ETag',value:'"SECRET"'}]}};
  const send = {request:{url:'SECRET',method:'PUT',headers:[{name:'If-Match',value:'"SECRET"'}]}};
  put('har',{log:{entries:[get,send]}});
  check(0,'webdav','har');
  put('har',{log:{entries:[send]}});
  check(1,'webdav','har');
  const event=(method,offset,status,requestHeaders=[],headers=[])=>({
    request:{url:'SECRET',method,headers:requestHeaders},startedDateTime:new Date(10000+offset).toISOString(),
    time:1,response:{status,headers}});
  const acquired=event('LOCK',0,200,[],[{name:'lock-token',value:'<SECRET>'},{name:'timeout',value:'Second-5'}]);
  const owner=event('PUT',10,204,[{name:'If',value:'(<SECRET>)'}]);
  for (const [competitor,expected] of [[423,0],[201,1]]) {
    put('har',{log:{entries:[acquired,owner,event('PUT',30,competitor)]}});
    check(expected,'lock','har');
  }
  put('har',{log:{entries:[acquired,owner]}});
  check(1,'lock','har');
  put('initial',{old:'SECRET'});
  put('wanted',{new:'SECRET'});
  put('reopened',{new:'SECRET'});
  check(0,'settings','initial','wanted','reopened');
  check(1,'settings','initial','wanted','initial');
  put('before',{version:'1.0.0'});
  put('after',{version:'2.0.0'});
  put('running',{version:'2.0.0'});
  check(0,'upgrade','before','after','running','wanted','reopened');
  check(1,'upgrade','before','after','running','wanted','initial');
  run('collect',2,'upgrade','before','after','after','wanted','reopened');
  put('older',{version:'1.0.0'});
  check(1,'upgrade','after','before','older','wanted','reopened');
  for (const file of ['after','wanted']) linkSync(join(cwd,file),join(cwd,file+'.link'));
  run('collect',2,'upgrade','before','after','after.link','wanted','reopened');
  run('collect',2,'upgrade','before','after','running','wanted','wanted.link');
  put('empty','');
  run('collect',2,'upgrade','before','after','running','wanted','empty');
  run('collect',2,'settings','initial','wanted','wanted');
  run('collect',2,'project','--create');
  put('invalid','SECRET');
  run('collect',2,'webdav','invalid');
});
