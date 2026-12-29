import {sdk} from './dotnet.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {randomUUID, createHash} from 'node:crypto';

function project(t) {
  const cwd = fs.mkdtempSync(join(tmpdir(),'WPF samples '));
  t.after(() => fs.rmSync(cwd,{recursive:true,force:true}));
  const write = (file,data) => fs.writeFileSync(join(cwd,file), typeof data === 'string' ? data : JSON.stringify(data));
  function run(args, failure, script = 'collect.ps1') {
    const r = spawnSync('pwsh',['-NoProfile','-File',join(import.meta.dirname,'../scripts',script),...args],
      {cwd,encoding:'utf8',timeout:90000});
    assert.ifError(r.error);
    if (!failure) assert.equal(r.status,0,r.stdout+r.stderr);
    else {
      assert.notEqual(r.status,0);
      assert.match(r.stderr,failure);
    }
  }
  return {write,run,cwd};
}
const windows = {skip: process.platform !== 'win32'};

test('selected SDK, self-contained runtime and local NuGet CLI',windows,t => {
  const {run,write,cwd} = project(t);
  const dotnet = args => {
    const r = spawnSync('dotnet',args,{cwd,encoding:'utf8',timeout:45000});
    assert.equal(r.status,0,r.stdout+r.stderr);
    return r.stdout.trim();
  };
  write('global.json', {sdk});
  const version = dotnet(['--version']);
  assert.match(version, /^10\.0\.\d+$/);
  write('releases.json',{'latest-sdk':version,'latest-runtime':'10.0.4',
    'eol-date':'2099-12-31','support-phase':'active'});
  const config = version => ({runtimeOptions:{includedFrameworks:[
    {name:'Microsoft.NETCore.App',version:'10.0.4'},{name:'Microsoft.WindowsDesktop.App',version}]}});
  const args = ['runtime','App.runtimeconfig.json','-Release','releases.json'];
  write(args[1],config('10.0.4'));
  run(args);
  write(args[1],config('10.0.3'));
  run(args,/runtime differs/);
  fs.mkdirSync(join(cwd,'local'));
  write('NuGet.Config','<configuration><packageSources><clear/><add key="local" value="./local"/></packageSources></configuration>');
  write('Demo.csproj','<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>');
  dotnet(['restore','Demo.csproj']);
  run(['packages','Demo.csproj']);
  fs.unlinkSync(join(cwd,'obj/project.assets.json'));
  run(['packages','Demo.csproj'],/package|assets|project/i);
});

test('reads actual current user startup entries, no writes',windows,t => {
  const {run,write} = project(t);
  const id = 'Standalone.'+randomUUID();
  write('Example.exe','not executable');
  const args = ['-Executable','Example.exe','-AppId',id,'-Mode'];
  run([...args,'off'],null,'check-startup.ps1');
  run([...args,'plain'],/legacy Run/,'check-startup.ps1');
});

test('release metadata checked against deps and actual ZIP bytes',windows,t => {
  const {run,write} = project(t);
  const asset = 'Client-preview.zip';
  write('plan.json',{executable:'App.exe',tag:'preview/rc2',version:'1.2-rc.2',versionOrder:['1.1.0','1.2-rc.2'],packages:[{name:asset,arch:'arm64'}]});
  const args = ['archive','App.deps.json','-Plan','plan.json','-Release','release.json','-Asset',asset];
  write('App.deps.json',{runtimeTarget:{name:'.NETCoreApp,Version=v10.0/win-arm64'},libraries:{'App/1.1.0':{type:'project'}}});
  write('release.json',{tag_name:'preview/rc2',assets:[{name:asset,digest:'sha256:'+createHash('sha256').update('fixture').digest('hex')}]});
  write(asset,'fixture');
  run(args);
  const standard = 'App-v1.2.0-win-arm64.zip';
  write(standard,'fixture');
  write('standard.json',{tag_name:'v1.2.0',assets:[{name:standard,digest:'sha256:'+createHash('sha256').update('fixture').digest('hex')}]});
  run(['archive','App.deps.json','-Release','standard.json','-Asset',standard]);
  write(asset,'changed');
  run(args,/SHA256 mismatch/);
});

test('XAML and TRX observations extracted from files',windows,t => {
  const {run,write} = project(t);
  const pill = r => '<Border Name="Tag" Width="50" Height="20" CornerRadius="'+r+'" VerticalAlignment="Center"><TextBlock VerticalAlignment="Center"/></Border>';
  const args = ['pill','Test.xaml','-Name','Tag'];
  write('Test.xaml',pill(10));
  run(args);
  write('Test.xaml',pill(11));
  run(args,/pill radius/);
  const result = fail => '<TestRun><Results><UnitTestResult testName="Case" computerName="pc" outcome="'+(fail?'Failed':'Passed')+
    '"/></Results><ResultSummary outcome="Completed"><Counters total="1" executed="1" passed="'+(1-fail)+'" failed="'+fail+'"/></ResultSummary></TestRun>';
  write('before.trx',result(1));
  write('after.trx',result(0));
  const compare = ['comparison','before.trx','-After','after.trx'];
  run(compare);
  write('before.trx',result(0));
  run(compare,/no reproduction/);
});
