#!/usr/bin/env node
// Offline, explicit unit/process tests. No YouTube, models or ambient test redirection.
import assert from 'node:assert/strict';
import {promises as fs} from 'node:fs';
import path from 'node:path';
import {tmpdir} from 'node:os';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {parseArgs,isAllowedYouTubeUrl,paddingBytes,runChild,classifyDevice,inferWithFallback,sizeGuard,conversionArgs} from './fetch.mjs';
const extra=process.argv.slice(2);
if(extra.length&&!(extra.length===2&&extra[0]==='--ffmpeg'&&path.isAbsolute(extra[1])))throw Error('Optional test input: --ffmpeg ABSOLUTE_TRUSTED_EXE');
let passed=0;
async function test(name,fn){await fn();passed++;console.log('PASS '+name);}
const base=['--audio',path.resolve('local.wav'),'--ffmpeg',process.execPath,'--model',path.resolve('model.bin')];
await test('canonical YouTube URLs',()=>{for(const x of ['https://www.youtube.com/watch?v=qxXKQhnBJyk','https://youtu.be/_uyN-ie7L9g'])assert.ok(isAllowedYouTubeUrl(x));});
await test('URL rejection before dependencies',()=>{for(const x of ['http://youtu.be/qxXKQhnBJyk','https://evil.test/watch?v=qxXKQhnBJyk','https://youtu.be/qxXKQhnBJyk#x','https://www.youtube.com/watch?v=qxXKQhnBJyk&list=abc','https://youtube.com/watch?v=short'])assert.equal(isAllowedYouTubeUrl(x),false);});
await test('absolute prerequisite paths',()=>assert.throws(()=>parseArgs(['--url','https://youtu.be/qxXKQhnBJyk','--ffmpeg','relative','--model','relative','--yt-dlp','relative'])));
await test('explicit local mode',()=>{const o=parseArgs(base);assert.equal(o.lang,'en');assert.equal(o.url,undefined);});
await test('duplicate/unknown/caption flags rejected',()=>{for(const tail of [['--lang','en','--lang','es'],['--no-dedup'],['--timestamps'],['--wat']])assert.throws(()=>parseArgs([...base,...tail]));});
await test('exactly one source',()=>{assert.throws(()=>parseArgs(base.slice(2)));assert.throws(()=>parseArgs([...base,'--url','https://youtu.be/qxXKQhnBJyk']));});
await test('bounded Whisper language',()=>{for(const x of ['all','en:queue=1','EN','en-US',''])assert.throws(()=>parseArgs([...base,'--lang',x]));assert.equal(parseArgs([...base,'--lang','auto']).lang,'auto');});
await test('padding final partial queue',()=>{assert.equal(paddingBytes(29.95*32000),1600);assert.equal(paddingBytes(30*32000),0);assert.equal(paddingBytes(30*32000+2),959998);assert.equal(paddingBytes(2),959998);});
await test('invalid PCM rejected',()=>{for(const n of [0,1,-2,NaN,Infinity])assert.throws(()=>paddingBytes(n));});
await test('conversion restricts input demuxers and protocols before input',()=>{
 const args=conversionArgs('source.local'), input=args.indexOf('-i');
 for(const flag of ['-protocol_whitelist','-format_whitelist'])assert.ok(args.indexOf(flag)>=0&&args.indexOf(flag)<input);
 assert.equal(args[args.indexOf('-protocol_whitelist')+1],'file,pipe');
 const formats=args[args.indexOf('-format_whitelist')+1].split(',');
 assert.deepEqual(formats,['aac','flac','matroska','webm','mov','mp4','m4a','3gp','3g2','mj2','mp3','ogg','wav']);
 for(const blocked of ['dash','hls','concat','sdp'])assert.ok(!formats.includes(blocked));
 assert.equal(args[input+1],'source.local');
});
await test('validated device selection and auto default',()=>{assert.equal(parseArgs(base).device,'auto');for(const d of ['auto','cpu','gpu'])assert.equal(parseArgs([...base,'--device',d]).device,d);for(const d of ['cuda','GPU','cpu:queue=1',''])assert.throws(()=>parseArgs([...base,'--device',d]));});
const confirmed='whisper_model_load: Vulkan0 total size = 573.40 MB\nwhisper_backend_init_gpu: using Vulkan0 backend';
await test('positive matched GPU allocation and selection required',()=>{for(const d of ['gpu','auto']){const r=classifyDevice(confirmed,d);assert.equal(r.actualDevice,'gpu');assert.equal(r.backend,'Vulkan0');assert.deepEqual(r.warnings,[]);}});
await test('discovery flags mismatches and zero allocation never confirm GPU',()=>{for(const log of ['', 'ggml_vulkan: Found 1 Vulkan devices use_gpu = true gpu_device = 0','whisper_backend_init_gpu: using Vulkan0 backend','whisper_model_load: Vulkan0 total size = 573.40 MB',confirmed.replace('573.40','0'),confirmed.replace('using Vulkan0','using Vulkan1')]){assert.throws(()=>classifyDevice(log,'gpu'),/not confirmed/);assert.equal(classifyDevice(log,'auto').actualDevice,'unconfirmed');assert.equal(classifyDevice(log,'auto').warnings.length,1);}});
await test('CPU fallback disclosed and explicit GPU rejects fallback',()=>{const log='whisper_model_load: CPU total size = 573.40 MB\nwhisper_backend_init_gpu: no GPU found';assert.equal(classifyDevice(log,'auto').actualDevice,'cpu');assert.equal(classifyDevice(log,'auto').warnings.length,1);assert.throws(()=>classifyDevice(log,'gpu'));assert.equal(classifyDevice(confirmed,'cpu').actualDevice,'cpu');});
await test('auto GPU success does not retry',async()=>{
 const calls=[];const r=await inferWithFallback('auto',async m=>{calls.push(m);return {actualDevice:'gpu',warnings:[]};},async()=>assert.fail('reset'));
 assert.deepEqual(calls,['gpu']);assert.equal(r.actualDevice,'gpu');
});
await test('auto GPU exit failure resets output then retries CPU once',async()=>{
 const calls=[];const r=await inferWithFallback('auto',async m=>{calls.push(m);if(m==='gpu')throw Object.assign(Error('exit'),{inferenceExitFailure:true});return {actualDevice:'cpu',warnings:[]};},async()=>calls.push('reset'));
 assert.deepEqual(calls,['gpu','reset','cpu']);assert.equal(r.requestedDevice,'auto');assert.equal(r.actualDevice,'cpu');assert.match(r.warnings[0],/retried once/);
});
await test('auto unconfirmed GPU output discarded before CPU retry',async()=>{
 const calls=[];const r=await inferWithFallback('auto',async m=>{calls.push(m);return {actualDevice:m==='gpu'?'unconfirmed':'cpu',warnings:[]};},async()=>calls.push('reset'));
 assert.deepEqual(calls,['gpu','reset','cpu']);assert.equal(r.actualDevice,'cpu');
});
await test('explicit GPU and CPU never retry',async()=>{
 for(const mode of ['gpu','cpu']){let n=0;await assert.rejects(inferWithFallback(mode,async()=>{n++;throw Object.assign(Error('exit'),{inferenceExitFailure:true});},async()=>assert.fail('reset')),/exit/);assert.equal(n,1);}
});
await test('safety failures never trigger CPU recovery',async()=>{
 for(const reason of ['time budget','stdout limit','execution blocked','filesystem failure']){let n=0;await assert.rejects(inferWithFallback('auto',async()=>{n++;throw Error(reason);},async()=>assert.fail('reset')));assert.equal(n,1);}
});
await test('CPU recovery failure propagates without further attempts',async()=>{
 const calls=[];await assert.rejects(inferWithFallback('auto',async m=>{calls.push(m);throw Object.assign(Error(m+' failed'),{inferenceExitFailure:true});},async()=>calls.push('reset')),/cpu failed/);assert.deepEqual(calls,['gpu','reset','cpu']);
});
await test('reset failure prevents CPU recovery',async()=>{
 const calls=[];await assert.rejects(inferWithFallback('auto',async m=>{calls.push(m);return {actualDevice:'unconfirmed'};},async()=>{throw Error('reset failed');}),/reset failed/);assert.deepEqual(calls,['gpu']);
});
const work=await fs.mkdtemp(path.join(tmpdir(),'video-text-test-'));
try{
 const scripts=path.dirname(fileURLToPath(import.meta.url));
 const linked=path.join(work,'linked-scripts');
 await fs.symlink(scripts,linked,process.platform==='win32'?'junction':'dir');
 for(const [kind,dir] of [['direct',scripts],['linked',linked]]){
  await test(kind+' CLI help executes',()=>{
   const r=spawnSync(process.execPath,[path.join(dir,'fetch.mjs'),'--help'],{encoding:'utf8',timeout:10000,windowsHide:true,shell:false});
   assert.ifError(r.error);assert.equal(r.status,0);assert.match(r.stdout,/Usage: fetch\.mjs/);assert.match(r.stdout,/AAC, FLAC, Matroska\/WebM, QuickTime\/MP4, MPEG audio \(mp3 demuxer\), Ogg and WAV/);assert.match(r.stdout,/No playlists\/manifests/);assert.equal(r.stderr,'');
  });
  await test(kind+' CLI unknown option fails',()=>{
   const r=spawnSync(process.execPath,[path.join(dir,'fetch.mjs'),'--wat'],{encoding:'utf8',timeout:10000,windowsHide:true,shell:false});
   assert.ifError(r.error);assert.equal(r.status,1);assert.equal(r.stdout,'');assert.match(r.stderr,/Unknown option/);
  });
 }
 await fs.writeFile(path.join(work,'import-only.mjs'),`await import(${JSON.stringify(new URL('./fetch.mjs',import.meta.url).href)});console.log('import only');`);
 await test('import does not execute CLI',()=>{
  const r=spawnSync(process.execPath,[path.join(work,'import-only.mjs'),'--wat'],{encoding:'utf8',timeout:10000,windowsHide:true,shell:false});
  assert.ifError(r.error);assert.equal(r.status,0);assert.equal(r.stdout.trim(),'import only');assert.equal(r.stderr,'');
 });
 await test('import with unresolved argv entry does not execute CLI or expose path',()=>{
  const r=spawnSync(process.execPath,['--input-type=module','--eval',`process.argv[1]=${JSON.stringify(path.join(work,'absent-entry.mjs'))};await import(${JSON.stringify(new URL('./fetch.mjs',import.meta.url).href)});console.log('import only')`],{encoding:'utf8',timeout:10000,windowsHide:true,shell:false});
  assert.ifError(r.error);assert.equal(r.status,0);assert.equal(r.stdout.trim(),'import only');assert.equal(r.stderr,'');
 });
  // Loader entry identity must ignore spoofed argv in an importing process.
  const guardFixture=path.join(work,'argv-spoof-import.mjs');
  await fs.writeFile(guardFixture,`process.argv=[process.argv[0],process.argv[2],...process.argv.slice(3)];
await import(${JSON.stringify(new URL('./fetch.mjs',import.meta.url).href)});
console.log('fixture returned');`);
  for(const [kind,entry] of [['direct',path.join(scripts,'fetch.mjs')],['linked',path.join(linked,'fetch.mjs')]])await test(kind+' argv spoof stays import-only',()=>{
    const r=spawnSync(process.execPath,[guardFixture,entry,'--wat'],{encoding:'utf8',timeout:10000,windowsHide:true,shell:false});
    assert.ifError(r.error);assert.equal(r.status,0);assert.equal(r.stdout.trim(),'fixture returned');assert.equal(r.stderr,'');
   });
  await test('unrelated argv entry stays import-only',()=>{
   const r=spawnSync(process.execPath,[guardFixture,path.join(work,'unrelated.mjs'),'--wat'],{encoding:'utf8',timeout:10000,windowsHide:true,shell:false});
   assert.ifError(r.error);assert.equal(r.status,0);assert.equal(r.stdout.trim(),'fixture returned');assert.equal(r.stderr,'');
  });
 await test('import without argv entry stays import-only',()=>{
   const r=spawnSync(process.execPath,['--input-type=module','--eval',`delete process.argv[1];await import(${JSON.stringify(new URL('./fetch.mjs',import.meta.url).href)});console.log('import only')`],{encoding:'utf8',timeout:10000,windowsHide:true,shell:false});
   assert.ifError(r.error);assert.equal(r.status,0);assert.equal(r.stdout.trim(),'import only');assert.equal(r.stderr,'');
  });
  // Deterministic list/stat race; restore the shared fs method before other tests.
 for(const code of ['ENOENT','EACCES'])await test('size monitor '+code+' disposition',async()=>{
  const original=fs.lstat;let calls=0;
  try{
   fs.lstat=async()=>{calls++;throw Object.assign(Error('fixture'),{code});};
   if(code==='ENOENT')await sizeGuard(work);
   else await assert.rejects(sizeGuard(work),e=>e.code===code);
   assert.ok(calls>0);
  }finally{fs.lstat=original;}
 });
 await test('size monitor missing directory still fails',async()=>assert.rejects(sizeGuard(path.join(work,'missing')),e=>e.code==='ENOENT'));
 await test('size monitor still rejects links',async()=>assert.rejects(sizeGuard(work),/symlink/));
 await fs.unlink(linked);
 await test('size monitor accepts ordinary bounded files',async()=>sizeGuard(work));
 await fs.writeFile(path.join(work,'success.mjs'),"console.log('text');");
 await fs.writeFile(path.join(work,'fail.mjs'),"process.exitCode=3;");
 await fs.writeFile(path.join(work,'hang.mjs'),"setInterval(()=>{},1000);");
 await fs.writeFile(path.join(work,'noisy.mjs'),"process.stdout.write('x'.repeat(2100000));");
 await test('literal no-shell process success',async()=>assert.equal((await runChild(process.execPath,['success.mjs'],work,Date.now()+5000,'test')).stdout.trim(),'text'));
 await test('nonzero child never accepted',async()=>assert.rejects(runChild(process.execPath,['fail.mjs'],work,Date.now()+5000,'test'),/failed/));
 await test('only transcription nonzero exit is retry eligible',async()=>{for(const stage of ['test','transcription'])await assert.rejects(runChild(process.execPath,['fail.mjs'],work,Date.now()+5000,stage),e=>e.inferenceExitFailure===(stage==='transcription'));});
 await fs.writeFile(path.join(work,'oversized.mjs'),"import fs from 'node:fs';fs.writeFileSync('transcript.txt','x'.repeat(2000001));process.exitCode=3;");
 await test('fast nonzero oversized transcript blocks CPU retry',async()=>{
   let calls=0,resets=0;
   await assert.rejects(inferWithFallback('auto',async()=>{
     calls++;
     return runChild(process.execPath,['oversized.mjs'],work,Date.now()+5000,'transcription');
   },async()=>{resets++;await fs.rm(path.join(work,'transcript.txt'),{force:true});}),e=>/output limit/.test(e.message)&&e.inferenceExitFailure!==true);
   assert.equal(calls,1);assert.equal(resets,0);
   assert.equal((await fs.stat(path.join(work,'transcript.txt'))).size,2000001);
   await fs.rm(path.join(work,'transcript.txt'));
 });
 await test('time budget enforced',async()=>assert.rejects(runChild(process.execPath,['hang.mjs'],work,Date.now()+150,'test'),/time budget/));
 await test('stdout bounded',async()=>assert.rejects(runChild(process.execPath,['noisy.mjs'],work,Date.now()+5000,'test'),/stdout limit/));
 if(extra.length){
  const ffmpeg=extra[1], deadline=Date.now()+120000;
  const generate=args=>runChild(ffmpeg,['-hide_banner','-nostdin','-v','error','-f','lavfi','-i','sine=frequency=440:duration=0.2',...args],work,deadline,'synthetic fixture');
  for(const [format,codec] of [['wav','pcm_s16le'],['mp3','libmp3lame'],['flac','flac'],['ogg','libopus'],['webm','libopus'],['m4a','aac'],['aac','aac']]){
   await test('synthetic '+format+' conversion',async()=>{
    const input='fixture.'+format;await generate(['-c:a',codec,input]);
    await runChild(ffmpeg,conversionArgs(input),work,deadline,'audio conversion');
    assert.ok((await fs.stat(path.join(work,'audio.pcm'))).size>0);await fs.unlink(path.join(work,'audio.pcm'));
   });
  }
  await generate(['-c:a','aac','-f','dash','fixture.mpd']);
  const checkManifest=async file=>{
   const restricted=conversionArgs(file);
   const unrestricted=[...restricted], at=unrestricted.indexOf('-format_whitelist');unrestricted.splice(at,2);
   const control=spawnSync(ffmpeg,unrestricted,{cwd:work,encoding:'utf8',shell:false,windowsHide:true,timeout:10000,maxBuffer:2000000});
   assert.ifError(control.error);
   assert.equal(control.status,0,'Synthetic manifest positive control must decode');
   assert.ok((await fs.stat(path.join(work,'audio.pcm'))).size>0);await fs.unlink(path.join(work,'audio.pcm'));
   const denied=spawnSync(ffmpeg,restricted,{cwd:work,encoding:'utf8',shell:false,windowsHide:true,timeout:10000,maxBuffer:2000000});
   assert.ifError(denied.error);assert.notEqual(denied.status,0);assert.match(denied.stderr,/not on whitelist/);
   await assert.rejects(fs.stat(path.join(work,'audio.pcm')),e=>e.code==='ENOENT');
  };
  await test('synthetic DASH manifest blocked before conversion',async()=>{
   await checkManifest('fixture.mpd');
  });
  await fs.writeFile(path.join(work,'fixture.concat'),"ffconcat version 1.0\nfile fixture.wav\n");
  await test('synthetic concat manifest blocked before conversion',async()=>{
   await checkManifest('fixture.concat');
  });
 }
}finally{await fs.rm(work,{recursive:true,force:true});}
console.log(passed+' '+(extra.length?'offline/synthetic conversion':'offline')+' checks PASS; inference and live retrieval are separate gates.');
