import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import {tmpdir} from 'node:os';
import {join,win32} from 'node:path';

function startupExample(example,exe) {
  assert.equal(example.Mode,'plain');
  const path = example.Executable;
  assert.ok(!path.includes('"') && win32.isAbsolute(path) && win32.parse(path).root.length > 1,'expected full executable path');
  // Like .NET Path.GetFileName, keep an empty last segment after a trailing separator.
  assert.equal(path.split(/[\\/]/).at(-1).toLowerCase(),example.Options.ExecutableName.toLowerCase(),'executable name mismatch');
  return {...example,Executable:exe,Run:example.Run.replace(path,()=>exe)};
}

test('validate the original Windows executable before substituting the fixture', () => {
  const plain = path => ({Mode:'plain',Executable:path,Options:{ExecutableName:'App.exe'},Run:'"'+path+'" --tray'});
  const exe = 'D:\\fixture\\App.exe';
  assert.equal(startupExample(plain('C:\\Program Files\\APP.exe'),exe).Run,'"'+exe+'" --tray');
  assert.throws(()=>startupExample(plain('App.exe'),exe),/full executable path/);
  assert.throws(()=>startupExample(plain('C:\\test\\Other.exe'),exe),/name mismatch/);
  assert.throws(()=>startupExample(plain('C:\\test\\App.exe\\'),exe),/name mismatch/);
  assert.throws(()=>startupExample(plain('C:\\te"st\\App.exe'),exe),/full executable path/);
});

test('startup checks exported state without registering or launching anything', {skip: process.platform !== 'win32'}, t => {
  const cwd = fs.realpathSync.native(fs.mkdtempSync(join(tmpdir(), 'startup test ')));
  t.after(() => fs.rmSync(cwd, {force:true, recursive:true}));
  // The standalone readback must not inherit an unrelated SDK from TEMP.
  fs.writeFileSync(join(cwd,'global.json'), JSON.stringify({sdk:{version:'11.0.101',rollForward:'disable'}}));
  const exe = join(cwd,'App.exe');
  fs.writeFileSync(exe,'fixture');
  const sid = 'S-1-5-21-111-222-333-1001';
  const base = {Options:{AppId:'Example.App',ExecutableName:'App.exe'}, Executable:exe, Sid:sid, Mode:'off',
    TaskName:null, TaskXml:null, Run:null, LegacyRun:null, Shortcut:null};
  const admin = {...base,Mode:'admin',TaskName:'Example.App.Startup.'+sid,TaskXml:
    '<Task xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">'+
    '<RegistrationInfo><Source>urn:desktop-startup:Example.App:'+sid+'</Source></RegistrationInfo>'+
    '<Triggers><LogonTrigger><UserId>'+sid+'</UserId><Delay>PT3S</Delay></LogonTrigger></Triggers>'+
    '<Principals><Principal id="User"><UserId>'+sid+'</UserId><LogonType>InteractiveToken</LogonType><RunLevel>HighestAvailable</RunLevel></Principal></Principals>'+
    '<Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>'+
    '<StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><Priority>4</Priority><ExecutionTimeLimit>PT0S</ExecutionTimeLimit></Settings>'+
    '<Actions Context="User"><Exec><Command>'+exe+'</Command><Arguments>--tray</Arguments><WorkingDirectory>'+cwd+'</WorkingDirectory></Exec></Actions></Task>'};
  const guide = fs.readFileSync(join(import.meta.dirname,'../references/deployment-checks.md'),'utf8');
  const [example] = JSON.parse(guide.match(/\x60{3}json\s+([\s\S]*?)\x60{3}/)[1]);
  const plain = startupExample(example,exe);
  const run = (rows, expected) => {
    fs.writeFileSync(join(cwd,'report.json'),JSON.stringify(rows));
    const r = spawnSync('pwsh',['-NoProfile','-File',join(import.meta.dirname,'../scripts/check-startup.ps1'),'-Report','report.json'],{cwd,encoding:'utf8',timeout:90000,env:{...process.env,TEMP:cwd,TMP:cwd}});
    if (expected) {
      assert.notEqual(r.status,0);
      assert.match(r.stderr,expected);
    } else assert.equal(r.status,0,r.error?.message || r.stdout+r.stderr);
  };
  run([base,plain,admin,{...base,Mode:'plain',Options:{...base.Options,UseStartupShortcut:true},
    Shortcut:{Executable:exe,Arguments:'--tray',WorkingDirectory:cwd}}]);
  run([{...admin,TaskXml:admin.TaskXml.replace('PT3S','PT4S')}],/Task identity/);
  run([{...plain,Approval:'AwAAAAAAAAAAAAAA'}],/disabled by StartupApproved/);
  run([{...plain,LegacyRun:'old'}],/legacy Run/);
  run([{...plain,Run:null}],/shortcut mismatch/);
});
