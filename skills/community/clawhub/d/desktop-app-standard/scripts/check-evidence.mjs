import {closeSync, fstatSync, openSync, readFileSync, readSync, realpathSync, statSync} from 'node:fs';
import {relative, isAbsolute, join, sep} from 'node:path';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual as same} from 'node:util';
import {isIP} from 'node:net';
import {compare, exact, minor} from './core.mjs';
import {load} from './vendor/js-yaml.mjs';

const text = v => typeof v === 'string' && v.trim().length > 0;
const count = v => Number.isSafeInteger(v) && v >= 0;
const object = v => !!v && typeof v === 'object' && !Array.isArray(v);
const list = v => Array.isArray(v) && v.length > 0 && v.every(text);
const hex = v => typeof v === 'string' && /^[a-f\d]{64}$/i.test(v);
const rect = v => Array.isArray(v) && v.length === 4 && v.every(Number.isFinite) && v[0] < v[2] && v[1] < v[3];
const includes = (a,b) => a[0] <= b[0] && a[1] <= b[1] && a[2] >= b[2] && a[3] >= b[3];
function regular(file) {
  need(text(file) && statSync(file).isFile(), 'expected regular file');
  return file;
}
const read = file => readFileSync(regular(file), 'utf8').replace(/^\uFEFF/, '');
function sha(file) {
  const hash = createHash('sha256');
  const chunk = Buffer.alloc(1024 * 1024);
  const fd = openSync(regular(file), 'r');
  try {
    need(fstatSync(fd).size > 0, 'empty artifact');
    let size;
    while ((size = readSync(fd, chunk))) hash.update(chunk.subarray(0, size));
    return hash.digest('hex');
  } finally { closeSync(fd); }
}

class Violation extends Error {}
function need(ok, rule) {
  if (!ok) throw new Violation(rule);
}
function strings(row, names) {
  for (const name of names.split(' ')) need(text(row?.[name]), 'missing ' + name);
}
function https(url) {
  if (!text(url) || !/^https:\/\/[^/\\\s]/i.test(url) || !URL.canParse(url)) return false;
  const u = new URL(url);
  return !u.username && !u.password;
}

const rules = {
  lockInstalled(r) {
    strings(r,'package resolved installed');
    need(exact(r.resolved) && r.resolved === r.installed, 'installed version differs from lock');
  },
  artifact(r) {
    need(hex(r.sha256) && sha(r.file) === r.sha256.toLowerCase(), 'artifact digest mismatch');
  },
  template(r) {
    strings(r, 'root stack');
    need(['electron','tauri'].includes(r.stack), 'unknown template');
    const scripts = ['release-version','release-state',r.stack === 'electron' ? 'delivery-checks' : 'release-assets'];
    for (const script of scripts) {
      const file = join(r.root,'.github/scripts',script + '.mjs');
      need(text(read(file)), 'missing template helper');
    }
    const targets = JSON.parse(read(join(r.root,'.github/desktop-version-targets.json')));
    need(same(targets,JSON.parse(read(join(import.meta.dirname,'../references/version-targets.json')))), 'template targets changed');
  },
  version(r) {
    strings(r, 'package source previous resolved installed target');
    need(r.installed === r.resolved, 'installed version differs from lock');
    if (r.installed !== r.target) strings(r, 'reason revisitWhen');
  },
  plugin(r) {
    strings(r, 'js rust');
    need(exact(r.js) && exact(r.rust) && (r.name === 'core' ? minor(r.js) === minor(r.rust) : text(r.name) && r.js === r.rust),
      'Tauri JS and Rust versions differ');
  },
  telemetry(r) {
    need(r.initial === false && count(r.firstSend) && count(r.declaration) && count(r.consent) &&
      r.declaration <= r.consent && r.consent <= r.firstSend, 'telemetry before consent');
  },
  testRun(r) {
    strings(r, 'command environment result expected');
    need(r.exit === 0 && count(r.queued) && count(r.completed) && count(r.deadline) &&
      r.queued <= r.completed && r.completed <= r.deadline && r.result === r.expected, 'missing or incorrect task result');
  },
  channel(r) {
    strings(r, 'expected opened');
    need(r.expected === r.opened, 'wrong channel destination');
  },
  winget(r) {
    need(list(r.submitters) && r.submitters.length === 1 && https(r.finalUrl) && r.finalUrl === r.manifestUrl &&
      text(r.silentArgs) && r.installerExit === 0 && hex(r.sha256) && sha(r.file) === r.sha256.toLowerCase(), 'winget installer or submission');
  },
  delivery(r) {
    strings(r, 'sha builtSha publishedSha version installed manifest feed arch downloadedArch');
    need(/^[a-f\d]{40}$/i.test(r.sha) && r.sha === r.builtSha && r.sha === r.publishedSha &&
      [r.installed,r.manifest,r.feed].every(v => v === r.version) && r.arch === r.downloadedArch, 'delivery identity mismatch');
    const local = statSync(r.local, {bigint:true});
    const download = statSync(r.download, {bigint:true});
    need(local.dev !== download.dev || local.ino !== download.ino, 'expected independent download');
    need(sha(r.download) === sha(r.local), 'download differs');
  },
  electron(r) {
    const p = r.preferences;
    need(p?.sandbox === true && p.contextIsolation === true && p.webSecurity === true && p.nodeIntegration === false,
      'unsafe effective webPreferences');
    need(text(r.csp) && r.devToolsOpen === false, 'missing CSP or DevTools open in packaged window');
    need(count(r.ciTokens) && r.ciTokens === 0, 'embedded CI credentials');
  },
  permission(r) {
    strings(r, 'request check unknown');
    need(r.request === 'display-capture' && r.check === r.request && r.unknown === 'deny', 'capture handlers or default decision');
  },
  storage(r) {
    strings(r, 'backend');
    need(list(r.allowedBackends) && r.allowedBackends.includes(r.backend) && r.backend !== 'basic_text',
      'expected an approved encrypted storage backend');
    need(r.syncCalls === 0 && r.plaintextWrites === 0 && r.failedWritesReportedAsSuccess === 0,
      'synchronous credential access, plaintext fallback or hidden failure');
  },
  capability(r) {
    const config = JSON.parse(read(r.file));
    strings(r, 'window permission');
    need(list(r.allowedWindows) && r.allowedWindows.includes(r.window) && list(config.windows) &&
      config.windows.includes(r.window) && config.windows.every(w => r.allowedWindows.includes(w)) &&
      (config.webviews === undefined || (Array.isArray(config.webviews) && !config.webviews.length)) &&
      config.remote === undefined && (config.local === undefined || config.local === true), 'expected explicit local window scope');
    need(Array.isArray(config.permissions) && list(r.allowedPermissions) &&
      config.permissions.every(p => r.allowedPermissions.includes(p?.identifier ?? p)), 'unexpected capability permission');
    const grants = config.permissions.filter(p => p?.identifier === r.permission);
    need(grants.length === 1 && Array.isArray(r.allow) && r.allow.length && same(grants[0].allow,r.allow) &&
      same(grants[0].deny ?? [], r.deny ?? []), 'unexpected command scope');
  },
  noUpdate(r) {
    need(r.httpStatus === 204 && r.feedback === 'current' && r.downloads === 0 &&
      r.installs === 0 && r.errors === 0, '204 must not trigger failure, download or installation');
  },
  handoff(r) {
    strings(r, 'platform installed asset method');
    need(r.installed === r.asset && (r.method !== 'nsis' || (r.platform === 'windows' && r.installed === 'nsis')),
      'update format mismatch');
    need(count(r.verifiedAt) && count(r.installAt) && r.verifiedAt <= r.installAt &&
      count(r.pendingEdits) && r.pendingEdits === 0, 'installation before verification or with pending edits');
  },
  external(r) {
    need(list(r.origins) && r.origins.every(o => https(o) && new URL(o).origin === o), 'trusted HTTPS origins');
    need(https(r.opened) && r.origins.includes(new URL(r.opened).origin), 'unexpected external URL');
  },
  ipc(r, strict) {
    strings(r, 'origin command');
    need(list(r.allowedOrigins) && list(r.allowedCommands), 'missing IPC policy');
    need(r.allowedOrigins.includes(r.origin) && r.allowedCommands.includes(r.command), 'unauthorized IPC execution');
    if (!Object.hasOwn(r,'binding')) {
      const hint = 'recollect IPC with id, origin and command binding';
      need(!strict,hint);
      console.warn('LEGACY IPC',r.id,hint);
      if (!['validated','invalidAttempts','rejected','invalidEffects'].some(key=>Object.hasOwn(r,key))) return;
    } else {
      need(object(r.binding) && ['id','origin','command'].every(k=>r.binding[k] === r[k]),'IPC binding mismatch');
    }
    need(r.validated === true && count(r.invalidAttempts) && r.invalidAttempts > 0 &&
      r.rejected === r.invalidAttempts && r.invalidEffects === 0, 'missing argument validation or invalid IPC had effects');
  },
  tauri(r) {
    for (const key of ['newProject','offlineWindows'])
      if (Object.hasOwn(r,key)) need(typeof r[key] === 'boolean', 'invalid ' + key);
    const config = JSON.parse(read(r.file));
    const csp = config?.app?.security?.csp;
    need(text(csp) || (object(csp) && Object.values(csp).some(v => text(v) || list(v))), 'missing CSP');
    need(['online','manual','v1Compatible'].includes(r.mode), 'unknown update mode');
    const u = config.plugins?.updater;
    if (r.mode === 'manual') {
      need(!config.bundle?.createUpdaterArtifacts && !u, 'manual configuration still enables updater');
    } else {
      need(config.bundle?.createUpdaterArtifacts === (r.mode === 'online' ? true : r.mode), 'createUpdaterArtifacts mismatch');
      need(text(u?.pubkey) && !/^https?:/i.test(u.pubkey.trim()) && list(u.endpoints) && u.endpoints.every(https), 'updater public key or endpoints');
    }
    if (Object.hasOwn(r,'previous')) {
      const old = JSON.parse(read(r.previous));
      need(text(old.identifier) && old.identifier === config.identifier, 'identifier changed');
      if (old.plugins?.updater?.pubkey) need(old.plugins.updater.pubkey === u?.pubkey, 'updater trust changed');
    }
    if (r.offlineWindows === true) need(config.bundle?.windows?.webviewInstallMode?.type === 'offlineInstaller', 'offline WebView2');
    if (r.newProject === true) need(config.version === '../package.json', 'version source');
  },
  appUpdate(r) {
    const config = load(read(r.file));
    strings(r, 'provider channel');
    need(config?.provider === r.provider && (config.channel ?? 'latest') === r.channel, 'provider or channel drift');
    need(!config.token && !Object.keys(config.requestHeaders ?? {}).some(k => k.toLowerCase() === 'authorization'), 'embedded updater credentials');
  },
  rust(r) {
    need(exact(r.toolchain) && list(r.msrv) && r.msrv.every(v => exact(v) && compare(r.toolchain, v) >= 0), 'Rust below MSRV');
    need(exact(r.tauri), 'expected Tauri version');
    if (compare(r.tauri, '2.12.0') >= 0) need(compare(r.toolchain,'1.90.0') >= 0 && r.windows7 === false, '2.12 compatibility');
    if (compare(r.tauri, '2.13.0') >= 0) need(compare(r.toolchain,'1.92.0') >= 0, 'Tauri 2.13 requires Rust 1.92+');
  },
  native(r) {
    strings(r, 'arch loadedArch runner targetAbi loadedAbi');
    need(r.arch === r.loadedArch && r.runner === r.arch && r.targetAbi === r.loadedAbi, 'native architecture or ABI mismatch');
  },
  login(r) {
    need(r.initial === false && typeof r.requested === 'boolean' && r.system === r.requested &&
      r.reopened === r.system && r.tray === r.system, 'login readback differs');
  },
  identity(r) {
    strings(r, 'process window shortcut before after exe target');
    need(r.process === r.window && r.window === r.shortcut && r.before === r.after && r.exe === r.target,
      'taskbar ID, installer identity or target changed');
  },
  isolated(r) {
    for (const dir of [r.production,r.data,r.backup])
      need(text(dir) && statSync(dir).isDirectory(), 'expected profile directory');
    const production = realpathSync(r.production);
    for (const item of [r.data,r.backup]) {
      const path = realpathSync(item);
      for (const delta of [relative(production,path), relative(path,production)])
        need(isAbsolute(delta) || delta === '..' || delta.startsWith('..' + sep), 'overlapping profile paths');
    }
    need(r.registrations === 0 && r.forwards === 0, 'test changed system registration or forwarded');
  },
  invalidProfile(r) {
    need(r.opens === 0 && r.writes === 0 && r.forwards === 0 && r.registrations === 0, 'invalid profile caused side effects');
  },
  parallel(r) {
    need(isIP(r.host) && (r.host === '::1' || r.host.startsWith('127.')), 'expected loopback');
    need([r.port,r.installedPort].every(v => count(v) && v > 0 && v <= 65535) && r.port !== r.installedPort && r.windowPort === r.port, 'service port');
    strings(r, 'created read reopened');
    need(r.created === r.read && r.created === r.reopened, 'record lost');
  },
  window(r) {
    need(rect(r.normal) && rect(r.work) && rect(r.restored) && same(r.normal,r.minimizedSave) &&
      typeof r.maximized === 'boolean' && r.maximized === r.savedMaximized && includes(r.work,r.restored), 'window state lost or out of bounds');
    need(same(r.events, r.maximized ? ['restore','maximize','activate'] : ['restore','activate']), 'restore order');
  },
  titlebar(r) {
    need(rect(r.area) && rect(r.control) && includes(r.area,r.control) && r.clicks === 1 && r.dragClicks === 0, 'title bar hit testing');
  },
  lifecycle(r) {
    need(count(r.handlesBefore) && r.handlesBefore === r.handlesAfter && r.callbacksAfterClose === 0 &&
      r.instances === 1 && r.activations === 1, 'lifecycle leak or duplicate activation');
  },
  protected(r) {
    need(hex(r.original) && list(r.snapshots) && r.snapshots.every(hash => hash === r.original) && r.writes === 0, 'protected settings changed');
  },
  settings(r) {
    need(object(r.old) && object(r.edits) && Array.isArray(r.deleted) && r.deleted.every(text), 'settings inputs');
    const expected = {...r.old, ...r.edits};
    for (const key of r.deleted) delete expected[key];
    need(same(expected, r.reopened), 'settings readback differs');
  },
  migration(r) {
    need(object(r.expected) && same(r.expected,r.lockedReadback), 'behavior fix blocked by statistics');
    need(count(r.old) && count(r.added) && count(r.merged) && r.merged === r.old + r.added && r.retried === r.merged, 'counts lost or merged twice');
  },
  cleanup(r) {
    need(Array.isArray(r.entries) && r.entries.length && count(r.remaining), 'cleanup inventory');
    let bytes = 0;
    for (const item of r.entries) {
      need(count(item?.bytes) && ['active','paste','expired','foreign'].includes(item.state), 'unknown staging entry');
      need(item.exists === (item.state !== 'expired'), 'unsafe cleanup');
      if (item.state !== 'foreign' && item.exists) bytes += item.bytes;
    }
    need(r.remaining === bytes, 'incorrect retained bytes');
  },
  package(r) {
    strings(r, 'version running arch loadedArch platform host');
    need(r.version === r.running && r.arch === r.loadedArch && r.platform === r.host, 'wrong package runtime');
    need(hex(r.sha256) && sha(r.file) === r.sha256.toLowerCase(), 'artifact digest mismatch');
    need(r.exit === 0 && count(r.passed) && r.passed > 0, 'failed or empty smoke');
  },
  busy(r) {
    const {before,first,final} = r;
    const installed = s => object(s) && exact(s.version) && hex(s.payload) && s.uninstaller === true &&
      typeof s.shortcut === 'boolean' && hex(s.userData);
    need(['upgrade','uninstall'].includes(r.action) && ['running','locked'].includes(r.condition) &&
      installed(before) && count(r.firstExit) && object(final), 'invalid maintenance observation');
    if (r.crossAccount !== undefined) {
      const x = r.crossAccount;
      const sid = value => typeof value === 'string' && /^S-1-5-21-(?:[1-9]\d*-){3}[1-9]\d*$/.test(value);
      need(object(x) && sid(x.installerSid) && sid(x.userSid) && x.installerSid !== x.userSid &&
        x.holderSid === x.userSid && count(x.pid) && x.pid > 0, 'wrong maintenance or holder identity');
      need(r.blocked === true && x.aliveAfterAttempt === true &&
        (r.condition === 'running' ? r.closedNormally !== true : x.sharingViolation === 32),
        'other account interrupted or unverified sharing violation');
      need(hex(before.otherData) && before.otherData.toLowerCase() !== before.userData.toLowerCase() &&
        final.otherData === before.otherData, 'other account data missing or changed');
    }
    if (r.blocked === true) {
      need(same(before,first) && r.retryExit === 0 && r.released === true, 'partial change or missing retry');
      if (r.condition === 'running') need(r.stillRunning === true, 'app terminated before retry');
    } else {
      need(r.blocked === false && r.condition === 'running' && r.closedNormally === true &&
        r.firstExit === 0 && same(first,final), 'unexpected exit or unconfirmed close');
    }
    need(final.userData === before.userData, 'retained user data changed');
    if (r.action === 'upgrade') {
      need(installed(final) && compare(before.version,final.version) < 0 &&
        final.version === r.target && final.version === r.running && final.payload === r.expectedPayload &&
        final.shortcut === before.shortcut, 'incomplete upgrade');
    } else {
      need(final.version === null && final.payload === null && final.uninstaller === false &&
        final.shortcut === false && final.remainingManaged === 0, 'incomplete uninstall');
    }
  },
  upgrade(r) {
    strings(r, 'target running previous');
    need(r.previous !== r.target && r.target === r.running && object(r.retained) &&
      Object.keys(r.retained).length && same(r.retained,r.reopened), 'upgrade readback');
    if (exact(r.previous) && exact(r.target)) need(compare(r.previous,r.target) < 0, 'downgrade');
  },
  updateFailure(r) {
    const feedback = new Map([['current','current'],['queryFailed','error'],['missingAsset','unavailable'],['invalidSignature','error'],['offline','error']]);
    strings(r, 'before after feedback');
    need(feedback.get(r.result) === r.feedback && r.before === r.after && r.handoffs === 0, 'failed update handling');
  },
  webdav(r) {
    need(object(r.headers), 'missing request headers');
    const h = Object.entries(r.headers);
    const values = key => h.filter(([name]) => name.toLowerCase() === key).map(([,value]) => value);
    const match = values('if-match'), create = values('if-none-match');
    if (r.mode === 'create') need(same(create,['*']) && !match.length, 'expected conditional create');
    else need(r.mode === 'update' && typeof r.etag === 'string' && /^"[\x21\x23-\x7e\x80-\xff]*"$/.test(r.etag)
      && same(match,[r.etag]) && !create.length, 'expected matching strong ETag');
  },
  lock(r) {
    strings(r, 'acquiredToken writeToken');
    need(r.acquiredToken === r.writeToken && count(r.acquired) && count(r.write) && count(r.expiry) &&
      r.acquired <= r.write && r.write < r.expiry && r.competingWritesAccepted === 0 &&
      r.competingAttempts > 0 && count(r.competingAttempts), 'unprotected or conflicting write under lock');
  },
  sync(r) {
    need(count(r.limit) && count(r.retries) && r.retries <= r.limit && r.recordedSuccessOnFailure === 0, 'retry or success accounting');
    need(object(r.expected) && same(r.expected,r.first) && same(r.first,r.second), 'clients failed to converge');
    need(list(r.events), 'missing synchronization events');
    let uncertain = false, committed = false;
    for (const event of r.events) {
      need(['unknownWrite','read','write','commit','304-fast','decryptFailed'].includes(event), 'unknown event');
      if (event === 'write') need(!uncertain, 'write retried before read');
      if (event === 'unknownWrite') uncertain = true;
      if (event === 'read') uncertain = false;
      if (event === '304-fast') need(committed && !uncertain, '304 before local commit');
      if (event === 'commit') committed = true;
      if (['read','write','decryptFailed','unknownWrite'].includes(event)) committed = false;
    }
  },
  performance(r) {
    for (const run of [r.before,r.after]) {
      strings(run, 'hardware os power build data framework toolchain commit path cache start end metric unit');
      need(count(run.count) && run.count > 0 && Array.isArray(run.samples) && run.samples.length === run.count &&
        run.samples.every(v => Number.isFinite(v) && v >= 0), 'missing raw samples');
      if (['rss','workingSet','private','cpu'].includes(run.metric)) need(run.scope === 'processTree', 'process tree required');
    }
    for (const key of ['hardware','os','power','build','data','path','cache','start','end','metric','unit'])
      need(r.before[key] === r.after[key], 'comparison differs: ' + key);
  },
};

function checkBusyMatrix(rows) {
  const groups = new Map();
  for (const row of rows) {
    if (row.kind !== 'busy') continue;
    need(row.framework === undefined || text(row.framework), 'invalid busy framework');
    const group = JSON.stringify([row.framework ?? null, row.crossAccount ? 'crossAccount' : 'standard']);
    if (!groups.has(group)) groups.set(group,{ids:new Set(),seen:new Set()});
    const {ids,seen} = groups.get(group);
    need(!ids.has(row.id), 'duplicate busy id: ' + row.id);
    ids.add(row.id);
    seen.add(row.condition + '/' + row.action);
  }
  need(groups.size, 'Missing required evidence: busy');
  for (const [group,{seen}] of groups) {
    const missing = ['locked/uninstall','locked/upgrade','running/uninstall','running/upgrade']
      .filter(pair=>!seen.has(pair));
    need(!missing.length, 'Incomplete busy matrix ' + group + ': ' + missing.join(', '));
  }
}

if (process.argv.length === 3 && process.argv[2] === '--list-kinds') {
  console.log(Object.keys(rules).sort().join(','));
} else try {
  const [file,...args] = process.argv.slice(2);
  const matrix = args.indexOf('--busy-matrix');
  if (matrix !== -1) args.splice(matrix,1);
  if (!file || (args.length && !(args.length === 2 && args[0] === '--require'))) throw Error('usage');
  const requested = args[1];
  const required = new Set(requested?.split(','));
  for (const kind of required) need(Object.hasOwn(rules, kind), 'unknown kind');
  const strictIpc = required.has('ipc');
  const data = JSON.parse(read(file));
  need(Array.isArray(data) && data.length, 'empty');
  for (const [i,r] of data.entries()) {
    if (!object(r) || !text(r.kind) || !text(r.id) || !Object.hasOwn(rules,r.kind)) throw Error('invalid row ' + i);
    required.delete(r.kind);
    try { rules[r.kind](r,strictIpc); }
    catch (e) {
      console.error('[' + i + '] ' + r.kind + ' ' + JSON.stringify(r.id) + ': ' + (e instanceof Violation ? e.message : 'unreadable or invalid evidence'));
      process.exitCode = 1;
    }
  }
  if (required.size) {
    console.error('Missing required evidence: ' + [...required].join(', '));
    process.exitCode = 1;
  }
  if (!process.exitCode && matrix !== -1) {
    try { checkBusyMatrix(data); }
    catch (error) {
      if (!(error instanceof Violation)) throw error;
      console.error(error.message);
      process.exitCode = 1;
    }
  }
  if (!process.exitCode) console.log('Checked ' + data.length + ' records');
} catch {
  console.error('Expected a nonempty JSON array with known kind and id: node check-evidence.mjs <evidence.json> [--require kind,...] [--busy-matrix]');
  process.exitCode = 2;
}
