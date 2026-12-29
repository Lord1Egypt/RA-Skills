import {sdk} from './dotnet.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';

function project(t) {
  const cwd = fs.mkdtempSync(join(tmpdir(), 'deployment target '));
  t.after(() => fs.rmSync(cwd, {force:true, recursive:true}));
  const write = (file, data) => fs.writeFileSync(join(cwd,file), typeof data === 'string' ? data : JSON.stringify(data));
  function run(args, failure, program = 'node') {
    const r = spawnSync(program, args, {cwd, encoding:'utf8',timeout:30000});
    assert.equal(r.status, failure ? 1 : 0, r.error?.message || r.stdout+r.stderr);
    if (failure) assert.match(r.stderr,failure);
  }
  function check(mode, data, failure, ...args) {
    write('input', data);
    run([join(import.meta.dirname,'../scripts/check-deployment.mjs'),mode,'input',...args],failure,process.execPath);
  }
  return {write,run,check};
}

test('installer checks expanded Inno configuration and policy overrides', t => {
  const {check,write} = project(t);
  const input = [
    '[Setup]', 'AppId=Stable', 'DefaultDirName={localappdata}\\Programs\\App', 'PrivilegesRequired=lowest',
    'UninstallDisplayName=App','SetupIconFile=app.ico','UninstallDisplayIcon={app}\\App.exe','ShowLanguageDialog=no',
    '[Languages]', 'Name: "english"; MessagesFile: "compiler:Default.isl"'
  ].join('\n');
  check('installer',input);
  const machine = input.replace('lowest','admin').replace('{localappdata}\\Programs','{autopf}');
  check('installer',machine);
  check('installer',machine.replace('{autopf}','{commonpf64}'));
  for (const userPath of ['{userpf}','{UserPF64}','{userdesktop}','{userdocs}','{userprograms}'])
    check('installer',machine.replace('{autopf}',userPath),/scope/);
  check('installer',machine.replace('{autopf}\\App','"{userpf}\\App"'),/scope/);
  write('policy.json',{installerLanguage:{innoMessagesFile:'French.isl'}});
  check('installer',input.replace('Default.isl','French.isl').replace('compiler:','').replace('english','french'),null,'policy.json');
  for (const [source,reason] of [
    [input.replace('lowest','admin'),/scope/],
    [input.replace('ShowLanguageDialog=no','ShowLanguageDialog=yes'),/ShowLanguageDialog/],
    [input.replace('SetupIconFile','UninstallIconFile'),/SetupIconFile/],
    [input.replace('UninstallDisplayName','AppName'),/UninstallDisplayName/],
    [input+'\nName: "extra"',/Languages/],
    [input+'\n[UninstallDelete]\nType: filesandordirs; Name: "{app}"',/blanket/],
    [input.replace('[Setup]','[Setup]\nAppId=Other'),/duplicate/],
  ]) check('installer',source,reason);
});

test('machine installation checks both registry views, public shortcut, payload and cleanup', t => {
  const {check} = project(t);
  const programFiles = 'C:\\Program Files', executable = programFiles+'\\Sample 测试\\App.exe';
  const key = 'HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Sample';
  const before = {keys:[key],version:'0.9.0',running:'0.9.0',payload:'a'.repeat(64),expectedPayload:'a'.repeat(64),
    commonShortcut:executable,uninstaller:true,userData:'b'.repeat(64)};
  const upgraded = {...before,version:'0.10.0',running:'0.10.0'};
  const removed = {keys:[],commonShortcut:null,uninstaller:false,remainingManaged:0,userData:before.userData};
  const row = {kind:'machine',programFiles,executable,before,upgraded,removed};
  check('trace',[row]);
  const installerSid='S-1-5-21-1-2-3-500', userSid='S-1-5-21-1-2-3-1002';
  const other = {sid:userSid,admin:false,hkcuEntries:0,userData:'c'.repeat(64)};
  const observed = state => ({...state,other:{...other,processSid:userSid,running:state.version}});
  const cross = {...row,kind:'crossAccount',installerSid,userSid,before:observed(before),
    upgraded:observed(upgraded),removed:{...removed,other}};
  check('trace',[cross]);
  check('trace',[{...cross,installerSid:userSid}],/distinct account/);
  check('trace',[{...cross,removed}],/identity/);
  for (const [patch,reason] of [
    [{sid:installerSid},/identity/],[{admin:true},/identity/],[{hkcuEntries:1},/registration/],
    [{userData:before.userData},/stable/],[{userData:'d'.repeat(64)},/stable/],
    [{processSid:installerSid},/process/],[{running:before.version},/version/]
  ]) check('trace',[{...cross,upgraded:{...upgraded,other:{...cross.upgraded.other,...patch}}}],reason);
  const keys=[key.replace('SOFTWARE','SOFTWARE\\WOW6432Node')];
  check('trace',[{...row,before:{...before,keys},upgraded:{...upgraded,keys}}]);
  for (const [patch,why] of [
    [{executable:'C:\\Program Files Fake\\App.exe'},/private directory/],
    [{before:{...before,keys:[key.replace('LOCAL_MACHINE','CURRENT_USER')]}},/HKLM/],
    [{upgraded:{...upgraded,keys:[key,...keys]}},/HKLM/],
    [{upgraded:{...upgraded,keys}},/identity/],
    [{upgraded:before},/order/],
    [{upgraded:{...upgraded,commonShortcut:'D:\\App.exe'}},/shortcut/],
    [{upgraded:{...upgraded,payload:'c'.repeat(64)}},/payload/],
    [{removed:{...removed,keys}},/incomplete/],
    [{removed:{...removed,userData:null}},/user data/]
  ]) check('trace',[{...row,...patch}],why);
});

test('release metadata, package updates, transitive vulnerability and source failures', t => {
  const {check} = project(t);
  const channel = {'latest-sdk':'10.0.400','latest-runtime':'10.0.10','support-phase':'active','eol-date':'2099-01-01'};
  check('runtime',channel,null,'10.0.400','10.0.10');
  check('runtime',channel,/SDK/,'10.0.100','10.0.10');
  check('runtime',channel,/runtime/,'10.0.400','10.0.2');
  check('runtime',{...channel,'eol-date':'2001-01-01'},/expired/,'10.0.400','10.0.10');
  const sts = {...channel,'channel-version':'11.0','latest-sdk':'11.0.101','latest-runtime':'11.0.1'};
  check('runtime',sts,null,'11.0.101','11.0.1');
  check('runtime',{...sts,'channel-version':'10.0'},/SDK/,'11.0.101','11.0.1');
  check('runtime',{...sts,'latest-runtime':'10.0.16'},/runtime/,'11.0.101','10.0.16');
  check('runtime',{...sts,'latest-sdk':'11.0.101-preview.1'},/SDK/,'11.0.101-preview.1','11.0.1');
  const packages = row => ({projects:[{path:'app.csproj',frameworks:[{framework:'net10.0',transitivePackages:[
    {id:'Sample',resolvedVersion:'1.0.0',...row}
  ]}]}]});
  check('packages',packages({}));
  check('packages',packages({latestVersion:'2.0.0'}),/review/);
  check('packages',packages({vulnerabilities:[{severity:'High'}]}),/vulnerable/);
  check('packages',{...packages({}),logs:[{level:'Error'}]},/diagnostics/);
});

test('published deployment traces pass and reject broken dispatch, prompt and cache events', t => {
  const {check} = project(t);
  const guide = fs.readFileSync(join(import.meta.dirname,'../references/deployment-checks.md'),'utf8');
  const rows = JSON.parse(guide.match(/## 部署事件[\s\S]*?\x60{3}json\s+([\s\S]*?)\x60{3}/)[1]);
  check('trace',rows);
  for (const [kind,change,reason] of [
    ['startup',{operations:[]},/startup dispatch/],
    ['update',{prompt:true},/non-newer/],
    ['cache',{events:['marker','hit']},/cache sequence/]
  ]) {
    const sample = rows.find(row=>row.kind===kind);
    assert.ok(sample,kind);
    check('trace',[{...sample,...change}],reason);
  }
});

test('startup dispatch, protected data, update cache and package delivery', t => {
  const {check,write} = project(t);
  const pending = {kind:'startup',state:'pending',action:'other',mode:'admin',needsRepair:true,dirty:true,
    delay:3,repairEnabled:false,operations:[],helperCalls:0,writes:0,preferenceBefore:'plain',preferenceAfter:'plain',
    draftAfter:{mode:'admin',delay:3}};
  const saved = {...pending,state:'confirmed',action:'save',operations:['Install'],helperCalls:1,outcome:'Applied',
    confirmed:'admin',confirmedDelay:3,preferenceAfter:'admin'};
  const repair = {...saved,dirty:false,repairEnabled:true,action:'repair',operations:['Repair']};
  const uncertain = {...saved,outcome:'Uncertain',preferenceAfter:'plain',retryEnabled:false,restored:false};
  const file = 'App-v1.10.0-win-arm64.zip';
  write(file,'sample');
  const sha256 = createHash('sha256').update('sample').digest('hex');
  const update = {kind:'update',local:'1.9.9',remote:'1.10.0',arch:'arm64',tag:'release-10',plan:{version:'1.10.0',tag:'release-10',packages:[{arch:'arm64',name:file}]},asset:file,prompt:true,sha256};
  const cache = {kind:'cache',stage:'C:\\tmp',destination:'C:\\cache',events:['download','verified','extracted','executable','marker','commit']};
  const url = 'https://example.org/setup.exe';
  const winget = {kind:'winget',url,assetUrl:url,file,sha256,exitCode:0,scope:'user',installedScope:'user',
    args:['/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-']};
  const removed = {kind:'uninstall',result:'removed',userFiles:[{before:sha256,after:sha256}],
    managed:[{path:'app.exe',present:false}],registration:false,foreignBefore:['other'],foreignAfter:['other']};
  check('trace',[pending,saved,repair,uncertain,update,cache,winget,removed]);
  check('trace',[{...update,local:'v1.9.9'}, {...cache,stage:'c:/cache-new'}]);
  check('trace',[{...update,local:'1.9.9.4'},{...update,local:'rc.2',versionOrder:['rc.2','1.10.0']}]);
  check('trace',[{...update,local:'rc.2',versionOrder:['1.10.0','rc.2']}],/non-newer/);
  const conventional = {kind:'update',local:'1.9.9',remote:'1.10.0',arch:'arm64',app:'App',asset:file,prompt:true,sha256};
  check('trace',[conventional, {...conventional,remote:'v1.10.0'}]);
  const plain = file.replace('-v','-');
  write(plain,'sample');
  check('trace',[{...conventional,asset:plain}]);
  check('trace',[{...conventional,asset:plain,tag:'v1.10.0'}],/wrong update/);
  write('App.exe','sample');
  check('trace',[{...update,asset:'App.exe',plan:{...update.plan,packages:[{arch:'arm64',name:'App.exe'}]}}],/wrong update/);
  check('trace',[{...conventional,variant:'needs-dotnet10'}],/wrong update/);
  check('trace',[{...conventional,arch:'x64'}],/wrong update/);
  check('trace',[{...update,tag:'wrong'}],/wrong update/);
  check('trace',[{...update,local:'v1.10.0'}],/non-newer/);
  check('trace',[{...cache,stage:'C:/'}],/volume/);
  check('trace',[{...cache,stage:'C:\\CACHE\\temp'}],/volume/);
  check('trace',[{...cache,destination:'C:\\tmp\\sub'}],/volume/);
  for (const [row,why] of [
    [{...pending,repairEnabled:true},/repair availability/],[{...pending,delay:301},/fields/],
    [{...pending,writes:1},/startup write/],[{...pending,draftAfter:null},/draft/],
    [{...saved,operations:['Install','Repair']},/dispatch/],[{...repair,operations:['Install']},/dispatch/],
    [{...saved,confirmedDelay:5},/readback/],[{...uncertain,retryEnabled:true},/rollback/],
    [{...update,local:'1.10.0'},/non-newer/],[{...update,arch:'x64'},/wrong update/],
    [{...update,sha256:'0'.repeat(64)},/SHA256/],[{...cache,events:['executable','hit']},/sequence/],
    [{...cache,stage:'D:\\tmp'},/volume/],[{...cache,stage:'C:\\temp\\..\\cache'},/volume/],[{...winget,args:[]},/silent/],
    [{...winget,installedScope:'machine'},/scope/],[{...winget,sha256:'1'.repeat(64)},/SHA256/],
    [{...removed,foreignAfter:[]},/installation/],[{...removed,registration:true},/registration/],
    [{...removed,userFiles:[{before:sha256,after:null}]},/user file/],[{},/unknown/],
  ]) check('trace',[row],why);
  check('trace',[],/empty/);
  check('trace',[{...cache,events:[cache.events.join(' ')]}],/cache/);
  write(file,'');
  const emptyHash = createHash('sha256').digest('hex');
  for (const row of [update, {...update,kind:'archive'}, winget])
    check('trace',[{...row,sha256:emptyHash}],/empty/);
});

test('simulated WPF 11 build requires explicit channel, stable SDK and matching TFM', {skip: process.platform !== 'win32'}, t => {
  const {write,run} = project(t);
  write('App.csproj','<Project/>');
  write('probe.ps1',`param($Script,$Version,$Tfm)
function dotnet {
  $global:LASTEXITCODE = 0
  if ($args[0] -eq '--version') { return $Version }
  @{Properties=@{UseWPF='true';TargetFramework=$Tfm}} | ConvertTo-Json
}
& $Script App.csproj @args`);
  const probe = (version,tfm,failure,...args) => run(['-NoProfile','-File','probe.ps1',
    join(import.meta.dirname,'../scripts/check-build.ps1'),version,tfm,...args],failure,'pwsh');
  const target = 'net11.0-windows10.0.19041.0';
  probe('11.0.101',target,/stable .NET 10/);
  probe('11.0.101',target,null,'-Channel','11');
  probe('11.0.101','net10.0-windows',/net11/,'-Channel','11');
  probe('11.0.101-preview.1',target,/stable .NET 11/,'-Channel','11');
});

test('evaluated SDK, manifest, app icon, MTP and unsafe publishing properties', {skip: process.platform !== 'win32'}, t => {
  const {write,run} = project(t);
  const config = {sdk,test:{runner:'Microsoft.Testing.Platform'}};
  write('global.json',config);
  write('app.manifest',fs.readFileSync(join(import.meta.dirname,'../templates/app.manifest.xml'),'utf8'));
  write('app.ico','fixture');
  const args = ['-NoProfile','-File',join(import.meta.dirname,'../scripts/check-build.ps1'),'App.csproj','-Mtp','-Template'];
  function probe(props, failure) {
    write('App.csproj','<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><UseWPF>true</UseWPF>'+
      '<TargetFramework>net10.0-windows</TargetFramework><ApplicationManifest>app.manifest</ApplicationManifest>'+
      '<ApplicationIcon>app.ico</ApplicationIcon>'+props+'</PropertyGroup></Project>');
    run(args,failure,'pwsh');
  }
  probe('');
  probe('<PublishTrimmed>true</PublishTrimmed>',/trimming/);
  probe('<EnableCompressionInSingleFile>true</EnableCompressionInSingleFile>',/Compression/);
  probe('<PublishSingleFile>true</PublishSingleFile>',/publish properties/);
  write('global.json',{sdk:config.sdk});
  probe('',/Testing.Platform/);
});
