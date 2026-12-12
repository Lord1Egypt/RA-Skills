#!/usr/bin/env node
// Local audio transcription; dependencies are supplied by the caller, never installed here.
import {spawn} from 'node:child_process';
import {promises as fs, constants} from 'node:fs';
import path from 'node:path';
import {tmpdir} from 'node:os';

export const LIMITS = Object.freeze({seconds:3600, inputBytes:268435456, textBytes:2000000, logBytes:2000000, taskMs:1800000});
// Ordinary media only: exclude playlist/manifest demuxers even for local files.
export function conversionArgs(media){
  return ['-hide_banner','-nostdin','-v','error','-protocol_whitelist','file,pipe',
    '-format_whitelist','aac,flac,matroska,webm,mov,mp4,m4a,3gp,3g2,mj2,mp3,ogg,wav','-i',media,
    '-t',String(LIMITS.seconds+1),'-map','0:a:0','-vn','-ar','16000','-ac','1','-c:a','pcm_s16le','-f','s16le','audio.pcm'];
}
const HELP = `Usage: fetch.mjs (--url URL | --audio ABSOLUTE_FILE) --ffmpeg ABSOLUTE_EXE --model ABSOLUTE_GGML [--yt-dlp ABSOLUTE_EXE] [--lang en] [--device auto|cpu|gpu] [--json] [--check]
Local video/audio to draft text. No captions, hosted API, installs, or model downloads.
--url requires trusted yt-dlp. --audio is local-only and does not run yt-dlp.
Both local media and URL downloads accept AAC, FLAC, Matroska/WebM, QuickTime/MP4, MPEG audio (mp3 demuxer), Ogg and WAV containers only; codec support depends on FFmpeg. No playlists/manifests.
--check verifies prerequisites only (no audio acquisition or inference).
Default language en; use auto or a two-letter Whisper language code.
Default device auto: try GPU, then retry CPU once on inference exit failure or unconfirmed offload; disclose fallback. gpu requires confirmed Vulkan offload.
Limits: 1 hour audio, 256 MiB source, 2 MB text, 30 minute task budget.
Choose trusted absolute executables and model files; see the skill dependency table.
`;
export function isAllowedYouTubeUrl(raw) {
  if(typeof raw!=='string'||raw.length>2048||/[\s\x00-\x1f\x7f-\x9f\\$`"';|<>(){}#]/.test(raw))return false;
  // Canonical single video forms only; never pass arbitrary query material onward.
  return /^https:\/\/(?:www\.|m\.)?youtube\.com\/watch\?v=[A-Za-z0-9_-]{11}$/.test(raw)
    || /^https:\/\/youtu\.be\/[A-Za-z0-9_-]{11}$/.test(raw);
}
export function paddingBytes(pcmBytes) {
  if(!Number.isSafeInteger(pcmBytes)||pcmBytes<=0||pcmBytes%2)throw Error('Invalid PCM sample count');
  const queue=16000*2*30;
  return (queue-pcmBytes%queue)%queue;
}
export function parseArgs(argv){
  const o={lang:'en',device:'auto'}, valued=new Set(['url','audio','ffmpeg','yt-dlp','model','lang','device']);
  const seen=new Set();
  for(let i=0;i<argv.length;i++){
    const a=argv[i];
    if(a==='--help'||a==='-h'){o.help=true;continue;}
    if(!a.startsWith('--'))throw Error('Expected named options');
    const k=a.slice(2);
    if(seen.has(k))throw Error('Duplicate option');seen.add(k);
    if(k==='json'||k==='check'){o[k]=true;continue;}
    if(!valued.has(k))throw Error('Unknown option (caption flags are no longer supported)');
    if(!argv[i+1]||argv[i+1].startsWith('--'))throw Error('Missing option value');
    o[k]=argv[++i];
  }
  if(o.help)return o;
  if(Boolean(o.url)===Boolean(o.audio))throw Error('Supply exactly one --url or --audio');
  if(o.url&&!isAllowedYouTubeUrl(o.url))throw Error('Unsupported single-video YouTube URL; use canonical watch?v=ID or youtu.be/ID');
  if(!['auto','cpu','gpu'].includes(o.device))throw Error('Device must be auto, cpu or gpu');
  if(!/^(?:auto|[a-z]{2})$/.test(o.lang))throw Error('Language must be auto or a two-letter Whisper code');
  for(const k of ['ffmpeg','model',...(o.url?['yt-dlp']:[]),...(o.audio?['audio']:[])]){
    if(!o[k]||!path.isAbsolute(o[k]))throw Error('Missing trusted absolute path: --'+k);
  }
  return o;
}
async function regularFile(p,label,max=Infinity){
  let s;
  try{s=await fs.stat(p);}catch{throw Error('Missing dependency/input: '+label);}
  if(!s.isFile()||s.size===0||s.size>max)throw Error('Invalid or oversized dependency/input: '+label);
  if(process.platform==='win32'&&['ffmpeg','yt-dlp'].includes(label)&&path.extname(p).toLowerCase()!=='.exe')throw Error('Windows executable must be .exe: '+label);
  if(['ffmpeg','yt-dlp'].includes(label)){
    try{await fs.access(p,constants.X_OK);}catch{throw Error('Executable not accessible: '+label);}
  }
}
function childEnv(work,exe){
  const env={PATH:[path.dirname(exe),...(process.platform==='win32'?[path.join(process.env.SystemRoot||'C:\\Windows','System32')]:['/usr/bin','/bin'])].join(path.delimiter),
    HOME:work,USERPROFILE:work,APPDATA:work,LOCALAPPDATA:work,XDG_CONFIG_HOME:work,XDG_CACHE_HOME:work,TMP:work,TEMP:work,TMPDIR:work};
  for(const k of ['SystemRoot','WINDIR'])if(process.env[k])env[k]=process.env[k];
  return env;
}
export async function sizeGuard(work){
  for(const name of await fs.readdir(work)){
    let s;
    try{s=await fs.lstat(path.join(work,name));}
    catch(e){if(e.code==='ENOENT')continue;throw e;}
    if(s.isSymbolicLink())throw Error('Unexpected temporary symlink');
    if(name!=='model.bin'&&s.size>LIMITS.inputBytes)throw Error('Temporary media exceeds byte limit');
    if(name==='transcript.txt'&&s.size>LIMITS.textBytes)throw Error('Transcript exceeds output limit');
  }
}
export async function runChild(exe,args,work,deadline,stage){
  const ms=Math.min(stage==='acquisition'?300000:LIMITS.taskMs,deadline-Date.now());
  if(ms<=0)throw Error('Task time budget exhausted');
  return new Promise((resolve,reject)=>{
    let cp,done=false,failure=null,out=[],err=[],outN=0,errN=0,timer,guard;
    function complete(error,code){
      if(done)return;done=true;clearTimeout(timer);clearInterval(guard);
      if(error)reject(error);
      else if(code!==0){const e=Error(stage+' failed (exit '+code+'); no transcript accepted');e.inferenceExitFailure=stage==='transcription';reject(e);}
      else resolve({stdout:Buffer.concat(out).toString('utf8'),stderr:Buffer.concat(err).toString('utf8')});
    }
    function finish(error,code){
      if(done)return;
      if(error){
        if(failure)return;
        failure=error;clearTimeout(timer);clearInterval(guard);
        if(!cp){complete(error);return;}
        cp.kill('SIGKILL');
        // Wait for close before deleting a child's cwd (Windows holds it open).
        timer=setTimeout(()=>complete(Error(stage+' termination unconfirmed; temporary cleanup may fail')),5000);
        return;
      }
      complete(failure,code);
    }
    try{cp=spawn(exe,args,{cwd:work,env:childEnv(work,exe),shell:false,windowsHide:true,stdio:['ignore','pipe','pipe']});}
    catch{finish(Error(stage+' could not start'));return;}
    timer=setTimeout(()=>finish(Error(stage+' exceeded time budget')),ms);
    guard=setInterval(()=>{sizeGuard(work).catch(e=>finish(e));},250);
    cp.stdout.on('data',b=>{outN+=b.length;if(outN>LIMITS.logBytes)finish(Error(stage+' stdout limit'));else out.push(b);});
    cp.stderr.on('data',b=>{errN+=b.length;if(errN>LIMITS.logBytes)finish(Error(stage+' stderr limit'));else err.push(b);});
    cp.on('error',()=>finish(Error(stage+' could not start; check trusted executable and OS security')));
    cp.on('close',async code=>{
      // A fast exit can occur between interval checks. Inspect final files before
      // classifying a nonzero inference exit as eligible for CPU recovery.
      clearTimeout(timer);clearInterval(guard);
      let finalFailure=null;
      try{await sizeGuard(work);}catch(e){finalFailure=e;}
      complete(failure||finalFailure,code);
    });
  });
}
// Deliberately narrow to the backend signatures verified in retained Vulkan inference logs.
// Device discovery and use_gpu flags alone never establish model offload.
export function classifyDevice(log,requested){
  if(!['auto','cpu','gpu'].includes(requested))throw Error('Device must be auto, cpu or gpu');
  if(requested==='cpu')return {requestedDevice:requested,actualDevice:'cpu',backend:'cpu',warnings:[]};
  const selected=[...log.matchAll(/whisper_backend_init_gpu:\s*using (Vulkan\d+) backend\b/g)].map(m=>m[1]);
  const allocated=new Set([...log.matchAll(/whisper_model_load:\s*(Vulkan\d+) total size\s*=\s*([\d.]+)\s*MB\b/g)].filter(m=>Number(m[2])>0).map(m=>m[1]));
  const matched=selected.filter(x=>allocated.has(x));
  if(matched.length)return {requestedDevice:requested,actualDevice:'gpu',backend:matched[0],warnings:[]};
  if(requested==='gpu')throw Error('GPU inference not confirmed; no transcript accepted. Use --device cpu or auto explicitly if fallback is acceptable.');
  const cpu=/whisper_model_load:\s*CPU total size\s*=\s*[\d.]+\s*MB\b/.test(log)&&/whisper_backend_init_gpu:\s*no GPU found\b/.test(log);
  return {requestedDevice:requested,actualDevice:cpu?'cpu':'unconfirmed',backend:cpu?'cpu':'unconfirmed',
    warnings:[cpu?'GPU unavailable; CPU fallback used.':'GPU offload unconfirmed; do not treat this transcript as accelerated.']};
}
// One disclosed CPU recovery within the original deadline. Never retry safety-limit,
// timeout, execution-policy, filesystem or cleanup failures.
export async function inferWithFallback(requested,attempt,reset){
  const mode=requested==='cpu'?'cpu':'gpu';
  let first;
  try{
    first=await attempt(mode);
    if(requested!=='auto'||first.actualDevice==='gpu')return first;
  }catch(e){
    if(requested!=='auto'||e.inferenceExitFailure!==true)throw e;
  }
  await reset();
  const cpu=await attempt('cpu');
  return {...cpu,requestedDevice:requested,warnings:[
    'GPU attempt failed or offload was unconfirmed; retried once with GPU disabled and used CPU.',
    ...(cpu.warnings||[])
  ]};
}
export async function transcribe(o){
  const deadline=Date.now()+LIMITS.taskMs;
  await regularFile(o.ffmpeg,'ffmpeg');
  await regularFile(o.model,'model',4*1024**3);
  if(o.url)await regularFile(o['yt-dlp'],'yt-dlp');
  if(o.audio)await regularFile(o.audio,'audio',LIMITS.inputBytes);
  const work=await fs.mkdtemp(path.join(tmpdir(),'video-text-'));
  let result;
  try{
    const filterHelp=await runChild(o.ffmpeg,['-hide_banner','-h','filter=whisper'],work,deadline,'dependency probe');
    if(!/Filter whisper\b/.test(filterHelp.stdout+filterHelp.stderr)||!/destination/.test(filterHelp.stdout+filterHelp.stderr))throw Error('FFmpeg whisper filter missing or incompatible');
    if(o.url)await runChild(o['yt-dlp'],['--version'],work,deadline,'dependency probe');
    if(o.check)return {status:'dependencies_available',inferenceTested:false,requestedDevice:o.device||'auto',actualDevice:'not_tested'};
    // Fixed relative names avoid FFmpeg filter-path escaping/drive-letter injection.
    await fs.copyFile(o.model,path.join(work,'model.bin'),constants.COPYFILE_EXCL);
    let media;
    if(o.url){
      await runChild(o['yt-dlp'],['--ignore-config','--no-cache-dir','--no-plugin-dirs','--no-playlist','--no-progress',
        '--no-write-subs','--no-write-auto-subs','--no-write-info-json','--no-write-thumbnail','--no-part',
        '--max-filesize',String(LIMITS.inputBytes),'--match-filter','!is_live & duration <= '+LIMITS.seconds,
        '--socket-timeout','30','--retries','1','--fragment-retries','1',
        '-f','bestaudio','-o','source.%(ext)s','--',o.url],work,deadline,'acquisition');
      const names=(await fs.readdir(work)).filter(n=>/^source\.[A-Za-z0-9]+$/.test(n));
      if(names.length!==1)throw Error('Audio acquisition returned no unique source; video may be unavailable or outside limits');
      media=path.join(work,names[0]);await regularFile(media,'downloaded audio',LIMITS.inputBytes);
    }else{
      media=path.join(work,'source.local');
      await fs.copyFile(o.audio,media,constants.COPYFILE_EXCL);
    }
    // Reject overlong input instead of silently presenting a truncated transcript.
    await runChild(o.ffmpeg,conversionArgs(media),work,deadline,'audio conversion');
    const pcm=path.join(work,'audio.pcm'), n=(await fs.stat(pcm)).size;
    if(n>LIMITS.seconds*32000)throw Error('Audio exceeds one-hour limit; no truncated transcript returned');
    const pad=paddingBytes(n);
    if(pad)await fs.appendFile(pcm,Buffer.alloc(pad));
    const requestedDevice=o.device||'auto';
    const device=await inferWithFallback(requestedDevice,async mode=>{
      const inference=await runChild(o.ffmpeg,['-hide_banner','-nostdin','-v',mode==='cpu'?'warning':'debug','-f','s16le','-ar','16000','-ac','1','-i','audio.pcm',
        '-af','whisper=model=model.bin:language='+o.lang+':queue=30:use_gpu='+(mode==='cpu'?'false':'true')+':destination=transcript.txt:format=text',
        '-f','null','-'],work,deadline,'transcription');
      return {...classifyDevice(inference.stderr,mode==='cpu'?'cpu':requestedDevice),requestedDevice};
    },()=>fs.rm(path.join(work,'transcript.txt'),{force:true}));
    await sizeGuard(work);
    let s;try{s=await fs.lstat(path.join(work,'transcript.txt'));}catch{throw Error('Transcription produced no text file');}
    if(!s.isFile()||s.isSymbolicLink()||s.size>LIMITS.textBytes)throw Error('Invalid or oversized transcript');
    const text=(await fs.readFile(path.join(work,'transcript.txt'),'utf8')).trim();
    if(!text)throw Error('Transcription produced no spoken text');
    result={status:'draft_transcript',method:'local-audio-whisper',source:o.url||'local audio',language:o.lang,
      audioSeconds:n/32000,paddingSeconds:pad/32000,...device,transcript:text,
      caveat:'Machine draft; verify names, quotes and silence hallucinations against audio.'};
  }finally{
    try{await fs.rm(work,{recursive:true,force:true});}catch{throw Error('Temporary cleanup failed; do not report an unqualified success');}
  }
  return result;
}
export async function main(argv=process.argv.slice(2)){
  const o=parseArgs(argv);if(o.help){process.stdout.write(HELP);return;}
  const r=await transcribe(o);
  if(!o.json)for(const warning of r.warnings||[])process.stderr.write('warning: '+warning+'\n');
  process.stdout.write(o.json?JSON.stringify(r)+'\n':(r.transcript||'Dependencies available; inference not tested.')+'\n');
}
// Loader-owned entry identity avoids filesystem resolution and argv spoofing.
if(typeof import.meta.main!=='boolean')throw Error('Unsupported Node.js: import.meta.main is required (22.18+ or 24.2+ supported releases)');
if(import.meta.main){
  main().catch(e=>{process.stderr.write('error: '+(e.code?'Local filesystem operation failed ('+e.code+')':e.message)+'\n');process.exitCode=1;});
}
