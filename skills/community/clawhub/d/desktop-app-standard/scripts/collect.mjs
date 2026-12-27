import {readFileSync, statSync, existsSync, realpathSync} from 'node:fs';
import {resolve, basename, join} from 'node:path';
import {createHmac, randomBytes} from 'node:crypto';
import {isDeepStrictEqual as same, parseArgs} from 'node:util';
import {load} from './vendor/js-yaml.mjs';
import {exact, cargoPackages, LOCKFILES, parseYarnLock, parsePnpmLock, parseBunLock, resolveFromLock} from './core.mjs';

const rows = [];
class Missing extends Error {}
function need(ok, message) { if (!ok) throw new Missing(message); }
function emit(kind, data) { rows.push({kind,id:kind+'-'+(rows.length+1),...data}); }
function read(file) {
  need(file && statSync(file).isFile(), 'expected regular file');
  return readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
}
const json = file => JSON.parse(read(file));
const unique = (values, message) => {
  need(values.length === 1, message);
  return values[0];
};
function version(value) {
  need(exact(value), 'expected stable x.y.z version');
  return value;
}
function token(value) {
  need(typeof value === 'string' && /^[a-zA-Z0-9._-]+$/.test(value), 'invalid identifier');
  return value;
}
const key = randomBytes(32);
const digest = value => createHmac('sha256',key).update(value).digest('hex');

function lock(root) {
  const name = unique(LOCKFILES.filter(f => existsSync(join(root,f))), 'expected one project lock');
  const body = read(join(root,name));
  const parsers = {'yarn.lock':parseYarnLock,'pnpm-lock.yaml':parsePnpmLock,'bun.lock':parseBunLock};
  need(name !== 'bun.lockb', 'binary lock unsupported');
  const data = parsers[name] ? parsers[name](body) : JSON.parse(body);
  return (pkg, declared) => version(parsers[name] ?
    resolveFromLock(name.split(/[.-]/)[0],data,{name:pkg,declared,importerPath:'.'}).version :
    (data.packages ? data.packages['node_modules/'+pkg] : data.dependencies?.[pkg])?.version);
}
function project(o) {
  const file = o.config ?? 'src-tauri/tauri.conf.json';
  // Static frontends can be built entirely by Cargo, without a JS package.
  const cargoOnly = !existsSync('package.json') && existsSync(file) &&
    existsSync('src-tauri/Cargo.toml') && !LOCKFILES.some(name => existsSync(name));
  const manifest = cargoOnly ? {} : json('package.json');
  const deps = {...manifest.devDependencies,...manifest.dependencies,...manifest.optionalDependencies};
  const names = Object.keys(deps).filter(n => /^(?:electron(?:-builder|-updater)?|@tauri-apps\/(?:cli|api|plugin-[a-z0-9-]+))$/.test(n));
  const current = names.length && lock('.');
  const previous = o.previous && names.length && lock(o.previous);
  const old = previous && json(join(o.previous,'package.json'));
  const crates = names.some(n => /^@tauri-apps\/(?:api|plugin-)/.test(n)) &&
    cargoPackages(read(o.cargo ?? 'src-tauri/Cargo.lock'));
  for (const name of names) {
    const installed = json(join('node_modules',name,'package.json'));
    need(installed.name === name, 'wrong installed package');
    const data = {package:name,resolved:current(name,deps[name]),installed:version(installed.version)};
    const oldRange = old && (old.dependencies?.[name] ?? old.devDependencies?.[name] ?? old.optionalDependencies?.[name]);
    if (oldRange && exact(deps[name])) emit('version',{...data,source:'npm',previous:previous(name,oldRange),target:deps[name]});
    else emit('lockInstalled',data);
    if (!/^@tauri-apps\/(?:api|plugin-)/.test(name)) continue;
    const plugin = name.split('/')[1];
    const crate = plugin === 'api' ? 'tauri' : 'tauri-'+plugin;
    const rust = unique(crates.filter(c => c.name === crate),'missing or ambiguous Rust crate '+crate);
    emit('plugin',{name:plugin === 'api' ? 'core' : plugin.slice(7),js:data.installed,rust:version(rust.version)});
  }
  if (o.config || o.mode || o.new || o.offline || existsSync(file) || names.some(n => n.startsWith('@tauri-apps/'))) {
    const cfg = json(file);
    const mode = o.mode ?? (cfg.bundle?.createUpdaterArtifacts === 'v1Compatible' ? 'v1Compatible' :
      cfg.plugins?.updater || cfg.bundle?.createUpdaterArtifacts || deps['@tauri-apps/plugin-updater'] ? 'online' : 'manual');
    need(['manual','online','v1Compatible'].includes(mode),'unknown mode');
    const prior = o.previous && resolve(o.previous,'src-tauri/tauri.conf.json');
    if (prior) {
      need(realpathSync(prior) !== realpathSync(file),'expected a separate previous configuration');
      json(prior);
    }
    emit('tauri',{file:resolve(file),mode,previous:prior,newProject:o.new,offlineWindows:o.offline});
  }
  if (o.stack || existsSync('.github/desktop-version-targets.json')) {
    const stack = o.stack ?? unique(['electron','tauri'].filter(s => s === 'electron' ? deps.electron :
      names.some(n => n.startsWith('@tauri-apps/')) || existsSync(file)),'specify --stack');
    need(['electron','tauri'].includes(stack),'unknown stack');
    emit('template',{root:process.cwd(),stack});
  }
  const updates = o.update ? [o.update] : ['dist/win-unpacked/resources/app-update.yml',
    'dist/linux-unpacked/resources/app-update.yml'].filter(f => existsSync(f));
  need(!o.builder || updates.length,'missing packaged app-update.yml');
  for (const update of updates) {
    const build = o.builder ? load(read(o.builder)) : manifest.build;
    const publish = Array.isArray(build?.publish) ? unique(build.publish,'ambiguous publish provider') : build?.publish;
    const provider = typeof publish === 'string' ? publish : publish?.provider;
    read(update);
    emit('appUpdate',{file:resolve(update),provider:token(provider),channel:token(publish.channel ?? 'latest')});
  }
}
function rust(o, metadata, compiler) {
  need(o.windows7 !== o.modern, 'choose --windows7 or --modern for support policy');
  const packages = json(metadata).packages;
  const tauri = unique(packages.filter(p => p.name === 'tauri'),'expected one tauri crate');
  const msrv = packages.map(p => p.rust_version).filter(v => v != null)
    .map(v => version(/^\d+\.\d+$/.test(v) ? v+'.0' : v));
  need(msrv.length,'missing rust-version declarations');
  emit('rust',{toolchain:version(/^rustc (\S+)/.exec(read(compiler))?.[1]),msrv,
    tauri:version(tauri.version),windows7:!!o.windows7});
}
function capability(o, baseline, actual) {
  need(realpathSync(baseline) !== realpathSync(actual),'use a separate approved capability');
  const approved = json(baseline);
  json(actual);
  const allowedPermissions = approved.permissions.map(p => typeof p === 'string' ? p : p.identifier);
  for (const window of approved.windows) {
    for (const grant of approved.permissions.filter(p => p?.allow)) {
      emit('capability',{file:resolve(actual),window,allowedWindows:approved.windows,allowedPermissions,
        permission:grant.identifier,allow:grant.allow,deny:grant.deny});
    }
  }
}
function artifact(o, sums, ...files) {
  const lines = read(sums).split(/\r?\n/);
  for (const file of files) {
    need(statSync(file).isFile(),'expected file');
    const matches = lines.map(line => /^([0-9a-f]{64}) [ *](.+)$/i.exec(line)).filter(m => m?.[2] === basename(file));
    emit('artifact',{file:resolve(file),sha256:unique(matches,'missing or duplicate checksum')[1]});
  }
}
function webdav(o, har) {
  const last = new Map();
  const header = (arr,key) => arr.filter(h => h.name.toLowerCase() === key).map(h => h.value);
  const redact = tag => /^"[\x21\x23-\x7e\x80-\xff]*"$/.test(tag) ? '"'+digest(tag)+'"' : 'invalid';
  for (const {request:req,response:res} of json(har).log.entries) {
    const url = req.url;
    need(typeof url === 'string' && url.length, 'missing request URL');
    if (['GET','HEAD'].includes(req.method)) {
      const tags = header(res.headers,'etag');
      if (res.status === 200 && tags.length === 1) last.set(url,redact(tags[0]));
      else last.delete(url);
    } else if (req.method === 'PUT') {
      const headers = {};
      for (const name of ['if-match','if-none-match']) {
        const values = header(req.headers,name);
        need(values.length <= 1,'duplicate conditional header');
        if (values.length) headers[name] = name === 'if-match' ? redact(values[0]) : values[0] === '*' ? '*' : 'invalid';
      }
      emit('webdav',{mode:o.create ? 'create' : 'update',headers,etag:last.get(url)});
      last.delete(url);
    }
  }
}
function davLock(o, har) {
  const entries = json(har).log.entries;
  const get = (headers,name) => unique(headers.filter(h=>h.name.toLowerCase()===name),'missing or duplicate '+name).value;
  const lock = unique(entries.filter(e=>e.request.method==='LOCK'),'expected one LOCK');
  const time = entry => Date.parse(entry.startedDateTime);
  const {status,headers} = lock.response;
  need([200,201].includes(status) && Number.isFinite(lock.time) && lock.time >= 0,'invalid lock response');
  const token = get(headers,'lock-token');
  const timeout = /^Second-(\d+)$/i.exec(get(headers,'timeout'));
  need(/^<[^<>\s]+>$/.test(token) && timeout,'expected finite lock lifetime and token');
  const start = time(lock);
  const expiry = start + Number(timeout[1])*1000;
  const acquired = Math.ceil(start+lock.time);
  const writes = entries.filter(e=>e.request.method==='PUT' && e.request.url===lock.request.url);
  const guarded = writes.filter(e=>e.request.headers.some(h=>h.name.toLowerCase()==='if'));
  const owner = unique(guarded,'expected one guarded PUT');
  const sent = /^\(\s*(<[^<>\s]+>)\s*\)$/.exec(get(owner.request.headers,'if'));
  need(sent && [200,201,204].includes(owner.response.status),'expected successful single-token PUT');
  const others = writes.filter(e=>e!==owner);
  need(others.every(e=>time(e)>=acquired && time(e)<expiry && [200,201,204,423].includes(e.response.status)),
    'unrelated or inconclusive competing write');
  emit('lock',{acquiredToken:digest(token),writeToken:digest(sent[1]),acquired,expiry,write:time(owner),
    competingAttempts:others.length,competingWritesAccepted:others.filter(e=>e.response.status!==423).length});
}
function settings(o, initial, desired, reopened) {
  need(realpathSync(desired) !== realpathSync(reopened),'expected independent settings snapshot');
  const snapshots = [initial,desired,reopened].map(file => {
    const obj = json(file);
    need(obj && typeof obj === 'object' && !Array.isArray(obj),'expected settings object');
    return obj;
  });
  const values = [];
  const encode = obj => Object.fromEntries(Object.entries(obj).map(([k,v]) => {
    let n = values.findIndex(value => same(v,value));
    if (n < 0) n = values.push(v)-1;
    return [digest(k),n];
  }));
  const [old,expected,actual] = snapshots.map(encode);
  emit('settings',{old,edits:Object.fromEntries(Object.entries(expected).filter(([k,v]) => old[k] !== v)),
    deleted:Object.keys(old).filter(k => !Object.hasOwn(expected,k)),reopened:actual});
}
function upgrade(o, old, target, running, before, after) {
  for (const pair of [[target,running],[before,after]]) {
    const [a,b] = pair.map(file => statSync(file,{bigint:true}));
    need(a.isFile() && b.isFile() && a.size > 0n && b.size > 0n &&
      (a.dev !== b.dev || a.ino !== b.ino), 'expected independent nonempty upgrade files');
  }
  const ver = f => version(json(f).version);
  emit('upgrade',{previous:ver(old),target:ver(target),running:ver(running),
    retained:{data:digest(readFileSync(before))},reopened:{data:digest(readFileSync(after))}});
}
const commands = {project:[project,0],rust:[rust,2],capability:[capability,2],artifact:[artifact,2,Infinity],
  webdav:[webdav,1],lock:[davLock,1],settings:[settings,3],upgrade:[upgrade,5]};
if (process.argv.length === 3 && process.argv[2] === '--help') {
  console.log([
    'Usage: node collect.mjs [project] [options] or collect.mjs <command> <paths...>',
    'Commands: '+Object.keys(commands).join(', ')+'. Path order: references/collection.md.',
    'project: --previous old-project compares identity and key. --cargo Cargo.lock --config merged.json',
    '--mode online|manual|v1Compatible sets independent updater policy. Auto-detection can miss a removed updater.',
    '--offline requires bundled Windows WebView2. --new requires the root package version source.',
    '--builder electron-builder.yml --update app-update.yml --stack electron|tauri',
    'rust: --modern or --windows7. webdav: --create for a new object.',
  ].join('\n'));
} else try {
  const options = Object.fromEntries(['config','mode','previous','cargo','update','builder','stack'].map(k => [k,{type:'string'}]));
  for (const k of ['new','offline','windows7','modern','create']) options[k] = {type:'boolean'};
  const {values,positionals:[cmd='project',...files]} = parseArgs({options,allowPositionals:true});
  need(Object.hasOwn(commands,cmd),'unknown command');
  const allowed = {project:['config','mode','previous','cargo','update','builder','stack','new','offline'],
    rust:['windows7','modern'],webdav:['create']}[cmd] ?? [];
  need(Object.keys(values).every(k => allowed.includes(k) && values[k]),'invalid option for command');
  const [collect,min,max=min] = commands[cmd];
  need(files.length >= min && files.length <= max,'wrong number of paths');
  collect(values,...files);
  need(rows.length,'no supported records found');
  console.log(JSON.stringify(rows,null,2));
} catch (error) {
  console.error('collect:',error instanceof Missing ? error.message : 'unreadable or invalid input',
    '— see references/collection.md');
  process.exitCode = 2;
}
